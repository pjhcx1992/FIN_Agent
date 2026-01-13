# -*- coding: utf-8 -*-
"""
📈 龙头战法策略 - 本地化版本
🚀 捕捉热点板块 + 强势龙头股 + 高仓位运作
📦 数据源: AKShare
"""

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import warnings
warnings.filterwarnings('ignore')

# ========== 全局变量定义 ==========
class GlobalVar:
    def __init__(self):
        # 热门板块列表
        self.hot_sectors = []
        
        # 龙头股池（动态更新）
        self.leader_stocks = []
        self.leader_stock_cache = {}  # 缓存龙头股评分
        self.last_update_date = None  # 上次更新日期
        
        # 板块字典（用于快速查询）
        self.sector_stocks = {}  # {板块名: [股票列表]}
        self.stock_sector_map = {}  # {股票代码: 板块名}
        
        # 策略参数
        self.ma_short = 5
        self.ma_mid = 10
        self.ma_long = 20
        
        # 仓位管理 - 高胜率版
        self.max_position_ratio = 0.30  # 单只最大仓位30%（提升收益能力）
        self.max_stock_num = 3          # 保持3只（集中优质股）
        self.min_position_ratio = 0.25  # 最小仓位25%
        
        # 风险控制 - 高胜率版
        self.stop_loss_ratio = 0.065    # 止损6.5%（快速止损）
        self.use_momentum_profit = True  # 启用动能止盈策略
        self.limit_up_threshold = 0.095  # 涨停判定阈值9.5%
        self.momentum_weak_threshold = -0.03  # 单日跌3%即动能减弱（更敏感）
        self.profit_take_after_limit = 0.12  # 涨停后回落12%止盈（更早）
        self.min_profit_for_pullback = 0.06  # 回撤止盈最低收益6%（更早获利）
        self.drawdown_threshold = 0.10  # 回撤触发阈值10%（更严格）
        self.min_profit_target = 0.10  # 最低目标收益10%（更早获利）
        self.trailing_profit_start = 0.10  # 启动跟踪止盈的收益阈值10%（更早启动）
        
        # 市场状态
        self.market_trend = 'neutral'
        self.market_score = 0.5
        
        # 交易统计
        self.trade_count = 0
        self.buy_count = 0
        self.sell_count = 0
        self.win_trades = 0
        self.loss_trades = 0
        
        # 缓存
        self.sector_performance = {}
        self.sector_update_interval = 5  # 板块更新间隔（天）
        
        # 动态选股参数
        self.update_interval = 5  # 股票池更新间隔（天）
        self.max_stock_pool_size = 30  # 股票池最大规模
        
        # 回测参数
        self.initial_cash = 100000  # 初始资金10万元
        self.cash = self.initial_cash
        self.positions = {}  # {股票代码: {'amount': 数量, 'avg_cost': 成本, 'highest_price': 最高价}}
        self.total_value = self.initial_cash
        self.max_value = self.initial_cash  # 历史最大资产（用于计算回撤）
        self.max_drawdown = 0  # 最大回撤额
        self.max_drawdown_pct = 0  # 最大回撤百分比
        self.max_drawdown_peak = self.initial_cash  # 产生最大回撤时的峰值
        
        # 夏普比率计算相关
        self.daily_returns = []  # 每日收益率列表
        self.prev_total_value = self.initial_cash  # 前一日总资产
        self.commission_rate = 0.0003  # 佣金万3
        self.stamp_tax = 0.001  # 印花税千1
        self.min_commission = 5  # 最小佣金5元
        
        # 本地数据路径
        self.data_dir = '/Users/hcx/Documents/股票工具/fin-agent/data/all_a_stock_data_2years'
        self.market_data_dir = '/Users/hcx/Documents/股票工具/fin-agent/data/market_data'
        self.historical_sentiment_dir = '/Users/hcx/Documents/股票工具/fin-agent/data/historical_sentiment'  # 历史情绪数据目录
        self.market_data_cache = {}  # 市场数据缓存（PE、PB、市值等）
        self.sentiment_data_cache = {}  # 历史情绪数据缓存 {date: {stock_code: {...}}}
        self.use_historical_sentiment = True  # 启用历史情绪数据
        
        # 交易统计
        self.trade_count = 0  # 总交易次数
        self.buy_count = 0  # 买入次数
        self.sell_count = 0  # 卖出次数
        self.win_trades = 0  # 盈利次数
        self.loss_trades = 0  # 亏损次数
        
        # 动态板块配置（龙头带动小市值版）
        self.use_dynamic_sectors = True  # 保持动态板块识别
        self.min_sector_stocks = 6  # 板块最少股票数量
        self.max_sectors = 2  # 只选前2个最热门板块
        self.sector_top_n = 5  # 每个板块只选前5只龙头（总池约10只）
        
        # 跟随者策略（纯技术指标版）
        self.use_small_cap_follow = True  # 开启跟随者策略
        self.market_cap_min = 10  # 市值下限10亿（仅用于显示）
        self.market_cap_max = 100  # 市值上限100亿（仅用于显示）
        self.small_cap_ratio = 0.2  # 跟随者股票占比20%（3只中0.6只，实际约1只）
        self.follow_leader_sectors = True  # 限制在龙头板块内
        self.select_middle_range = True  # 从中段选股（剩除前10%龙头）
        
        # 基本面筛选（使用市场数据：PE、PB、市值、换手率）
        self.use_fundamental_filter = True  # 启用基本面筛选
        self.fundamental_weight = 0.20  # 基本面权重20%（技术面80%）
        # 基本面评分标准（总分20分）
        self.pe_threshold = 30  # 市盈率 < 30，得5分
        self.pb_threshold = 3   # 市净率 < 3，得5分
        self.mv_threshold = 50  # 总市值 > 50亿，得5分（单位：亿）
        self.turnover_threshold = 10  # 换手率 < 10%，得5分（筹码稳定）
        
        # 市场情绪评分（新增，总分10分）
        self.use_sentiment_filter = True  # 启用市场情绪筛选
        self.sentiment_weight = 0.10  # 情绪权重10%（技术75%+基本20%+情绪10%=105分）
        # 情绪评分标准（总分10分）
        self.momentum_threshold = 5  # 短期涨跌幅 > 5%，得3分（强势动量）
        self.volume_ratio_threshold = 1.5  # 成交额比 > 1.5倍，得3分（资金关注）
        self.relative_strength_days = 60  # 相对强度周期60日
        self.price_momentum_positive = True  # 当日涨速 > 0，得2分（持续上涨）
        
        # 资金流入配置（平衡版）
        self.use_money_flow = True  # 启用资金流入筛选
        self.min_money_flow_days = 4  # 连续4天资金流入（适度要求）
        self.min_flow_ratio = 0.05  # 净流入占比≥5%（适度要求）
        
        self.debug_mode = True  # 开启调试模式
        self.verbose = False  # 关闭详细日志，减少输出

# 初始化全局变量
g = GlobalVar()

# ========== 数据获取函数 ==========
def get_stock_data(stock_code, start_date, end_date, max_retries=3):
    """
    从本地文件获取股票历史数据
    """
    try:
        # 转换股票代码格式
        if stock_code.endswith('.XSHE'):
            code = stock_code.replace('.XSHE', '')
        elif stock_code.endswith('.XSHG'):
            code = stock_code.replace('.XSHG', '')
        else:
            code = stock_code
        
        # 构建本地文件路径
        file_path = f"{g.data_dir}/{code}.csv"
        
        if not pd.io.common.file_exists(file_path):
            return None
        
        # 读取CSV文件
        df = pd.read_csv(file_path)
        
        if df is None or df.empty:
            return None
        
        # 检查列名，如果需要则重命名
        if '日期' in df.columns:
            df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'money'
            }, inplace=True)
        
        # 处理日期
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
        
        # 重命名 amount 为 money
        if 'amount' in df.columns and 'money' not in df.columns:
            df.rename(columns={'amount': 'money'}, inplace=True)
        
        # 筛选日期范围
        if isinstance(start_date, str):
            start_date = pd.to_datetime(start_date)
        if isinstance(end_date, str):
            end_date = pd.to_datetime(end_date)
        
        mask = (df.index >= start_date) & (df.index <= end_date)
        df = df[mask]
        
        return df if not df.empty else None
        
    except Exception as e:
        if g.debug_mode:
            print(f"获取{stock_code}本地数据失败: {str(e)}")
        return None

def get_index_data(index_code, start_date, end_date):
    """
    从本地获取指数数据
    """
    try:
        # 转换指数代码
        if index_code == '399006.XSHE':  # 创业板指
            code = '399006'
        elif index_code == '000300.XSHG':  # 沪深300
            code = '000300'
        else:
            code = index_code.split('.')[0]
        
        # 尝试从本地读取指数数据
        file_path = f"{g.data_dir}/{code}.csv"
        
        if pd.io.common.file_exists(file_path):
            df = pd.read_csv(file_path)
            df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume'
            }, inplace=True)
            
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # 筛选日期范围
            if isinstance(start_date, str):
                start_date = pd.to_datetime(start_date)
            if isinstance(end_date, str):
                end_date = pd.to_datetime(end_date)
            
            mask = (df.index >= start_date) & (df.index <= end_date)
            return df[mask]
        
        # 如果本地没有，尝试使用akshare获取
        df = ak.stock_zh_index_daily(symbol=f"sz{code}")
        
        if df is not None and not df.empty:
            df.rename(columns={
                'date': 'date',
                'open': 'open',
                'close': 'close',
                'high': 'high',
                'low': 'low',
                'volume': 'volume'
            }, inplace=True)
            
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            mask = (df.index >= start_date) & (df.index <= end_date)
            return df[mask]
            
    except Exception as e:
        if g.debug_mode:
            print(f"获取指数{index_code}数据失败: {str(e)}")
        return None

def load_market_data():
    """
    加载市场数据（PE、PB、总市值、换手率等）
    从本地缓存读取，仅用于基本面评分
    注：情绪数据已移至 load_sentiment_data_for_date()
    """
    try:
        market_file = f"{g.market_data_dir}/a_stock_spot_data.csv"
        if not os.path.exists(market_file):
            print("\n⚠️ 市场数据文件不存在，基本面筛选将被禁用")
            print(f"   请先运行: python download_market_data.py")
            g.use_fundamental_filter = False
            return
        
        df = pd.read_csv(market_file)
        
        if df.empty:
            print("\n⚠️ 市场数据为空，基本面筛选将被禁用")
            g.use_fundamental_filter = False
            return
        
        # 构建缓存字典：仅基本面数据
        for _, row in df.iterrows():
            stock_code = str(row['代码'])
            g.market_data_cache[stock_code] = {
                # 基本面指标
                'pe': row['市盈率-动态'] if '市盈率-动态' in df.columns and pd.notna(row['市盈率-动态']) else None,
                'pb': row['市净率'] if '市净率' in df.columns and pd.notna(row['市净率']) else None,
                'total_mv': row['总市值'] / 100000000 if '总市值' in df.columns and pd.notna(row['总市值']) else None,  # 转为亿
                'turnover': row['换手率'] if '换手率' in df.columns and pd.notna(row['换手率']) else None,
                'name': row['名称'] if '名称' in df.columns else None,
            }
        
        print(f"\n✅ 市场数据加载成功: {len(g.market_data_cache)} 只股票")
        
        # 统计数据完整性
        pe_count = sum(1 for v in g.market_data_cache.values() if v['pe'] is not None)
        pb_count = sum(1 for v in g.market_data_cache.values() if v['pb'] is not None)
        mv_count = sum(1 for v in g.market_data_cache.values() if v['total_mv'] is not None)
        
        print(f"   📊 基本面数据:")
        print(f"      PE: {pe_count}/{len(g.market_data_cache)} ({pe_count/len(g.market_data_cache)*100:.1f}%)")
        print(f"      PB: {pb_count}/{len(g.market_data_cache)} ({pb_count/len(g.market_data_cache)*100:.1f}%)")
        print(f"      市值: {mv_count}/{len(g.market_data_cache)} ({mv_count/len(g.market_data_cache)*100:.1f}%)")
        
    except Exception as e:
        print(f"\n❌ 加载市场数据失败: {e}")
        g.use_fundamental_filter = False

def load_sentiment_data_for_date(date):
    """
    加载指定日期的市场情绪数据
    
    参数:
        date: datetime或str格式的日期
    
    返回:
        bool: 加载成功返回true
    """
    if not g.use_historical_sentiment or not g.use_sentiment_filter:
        return False
    
    try:
        # 转换日期格式
        if isinstance(date, str):
            date_str = date
            date_obj = pd.to_datetime(date)
        else:
            date_str = date.strftime('%Y-%m-%d')
            date_obj = date
        
        # 检查缓存
        if date_str in g.sentiment_data_cache:
            return True
        
        # 构建文件路径
        file_path = f"{g.historical_sentiment_dir}/{date_str}.csv"
        
        if not os.path.exists(file_path):
            # 文件不存在，尝试往前找最近3天的数据
            for i in range(1, 4):
                prev_date = date_obj - timedelta(days=i)
                prev_date_str = prev_date.strftime('%Y-%m-%d')
                alt_file_path = f"{g.historical_sentiment_dir}/{prev_date_str}.csv"
                
                if os.path.exists(alt_file_path):
                    file_path = alt_file_path
                    date_str = prev_date_str
                    break
            else:
                # 没找到任何数据
                return False
        
        # 读取CSV文件
        df = pd.read_csv(file_path)
        
        if df.empty:
            return False
        
        # 构建情绪数据缓存
        sentiment_dict = {}
        for _, row in df.iterrows():
            stock_code = str(row['代码'])
            sentiment_dict[stock_code] = {
                # 市场情绪指标
                'change_pct': row['涨跌幅'] if '涨跌幅' in df.columns and pd.notna(row['涨跌幅']) else None,
                'money': row['成交额'] if '成交额' in df.columns and pd.notna(row['成交额']) else None,
                'change_60d': row['60日涨跌幅'] if '60日涨跌幅' in df.columns and pd.notna(row['60日涨跌幅']) else None,
                'change_ytd': row['年初至今涨跌幅'] if '年初至今涨跌幅' in df.columns and pd.notna(row['年初至今涨跌幅']) else None,
                'price_speed': row['涨速'] if '涨速' in df.columns and pd.notna(row['涨速']) else None,
            }
        
        # 存入缓存
        g.sentiment_data_cache[date_str] = sentiment_dict
        
        return True
        
    except Exception as e:
        if g.debug_mode:
            print(f"   ⚠️ 加载{date_str}情绪数据失败: {e}")
        return False

def check_historical_sentiment_data():
    """
    检查历史情绪数据是否存在
    """
    if not os.path.exists(g.historical_sentiment_dir):
        print("\n⚠️ 历史情绪数据目录不存在")
        print(f"   请先运行: python download_historical_sentiment.py")
        g.use_historical_sentiment = False
        g.use_sentiment_filter = False
        return False
    
    # 统计文件数量
    files = [f for f in os.listdir(g.historical_sentiment_dir) if f.endswith('.csv')]
    
    if len(files) == 0:
        print("\n⚠️ 历史情绪数据目录为空")
        print(f"   请先运行: python download_historical_sentiment.py")
        g.use_historical_sentiment = False
        g.use_sentiment_filter = False
        return False
    
    print(f"\n✅ 历史情绪数据检查通过: {len(files)} 个交易日")
    return True

def get_fundamental_score(stock_code):
    """
    计算股票的基本面评分（总分20分）
    评分标准：
    1. 市盈率(PE) < 30 且 > 0：+5分
    2. 市净率(PB) < 3：+5分
    3. 总市值 > 50亿：+5分
    4. 换手率 < 10%：+5分
    """
    if not g.use_fundamental_filter or stock_code not in g.market_data_cache:
        return 0
    
    data = g.market_data_cache[stock_code]
    score = 0
    
    # 1. 市盈率评分（5分）
    if data['pe'] is not None:
        if 0 < data['pe'] < g.pe_threshold:
            score += 5
    
    # 2. 市净率评分（5分）
    if data['pb'] is not None:
        if data['pb'] < g.pb_threshold:
            score += 5
    
    # 3. 总市值评分（5分）
    if data['total_mv'] is not None:
        if data['total_mv'] > g.mv_threshold:
            score += 5
    
    # 4. 换手率评分（5分）
    if data['turnover'] is not None:
        if data['turnover'] < g.turnover_threshold:
            score += 5
    
    return score

def get_sentiment_score(stock_code, current_date=None):
    """
    计算股票的市场情绪评分（总分10分）
    评分标准：
    1. 短期动量强势：当日涨跌幅 > 5%，+3分
    2. 资金关注度高：成交额大（假设 > 5亿），+3分
    3. 相对强度领先：60日涨跌幅 > 10%，+2分
    4. 情绪持续性好：当日涨速 > 0，+2分
    
    参数:
        stock_code: 股票代码
        current_date: 当前日期（用于加载历史情绪数据）
    """
    if not g.use_sentiment_filter:
        return 0
    
    # 尝试从历史情绪数据获取
    if g.use_historical_sentiment and current_date is not None:
        # 转换日期格式
        if isinstance(current_date, str):
            date_str = current_date
        else:
            date_str = current_date.strftime('%Y-%m-%d')
        
        # 检查缓存
        if date_str in g.sentiment_data_cache:
            if stock_code in g.sentiment_data_cache[date_str]:
                data = g.sentiment_data_cache[date_str][stock_code]
            else:
                return 0  # 股票不在当日数据中
        else:
            # 尝试加载该日期的数据
            if load_sentiment_data_for_date(current_date):
                if stock_code in g.sentiment_data_cache.get(date_str, {}):
                    data = g.sentiment_data_cache[date_str][stock_code]
                else:
                    return 0
            else:
                return 0  # 无法加载数据
    else:
        # 降级：使用market_data_cache（如果有）
        if stock_code not in g.market_data_cache:
            return 0
        data = g.market_data_cache[stock_code]
    
    score = 0
    
    # 1. 短期动量评分（3分）
    if data.get('change_pct') is not None:
        if data['change_pct'] > g.momentum_threshold:
            score += 3
    
    # 2. 资金关注度评分（3分）
    if data.get('money') is not None:
        # 成交额 > 5亿（500000000）
        if data['money'] > 500000000:
            score += 3
    
    # 3. 相对强度评分（2分）
    if data.get('change_60d') is not None:
        if data['change_60d'] > 10:  # 60日涨幅 > 10%
            score += 2
    
    # 4. 情绪持续性评分（2分）
    if data.get('price_speed') is not None:
        if data['price_speed'] > 0:  # 当日涨速为正
            score += 2
    
    return score

def calculate_ma(data, period):
    """
    计算移动平均线
    """
    if len(data) < period:
        return None
    return data.rolling(window=period).mean()

def get_market_cap(stock_code):
    """
    获取股票市值（亿元）
    注：由于本地数据不包含市值，这里用价格×成交量估算
    实际应用时可使用 ak.stock_a_lg_indicator() 获取真实市值
    """
    try:
        # 从本地文件读取最近一天的数据
        file_path = os.path.join(g.data_dir, f"{stock_code}.csv")
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            if len(df) > 0:
                # 使用最近一天的数据估算市值
                latest = df.iloc[-1]
                price = latest['close']
                volume = latest['volume']
                # 简单估算：市值 ≈ 成交量 × 价格 / 100万（转换为亿元）
                # 这是个粗略估算，实际应使用真实总股本
                market_cap = (volume * price) / 1000000  # 转换为亿元
                return market_cap
        return None
    except:
        return None

def get_financial_data(stock_code):
    """
    获取股票财务数据
    注：由于本地数据不包含财务指标，这里模拟返回
    实际应用时可使用 ak.stock_financial_analysis_indicator() 获取真实数据
    
    返回格式: {
        'net_profit': 净利润（亿元）,
        'revenue': 营业收入（亿元）,
        'deduct_profit': 扣非净利润（亿元）
    }
    """
    try:
        # 模拟财务数据：根据股票价格和成交量简单估算
        file_path = os.path.join(g.data_dir, f"{stock_code}.csv")
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            if len(df) > 20:
                # 使用近期数据估算财务指标
                recent = df.tail(20)
                avg_price = recent['close'].mean()
                avg_volume = recent['volume'].mean()
                
                # 粗略估算：成交量大、价格高的股票假设财务较好
                estimated_revenue = (avg_volume * avg_price) / 10000  # 估算营收
                estimated_profit = estimated_revenue * 0.1  # 假设10%净利率
                
                # 注意：这是非常粗略的估算，实际应用必须使用真实财务数据
                return {
                    'net_profit': max(0.1, estimated_profit),  # 保证有一个正值
                    'revenue': max(1, estimated_revenue),
                    'deduct_profit': max(0.05, estimated_profit * 0.9)
                }
        return None
    except:
        return None

def get_money_flow_data(stock_code, current_date):
    """
    获取股票资金流入数据（模拟）
    注：由于本地数据不包含资金流向，这里用成交量和价格模拟
    实际应用时可使用 ak.stock_individual_fund_flow() 获取真实数据
    """
    try:
        end_date = current_date
        start_date = current_date - timedelta(days=10)
        
        df = get_stock_data(stock_code, start_date, end_date)
        
        if df is None or len(df) < 3:
            return None
        
        # 模拟资金流入：价涨量增 ≈ 资金流入
        df['money_flow'] = 0.0
        for i in range(1, len(df)):
            price_change = (df['close'].iloc[i] - df['close'].iloc[i-1]) / df['close'].iloc[i-1]
            volume_ratio = df['volume'].iloc[i] / df['volume'].iloc[i-1] if df['volume'].iloc[i-1] > 0 else 1
            
            # 简化模型：价涨量增为正，价跌量增为负
            if price_change > 0 and volume_ratio > 1:
                df.loc[df.index[i], 'money_flow'] = price_change * volume_ratio * 100
            elif price_change < 0 and volume_ratio > 1:
                df.loc[df.index[i], 'money_flow'] = price_change * volume_ratio * 100
            else:
                df.loc[df.index[i], 'money_flow'] = price_change * 50
        
        # 计算净流入比例
        df['flow_ratio'] = df['money_flow'] / 100  # 简化比例
        
        return df[['close', 'volume', 'money_flow', 'flow_ratio']].tail(5)
        
    except Exception as e:
        return None

# ========== 初始化板块映射 ==========
def init_sector_mapping():
    """
    初始化板块映射关系
    """
    g.sector_stocks = {
        '新能源': ['300750', '002594', '601012', '300274', '688599'],
        '芯片半导体': ['002415', '603986', '688981', '002049', '300782'],
        '医药医疗': ['600276', '300015', '603259', '300347', '688185'],
        '白酒消费': ['600519', '000858', '000568', '600809', '603369'],
        '科技互联': ['300059', '002475', '002230', '300454', '002938'],
        '金融地产': ['600036', '000001', '601318', '600030', '000002'],
        '家电制造': ['000333', '000651', '600690', '002032', '603833'],
        '军工国防': ['600118', '002013', '000768', '600893', '002179'],
        '新基建': ['601888', '600900', '601668', '600028', '601012'],
        '人工智能': ['002230', '002410', '300033', '002405', '300496'],
    }
    
    # 构建反向映射
    for sector, stocks in g.sector_stocks.items():
        for stock in stocks:
            g.stock_sector_map[stock] = sector
    
    if g.debug_mode:
        print(f"✅ 板块映射初始化完成: {len(g.sector_stocks)}个板块, {len(g.stock_sector_map)}只股票")

def get_dynamic_sectors():
    """
    动态获取全市场板块分类
    使用AKShare获取最新的板块数据
    """
    try:
        import time
        print("  正在获取板块列表...")
        
        # 获取板块成分股
        sector_df = ak.stock_board_industry_name_em()
        
        if sector_df is None or sector_df.empty:
            print("  ⚠️ 无法获取板块数据")
            return False
        
        print(f"  发现 {len(sector_df)} 个板块，开始解析...")
        
        # 清空现有映射
        g.sector_stocks = {}
        g.stock_sector_map = {}
        
        sector_count = 0
        total_stocks = 0
        
        # 遍历所有板块（限制数量避免太慢）
        for idx, row in sector_df.iterrows():
            if sector_count >= g.max_sectors:
                break
            
            sector_name = row['板块名称']
            
            try:
                # 获取该板块的成分股
                sector_stocks_df = ak.stock_board_industry_cons_em(symbol=sector_name)
                
                if sector_stocks_df is None or len(sector_stocks_df) < g.min_sector_stocks:
                    continue
                
                # 按市值排序，只选取前5只龙头股（新增）
                if '总市值' in sector_stocks_df.columns:
                    sector_stocks_df = sector_stocks_df.sort_values('总市值', ascending=False)
                
                # 提取股票代码（去掉市场后缀）
                stock_codes = []
                for code in sector_stocks_df['代码'].tolist()[:g.sector_top_n]:  # 从10只改为5只
                    clean_code = code.split('.')[0] if '.' in code else code
                    stock_codes.append(clean_code)
                
                if len(stock_codes) >= g.min_sector_stocks:
                    g.sector_stocks[sector_name] = stock_codes
                    
                    # 构建反向映射
                    for stock in stock_codes:
                        g.stock_sector_map[stock] = sector_name
                    
                    sector_count += 1
                    total_stocks += len(stock_codes)
                    
                    # 每5个板块输出一次进度
                    if sector_count % 5 == 0:
                        print(f"  已解析 {sector_count} 个板块...")
                
                # 避免请求过快
                time.sleep(0.1)
                    
            except Exception as e:
                continue
        
        if g.debug_mode:
            print(f"\n✅ 动态板块获取完成: {sector_count}个板块, {total_stocks}只股票")
            if sector_count > 0:
                sector_list = list(g.sector_stocks.keys())
                print(f"🔥 覆盖板块：")
                for i in range(0, min(len(sector_list), 15), 5):
                    print(f"   {', '.join(sector_list[i:i+5])}")
        
        return sector_count > 0
        
    except Exception as e:
        print(f"\n⚠️ 动态板块获取失败: {str(e)}")
        return False

# ========== 动态更新股票池 ==========
def update_leader_pool(current_date):
    """
    动态更新龙头股池
    """
    if g.last_update_date is not None:
        days_diff = (current_date - g.last_update_date).days
        if days_diff < g.update_interval:
            return
    
    print(f"\n🔄 更新龙头股池: {current_date.strftime('%Y-%m-%d')}")
    
    # 识别热门板块
    hot_sectors = identify_hot_sectors(current_date)
    g.hot_sectors = hot_sectors
    
    # 从热门板块中选择龙头股
    leader_candidates = []
    
    for sector in hot_sectors:
        if sector in g.sector_stocks:
            stocks = g.sector_stocks[sector]
            sector_leaders = rank_sector_leaders(current_date, stocks)
            leader_candidates.extend(sector_leaders[:2])
    
    # 综合排序
    leader_candidates.sort(key=lambda x: x['score'], reverse=True)
    g.leader_stocks = [s['stock'] for s in leader_candidates[:g.max_stock_pool_size]]
    g.leader_stock_cache = {s['stock']: s for s in leader_candidates[:g.max_stock_pool_size]}
    g.last_update_date = current_date
    
    if g.debug_mode:
        print(f"✅ 股票池已更新: {len(g.leader_stocks)}只")
        print(f"🔥 热门板块: {', '.join(hot_sectors[:5])}")

def identify_hot_sectors(current_date):
    """
    识别热门板块
    """
    sector_scores = {}
    end_date = current_date
    start_date = current_date - timedelta(days=30)
    
    for sector, stocks in g.sector_stocks.items():
        sector_momentum = 0
        sector_volume = 0
        valid_count = 0
        
        for stock in stocks:
            try:
                df = get_stock_data(stock, start_date, end_date)
                
                if df is None or len(df) < 10:
                    continue
                
                closes = df['close'].values
                volumes = df['volume'].values
                
                # 计算近5日涨幅
                if len(closes) >= 6:
                    momentum = (closes[-1] / closes[-6] - 1) * 100
                    sector_momentum += momentum
                
                # 计算成交量变化
                if len(volumes) >= 10:
                    vol_ma10 = np.mean(volumes[-10:])
                    vol_ratio = volumes[-1] / vol_ma10 if vol_ma10 > 0 else 1
                    sector_volume += vol_ratio
                
                valid_count += 1
                
            except:
                continue
        
        if valid_count > 0:
            avg_momentum = sector_momentum / valid_count
            avg_volume = sector_volume / valid_count
            score = avg_momentum * 0.7 + (avg_volume - 1) * 20 * 0.3
            sector_scores[sector] = score
    
    sorted_sectors = sorted(sector_scores.items(), key=lambda x: x[1], reverse=True)
    return [s[0] for s in sorted_sectors if s[1] > 0][:5]

def rank_sector_leaders(current_date, stocks):
    """
    板块内龙头排序
    """
    leaders = []
    end_date = current_date
    start_date = current_date - timedelta(days=60)
    
    for stock in stocks:
        try:
            df = get_stock_data(stock, start_date, end_date)
            
            if df is None or len(df) < 20:
                continue
            
            closes = df['close'].values
            volumes = df['volume'].values
            money = df['money'].values if 'money' in df.columns else volumes * closes
            
            current_price = closes[-1]
            
            if current_price < 3:
                continue
            
            score = 0
            
            # 1. 市场地位（成交额）
            if len(money) >= 5:
                avg_turnover = np.mean(money[-5:]) / 100000000
                if avg_turnover >= 10:
                    score += 25
                elif avg_turnover >= 5:
                    score += 15
                elif avg_turnover >= 2:
                    score += 5
            
            # 2. 价格动量
            if len(closes) >= 11:
                momentum_5 = (closes[-1] / closes[-6] - 1) * 100
                momentum_10 = (closes[-1] / closes[-11] - 1) * 100
                
                if momentum_5 > 10:
                    score += 25
                elif momentum_5 > 5:
                    score += 15
                elif momentum_5 > 0:
                    score += 5
                
                if momentum_10 > 15:
                    score += 20
                elif momentum_10 > 8:
                    score += 10
            
            # 3. 成交量
            if len(volumes) >= 20:
                vol_ma20 = np.mean(volumes[-20:])
                recent_vol = np.mean(volumes[-5:])
                if recent_vol > vol_ma20 * 1.5:
                    score += 15
                elif recent_vol > vol_ma20:
                    score += 8
            
            # 4. 价格位置
            if len(closes) >= 20:
                high_20 = np.max(closes[-20:])
                low_20 = np.min(closes[-20:])
                if high_20 > low_20:
                    position = (current_price - low_20) / (high_20 - low_20)
                    if position > 0.8:
                        score += 15
                    elif position > 0.6:
                        score += 8
            
            leaders.append({
                'stock': stock,
                'score': score,
                'price': current_price
            })
            
        except:
            continue
    
    leaders.sort(key=lambda x: x['score'], reverse=True)
    return leaders

# ========== 市场趋势判断 ==========
def analyze_market_trend(current_date):
    """
    分析市场趋势
    """
    try:
        end_date = current_date
        start_date = current_date - timedelta(days=90)
        
        df = get_index_data('399006.XSHE', start_date, end_date)
        
        if df is None or len(df) < 30:
            return 'neutral', 0.5
        
        closes = df['close'].values
        volumes = df['volume'].values
        
        ma10 = calculate_ma(pd.Series(closes), 10).iloc[-1]
        ma20 = calculate_ma(pd.Series(closes), 20).iloc[-1]
        current_price = closes[-1]
        
        score = 0.5
        
        if current_price > ma10:
            score += 0.15
        if current_price > ma20:
            score += 0.15
        
        if len(closes) >= 10:
            momentum_5 = (closes[-1] / closes[-5] - 1) * 100
            momentum_10 = (closes[-1] / closes[-10] - 1) * 100
            
            if momentum_5 > 5:
                score += 0.1
            if momentum_10 > 8:
                score += 0.1
        
        if len(volumes) >= 20:
            vol_ma20 = np.mean(volumes[-20:])
            if volumes[-1] > vol_ma20 * 1.5:
                score += 0.1
        
        score = max(0.1, min(0.95, score))
        
        if score > 0.7:
            return 'bullish', score
        elif score < 0.4:
            return 'bearish', score
        else:
            return 'neutral', score
            
    except:
        return 'neutral', 0.5

# ========== 强势股识别 ==========
def identify_strong_stocks(current_date):
    """
    识别强势股
    """
    strong_stocks = []
    end_date = current_date
    start_date = current_date - timedelta(days=60)
    
    if not g.leader_stocks:
        return strong_stocks
    
    for stock in g.leader_stocks:
        try:
            df = get_stock_data(stock, start_date, end_date)
            
            if df is None or len(df) < 20:
                continue
            
            closes = df['close'].values
            highs = df['high'].values
            volumes = df['volume'].values
            
            current_price = closes[-1]
            
            if current_price < 5:
                continue
            
            recent_high_20 = np.max(highs[-20:])
            
            strength_score = 0
            
            # 创新高
            if current_price >= recent_high_20 * 0.98:
                strength_score += 30
            
            # 价格位置
            recent_low_20 = np.min(closes[-20:])
            if recent_high_20 > recent_low_20:
                price_position = (current_price - recent_low_20) / (recent_high_20 - recent_low_20) * 100
                if price_position > 70:
                    strength_score += 20
            
            # 成交量
            if len(volumes) >= 20:
                vol_ma20 = np.mean(volumes[-20:])
                if volumes[-1] > vol_ma20 * 1.5:
                    strength_score += 15
            
            # 短期动量（高胜率版：更严格）
            momentum_5 = 0
            if len(closes) >= 10:
                momentum_5 = (closes[-1] / closes[-5] - 1) * 100
                if momentum_5 > 8:  # 提高到8%，确保强势
                    strength_score += 20  # 增加权重
                elif momentum_5 > 5:  # 5-8%也给予一定分数
                    strength_score += 10
            
            # 均线多头排列
            if len(closes) >= 20:
                ma5 = calculate_ma(pd.Series(closes), 5).iloc[-1]
                ma10 = calculate_ma(pd.Series(closes), 10).iloc[-1]
                ma20 = calculate_ma(pd.Series(closes), 20).iloc[-1]
                
                if ma5 > ma10 > ma20 and current_price > ma5:
                    strength_score += 20
            
            # 价格趋势强度（高胜率版）
            if len(closes) >= 10:
                # 计算10日内的上涨天数比例
                daily_returns = np.diff(closes[-10:]) / closes[-10:-1]
                up_days_ratio = np.sum(daily_returns > 0) / len(daily_returns)
                if up_days_ratio >= 0.7:  # 70%以上的交易日上涨
                    strength_score += 15
            
            # 波动率控制（高胜率版）
            if len(closes) >= 20:
                returns = np.diff(closes[-20:]) / closes[-20:-1]
                volatility = np.std(returns)
                if volatility <= 0.08:  # 日收益率标准差不超过8%，避免过度波动
                    strength_score += 10
            
            # MACD金叉确认（50%+胜率版）
            if len(closes) >= 26:
                try:
                    # 计算MACD
                    ema12 = pd.Series(closes).ewm(span=12, adjust=False).mean()
                    ema26 = pd.Series(closes).ewm(span=26, adjust=False).mean()
                    dif = ema12 - ema26
                    dea = dif.ewm(span=9, adjust=False).mean()
                    macd = dif - dea
                    
                    # MACD金叉且柱状线为正
                    if macd.iloc[-1] > 0 and dif.iloc[-1] > dea.iloc[-1]:
                        strength_score += 15  # 重要加分
                    # MACD即将金叉
                    elif macd.iloc[-1] > macd.iloc[-2] and dif.iloc[-1] > dif.iloc[-2]:
                        strength_score += 8
                except:
                    pass
            
            # 资金流入过滤（高胜率版：更严格）
            if g.use_money_flow:
                money_flow_df = get_money_flow_data(stock, current_date)
                if money_flow_df is not None and len(money_flow_df) >= g.min_money_flow_days:
                    # 检查连续流入
                    recent_flows = money_flow_df['money_flow'].tail(g.min_money_flow_days)
                    positive_days = sum(recent_flows > 0)
                    
                    if positive_days >= g.min_money_flow_days:
                        strength_score += 40  # 资金持续流入（提高剀30→40）
                        
                        # 流入力度加分
                        avg_flow_ratio = money_flow_df['flow_ratio'].tail(g.min_money_flow_days).mean()
                        if avg_flow_ratio > g.min_flow_ratio:
                            strength_score += 30  # 大额流入（提高剀20→30）
                        
                        # 流入加速加分
                        if len(recent_flows) >= 2:
                            flow_acceleration = recent_flows.iloc[-1] > recent_flows.iloc[-2]
                            if flow_acceleration and recent_flows.iloc[-1] > 0:
                                strength_score += 15  # 流入加速（提高剀10→15）
                    else:
                        # 不满足连续流入要求，直接过滤掉
                        continue
            
            # 基本面评分（新增，总分20分）
            if g.use_fundamental_filter:
                fundamental_score = get_fundamental_score(stock)
                strength_score += fundamental_score
                if g.verbose and fundamental_score > 0:
                    print(f"    📋 {stock} 基本面评分: +{fundamental_score}分")
            
            # 市场情绪评分（新增，总分10分）
            if g.use_sentiment_filter:
                sentiment_score = get_sentiment_score(stock, current_date)  # 传入current_date
                strength_score += sentiment_score
                if g.verbose and sentiment_score > 0:
                    print(f"    📈 {stock} 情绪评分: +{sentiment_score}分")
            
            # 技术面75分 + 基本靠20分 + 情绪10分 = 总分105分
            # 调整门槛：纯技术75分 -> 混合78分（情绪加入后略微提高）
            if strength_score >= 78:  # 门槛从75提高到78，要求情绪较好
                sector = g.stock_sector_map.get(stock, '未知')
                market_cap = get_market_cap(stock)  # 获取市值
                            
                strong_stocks.append({
                    'stock': stock,
                    'score': strength_score,
                    'price': current_price,
                    'momentum': momentum_5,
                    'sector': sector,
                    'market_cap': market_cap,
                    'is_leader': True  # 标记为龙头股
                })
                if g.verbose:
                    cap_str = f"{market_cap:.1f}亿" if market_cap else "未知"
                    print(f"  ✅ 龙头股: {stock} ({sector}), 得分{strength_score}, 市值{cap_str}")
                
        except Exception as e:
            if g.debug_mode:
                print(f"分析{stock}失败: {str(e)}")
            continue
    
    strong_stocks.sort(key=lambda x: x['score'], reverse=True)
    leader_stocks = strong_stocks[:10]
    
    # 如果启用小市值跟随策略，添加同板块小市值股票
    if g.use_small_cap_follow and leader_stocks:
        small_cap_followers = find_small_cap_followers(leader_stocks, current_date)
        # 按照比例混合：80%龙头 + 20%中段精选 (8:2)
        num_small_cap = int(10 * g.small_cap_ratio)  # 2只
        num_leaders = 10 - num_small_cap  # 8只
        
        final_stocks = leader_stocks[:num_leaders] + small_cap_followers[:num_small_cap]
        return final_stocks
    
    return leader_stocks

def find_small_cap_followers(leader_stocks, current_date):
    """
    在龙头股板块中寻找跟随者（纯技术指标版）
    策略：在板块中剩除前10%龙头，从剩余股票中按技术指标评分选取最强的
    去除市值限制，纯粹按动量、成交量、均线等技术指标筛选
    """
    small_cap_candidates = []
    
    # 提取龙头股板块
    leader_sectors = set([stock['sector'] for stock in leader_stocks if stock.get('sector')])
    
    if not leader_sectors:
        return []
    
    # 从所有股票中筛选同板块小市值股票
    all_stocks = []
    for file in os.listdir(g.data_dir):
        if file.endswith('.csv'):
            stock_code = file.replace('.csv', '')
            # 过滤已经是龙头的股票
            if any(stock_code == leader['stock'] for leader in leader_stocks):
                continue
            all_stocks.append(stock_code)
    
    # 如果启用中段选股，扩大扫描范围
    import random
    scan_size = 200 if g.select_middle_range else 100
    if len(all_stocks) > scan_size:
        all_stocks = random.sample(all_stocks, scan_size)
    
    end_date = current_date
    start_date = current_date - timedelta(days=60)
    
    # 如果启用中段选股，按板块分组
    if g.select_middle_range:
        sector_stocks_dict = {sector: [] for sector in leader_sectors}
    
    # 第一步：收集并评分所有股票
    for stock in all_stocks:
        try:
            # 检查是否在龙头板块中
            sector = g.stock_sector_map.get(stock)
            if not sector or sector not in leader_sectors:
                continue
            
            # 获取市值（仅用于显示，不作为筛选条件）
            market_cap = get_market_cap(stock)
            
            # 财务数据筛选（新增）
            if g.use_financial_filter:
                financial = get_financial_data(stock)
                if not financial:
                    continue
                
                # 检查财务指标
                if financial['net_profit'] <= g.min_net_profit:
                    continue  # 净利润不符合
                if financial['revenue'] <= g.min_revenue:
                    continue  # 营收不符合
                if financial['deduct_profit'] <= g.min_deduct_profit:
                    continue  # 扣非净利润不符合
            
            # 获取股票数据
            df = get_stock_data(stock, start_date, end_date)
            if df is None or len(df) < 20:
                continue
            
            closes = df['close'].values
            volumes = df['volume'].values
            current_price = closes[-1]
            
            if current_price < 5:  # 过滤低价股
                continue
            
            # 简化评分：主要看动量和放量
            follower_score = 0
            
            # 1. 短期动量
            if len(closes) >= 10:
                momentum_5 = (closes[-1] / closes[-5] - 1) * 100
                if momentum_5 > 3:  # 5日涨3%以上
                    follower_score += 30
            
            # 2. 放量上涨
            if len(volumes) >= 20:
                vol_ma20 = np.mean(volumes[-20:])
                if volumes[-1] > vol_ma20 * 1.3:  # 放量1.3個
                    follower_score += 20
            
            # 3. 均线多头
            if len(closes) >= 20:
                ma5 = calculate_ma(pd.Series(closes), 5).iloc[-1]
                ma10 = calculate_ma(pd.Series(closes), 10).iloc[-1]
                ma20 = calculate_ma(pd.Series(closes), 20).iloc[-1]
                if ma5 > ma10 > ma20 and current_price > ma5:
                    follower_score += 25
            
            # 去除市值加分，纯粹按技术指标评分
            
            # 基本面评分（新增，总分20分）
            if g.use_fundamental_filter:
                fundamental_score = get_fundamental_score(stock)
                follower_score += fundamental_score
            
            # 市场情绪评分（新增，总分10分）
            if g.use_sentiment_filter:
                sentiment_score = get_sentiment_score(stock, current_date)  # 传入current_date
                follower_score += sentiment_score
            
            # 跟随者门槛48分（技术面+基本面+情绪）
            if follower_score >= 48:  # 从45提高到48，与龙头同步提高
                stock_info = {
                    'stock': stock,
                    'score': follower_score,
                    'price': current_price,
                    'momentum': momentum_5 if 'momentum_5' in locals() else 0,
                    'sector': sector,
                    'market_cap': market_cap,
                    'financial': financial if g.use_financial_filter and 'financial' in locals() else None,
                    'is_leader': False  # 标记为跟随者
                }
                
                # 按板块分组或直接加入
                if g.select_middle_range:
                    sector_stocks_dict[sector].append(stock_info)
                else:
                    small_cap_candidates.append(stock_info)
                    
                    if g.verbose or g.debug_mode:
                        # 财务信息显示
                        fin_str = ""
                        if g.use_financial_filter and 'financial' in locals() and financial:
                            fin_str = f", 营收{financial['revenue']:.1f}亿, 净利{financial['net_profit']:.2f}亿"
                        print(f"  🐣 小市值跟随: {stock} ({sector}), 市值{market_cap:.1f}亿{fin_str}, 得分{follower_score}")
        
        except:
            continue
    
    # 第二步：如果启用中段选股，在每个板块中选取中段最强
    if g.select_middle_range:
        for sector, stocks_list in sector_stocks_dict.items():
            if len(stocks_list) == 0:
                continue
            
            if len(stocks_list) <= 3:  # 板块股票太少，全部要
                small_cap_candidates.extend(stocks_list)
                if g.verbose or g.debug_mode:
                    print(f"  🐣 {sector}板块股票少(≤3只)，全部入选: {len(stocks_list)}只")
                continue
            
            # 按评分排序
            stocks_list.sort(key=lambda x: x['score'], reverse=True)
            total_count = len(stocks_list)
            
            # 恢复到前10%剩除版本
            skip_top = max(1, int(total_count * 0.1))  # 跳过前10%
            
            # 从中段选取2-3只最强
            middle_start = skip_top
            select_count = min(3, total_count - skip_top)  # 最多选3只
            
            if select_count > 0:
                middle_stocks = stocks_list[middle_start:middle_start + select_count]
                small_cap_candidates.extend(middle_stocks)
                
                if (g.verbose or g.debug_mode) and middle_stocks:
                    print(f"  🎯 {sector}杻an: 总{total_count}只, 跳过前{skip_top}只龙头, 中段精选{len(middle_stocks)}只")
                    # 显示选中的股票
                    for s in middle_stocks:
                        fin_str = ""
                        if g.use_financial_filter and s['financial']:
                            fin_str = f", 营收{s['financial']['revenue']:.1f}亿, 净利{s['financial']['net_profit']:.2f}亿"
                        print(f"    • {s['stock']} (市值{s['market_cap']:.1f}亿{fin_str}, 评分{s['score']})") 
        
        if (g.verbose or g.debug_mode) and small_cap_candidates:
            print(f"  👣 总计中段精选: {len(small_cap_candidates)}只")
    
    # 按得分排序
    small_cap_candidates.sort(key=lambda x: x['score'], reverse=True)
    return small_cap_candidates

# ========== 买入信号 ==========
def generate_buy_signals(current_date, strong_stocks):
    """
    生成买入信号（高胜率版）
    """
    buy_signals = []
    
    market_trend, market_score = analyze_market_trend(current_date)
    g.market_trend = market_trend
    g.market_score = market_score
    
    # 高胜率版：只在市场中性或看多时交易
    if market_trend == 'bearish':
        return buy_signals
    
    if g.verbose:
        print(f"  ℹ️ 市场状态: {market_trend}, 得分{market_score:.2f}")
    
    end_date = current_date
    start_date = current_date - timedelta(days=45)
    
    for stock_info in strong_stocks:
        stock = stock_info['stock']
        
        try:
            df = get_stock_data(stock, start_date, end_date)
            
            if df is None or len(df) < 20:
                continue
            
            closes = df['close'].values
            volumes = df['volume'].values
            highs = df['high'].values
            current_price = closes[-1]
            
            buy_condition = False
            buy_reason = ""
            signal_count = 0  # 信号计数
            
            # 条件1: 突破近期高点（提高到1%突破）
            recent_high_10 = np.max(closes[-10:])
            if current_price >= recent_high_10 * 1.01:  # 1%突破（高胜率版）
                buy_condition = True
                buy_reason = "突破高点"
                signal_count += 1
            
            # 条件2: 连续3日上涨（提高到3日）
            if len(closes) >= 4:
                if closes[-1] > closes[-2] > closes[-3] > closes[-4]:
                    buy_condition = True
                    if not buy_reason:
                        buy_reason = "连续上涨"
                    else:
                        buy_reason += "+连续上涨"
                    signal_count += 1
            
            # 条件3: 放量上涨（提高到1.5倍）
            if len(volumes) >= 10:
                vol_ma5 = np.mean(volumes[-5:])
                if volumes[-1] > vol_ma5 * 1.5 and closes[-1] > closes[-2]:  # 1.5倍放量
                    buy_condition = True
                    if not buy_reason:
                        buy_reason = "放量上涨"
                    else:
                        buy_reason += "+放量上涨"
                    signal_count += 1
            
            # 条件4: 均线多头且价格在均线上方（新增）
            if len(closes) >= 20:
                ma5 = calculate_ma(pd.Series(closes), 5).iloc[-1]
                ma10 = calculate_ma(pd.Series(closes), 10).iloc[-1]
                ma20 = calculate_ma(pd.Series(closes), 20).iloc[-1]
                
                if ma5 > ma10 > ma20 and current_price > ma5 * 1.02:  # 价格超过5日均线2%
                    signal_count += 1
            
            # 最优平衡：至少满足2个信号条件+均线支撑
            if buy_condition and signal_count >= 2:
                # 必须满足均线多头条件
                if len(closes) >= 20:
                    ma5 = calculate_ma(pd.Series(closes), 5).iloc[-1]
                    ma10 = calculate_ma(pd.Series(closes), 10).iloc[-1]
                    ma20 = calculate_ma(pd.Series(closes), 20).iloc[-1]
                    
                    # 均线多头且价格在均线上方
                    if not (ma5 > ma10 > ma20 and current_price > ma5):
                        continue
                
                strength = stock_info['score'] / 100
                
                if market_trend == 'bullish':
                    strength *= 1.5  # 提高牛市加权
                elif market_trend == 'neutral':
                    strength *= 1.2
                
                buy_signals.append({
                    'stock': stock,
                    'price': current_price,
                    'strength': min(strength, 0.95),
                    'reason': buy_reason,
                    'original_score': stock_info['score'],
                    'signal_count': signal_count
                })
                
                if g.verbose:
                    sector = g.stock_sector_map.get(stock, '未知')
                    print(f"  📌 买入信号: {stock} ({sector}), 理由:{buy_reason}, 强度{strength:.2f}, 信号数{signal_count}")
                
        except:
            continue
    
    # 总是输出买入信号统计
    if g.debug_mode and buy_signals:
        print(f"  📌 生成{len(buy_signals)}个买入信号")
        for i, signal in enumerate(buy_signals[:3]):
            sector = g.stock_sector_map.get(signal['stock'], '未知')
            print(f"     {i+1}. {signal['stock']} ({sector}): {signal['reason']}, 强度{signal['strength']:.2f}")
    
    return buy_signals

# ========== 卖出信号检查 ==========
def check_sell_signals(current_date):
    """
    检查卖出信号 - 动能止盈策略
    核心逻辑：
    1. 连续涨停不卖出（追求超额收益）
    2. 涨停后动能减弱时减仓50%
    3. 出现回撤时分批止盈
    4. 保留基础止损保护
    """
    sell_signals = []
    end_date = current_date
    start_date = current_date - timedelta(days=30)
    
    for stock, position in g.positions.items():
        if position['amount'] == 0:
            continue
        
        try:
            df = get_stock_data(stock, start_date, end_date)
            
            if df is None or len(df) < 5:
                continue
            
            closes = df['close'].values
            current_price = closes[-1]
            avg_cost = position['avg_cost']
            
            if avg_cost <= 0:
                continue
            
            profit_ratio = (current_price - avg_cost) / avg_cost
            
            sell_condition = False
            sell_reason = ""
            sell_ratio = 1.0  # 卖出比例，1.0表示全部卖出
            
            # 获取前一日价格
            last_close = position.get('last_close', avg_cost)
            
            # 计算当日涨幅
            if len(closes) >= 2:
                prev_close = closes[-2]
                daily_change = (current_price - prev_close) / prev_close
            else:
                daily_change = 0
            
            # 更新连续涨停天数
            if daily_change >= g.limit_up_threshold:
                position['limit_up_days'] = position.get('limit_up_days', 0) + 1
            else:
                position['limit_up_days'] = 0
            
            # 更新最高价
            highest_price = position.get('highest_price', avg_cost)
            if current_price > highest_price:
                position['highest_price'] = current_price
                highest_price = current_price
            
            # ====== 核心策略：连续涨停不卖 ======
            if position.get('limit_up_days', 0) > 0:
                # 涨停中，但检查是否出现回落
                if position.get('limit_up_days', 0) >= 1 and daily_change < 0:
                    # 涨停后回落，判断是否需要止盈
                    drawdown_from_high = (highest_price - current_price) / highest_price
                    if drawdown_from_high >= g.profit_take_after_limit:
                        sell_condition = True
                        sell_reason = f"涨停后回落(收益{profit_ratio:.1%},回落{drawdown_from_high:.1%})"
                        sell_ratio = 1.0  # 全部止盈
                else:
                    # 连续涨停中，不触发其他卖出
                    position['last_close'] = current_price
                    continue
            
            # ====== 1. 基础止损（无条件执行） ======
            if profit_ratio <= -g.stop_loss_ratio:
                sell_condition = True
                sell_reason = f"止损(亏损{abs(profit_ratio):.1%})"
                sell_ratio = 1.0
            
            # ====== 2. 动能减弱检测（优化：下跌2.5%即触发） ======
            elif profit_ratio > g.min_profit_for_pullback:
                # 单日下跌超过2.5%
                if daily_change <= g.momentum_weak_threshold:
                    sell_condition = True
                    sell_reason = f"动能减弱(收益{profit_ratio:.1%},今日{daily_change:.1%})"
                    sell_ratio = 1.0  # 全部卖出
            
            # ====== 3. 跟踪止盈（新增：收益15%以上启动） ======
            elif profit_ratio >= g.trailing_profit_start:
                # 从最高点回撤超过8%
                drawdown_from_high = (highest_price - current_price) / highest_price
                if drawdown_from_high >= g.drawdown_threshold:
                    sell_condition = True
                    sell_reason = f"跟踪止盈(收益{profit_ratio:.1%},回撤{drawdown_from_high:.1%})"
                    sell_ratio = 1.0  # 全部卖出
            
            # ====== 4. 跌破关键均线（强卖信号） ======
            if len(closes) >= 10:
                ma10 = calculate_ma(pd.Series(closes), 10).iloc[-1]
                # 跌破10日均线且收益低于10%
                if current_price < ma10 * 0.97 and profit_ratio < 0.10:
                    sell_condition = True
                    if not sell_reason:
                        sell_reason = "跌破10日均线"
                    else:
                        sell_reason += "+跌破10日均线"
                    sell_ratio = 1.0  # 全部卖出
            
            # ====== 5. 连续下跌（高胜率版：更智能） ======
            # 只有在亏损时才关注连续下跌，盈利时允许调整
            if profit_ratio < 0 and len(closes) >= 5:
                # 计算5日内下跌天数
                down_count = 0
                for i in range(1, 5):
                    if closes[-i] < closes[-(i+1)]:
                        down_count += 1
                # 5天中有4天以上下跌，且总跌幅超过5%
                total_decline = (closes[-5] - closes[-1]) / closes[-5]
                if down_count >= 4 and total_decline > 0.05:
                    sell_condition = True
                    if not sell_reason:
                        sell_reason = f"连续下跌(亏损{profit_ratio:.1%})"
                    else:
                        sell_reason += "+连续下跌"
                    sell_ratio = 1.0  # 全部卖出
            
            if sell_condition:
                sell_signals.append({
                    'stock': stock,
                    'price': current_price,
                    'profit': profit_ratio,
                    'reason': sell_reason,
                    'sell_ratio': sell_ratio  # 新增：卖出比例
                })
            
            # 更新上一日收盘价
            position['last_close'] = current_price
                
        except:
            continue
    
    return sell_signals

# ========== 仓位计算 ==========
def calculate_position_size(stock, buy_signal):
    """
    计算买入仓位
    """
    # 基础仓位比例
    if g.market_trend == 'bullish':
        base_ratio = 0.25
    elif g.market_trend == 'neutral':
        base_ratio = 0.18
    else:
        base_ratio = 0.12
    
    # 根据信号强度调整
    signal_strength = buy_signal['strength']
    strength_factor = 0.8 + signal_strength * 0.4
    
    target_ratio = min(base_ratio * strength_factor, g.max_position_ratio)
    
    # 如果持仓较少，可以增加仓位
    current_positions = len([p for p in g.positions.values() if p['amount'] > 0])
    if current_positions < 3:
        target_ratio *= 1.3
    
    buy_amount = g.total_value * target_ratio
    min_amount = buy_signal['price'] * 100
    
    return max(buy_amount, min_amount)

# ========== 交易执行 ==========
def execute_buy(stock, price, amount_value, current_date, reason):
    """
    执行买入
    """
    # 计算手续费
    commission = max(amount_value * g.commission_rate, g.min_commission)
    total_cost = amount_value + commission
    
    if total_cost > g.cash:
        return False
    
    shares = int(amount_value / price / 100) * 100  # 买入整手
    if shares < 100:
        return False
    
    actual_cost = shares * price
    actual_commission = max(actual_cost * g.commission_rate, g.min_commission)
    total_actual_cost = actual_cost + actual_commission
    
    # 更新持仓
    if stock not in g.positions:
        g.positions[stock] = {'amount': 0, 'avg_cost': 0, 'highest_price': price}
    
    old_amount = g.positions[stock]['amount']
    old_cost = g.positions[stock]['avg_cost']
    
    new_amount = old_amount + shares
    new_avg_cost = ((old_amount * old_cost) + actual_cost) / new_amount if new_amount > 0 else price
    
    g.positions[stock]['amount'] = new_amount
    g.positions[stock]['avg_cost'] = new_avg_cost
    g.positions[stock]['highest_price'] = price
    g.positions[stock]['limit_up_days'] = 0  # 连续涨停天数
    g.positions[stock]['last_close'] = price  # 上一日收盘价
    
    g.cash -= total_actual_cost
    g.buy_count += 1
    g.trade_count += 1
    
    sector = g.stock_sector_map.get(stock, '未知')
    if g.debug_mode:
        print(f"✅ 买入 {stock} ({sector}): {shares}股 @ {price:.2f}元")
        print(f"   理由: {reason}, 成本: {total_actual_cost:.0f}元")
    
    return True

def execute_sell(stock, price, current_date, reason, sell_ratio=1.0):
    """
    执行卖出
    @param sell_ratio: 卖出比例，1.0为全部卖出，0.5为卖出一半
    """
    if stock not in g.positions or g.positions[stock]['amount'] == 0:
        return False
    
    # 计算实际卖出数量（向下取整到100股整数倍）
    total_shares = g.positions[stock]['amount']
    shares_to_sell = int(total_shares * sell_ratio / 100) * 100
    
    # 如果剩余不足100股，则全部卖出
    if total_shares - shares_to_sell < 100:
        shares_to_sell = total_shares
    
    if shares_to_sell < 100:
        return False
    
    avg_cost = g.positions[stock]['avg_cost']
    
    sell_value = shares_to_sell * price
    commission = max(sell_value * g.commission_rate, g.min_commission)
    stamp_tax = sell_value * g.stamp_tax
    total_fee = commission + stamp_tax
    
    actual_receive = sell_value - total_fee
    profit = (price - avg_cost) * shares_to_sell - total_fee
    profit_ratio = (price - avg_cost) / avg_cost
    
    g.cash += actual_receive
    
    # 更新持仓
    g.positions[stock]['amount'] -= shares_to_sell
    if g.positions[stock]['amount'] < 100:  # 剩余不足一手，清零
        g.positions[stock]['amount'] = 0
        g.positions[stock]['avg_cost'] = 0
    
    g.sell_count += 1
    g.trade_count += 1
    
    if profit > 0:
        g.win_trades += 1
    else:
        g.loss_trades += 1
    
    action_desc = '卖出' if sell_ratio >= 0.99 else f'减仓{sell_ratio:.0%}'
    sector = g.stock_sector_map.get(stock, '未知')
    if g.debug_mode:
        print(f"✅ {action_desc} {stock} ({sector}): {shares_to_sell}股 @ {price:.2f}元")
        print(f"   理由: {reason}, 盈亏: {profit:.0f}元 ({profit_ratio:+.1%})")
    
    return True

def update_portfolio_value(current_date):
    """
    更新投资组合价值
    """
    position_value = 0
    end_date = current_date
    start_date = current_date - timedelta(days=5)
    
    for stock, position in g.positions.items():
        if position['amount'] > 0:
            try:
                df = get_stock_data(stock, start_date, end_date)
                if df is not None and not df.empty:
                    current_price = df['close'].iloc[-1]
                    position_value += position['amount'] * current_price
                    # 更新当前价格
                    position['current_price'] = current_price
                else:
                    # 如果数据为空，使用成本价估算
                    if g.debug_mode:
                        print(f"   ⚠️  {stock} 数据缺失，使用成本价: {position['avg_cost']:.2f}元")
                    position_value += position['amount'] * position['avg_cost']
                    position['current_price'] = position['avg_cost']
            except Exception as e:
                # 如果获取失败，使用成本价估算
                if g.debug_mode:
                    print(f"   ⚠️  {stock} 读取失败: {e}，使用成本价: {position['avg_cost']:.2f}元")
                position_value += position['amount'] * position['avg_cost']
                position['current_price'] = position['avg_cost']
    
    g.total_value = g.cash + position_value
    
    # 调试：如果资产异常低，输出详细信息
    if g.debug_mode and g.total_value < 50000 and g.max_value > 100000:
        print(f"\n🚨 资产异常！")
        print(f"   现金: {g.cash:,.0f}元")
        print(f"   持仓市值: {position_value:,.0f}元")
        print(f"   总资产: {g.total_value:,.0f}元")
        print(f"   历史最高: {g.max_value:,.0f}元")
        print(f"   活跃持仓: {len([p for p in g.positions.values() if p['amount'] > 0])}只")
    
    # 计算最大回撤
    if g.total_value > g.max_value:
        g.max_value = g.total_value  # 更新历史最大值
    
    # 计算当前回撤（从历史最高点）
    current_drawdown_pct = (g.max_value - g.total_value) / g.max_value if g.max_value > 0 else 0
    
    # 更新最大回撤百分比
    if current_drawdown_pct > g.max_drawdown_pct:
        g.max_drawdown_pct = current_drawdown_pct
        g.max_drawdown = g.max_value - g.total_value
        g.max_drawdown_peak = g.max_value  # 记录产生最大回撤的峰值
        # 调试信息
        if g.debug_mode:
            print(f"\n⚠️  发现新的最大回撤: {current_drawdown_pct:.2%}")
            print(f"   峰值: {g.max_value:,.0f}元")
            print(f"   当前: {g.total_value:,.0f}元")
            print(f"   回撤: {g.max_drawdown:,.0f}元")
    
    # 计算每日收益率（用于夏普比率）
    if g.prev_total_value > 0:
        daily_return = (g.total_value - g.prev_total_value) / g.prev_total_value
        g.daily_returns.append(daily_return)
    g.prev_total_value = g.total_value
    
    return g.total_value
def run_backtest(start_date, end_date):
    """
    运行回测
    """
    print("=" * 80)
    print("📈 龙头战法策略回测 - 本地化版本")
    print("=" * 80)
    print(f"📅 回测周期: {start_date} ~ {end_date}")
    print(f"💰 初始资金: {g.initial_cash:,.0f}元")
    print("=" * 80)
    
    # 初始化板块
    if g.use_dynamic_sectors:
        print("\n🔍 尝试动态获取全市场板块...")
        success = get_dynamic_sectors()
        if not success:
            print("⚠️ 动态板块获取失败，使用预设板块")
            init_sector_mapping()
    else:
        init_sector_mapping()
    
    # 生成交易日列表（简化版，实际应使用交易日历）
    current = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    
    trade_dates = []
    while current <= end:
        if current.weekday() < 5:  # 周一到周五
            trade_dates.append(current)
        current += timedelta(days=1)
    
    # 每日回测
    for trade_date in trade_dates:
        if g.debug_mode and trade_date.day == 1:  # 每月第一天输出进度
            print(f"\n{'='*60}")
            print(f"📅 回测进度: {trade_date.strftime('%Y-%m-%d')}")
            print(f"💰 总资产: {g.total_value:,.0f}元")
            active_positions = len([p for p in g.positions.values() if p['amount'] > 0])
            print(f"📦 持仓数量: {active_positions}")
            print(f"{'='*60}")
        
        # 更新股票池
        update_leader_pool(trade_date)
        
        # 识别强势股
        strong_stocks = identify_strong_stocks(trade_date)
        
        # 生成买入信号
        buy_signals = generate_buy_signals(trade_date, strong_stocks)
        
        # 检查卖出信号
        sell_signals = check_sell_signals(trade_date)
        
        # 执行卖出（支持分批减仓）
        for signal in sell_signals:
            sell_ratio = signal.get('sell_ratio', 1.0)
            execute_sell(signal['stock'], signal['price'], trade_date, signal['reason'], sell_ratio)
        
        # 执行买入
        if buy_signals:
            current_positions = len([p for p in g.positions.values() if p['amount'] > 0])
            
            # 根据市场趋势调整持仓数量和现金比例（高胜率版）
            if g.market_trend == 'bullish':
                target_position_count = g.max_stock_num  # 3只
                min_cash_ratio = 0.10  # 保留10%现金（最多90%仓位）
            elif g.market_trend == 'neutral':
                target_position_count = max(1, g.max_stock_num - 1)  # 2只
                min_cash_ratio = 0.15  # 保留15%现金（最多85%仓位）
            else:  # bearish
                target_position_count = max(1, g.max_stock_num - 2)  # 1只
                min_cash_ratio = 0.25  # 保留25%现金（最多75%仓位）
            
            # 计算可用于买入的现金
            available_cash = g.cash * (1 - min_cash_ratio)
            
            # 如果还有持仓空间且有可用现金
            if current_positions < target_position_count and available_cash > 10000:
                # 计算每只股票的目标仓位
                position_value = available_cash / (target_position_count - current_positions)
                
                # 执行买入
                for signal in buy_signals[:target_position_count - current_positions]:
                    if g.cash >= position_value:
                        execute_buy(signal['stock'], signal['price'], position_value, trade_date, signal['reason'])
        
        # 更新投资组合价值
        update_portfolio_value(trade_date)
    
    print("\n" + "=" * 80)
    print("📊 回测完成")
    print("=" * 80)
    
    # 最终统计
    total_return = (g.total_value / g.initial_cash - 1) * 100
    
    # 计算夏普比率
    if len(g.daily_returns) > 0:
        import numpy as np
        daily_returns_array = np.array(g.daily_returns)
        
        # 平均日收益率
        mean_daily_return = np.mean(daily_returns_array)
        
        # 日收益率标准差
        std_daily_return = np.std(daily_returns_array, ddof=1)
        
        # 年化收益率（假设252个交易日）
        annualized_return = mean_daily_return * 252
        
        # 年化波动率
        annualized_volatility = std_daily_return * np.sqrt(252)
        
        # 无风险利率（假设年化3%）
        risk_free_rate = 0.03
        
        # 夏普比率
        if annualized_volatility > 0:
            sharpe_ratio = (annualized_return - risk_free_rate) / annualized_volatility
        else:
            sharpe_ratio = 0
    else:
        sharpe_ratio = 0
        annualized_return = 0
        annualized_volatility = 0
    
    print(f"\n💰 初始资金: {g.initial_cash:,.0f}元")
    print(f"💰 最终资产: {g.total_value:,.0f}元")
    print(f"💰 历史最大资产: {g.max_value:,.0f}元")
    print(f"💵 可用现金: {g.cash:,.0f}元")
    print(f"📈 累计收益: {g.total_value - g.initial_cash:+,.0f}元")
    print(f"📈 收益率: {total_return:+.2f}%")
    print(f"📈 年化收益率: {annualized_return*100:+.2f}%")
    print(f"📉 最大回撤: {g.max_drawdown:,.0f}元 ({g.max_drawdown_pct:.2%}), 从峰值{g.max_drawdown_peak:,.0f}元")
    print(f"📊 年化波动率: {annualized_volatility*100:.2f}%")
    print(f"🎯 夏普比率: {sharpe_ratio:.3f}")
    print(f"\n🔄 交易次数: {g.trade_count}次 (买{g.buy_count}/卖{g.sell_count})")
    
    if (g.win_trades + g.loss_trades) > 0:
        win_rate = g.win_trades / (g.win_trades + g.loss_trades)
        print(f"🏆 胜率: {win_rate:.1%} (盈利{g.win_trades}次/亏损{g.loss_trades}次)")
    
    # 持仓详情
    active_positions = {k: v for k, v in g.positions.items() if v['amount'] > 0}
    if active_positions:
        print(f"\n📦 最终持仓: {len(active_positions)}只股票")
        position_value = 0
        for stock, pos in active_positions.items():
            current_value = pos['amount'] * pos.get('current_price', pos['avg_cost'])
            position_value += current_value
            profit = (pos.get('current_price', pos['avg_cost']) - pos['avg_cost']) / pos['avg_cost']
            sector = g.stock_sector_map.get(stock, '未知')
            print(f"  • {stock} ({sector}): {pos['amount']}股, 成本{pos['avg_cost']:.2f}, 盈亏{profit:+.1%}")
        print(f"\n持仓市值: {position_value:,.0f}元 ({position_value/g.total_value:.1%})")
    else:
        print("\n📦 最终持仓: 空仓")
    
    print("\n" + "=" * 80)

# ========== 主程序入口 ==========
if __name__ == "__main__":
    # 设置回测参数 - 过去两年
    from datetime import datetime
    end = datetime.now()
    start = datetime(end.year - 2, end.month, end.day)
    
    start_date = start.strftime("%Y-%m-%d")
    end_date = end.strftime("%Y-%m-%d")
    
    print(f"\n🎯 回测配置")
    print(f"📅 回测周期: {start_date} ~ {end_date} (约2年)")
    print(f"💰 初始资金: 100,000元")
    print(f"🎲 策略: 龙头战法 - 动态选股 + 热门板块追踪")
    print(f"💾 数据源: 本地CSV文件 ({g.data_dir})")
    
    # 加载市场数据（基本面指标）
    if g.use_fundamental_filter:
        print(f"\n📋 加载基本面数据...")
        load_market_data()
    else:
        print(f"\n⚠️ 基本面筛选已禁用")
    
    # 检查历史情绪数据（市场情绪评分）
    if g.use_sentiment_filter:
        print(f"\n📈 检查历史情绪数据...")
        check_historical_sentiment_data()
    else:
        print(f"\n⚠️ 市场情绪筛选已禁用")
    
    # 运行回测
    run_backtest(start_date, end_date)
