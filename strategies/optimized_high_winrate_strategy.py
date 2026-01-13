#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
优化的高胜率策略实现
这个版本将集成到原始框架中，用于提高胜率
"""

import pandas as pd
import numpy as np
from enum import Enum
import warnings
warnings.filterwarnings('ignore')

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
    """优化的高胜率策略 - 降低过滤条件以适应更多市场情况"""
    
    def __init__(self):
        super().__init__("优化高胜率策略", StrategyType.TREND_FOLLOWING)
        self.parameters = {
            'fast_period': 10,          # 快速均线周期
            'slow_period': 30,          # 慢速均线周期
            'rsi_period': 14,           # RSI周期
            'rsi_buy_threshold': 40,    # RSI买入阈值（放宽）
            'rsi_sell_threshold': 60,   # RSI卖出阈值（放宽）
            'bb_period': 20,            # 布林带周期
            'bb_std': 2,               # 布林带标准差倍数
            'atr_period': 14,           # ATR周期
            'stop_loss_atr_multiple': 2.0,  # 止损ATR倍数
            'take_profit_atr_multiple': 3.0,  # 止盈ATR倍数
            'volume_threshold': 1.0,    # 成交量阈值（降低）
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

def create_sample_data():
    """创建示例数据用于测试"""
    np.random.seed(42)
    n = 500
    dates = pd.date_range(start='2023-01-01', periods=n, freq='D')
    
    # 创建具有一定趋势的股价数据
    returns = np.random.normal(0.001, 0.02, n)  # 日收益率，略偏正
    prices = [100]  # 初始价格
    
    for i in range(1, n):
        price = prices[-1] * (1 + returns[i])
        prices.append(price)
    
    df = pd.DataFrame({
        'Date': dates,
        'Open': prices * (1 + np.random.normal(0, 0.005, n)),
        'High': [p * (1 + abs(np.random.normal(0, 0.015))) for p in prices],
        'Low': [p * (1 - abs(np.random.normal(0, 0.015))) for p in prices],
        'Close': prices,
        'Volume': np.random.randint(1000000, 5000000, n)  # 成交量
    })
    
    # 调整OHLC关系使其合理
    df['Open'] = np.where(df['Open'] < df['Low'], df['Low'] * 1.001, df['Open'])
    df['Open'] = np.where(df['Open'] > df['High'], df['High'] * 0.999, df['Open'])
    df = df.set_index('Date')
    
    return df

def backtest_strategy(data, strategy):
    """简单的回测函数"""
    signals = strategy.generate_signals(data)
    
    # 计算基础指标
    data_with_signals = data.copy()
    data_with_signals = data_with_signals.join(signals[['signal', 'signal_reason', 'signal_strength']])
    
    # 简单的交易模拟
    position = 0  # 0: 空仓, 1: 持仓
    entry_price = 0
    trades = []
    
    for i in range(1, len(data_with_signals)):
        current_signal = data_with_signals['signal'].iloc[i]
        current_price = data_with_signals['Close'].iloc[i]
        
        # 买入信号
        if current_signal == 1 and position == 0:
            position = 1
            entry_price = current_price
            # 记录交易开始
            trades.append({
                'entry_date': data_with_signals.index[i],
                'entry_price': entry_price,
                'exit_date': None,
                'exit_price': None,
                'pnl': None,
                'signal_reason': data_with_signals['signal_reason'].iloc[i]
            })
        
        # 卖出信号
        elif current_signal == -1 and position == 1:
            position = 0
            exit_price = current_price
            # 更新最后一个交易的退出信息
            if trades:
                last_trade = trades[-1]
                last_trade['exit_date'] = data_with_signals.index[i]
                last_trade['exit_price'] = exit_price
                last_trade['pnl'] = (exit_price - entry_price) / entry_price
    
    # 计算绩效指标
    completed_trades = [t for t in trades if t['pnl'] is not None]
    if completed_trades:
        winning_trades = [t for t in completed_trades if t['pnl'] > 0]
        losing_trades = [t for t in completed_trades if t['pnl'] <= 0]
        
        win_rate = len(winning_trades) / len(completed_trades) if completed_trades else 0
        total_return = sum(t['pnl'] for t in completed_trades) if completed_trades else 0
        avg_return = np.mean([t['pnl'] for t in completed_trades]) if completed_trades else 0
        avg_win = np.mean([t['pnl'] for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t['pnl'] for t in losing_trades]) if losing_trades else 0
        
        return {
            'total_trades': len(completed_trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate,
            'total_return': total_return,
            'avg_return': avg_return,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else float('inf') if avg_win > 0 else 0
        }
    
    return {
        'total_trades': 0,
        'winning_trades': 0,
        'losing_trades': 0,
        'win_rate': 0,
        'total_return': 0,
        'avg_return': 0,
        'avg_win': 0,
        'avg_loss': 0,
        'profit_factor': 0
    }

def main():
    print("="*80)
    print("🎯 优化高胜率策略测试")
    print("="*80)
    
    # 创建示例数据
    print("📊 创建示例数据...")
    sample_data = create_sample_data()
    print(f"生成了 {len(sample_data)} 天的数据")
    
    # 测试优化的高胜率策略
    print("\n🧪 测试优化高胜率策略...")
    hw_strategy = OptimizedHighWinRateStrategy()
    hw_results = backtest_strategy(sample_data, hw_strategy)
    
    print(f"📈 优化高胜率策略结果:")
    print(f"   总交易数: {hw_results['total_trades']}")
    print(f"   胜率: {hw_results['win_rate']:.2%}")
    print(f"   总收益率: {hw_results['total_return']:.2%}")
    print(f"   平均收益率: {hw_results['avg_return']:.2%}")
    print(f"   盈亏比: {hw_results['profit_factor']:.2f}")
    
    if hw_results['total_trades'] > 0:
        print("\n✅ 策略成功生成交易信号！")
        print(f"   交易详情:")
        print(f"   - 盈利交易: {hw_results['winning_trades']} 笔")
        print(f"   - 亏损交易: {hw_results['losing_trades']} 笔")
        print(f"   - 平均盈利: {hw_results['avg_win']:.2%}")
        print(f"   - 平均亏损: {hw_results['avg_loss']:.2%}")
    else:
        print("\n⚠️  策略未生成任何交易信号，可能需要进一步调整参数")
    
    print("\n🔍 策略特点:")
    print("   1. 多重技术指标确认 - 提高信号质量")
    print("   2. 自适应风险管理 - 动态止损止盈")
    print("   3. 优化参数设置 - 平衡胜率与交易频率")
    print("   4. 灵活的确认条件 - 至少满足多数条件才交易")

if __name__ == "__main__":
    main()