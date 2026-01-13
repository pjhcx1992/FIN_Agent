"""
A股数据自动更新服务
根据A股交易时间自动更新数据，非交易时间停止更新
"""
import threading
import time
from datetime import datetime, timedelta
import pytz
from typing import List, Dict, Any
import logging
from fin_agent.time_utils import is_a_share_trading_time, is_a_share_closing_time, get_next_trading_day_start
from fin_agent.tools.akshare_tools import (
    get_realtime_price, get_index_daily, get_technical_indicators,
    get_stock_basic, get_daily_price
)
from fin_agent.database import get_db
from fin_agent.db_operations import (
    create_stock_price, create_technical_indicator, 
    get_or_create_stock, create_fund_flow
)
import pandas as pd
from sqlalchemy.orm import Session


class DataUpdater:
    def __init__(self, watchlist: List[str] = None):
        """
        初始化数据更新服务
        :param watchlist: 关注的股票列表，默认为一些主要股票
        """
        if watchlist is None:
            # 默认关注一些主要的股票和指数
            self.watchlist = [
                '000001.SZ',  # 平安银行
                '600519.SH',  # 贵州茅台
                '300750.SZ',  # 宁德时代
                '002594.SZ',  # 比亚迪
                '601318.SH',  # 中国平安
            ]
        else:
            self.watchlist = watchlist
        
        self.is_running = False
        self.update_thread = None
        self.update_interval = 600  # 10分钟更新一次，单位为秒
        
        # 设置日志
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def update_single_stock(self, db_session: Session, ts_code: str):
        """
        更新单个股票的数据
        """
        try:
            # 获取股票基本信息
            stock_info = get_stock_basic(ts_code)
            if isinstance(stock_info, pd.DataFrame) and not stock_info.empty:
                stock_name = stock_info.iloc[0]['name']
                industry = stock_info.iloc[0].get('industry', None)
                market = stock_info.iloc[0].get('market', None)
            else:
                stock_name = ts_code
                industry = None
                market = None
            
            # 创建或获取股票记录
            stock = get_or_create_stock(db_session, ts_code, stock_name, industry, market)
            
            # 获取实时价格数据
            price_data = get_realtime_price(ts_code)
            if "Error" not in price_data and "No realtime data" not in price_data:
                try:
                    df = pd.read_json(price_data, orient='records')
                    if not df.empty:
                        row = df.iloc[0]
                        # 创建价格记录
                        create_stock_price(
                            db_session,
                            stock_id=stock.id,
                            date=datetime.now(),
                            open=float(row.get('open', 0)),
                            high=float(row.get('high', 0)),
                            low=float(row.get('low', 0)),
                            close=float(row.get('price', 0)),  # 使用当前价格作为收盘价
                            volume=int(row.get('volume', 0)),
                            turnover=float(row.get('amount', 0)) if 'amount' in row else None
                        )
                except Exception as e:
                    self.logger.error(f"处理价格数据时出错 {ts_code}: {e}")
            
            # 获取技术指标
            try:
                # 获取最近的技术指标
                indicators = get_technical_indicators(ts_code, '2026-01-01', datetime.now().strftime('%Y-%m-%d'))
                if isinstance(indicators, pd.DataFrame) and not indicators.empty:
                    latest = indicators.iloc[-1]  # 获取最新数据
                    for indicator_name in ['macd', 'rsi', 'kdj']:
                        if indicator_name in latest:
                            create_technical_indicator(
                                db_session,
                                stock_id=stock.id,
                                date=datetime.now(),
                                indicator_name=indicator_name,
                                value=float(latest[indicator_name])
                            )
            except Exception as e:
                self.logger.error(f"处理技术指标时出错 {ts_code}: {e}")
                
        except Exception as e:
            self.logger.error(f"更新股票 {ts_code} 时出错: {e}")
    
    def update_market_indices(self, db_session: Session):
        """
        更新市场指数数据
        """
        try:
            # 更新主要指数
            indices = {
                '000001.SH': '上证指数',   # SSE Composite Index
                '399001.SZ': '深证成指',  # SZSE Component Index
                '399006.SZ': '创业板指',  # ChiNext Composite Index
            }
            
            for ts_code, name in indices.items():
                try:
                    # 获取指数实时数据
                    price_data = get_realtime_price(ts_code)
                    if "Error" not in price_data and "No realtime data" not in price_data:
                        df = pd.read_json(price_data, orient='records')
                        if not df.empty:
                            row = df.iloc[0]
                            # 创建指数价格记录
                            stock = get_or_create_stock(db_session, ts_code, name)
                            create_stock_price(
                                db_session,
                                stock_id=stock.id,
                                date=datetime.now(),
                                open=float(row.get('open', 0)),
                                high=float(row.get('high', 0)),
                                low=float(row.get('low', 0)),
                                close=float(row.get('price', 0)),
                                volume=int(row.get('volume', 0)),
                                turnover=float(row.get('amount', 0)) if 'amount' in row else None
                            )
                except Exception as e:
                    self.logger.error(f"更新指数 {ts_code} 时出错: {e}")
        except Exception as e:
            self.logger.error(f"更新市场指数时出错: {e}")
    
    def update_data(self):
        """
        更新所有关注股票的数据
        """
        self.logger.info("开始更新数据...")
        
        db_gen = get_db()
        try:
            db_session: Session = next(db_gen)
            
            # 更新关注列表中的股票
            for ts_code in self.watchlist:
                self.update_single_stock(db_session, ts_code)
                # 为了不给API造成过大压力，每次更新后暂停一下
                time.sleep(1)
            
            # 更新市场指数
            self.update_market_indices(db_session)
            
            # 提交事务
            db_session.commit()
            self.logger.info("数据更新完成")
            
        except Exception as e:
            self.logger.error(f"更新数据时出错: {e}")
            if 'db_session' in locals():
                db_session.rollback()
        finally:
            if 'db_gen' in locals():
                next(db_gen, None)  # 关闭生成器
    
    def _run_update_loop(self):
        """
        数据更新主循环
        """
        last_closing_update = None
        
        while self.is_running:
            try:
                current_time = datetime.now(pytz.timezone('Asia/Shanghai'))
                
                # 检查是否接近收盘时间，准备收盘后更新
                if is_a_share_closing_time(current_time):
                    self.logger.info(f"接近收盘时间，准备收盘后数据更新: {current_time}")
                    # 等待到收盘后执行收盘后更新
                    time.sleep(300)  # 等待5分钟让市场数据稳定
                    
                    # 执行收盘后数据更新
                    self._perform_closing_update()
                    
                    # 记录本次收盘更新时间
                    last_closing_update = datetime.now(pytz.timezone('Asia/Shanghai')).date()
                    
                elif is_a_share_trading_time(current_time):
                    self.logger.info(f"当前为交易时间，执行数据更新: {current_time}")
                    self.update_data()
                    
                    # 等待下一个更新时间点（10分钟）
                    time.sleep(self.update_interval)
                else:
                    # 检查是否是交易日但已收盘，且今天还未执行收盘后更新
                    today = datetime.now(pytz.timezone('Asia/Shanghai')).date()
                    if (not is_a_share_trading_time(current_time) and 
                        current_time.weekday() < 5 and  # 是工作日
                        (last_closing_update != today or last_closing_update is None)):
                        # 检查是否过了正常收盘时间
                        if current_time.time() > time(15, 10):  # 收盘后10分钟
                            self.logger.info(f"收盘后数据更新: {current_time}")
                            self._perform_closing_update()
                            last_closing_update = today
                    
                    self.logger.info(f"当前非交易时间，暂停更新: {current_time}")
                    # 非交易时间，检查到下一个交易时间还需要多久
                    time.sleep(60)  # 每分钟检查一次是否进入交易时间
                    
            except Exception as e:
                self.logger.error(f"更新循环出错: {e}")
                time.sleep(60)  # 出错后等待1分钟再继续
    
    def _perform_closing_update(self):
        """
        执行收盘后数据更新，确保数据完整性
        """
        self.logger.info("开始执行收盘后数据更新...")
        
        db_gen = get_db()
        try:
            db_session: Session = next(db_gen)
            
            # 更新关注列表中的股票
            for ts_code in self.watchlist:
                self.update_single_stock(db_session, ts_code)
                # 为了不给API造成过大压力，每次更新后暂停一下
                time.sleep(1)
            
            # 更新市场指数
            self.update_market_indices(db_session)
            
            # 提交事务
            db_session.commit()
            self.logger.info("收盘后数据更新完成")
            
        except Exception as e:
            self.logger.error(f"收盘后数据更新出错: {e}")
            if 'db_session' in locals():
                db_session.rollback()
        finally:
            if 'db_gen' in locals():
                next(db_gen, None)  # 关闭生成器
    
    def start(self):
        """
        启动数据更新服务
        """
        if self.is_running:
            self.logger.warning("数据更新服务已在运行中")
            return
        
        self.is_running = True
        self.update_thread = threading.Thread(target=self._run_update_loop, daemon=True)
        self.update_thread.start()
        self.logger.info("数据更新服务已启动")
    
    def stop(self):
        """
        停止数据更新服务
        """
        self.is_running = False
        if self.update_thread:
            self.update_thread.join(timeout=5)  # 等待最多5秒
        self.logger.info("数据更新服务已停止")


# 全局数据更新服务实例
data_updater = None


def get_data_updater() -> DataUpdater:
    """
    获取数据更新服务实例
    """
    global data_updater
    if data_updater is None:
        data_updater = DataUpdater()
    return data_updater


if __name__ == "__main__":
    # 测试数据更新服务
    updater = DataUpdater()
    print(f"当前是否为A股交易时间: {is_a_share_trading_time()}")
    
    # 可以手动测试更新功能
    # updater.update_data()