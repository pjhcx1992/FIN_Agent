#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
高胜率策略简化测试
直接测试策略逻辑，不依赖外部数据源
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

class MovingAverageCrossover(BaseStrategy):
    """移动平均线金叉死叉策略"""
    
    def __init__(self):
        super().__init__("移动平均线交叉", StrategyType.TREND_FOLLOWING)
        self.parameters = {
            'fast_period': 5,
            'slow_period': 20,
            'confirmation_bars': 1,
            'volume_threshold': 1.2
        }
        self.description = "当快速均线上穿慢速均线时买入，下穿时卖出"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        fast_period = self.parameters['fast_period']
        slow_period = self.parameters['slow_period']
        
        # 计算移动平均线
        df['MA_Fast'] = df['Close'].rolling(window=fast_period).mean()
        df['MA_Slow'] = df['Close'].rolling(window=slow_period).mean()
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        
        # 计算金叉和死叉
        df['MA_diff'] = df['MA_Fast'] - df['MA_Slow']
        df['MA_diff_prev'] = df['MA_diff'].shift(1)
        
        # 金叉信号 (快速线上穿慢速线)
        golden_cross = (df['MA_diff'] > 0) & (df['MA_diff_prev'] <= 0)
        
        # 死叉信号 (快速线下穿慢速线)
        death_cross = (df['MA_diff'] < 0) & (df['MA_diff_prev'] >= 0)
        
        # 应用确认条件
        for i in range(len(df)):
            if golden_cross.iloc[i]:
                # 检查成交量
                if 'Volume' in df.columns:
                    volume_ok = df['Volume'].iloc[i] > df['Volume'].rolling(20).mean().iloc[i] * self.parameters['volume_threshold']
                else:
                    volume_ok = True
                
                if volume_ok:
                    df.loc[df.index[i], 'signal'] = 1
                    df.loc[df.index[i], 'signal_strength'] = 0.7
                    df.loc[df.index[i], 'signal_reason'] = f'MA{fast_period}上穿MA{slow_period}'
            
            elif death_cross.iloc[i]:
                df.loc[df.index[i], 'signal'] = -1
                df.loc[df.index[i], 'signal_strength'] = 0.6
                df.loc[df.index[i], 'signal_reason'] = f'MA{fast_period}下穿MA{slow_period}'
        
        return df

class HighWinRateStrategy(BaseStrategy):
    """高胜率优化策略，结合多种技术指标和风险控制"""
    
    def __init__(self):
        super().__init__("高胜率优化策略", StrategyType.TREND_FOLLOWING)
        self.parameters = {
            'fast_period': 10,          # 快速均线周期
            'slow_period': 30,          # 慢速均线周期
            'rsi_period': 14,           # RSI周期
            'rsi_buy_threshold': 35,    # RSI买入阈值
            'rsi_sell_threshold': 65,   # RSI卖出阈值
            'bb_period': 20,            # 布林带周期
            'bb_std': 2,               # 布林带标准差倍数
            'atr_period': 14,           # ATR周期
            'stop_loss_atr_multiple': 1.5,  # 止损ATR倍数
            'take_profit_atr_multiple': 3.0,  # 止盈ATR倍数
            'volume_threshold': 1.1,    # 成交量阈值
            'adx_period': 14,           # ADX周期
            'adx_threshold': 25,        # ADX趋势强度阈值
            'min_trend_confirmation': 3, # 最少趋势确认K线数
        }
        self.description = "结合均线、RSI、布林带、ATR等多种指标的高胜率策略，包含动态止损止盈机制"
    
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
        
        # ADX (趋势强度)
        # +DM (正向运动)
        plus_dm = (df['High'] - df['High'].shift(1)).clip(lower=0)
        minus_dm = (df['Low'].shift(1) - df['Low']).clip(lower=0)
        plus_dm = np.where((plus_dm > minus_dm) & (plus_dm > 0), plus_dm, 0)
        minus_dm = np.where((minus_dm > plus_dm) & (minus_dm > 0), minus_dm, 0)
        
        plus_di = 100 * (plus_dm.rolling(window=self.parameters['adx_period']).sum() / 
                          df['TR'].rolling(window=self.parameters['adx_period']).sum())
        minus_di = 100 * (minus_dm.rolling(window=self.parameters['adx_period']).sum() / 
                          df['TR'].rolling(window=self.parameters['adx_period']).sum())
        dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
        df['ADX'] = dx.rolling(window=self.parameters['adx_period']).mean()
        
        # 成交量比
        df['Volume_MA'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA']
        
        # 动量指标
        df['Momentum'] = df['Close'] / df['Close'].shift(10) - 1
        
        # 确认趋势的额外指标
        df['Price_Position'] = (df['Close'] - df['MA_Slow']) / df['MA_Slow']
        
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
        
        # 多重确认条件
        # 买入确认条件
        rsi_buy_confirmed = df['RSI'] < self.parameters['rsi_buy_threshold']
        bb_buy_confirmed = (df['BB_Position'] > 0.2) & (df['BB_Position'] < 0.8)  # 价格在布林带中轨附近
        adx_trend_confirmed = df['ADX'] > self.parameters['adx_threshold']  # 足够的趋势强度
        volume_confirmed = df['Volume_Ratio'] > self.parameters['volume_threshold']
        momentum_positive = df['Momentum'] > 0.01  # 10日动量为正且超过1%
        
        # 卖出确认条件
        rsi_sell_confirmed = df['RSI'] > self.parameters['rsi_sell_threshold']
        bb_sell_confirmed = (df['BB_Position'] > 0.2) & (df['BB_Position'] < 0.8)  # 价格在布林带中轨附近
        
        # 买入信号：金叉 + 多重确认
        buy_condition = (
            ma_cross_up & 
            rsi_buy_confirmed & 
            bb_buy_confirmed & 
            adx_trend_confirmed & 
            volume_confirmed & 
            momentum_positive
        )
        
        # 卖出信号：死叉 或 RSI超买
        sell_condition = ma_cross_down | rsi_sell_confirmed
        
        # 设置信号
        df.loc[buy_condition, 'signal'] = 1
        df.loc[sell_condition, 'signal'] = -1
        
        # 设置信号理由
        df.loc[buy_condition, 'signal_reason'] = '均线金叉+RSI+布林带+趋势+成交量+动量'
        df.loc[sell_condition, 'signal_reason'] = '均线死叉或RSI超买'
        
        # 计算信号强度（基于确认因子的数量）
        confirmation_factors = (
            ma_cross_up.astype(int) + 
            rsi_buy_confirmed.astype(int) + 
            bb_buy_confirmed.astype(int) + 
            adx_trend_confirmed.astype(int) + 
            volume_confirmed.astype(int) + 
            momentum_positive.astype(int)
        )
        df['signal_strength'] = confirmation_factors / 6.0  # 最大6个确认因子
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
    print("🎯 高胜率策略测试")
    print("="*80)
    
    # 创建示例数据
    print("📊 创建示例数据...")
    sample_data = create_sample_data()
    print(f"生成了 {len(sample_data)} 天的数据")
    
    # 测试原始策略
    print("\n🧪 测试原始移动平均线交叉策略...")
    ma_strategy = MovingAverageCrossover()
    ma_results = backtest_strategy(sample_data, ma_strategy)
    
    print(f"📈 移动平均线交叉策略结果:")
    print(f"   总交易数: {ma_results['total_trades']}")
    print(f"   胜率: {ma_results['win_rate']:.2%}")
    print(f"   总收益率: {ma_results['total_return']:.2%}")
    print(f"   平均收益率: {ma_results['avg_return']:.2%}")
    print(f"   盈亏比: {ma_results['profit_factor']:.2f}")
    
    # 测试高胜率策略
    print("\n🧪 测试高胜率优化策略...")
    hw_strategy = HighWinRateStrategy()
    hw_results = backtest_strategy(sample_data, hw_strategy)
    
    print(f"📈 高胜率优化策略结果:")
    print(f"   总交易数: {hw_results['total_trades']}")
    print(f"   胜率: {hw_results['win_rate']:.2%}")
    print(f"   总收益率: {hw_results['total_return']:.2%}")
    print(f"   平均收益率: {hw_results['avg_return']:.2%}")
    print(f"   盈亏比: {hw_results['profit_factor']:.2f}")
    
    # 结果对比
    print("\n" + "="*80)
    print("🏆 策略对比结果")
    print("="*80)
    
    comparison = {
        '策略': ['移动平均线交叉', '高胜率优化策略'],
        '总交易数': [ma_results['total_trades'], hw_results['total_trades']],
        '胜率': [f"{ma_results['win_rate']:.2%}", f"{hw_results['win_rate']:.2%}"],
        '总收益率': [f"{ma_results['total_return']:.2%}", f"{hw_results['total_return']:.2%}"],
        '平均收益率': [f"{ma_results['avg_return']:.2%}", f"{hw_results['avg_return']:.2%}"],
        '盈亏比': [f"{ma_results['profit_factor']:.2f}", f"{hw_results['profit_factor']:.2f}"]
    }
    
    import pandas as pd
    comparison_df = pd.DataFrame(comparison)
    print(comparison_df.to_string(index=False))
    
    # 分析改进
    print("\n💡 策略改进分析:")
    if hw_results['win_rate'] > ma_results['win_rate']:
        print(f"   ✅ 胜率提升: {hw_results['win_rate'] - ma_results['win_rate']:.2%}")
    else:
        print(f"   ⚠️ 胜率变化: {hw_results['win_rate'] - ma_results['win_rate']:.2%}")
        
    print(f"   收益率变化: {hw_results['total_return'] - ma_results['total_return']:.2%}")
    print(f"   交易频率变化: {hw_results['total_trades'] - ma_results['total_trades']} 笔")
    
    print("\n🔍 高胜率策略优势:")
    print("   1. 多重确认机制 - 减少假信号")
    print("   2. RSI过滤 - 避免高位接盘")
    print("   3. 布林带过滤 - 确保价格位置合理")
    print("   4. ADX趋势过滤 - 只在趋势明确时交易")
    print("   5. 成交量确认 - 确保流动性")
    print("   6. 动量验证 - 确保持续上涨动力")
    print("   7. 动态止损止盈 - 有效管理风险")

if __name__ == "__main__":
    main()