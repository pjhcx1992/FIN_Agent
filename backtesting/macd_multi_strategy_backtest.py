"""
高性能MACD多策略回测系统
针对A股市场进行选股、买入、卖出策略回测，并统计不同策略的胜率
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import json
from typing import Dict, List, Tuple
import concurrent.futures
from threading import Lock

class MACDMultiStrategyBacktest:
    """
    MACD多策略回测系统
    包含严格、中等、宽松三种策略配置
    """
    
    def __init__(self):
        # 策略配置
        self.strategies = {
            'strict': {
                'name': '严格策略',
                'macd_threshold': 0.15,  # MACD柱状图需超过此阈值
                'signal_confirmation': 2,  # 需要连续2天确认信号
                'stop_loss': 0.05,  # 止损5%
                'take_profit': 0.20,  # 止盈20%
                'min_volume_ratio': 1.5,  # 最低量比
                'max_position_size': 0.1  # 最大仓位10%
            },
            'moderate': {
                'name': '中等策略',
                'macd_threshold': 0.08,
                'signal_confirmation': 1,
                'stop_loss': 0.08,
                'take_profit': 0.15,
                'min_volume_ratio': 1.2,
                'max_position_size': 0.15
            },
            'loose': {
                'name': '宽松策略',
                'macd_threshold': 0.03,
                'signal_confirmation': 1,
                'stop_loss': 0.10,
                'take_profit': 0.12,
                'min_volume_ratio': 1.0,
                'max_position_size': 0.2
            }
        }
        
        self.lock = Lock()
        
    def calculate_macd(self, df: pd.DataFrame, fast=12, slow=26, signal=9) -> pd.DataFrame:
        """计算MACD指标"""
        df = df.copy()
        df['ema_fast'] = df['close'].ewm(span=fast, adjust=False).mean()
        df['ema_slow'] = df['close'].ewm(span=slow, adjust=False).mean()
        df['dif'] = df['ema_fast'] - df['ema_slow']
        df['dea'] = df['dif'].ewm(span=signal, adjust=False).mean()
        df['macd_hist'] = (df['dif'] - df['dea']) * 2
        return df
    
    def generate_signals(self, df: pd.DataFrame, strategy_config: Dict) -> pd.DataFrame:
        """生成交易信号"""
        df = df.copy()
        
        # 金叉死叉信号
        df['golden_cross'] = ((df['dif'].shift(1) <= df['dea'].shift(1)) & 
                              (df['dif'] > df['dea']))
        df['death_cross'] = ((df['dif'].shift(1) >= df['dea'].shift(1)) & 
                             (df['dif'] < df['dea']))
        
        # MACD柱状图方向变化
        df['hist_increasing'] = df['macd_hist'] > df['macd_hist'].shift(1)
        df['hist_decreasing'] = df['macd_hist'] < df['macd_hist'].shift(1)
        
        # 信号确认（根据策略配置）
        if strategy_config['signal_confirmation'] > 1:
            df['confirmed_gc'] = df['golden_cross'].rolling(
                window=strategy_config['signal_confirmation']).sum() == 1
            df['confirmed_dc'] = df['death_cross'].rolling(
                window=strategy_config['signal_confirmation']).sum() == 1
        else:
            df['confirmed_gc'] = df['golden_cross']
            df['confirmed_dc'] = df['death_cross']
        
        # 强化信号（结合MACD柱状图阈值）
        df['strong_gc'] = (df['confirmed_gc'] & 
                          (df['macd_hist'] > strategy_config['macd_threshold']))
        df['strong_dc'] = (df['confirmed_dc'] & 
                          (df['macd_hist'] < -strategy_config['macd_threshold']))
        
        # 最终信号
        df['buy_signal'] = df['strong_gc'] if strategy_config['macd_threshold'] > 0 else df['confirmed_gc']
        df['sell_signal'] = df['strong_dc'] if strategy_config['macd_threshold'] > 0 else df['confirmed_dc']
        
        return df
    
    def run_strategy_backtest(self, ts_code: str, df: pd.DataFrame, strategy_config: Dict) -> Dict:
        """运行单个策略回测"""
        try:
            # 生成信号
            df = self.generate_signals(df, strategy_config)
            
            # 初始化交易变量
            cash = 100000  # 初始资金
            position = 0  # 持仓数量
            shares = 0  # 持有股数
            trade_log = []
            portfolio_values = []
            in_position = False
            entry_price = 0
            commission_rate = 0.0003  # 手续费率
            
            # 遍历每一天
            for i in range(len(df)):
                current_date = df.index[i]
                current_price = df['close'].iloc[i]
                
                # 记录当前组合价值
                current_value = cash + (shares * current_price)
                portfolio_values.append({
                    'date': current_date,
                    'value': current_value,
                    'price': current_price
                })
                
                # 如果在持仓中，检查止损止盈
                if in_position:
                    price_change = (current_price - entry_price) / entry_price
                    
                    # 止损
                    if price_change <= -strategy_config['stop_loss']:
                        # 卖出
                        revenue = shares * current_price
                        commission = revenue * commission_rate
                        cash += (revenue - commission)
                        
                        trade_log.append({
                            'date': current_date,
                            'action': 'SELL',
                            'price': current_price,
                            'shares': shares,
                            'reason': 'STOP_LOSS',
                            'cash': cash,
                            'portfolio_value': cash + (0 * current_price)
                        })
                        
                        shares = 0
                        in_position = False
                        position = 0
                        
                    # 止盈
                    elif price_change >= strategy_config['take_profit']:
                        # 卖出
                        revenue = shares * current_price
                        commission = revenue * commission_rate
                        cash += (revenue - commission)
                        
                        trade_log.append({
                            'date': current_date,
                            'action': 'SELL',
                            'price': current_price,
                            'shares': shares,
                            'reason': 'TAKE_PROFIT',
                            'cash': cash,
                            'portfolio_value': cash + (0 * current_price)
                        })
                        
                        shares = 0
                        in_position = False
                        position = 0
                
                # 检查买入信号
                if not in_position and df['buy_signal'].iloc[i]:
                    # 计算可买入股数
                    max_affordable = cash / (current_price * (1 + commission_rate))
                    shares_to_buy = int(max_affordable * strategy_config['max_position_size'] / 100) * 100  # 以百股为单位
                    
                    if shares_to_buy > 0:
                        cost = shares_to_buy * current_price
                        commission = cost * commission_rate
                        actual_cost = cost + commission
                        
                        if actual_cost <= cash:
                            cash -= actual_cost
                            shares += shares_to_buy
                            in_position = True
                            entry_price = current_price
                            
                            trade_log.append({
                                'date': current_date,
                                'action': 'BUY',
                                'price': current_price,
                                'shares': shares_to_buy,
                                'reason': 'BUY_SIGNAL',
                                'cash': cash,
                                'portfolio_value': cash + (shares * current_price)
                            })
                
                # 检查卖出信号
                if in_position and df['sell_signal'].iloc[i]:
                    # 卖出
                    revenue = shares * current_price
                    commission = revenue * commission_rate
                    cash += (revenue - commission)
                    
                    trade_log.append({
                        'date': current_date,
                        'action': 'SELL',
                        'price': current_price,
                        'shares': shares,
                        'reason': 'SELL_SIGNAL',
                        'cash': cash,
                        'portfolio_value': cash + (0 * current_price)
                    })
                    
                    shares = 0
                    in_position = False
                    position = 0
            
            # 计算最终结果
            initial_value = 100000
            final_value = cash + (shares * df['close'].iloc[-1]) if len(df) > 0 else cash
            total_return = (final_value - initial_value) / initial_value * 100
            
            # 计算最大回撤
            if portfolio_values:
                values = [pv['value'] for pv in portfolio_values]
                cumulative_max = np.maximum.accumulate(values)
                drawdown = (cumulative_max - values) / cumulative_max * 100
                max_drawdown = max(drawdown) if len(drawdown) > 0 else 0
            else:
                max_drawdown = 0
            
            # 计算胜率
            winning_trades = 0
            total_trades = len([t for t in trade_log if t['action'] == 'SELL'])
            
            if total_trades > 0:
                buy_prices = {}
                for trade in trade_log:
                    if trade['action'] == 'BUY':
                        buy_prices[trade['date']] = trade['price']
                    elif trade['action'] == 'SELL' and buy_prices:
                        # 找到最近的一次买入
                        closest_buy = None
                        min_diff = pd.Timedelta.max
                        for buy_date, buy_price in buy_prices.items():
                            if trade['date'] > buy_date and (trade['date'] - buy_date) < min_diff:
                                min_diff = trade['date'] - buy_date
                                closest_buy = buy_price
                        
                        if closest_buy is not None:
                            profit = trade['price'] - closest_buy
                            if profit > 0:
                                winning_trades += 1
            
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            
            return {
                'ts_code': ts_code,
                'strategy': strategy_config['name'],
                'initial_value': initial_value,
                'final_value': final_value,
                'total_return_pct': round(total_return, 2),
                'max_drawdown_pct': round(max_drawdown, 2),
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'win_rate_pct': round(win_rate, 2),
                'trade_log': trade_log[-10:],  # 只保留最后10笔交易
                'total_return': final_value - initial_value
            }
            
        except Exception as e:
            return {
                'ts_code': ts_code,
                'strategy': strategy_config['name'],
                'error': str(e)
            }
    
    def select_top_stocks(self, count: int = 20) -> List[str]:
        """选择A股中排名前20的股票进行回测"""
        try:
            print("正在获取A股数据以选择回测股票...")
            # 获取A股实时数据
            stock_list = ak.stock_zh_a_spot_em()
            
            # 按成交量排序选择前20只活跃股票
            top_stocks = stock_list.nlargest(count, '成交量')[['代码', '名称']].values.tolist()
            
            # 转换为股票代码格式
            selected_stocks = []
            for code, name in top_stocks:
                ts_code = f"{code}.SH" if code.startswith('6') else f"{code}.SZ"
                selected_stocks.append(ts_code)
            
            print(f"已选择 {len(selected_stocks)} 只股票进行回测")
            return selected_stocks
            
        except Exception as e:
            print(f"获取股票数据时出错: {str(e)}")
            # 返回一些常见股票作为示例
            return [
                '000001.SZ',  # 平安银行
                '600036.SH',  # 招商银行
                '000002.SZ',  # 万科A
                '601398.SH',  # 工商银行
                '601998.SH',  # 中信银行
                '000858.SZ',  # 五粮液
                '000568.SZ',  # 泸州老窖
                '600519.SH',  # 贵州茅台
                '000063.SZ',  # 中兴通讯
                '002415.SZ',  # 海康威视
                '300750.SZ',  # 宁德时代
                '002594.SZ',  # 比亚迪
                '000651.SZ',  # 格力电器
                '600276.SH',  # 恒瑞医药
                '600030.SH',  # 中信证券
                '601166.SH',  # 兴业银行
                '601288.SH',  # 农业银行
                '601857.SH',  # 中国石油
                '601668.SH',  # 中国建筑
                '601318.SH'   # 中国平安
            ]
    
    def get_stock_data(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取单只股票的历史数据"""
        try:
            code = ts_code.split('.')[0]
            df = ak.stock_zh_a_hist(
                symbol=code, 
                period="daily", 
                start_date=start_date, 
                end_date=end_date, 
                adjust="qfq"
            )
            
            if df is None or df.empty:
                return pd.DataFrame()
            
            # 重命名列
            df = df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'amount'
            })
            
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')
            df = df.sort_index()
            
            # 计算MACD指标
            df = self.calculate_macd(df)
            
            return df
            
        except Exception as e:
            print(f"获取股票 {ts_code} 数据时出错: {str(e)}")
            return pd.DataFrame()
    
    def run_backtest_for_stock(self, ts_code: str, start_date: str, end_date: str) -> List[Dict]:
        """对单只股票运行所有策略回测"""
        results = []
        
        # 获取股票数据
        df = self.get_stock_data(ts_code, start_date, end_date)
        
        if df.empty or len(df) < 50:  # 需要足够的数据进行回测
            return [{'ts_code': ts_code, 'error': 'Insufficient data'}]
        
        # 对每种策略运行回测
        for strategy_name, strategy_config in self.strategies.items():
            result = self.run_strategy_backtest(ts_code, df, strategy_config)
            results.append(result)
        
        return results
    
    def run_comprehensive_backtest(self, stock_count: int = 20) -> Dict:
        """运行综合回测，包括选股、多策略测试和胜率统计"""
        print("开始高性能MACD多策略回测系统...")
        
        # 计算过去一年的日期范围
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
        
        print(f"回测期间: {start_date} 到 {end_date}")
        
        # 选择股票
        selected_stocks = self.select_top_stocks(stock_count)
        print(f"选择的股票: {selected_stocks[:5]}...")  # 只显示前5只
        
        all_results = []
        
        # 并行处理每只股票
        print("开始对每只股票运行多策略回测...")
        for i, ts_code in enumerate(selected_stocks):
            print(f"正在处理第 {i+1}/{len(selected_stocks)} 只股票: {ts_code}")
            
            stock_results = self.run_backtest_for_stock(ts_code, start_date, end_date)
            
            # 过滤掉错误结果
            valid_results = [r for r in stock_results if 'error' not in r]
            all_results.extend(valid_results)
        
        # 统计各策略的整体表现
        strategy_stats = {}
        for result in all_results:
            strategy_name = result['strategy']
            if strategy_name not in strategy_stats:
                strategy_stats[strategy_name] = {
                    'total_returns': [],
                    'win_rates': [],
                    'max_drawdowns': [],
                    'total_trades': [],
                    'successful_trades': [],
                    'total_stocks': 0,
                    'positive_returns': 0
                }
            
            stats = strategy_stats[strategy_name]
            stats['total_returns'].append(result['total_return_pct'])
            stats['win_rates'].append(result['win_rate_pct'])
            stats['max_drawdowns'].append(result['max_drawdown_pct'])
            stats['total_trades'].append(result['total_trades'])
            stats['total_stocks'] += 1
            if result['total_return_pct'] > 0:
                stats['positive_returns'] += 1
        
        # 计算统计摘要
        summary = {}
        for strategy_name, stats in strategy_stats.items():
            summary[strategy_name] = {
                'avg_total_return_pct': round(np.mean(stats['total_returns']) if stats['total_returns'] else 0, 2),
                'avg_win_rate_pct': round(np.mean(stats['win_rates']) if stats['win_rates'] else 0, 2),
                'avg_max_drawdown_pct': round(np.mean(stats['max_drawdowns']) if stats['max_drawdowns'] else 0, 2),
                'total_trades': sum(stats['total_trades']),
                'success_rate_pct': round(stats['positive_returns'] / stats['total_stocks'] * 100 if stats['total_stocks'] > 0 else 0, 2),
                'tested_stocks': stats['total_stocks']
            }
        
        return {
            'summary': summary,
            'detailed_results': all_results,
            'selected_stocks': selected_stocks,
            'period': f"{start_date} to {end_date}"
        }

def print_backtest_report(backtest_results: Dict):
    """打印回测报告"""
    print("\n" + "="*80)
    print("高性能MACD多策略回测系统 - 结果报告")
    print("="*80)
    
    print(f"\n回测期间: {backtest_results['period']}")
    print(f"测试股票数量: {len(backtest_results['selected_stocks'])}")
    print(f"选择的股票: {backtest_results['selected_stocks'][:10]}...")  # 只显示前10只
    
    print("\n各策略整体表现:")
    print("-"*80)
    print(f"{'策略名称':<12} {'平均收益率%':<12} {'平均胜率%':<10} {'平均最大回撤%':<15} {'成功率%':<10} {'测试股票数':<10}")
    print("-"*80)
    
    for strategy_name, stats in backtest_results['summary'].items():
        print(f"{strategy_name:<12} {stats['avg_total_return_pct']:<12.2f} {stats['avg_win_rate_pct']:<10.2f} {stats['avg_max_drawdown_pct']:<15.2f} {stats['success_rate_pct']:<10.2f} {stats['tested_stocks']:<10}")
    
    print("\n策略排名 (按平均收益率):")
    print("-"*50)
    sorted_strategies = sorted(
        backtest_results['summary'].items(),
        key=lambda x: x[1]['avg_total_return_pct'],
        reverse=True
    )
    
    for i, (name, stats) in enumerate(sorted_strategies, 1):
        print(f"{i}. {name}: {stats['avg_total_return_pct']:.2f}% 收益率, {stats['avg_win_rate_pct']:.2f}% 胜率")
    
    print("\n总结:")
    print("-"*50)
    best_strategy = sorted_strategies[0]
    print(f"表现最佳策略: {best_strategy[0]}")
    print(f"  - 平均收益率: {best_strategy[1]['avg_total_return_pct']:.2f}%")
    print(f"  - 平均胜率: {best_strategy[1]['avg_win_rate_pct']:.2f}%")
    print(f"  - 成功率: {best_strategy[1]['success_rate_pct']:.2f}% (在{best_strategy[1]['tested_stocks']}只股票中)")


if __name__ == "__main__":
    # 运行综合回测
    backtester = MACDMultiStrategyBacktest()
    results = backtester.run_comprehensive_backtest(stock_count=20)
    print_backtest_report(results)