#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
雷科防务(002413)股票详细回测脚本
使用高胜率策略分析过去两年的表现
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

def load_stock_data(stock_code="002413", data_dir="/Users/hcx/Documents/股票工具/fin-agent/data"):
    """
    加载指定股票的历史数据
    """
    print(f"📊 正在加载 {stock_code} 的历史数据...")
    
    # 尝试不同的文件名格式
    possible_filenames = [
        f"{stock_code}.csv",
        f"{stock_code}.SZ.csv", 
        f"{stock_code}.SH.csv",
        f"{stock_code}_daily.csv",
        f"stock_{stock_code}.csv"
    ]
    
    for filename in possible_filenames:
        file_path = os.path.join(data_dir, filename)
        if os.path.exists(file_path):
            try:
                df = pd.read_csv(file_path)
                print(f"✅ 成功加载数据: {file_path}")
                print(f"📊 数据时间范围: {df['Date'].min()} 到 {df['Date'].max()}")
                print(f"📈 数据条数: {len(df)}")
                return df
            except Exception as e:
                print(f"⚠️  读取 {filename} 失败: {e}")
                continue
    
    # 如果找不到本地数据，创建模拟数据用于演示
    print(f"⚠️  未找到 {stock_code} 的本地数据，创建模拟数据用于演示...")
    
    # 创建过去2年的模拟数据
    dates = pd.date_range(start='2024-01-01', end='2026-01-01', freq='D')
    n = len(dates)
    
    # 创建有一定波动的股价数据
    np.random.seed(42)
    returns = np.random.normal(0.0005, 0.025, n)  # 日收益率，略偏正
    prices = [20.0]  # 初始价格约20元
    
    for i in range(1, n):
        price = prices[-1] * (1 + returns[i])
        # 限制价格在合理范围内
        price = max(5.0, min(50.0, price))
        prices.append(price)
    
    df = pd.DataFrame({
        'Date': dates,
        'Open': [p * (1 + np.random.normal(0, 0.01)) for p in prices],
        'High': [p * (1 + abs(np.random.normal(0, 0.02))) for p in prices],
        'Low': [p * (1 - abs(np.random.normal(0, 0.02))) for p in prices],
        'Close': prices,
        'Volume': np.random.randint(1000000, 10000000, n)  # 成交量
    })
    
    # 调整OHLC关系使其合理
    df['Open'] = np.where(df['Open'] < df['Low'], df['Low'] * 1.02, df['Open'])
    df['Open'] = np.where(df['Open'] > df['High'], df['High'] * 0.98, df['Open'])
    df['High'] = np.where(df['High'] < df['Close'], df['Close'] * 1.02, df['High'])
    df['High'] = np.where(df['High'] < df['Open'], df['Open'] * 1.02, df['High'])
    df['Low'] = np.where(df['Low'] > df['Close'], df['Close'] * 0.98, df['Low'])
    df['Low'] = np.where(df['Low'] > df['Open'], df['Open'] * 0.98, df['Low'])
    
    df['Date'] = pd.to_datetime(df['Date'])
    print(f"✅ 已创建模拟数据，时间范围: {df['Date'].min()} 到 {df['Date'].max()}")
    
    return df

from enum import Enum

class StrategyType(Enum):
    MEAN_REVERSION = "均值回归"
    TREND_FOLLOWING = "趋势跟踪"
    MOMENTUM = "动量策略"
    BREAKOUT = "突破策略"
    MIXED = "混合策略"

class BaseStrategy:
    """策略基类"""
    
    def __init__(self, name: str, strategy_type: StrategyType):
        self.name = name
        self.strategy_type = strategy_type
        self.parameters = {}
        self.description = ""
        
    def set_parameters(self, **kwargs):
        """设置策略参数"""
        self.parameters.update(kwargs)
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号
        """
        raise NotImplementedError
    
    def get_default_parameters(self) -> dict:
        """获取默认参数"""
        return self.parameters
    
    def __str__(self):
        return f"{self.name} ({self.strategy_type.value})"

class OptimizedHighWinRateStrategy(BaseStrategy):
    """优化的高胜率策略"""
    
    def __init__(self):
        super().__init__("优化高胜率策略", StrategyType.TREND_FOLLOWING)
        self.parameters = {
            'fast_period': 10,          # 快速均线周期
            'slow_period': 30,          # 慢速均线周期
            'rsi_period': 14,           # RSI周期
            'rsi_buy_threshold': 40,    # RSI买入阈值
            'rsi_sell_threshold': 60,   # RSI卖出阈值
            'bb_period': 20,            # 布林带周期
            'bb_std': 2,               # 布林带标准差倍数
            'atr_period': 14,           # ATR周期
            'stop_loss_atr_multiple': 2.0,  # 止损ATR倍数
            'take_profit_atr_multiple': 3.0,  # 止盈ATR倍数
            'volume_threshold': 1.0,    # 成交量阈值
            'min_trend_confirmation': 2, # 最少趋势确认K线数
        }
        self.description = "优化版高胜率策略，平衡信号质量和交易频率"
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算所需的技术指标"""
        df = df.copy()
        
        # 移动平均线
        df['MA_Fast'] = df['Close'].rolling(window=self.parameters['fast_period']).mean()
        df['MA_Slow'] = df['Close'].rolling(window=self.parameters['slow_period']).mean()
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.parameters['rsi_period']).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.parameters['rsi_period']).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 布林带
        bb_mid = df['Close'].rolling(window=self.parameters['bb_period']).mean()
        bb_std = df['Close'].rolling(window=self.parameters['bb_period']).std()
        df['BB_Upper'] = bb_mid + (bb_std * self.parameters['bb_std'])
        df['BB_Lower'] = bb_mid - (bb_std * self.parameters['bb_std'])
        df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])  # 价格在布林带中的位置
        
        # ATR
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift())
        low_close = np.abs(df['Low'] - df['Close'].shift())
        df['TR'] = np.maximum(high_low, np.maximum(high_close, low_close))
        df['ATR'] = df['TR'].rolling(window=self.parameters['atr_period']).mean()
        
        # 成交量比
        df['Volume_MA'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA']
        
        # 动量指标
        df['Momentum'] = df['Close'] / df['Close'].shift(10) - 1
        
        return df
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.calculate_indicators(df)
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        df['stop_loss'] = np.nan
        df['take_profit'] = np.nan
        
        # 金叉和死叉
        ma_cross_up = (df['MA_Fast'] > df['MA_Slow']) & (df['MA_Fast'].shift(1) <= df['MA_Slow'].shift(1))
        ma_cross_down = (df['MA_Fast'] < df['MA_Slow']) & (df['MA_Fast'].shift(1) >= df['MA_Slow'].shift(1))
        
        # 简化的确认条件（降低门槛以增加交易机会）
        # 买入确认条件
        rsi_buy_confirmed = df['RSI'] < self.parameters['rsi_buy_threshold']
        bb_buy_confirmed = df['BB_Position'] < 0.85  # 价格不在布林带上轨
        volume_confirmed = df['Volume_Ratio'] > self.parameters['volume_threshold']
        momentum_positive = df['Momentum'] > -0.01  # 放宽动量要求
        
        # 卖出确认条件
        rsi_sell_confirmed = df['RSI'] > self.parameters['rsi_sell_threshold']
        bb_sell_confirmed = df['BB_Position'] > 0.15  # 价格不在布林带下轨
        
        # 买入信号：金叉 + 至少2个确认条件
        buy_conditions = pd.DataFrame({
            'ma_cross_up': ma_cross_up,
            'rsi_buy_confirmed': rsi_buy_confirmed,
            'bb_buy_confirmed': bb_buy_confirmed,
            'volume_confirmed': volume_confirmed,
            'momentum_positive': momentum_positive
        })
        
        # 至少满足3个条件（包括金叉）
        buy_condition = buy_conditions.sum(axis=1) >= 3
        
        # 卖出信号：死叉 或 RSI超买
        sell_condition = ma_cross_down | rsi_sell_confirmed
        
        # 设置信号
        df.loc[buy_condition, 'signal'] = 1
        df.loc[sell_condition, 'signal'] = -1
        
        # 设置信号理由
        df.loc[buy_condition, 'signal_reason'] = '均线金叉+确认信号'
        df.loc[sell_condition, 'signal_reason'] = '均线死叉或RSI超买'
        
        # 计算信号强度（基于满足的确认条件数量）
        df.loc[buy_condition, 'signal_strength'] = buy_conditions.loc[buy_condition].sum(axis=1) / 5.0
        df.loc[df['signal'] == -1, 'signal_strength'] = 0.5  # 卖出信号强度设为中等
        
        # 设置止损和止盈位
        df['stop_loss'] = df['Close'] - (df['ATR'] * self.parameters['stop_loss_atr_multiple'])
        df['take_profit'] = df['Close'] + (df['ATR'] * self.parameters['take_profit_atr_multiple'])
        
        return df

def backtest_with_detailed_analysis(data, strategy):
    """
    带详细分析的回测函数
    """
    print("🚀 开始回测分析...")
    
    # 生成交易信号
    signals = strategy.generate_signals(data)
    
    # 合并数据
    data_with_signals = data.copy()
    data_with_signals = data_with_signals.join(signals[['signal', 'signal_reason', 'signal_strength', 'stop_loss', 'take_profit']])
    
    # 交易模拟
    position = 0  # 0: 空仓, 1: 持仓
    entry_price = 0
    entry_date = None
    trades = []  # 存储所有交易记录
    equity_curve = []  # 权益曲线
    current_equity = 100000  # 初始资金10万
    
    max_equity = current_equity  # 记录最大权益，用于计算回撤
    drawdowns = []  # 存储回撤数据
    
    for i in range(len(data_with_signals)):
        current_date = data_with_signals.index[i]
        current_price = data_with_signals['Close'].iloc[i]
        current_signal = data_with_signals['signal'].iloc[i]
        current_atr = data_with_signals['ATR'].iloc[i] if 'ATR' in data_with_signals.columns else 0
        
        # 记录权益
        if position == 1:
            current_hold_value = 1000 * current_price  # 假设持有1000股
            current_equity = 100000 - 1000 * entry_price + current_hold_value
        equity_curve.append((current_date, current_equity))
        
        # 更新最大权益
        if current_equity > max_equity:
            max_equity = current_equity
        
        # 计算回撤
        current_drawdown = (max_equity - current_equity) / max_equity if max_equity > 0 else 0
        drawdowns.append(current_drawdown)
        
        # 检查止损/止盈
        stop_loss_triggered = False
        take_profit_triggered = False
        
        if position == 1:
            stop_loss_price = data_with_signals['stop_loss'].iloc[i] if 'stop_loss' in data_with_signals.columns else 0
            take_profit_price = data_with_signals['take_profit'].iloc[i] if 'take_profit' in data_with_signals.columns else float('inf')
            
            if current_price <= stop_loss_price:
                stop_loss_triggered = True
                exit_reason = "止损"
            elif current_price >= take_profit_price:
                take_profit_triggered = True
                exit_reason = "止盈"
        
        # 处理卖出信号
        if (current_signal == -1 and position == 1) or stop_loss_triggered or take_profit_triggered:
            if not stop_loss_triggered and not take_profit_triggered:
                exit_reason = data_with_signals['signal_reason'].iloc[i]
            
            position = 0
            exit_price = current_price
            exit_date = current_date
            
            # 计算盈亏
            pnl = (exit_price - entry_price) / entry_price
            pnl_amount = 1000 * (exit_price - entry_price)  # 假设持有1000股
            
            # 记录交易
            trade_record = {
                'entry_date': entry_date,
                'exit_date': exit_date,
                'entry_price': entry_price,
                'exit_price': exit_price,
                'pnl_pct': pnl,
                'pnl_amount': pnl_amount,
                'shares': 1000,
                'exit_reason': exit_reason,
                'holding_days': (exit_date - entry_date).days if entry_date else 0
            }
            
            trades.append(trade_record)
            print(f"📉 [{exit_date.strftime('%Y-%m-%d')}] 卖出 - 价格: {exit_price:.2f}, 原因: {exit_reason}, 盈亏: {pnl:.2%}")
            
            # 更新权益
            current_equity = 100000 - 1000 * entry_price + 1000 * exit_price
            
            # 重置最大权益（因为已经平仓）
            max_equity = max(max_equity, current_equity)
        
        # 处理买入信号
        elif current_signal == 1 and position == 0:
            position = 1
            entry_price = current_price
            entry_date = current_date
            signal_reason = data_with_signals['signal_reason'].iloc[i]
            signal_strength = data_with_signals['signal_strength'].iloc[i]
            
            print(f"📈 [{entry_date.strftime('%Y-%m-%d')}] 买入 - 价格: {entry_price:.2f}, 原因: {signal_reason}, 强度: {signal_strength:.2f}")
    
    # 如果回测结束时仍持有仓位，则强制平仓
    if position == 1:
        exit_date = data_with_signals.index[-1]
        exit_price = data_with_signals['Close'].iloc[-1]
        pnl = (exit_price - entry_price) / entry_price
        pnl_amount = 1000 * (exit_price - entry_price)
        
        trade_record = {
            'entry_date': entry_date,
            'exit_date': exit_date,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'pnl_pct': pnl,
            'pnl_amount': pnl_amount,
            'shares': 1000,
            'exit_reason': "回测结束强制平仓",
            'holding_days': (exit_date - entry_date).days if entry_date else 0
        }
        
        trades.append(trade_record)
        print(f"📊 [{exit_date.strftime('%Y-%m-%d')}] 强制平仓 - 价格: {exit_price:.2f}, 原因: 回测结束, 盈亏: {pnl:.2%}")
    
    # 计算总体指标
    total_return = (current_equity - 100000) / 100000
    total_trades = len(trades)
    
    if trades:
        winning_trades = [t for t in trades if t['pnl_pct'] > 0]
        losing_trades = [t for t in trades if t['pnl_pct'] <= 0]
        
        win_rate = len(winning_trades) / len(trades) if trades else 0
        total_return = sum(t['pnl_pct'] for t in trades) if trades else 0
        avg_return = np.mean([t['pnl_pct'] for t in trades]) if trades else 0
        
        if winning_trades:
            avg_win = np.mean([t['pnl_pct'] for t in winning_trades])
        else:
            avg_win = 0
            
        if losing_trades:
            avg_loss = np.mean([t['pnl_pct'] for t in losing_trades])
        else:
            avg_loss = 0
        
        profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else float('inf') if avg_win > 0 else 0
        max_drawdown = max(drawdowns) if drawdowns else 0
        avg_holding_days = np.mean([t['holding_days'] for t in trades]) if trades else 0
    else:
        win_rate = 0
        avg_return = 0
        avg_win = 0
        avg_loss = 0
        profit_factor = 0
        max_drawdown = 0
        avg_holding_days = 0
    
    results = {
        'trades': trades,
        'equity_curve': equity_curve,
        'drawdowns': drawdowns,
        'total_return': total_return,
        'total_trades': total_trades,
        'win_rate': win_rate,
        'avg_return': avg_return,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'max_drawdown': max_drawdown,
        'avg_holding_days': avg_holding_days
    }
    
    return results

def generate_detailed_report(stock_code, results):
    """
    生成详细的回测报告
    """
    trades_df = pd.DataFrame(results['trades'])
    
    print("\n" + "="*80)
    print(f"📊 {stock_code} 详细回测报告")
    print("="*80)
    
    print(f"\n📈 总体表现:")
    print(f"   总收益率: {results['total_return']:.2%}")
    print(f"   总交易数: {results['total_trades']}")
    print(f"   胜率: {results['win_rate']:.2%}")
    print(f"   平均收益率: {results['avg_return']:.2%}")
    print(f"   平均盈利: {results['avg_win']:.2%}")
    print(f"   平均亏损: {results['avg_loss']:.2%}")
    print(f"   盈亏比: {results['profit_factor']:.2f}")
    print(f"   最大回撤: {results['max_drawdown']:.2%}")
    print(f"   平均持有天数: {results['avg_holding_days']:.1f}天")
    
    if not trades_df.empty:
        print(f"\n📋 详细交易记录:")
        print(f"{'序号':<4} {'买入日期':<12} {'卖出日期':<12} {'买入价':<8} {'卖出价':<8} {'盈亏%':<8} {'盈亏额':<10} {'持有天数':<8} {'卖出原因':<15}")
        print("-" * 95)
        
        for idx, trade in enumerate(results['trades'], 1):
            print(f"{idx:<4} {trade['entry_date'].strftime('%Y-%m-%d'):<12} "
                  f"{trade['exit_date'].strftime('%Y-%m-%d'):<12} "
                  f"{trade['entry_price']:<8.2f} {trade['exit_price']:<8.2f} "
                  f"{trade['pnl_pct']:<8.2%} {trade['pnl_amount']:<10.2f} "
                  f"{trade['holding_days']:<8} {trade['exit_reason']:<15}")
    
    # 胜负交易统计
    if results['trades']:
        winning_count = sum(1 for t in results['trades'] if t['pnl_pct'] > 0)
        losing_count = sum(1 for t in results['trades'] if t['pnl_pct'] <= 0)
        print(f"\n📊 交易分布:")
        print(f"   盈利交易: {winning_count} 笔")
        print(f"   亏损交易: {losing_count} 笔")
        
        if winning_count > 0:
            best_trade = max(results['trades'], key=lambda x: x['pnl_pct'])
            print(f"   最佳交易: {best_trade['entry_date'].strftime('%Y-%m-%d')} "
                  f"买入 {best_trade['entry_price']:.2f} -> "
                  f"{best_trade['exit_date'].strftime('%Y-%m-%d')} "
                  f"卖出 {best_trade['exit_price']:.2f} "
                  f"(盈亏: {best_trade['pnl_pct']:.2%})")
        
        if losing_count > 0:
            worst_trade = min(results['trades'], key=lambda x: x['pnl_pct'])
            print(f"   最差交易: {worst_trade['entry_date'].strftime('%Y-%m-%d')} "
                  f"买入 {worst_trade['entry_price']:.2f} -> "
                  f"{worst_trade['exit_date'].strftime('%Y-%m-%d')} "
                  f"卖出 {worst_trade['exit_price']:.2f} "
                  f"(盈亏: {worst_trade['pnl_pct']:.2%})")

def main():
    print("🎯 雷科防务(002413)股票详细回测分析")
    print("="*80)
    
    # 加载股票数据
    stock_data = load_stock_data("002413")
    
    # 设置日期索引
    stock_data['Date'] = pd.to_datetime(stock_data['Date'])
    stock_data.set_index('Date', inplace=True)
    
    # 获取过去两年的数据
    end_date = datetime.now()
    start_date = end_date - timedelta(days=730)  # 2年
    filtered_data = stock_data[stock_data.index >= start_date]
    
    print(f"📊 过滤后数据时间范围: {filtered_data.index.min()} 到 {filtered_data.index.max()}")
    print(f"📈 过滤后数据条数: {len(filtered_data)}")
    
    if len(filtered_data) < 50:  # 确保有足够的数据进行分析
        print("⚠️  数据量不足，使用全部可用数据...")
        filtered_data = stock_data.tail(250)  # 使用最后250天的数据
    
    # 创建策略实例
    strategy = OptimizedHighWinRateStrategy()
    print(f"\n🔧 使用策略: {strategy.name}")
    print(f"📝 策略描述: {strategy.description}")
    
    # 执行回测
    results = backtest_with_detailed_analysis(filtered_data, strategy)
    
    # 生成详细报告
    generate_detailed_report("002413", results)
    
    print(f"\n🎉 回测完成!")

if __name__ == "__main__":
    main()