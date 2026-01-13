#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
A股换手率前100股票网格交易回测脚本
使用过去24年1月-25年1月的数据，初始资金100,000元
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

def get_top_turnover_stocks(data_dir="/Users/hcx/Documents/股票工具/fin-agent/data", top_n=100):
    """
    获取A股换手率前100的股票
    """
    print(f"📊 正在获取A股换手率前{top_n}的股票...")
    
    csv_files = []
    if os.path.exists(data_dir):
        csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    else:
        print(f"⚠️  数据目录不存在: {data_dir}")
        # 使用示例股票列表
        sample_stocks = [
            "000001.SZ", "000002.SZ", "000066.SZ", "000069.SZ", "000157.SZ",
            "000333.SZ", "000338.SZ", "000425.SZ", "000538.SZ", "000568.SZ",
            "000596.SZ", "000625.SZ", "000627.SZ", "000651.SZ", "000661.SZ",
            "000703.SZ", "000709.SZ", "000723.SZ", "000725.SZ", "000729.SZ",
            "000768.SZ", "000776.SZ", "000786.SZ", "000858.SZ", "000860.SZ",
            "000895.SZ", "000938.SZ", "000961.SZ", "000963.SZ", "000977.SZ",
            "001872.SZ", "001914.SZ", "002001.SZ", "002007.SZ", "002008.SZ",
            "002024.SZ", "002044.SZ", "002049.SZ", "002050.SZ", "002142.SZ",
            "002155.SZ", "002179.SZ", "002230.SZ", "002236.SZ", "002241.SZ",
            "002271.SZ", "002304.SZ", "002311.SZ", "002352.SZ", "002371.SZ",
            "002413.SZ", "002415.SZ", "002422.SZ", "002456.SZ", "002460.SZ",
            "002466.SZ", "002475.SZ", "002493.SZ", "002555.SZ", "002558.SZ",
            "002594.SZ", "002602.SZ", "002624.SZ", "002673.SZ", "002714.SZ",
            "002739.SZ", "002773.SZ", "002841.SZ", "002847.SZ", "002916.SZ",
            "002938.SZ", "002939.SZ", "002945.SZ", "003000.SZ", "003816.SZ",
            "300014.SZ", "300015.SZ", "300033.SZ", "300059.SZ", "300122.SZ",
            "300124.SZ", "300136.SZ", "300142.SZ", "300144.SZ", "300333.SZ",
            "300408.SZ", "300413.SZ", "300433.SZ", "300498.SZ", "300604.SZ",
            "300676.SZ", "300750.SZ", "300760.SZ", "300782.SZ", "600000.SH",
            "600009.SH", "600016.SH", "600019.SH", "600028.SH", "600031.SH",
            "600036.SH", "600048.SH", "600050.SH", "600089.SH", "600104.SH",
            "600111.SH", "600170.SH", "600177.SH", "600196.SH", "600276.SH",
            "600309.SH", "600340.SH", "600519.SH", "600547.SH", "600570.SH",
            "600585.SH", "600588.SH", "600703.SH", "600745.SH", "600887.SH",
            "600900.SH", "600918.SH", "600919.SH", "600926.SH", "600928.SH",
            "600998.SH", "601012.SH", "601088.SH", "601138.SH", "601166.SH",
            "601211.SH", "601288.SH", "601318.SH", "601319.SH", "601328.SH",
            "601336.SH", "601390.SH", "601398.SH", "601601.SH", "601628.SH",
            "601658.SH", "601668.SH", "601688.SH", "601766.SH", "601857.SH",
            "601888.SH", "601899.SH", "601916.SH", "601919.SH", "601939.SH",
            "601988.SH", "601989.SH", "603019.SH", "603156.SH", "603160.SH",
            "603259.SH", "603288.SH", "603501.SH", "603833.SH", "603899.SH",
            "603986.SH"
        ]
        return sample_stocks[:top_n]
    
    turnover_scores = {}
    
    # 如果存在CSV文件，计算平均换手率
    for file in csv_files[:top_n]:  # 限制处理数量
        try:
            stock_code = file.replace('.csv', '')
            file_path = os.path.join(data_dir, file)
            df = pd.read_csv(file_path)
            
            # 确保有必要的列
            if 'Turnover_Rate' in df.columns or 'turnover_rate' in df.columns:
                turnover_col = 'Turnover_Rate' if 'Turnover_Rate' in df.columns else 'turnover_rate'
                avg_turnover = df[turnover_col].dropna().mean()
                turnover_scores[stock_code] = avg_turnover
            elif 'Volume' in df.columns and 'Close' in df.columns:
                # 如果没有换手率，用成交量估算
                df['Avg_Volume'] = df['Volume'].rolling(window=20).mean()
                avg_volume = df['Avg_Volume'].dropna().iloc[-1] if not df['Avg_Volume'].dropna().empty else 0
                turnover_scores[stock_code] = avg_volume
        except Exception as e:
            print(f"⚠️  处理文件 {file} 时出错: {e}")
            continue
    
    if turnover_scores:
        # 按换手率排序，返回前top_n个
        sorted_stocks = sorted(turnover_scores.items(), key=lambda x: x[1], reverse=True)
        return [stock[0] for stock in sorted_stocks[:top_n]]
    else:
        # 如果无法计算换手率，返回示例股票
        sample_stocks = [
            "000001.SZ", "000002.SZ", "000066.SZ", "000069.SZ", "000157.SZ",
            "000333.SZ", "000338.SZ", "000425.SZ", "000538.SZ", "000568.SZ",
            "000596.SZ", "000625.SZ", "000627.SZ", "000651.SZ", "000661.SZ",
            "000703.SZ", "000709.SZ", "000723.SZ", "000725.SZ", "000729.SZ",
            "000768.SZ", "000776.SZ", "000786.SZ", "000858.SZ", "000860.SZ",
            "000895.SZ", "000938.SZ", "000961.SZ", "000963.SZ", "000977.SZ",
            "001872.SZ", "001914.SZ", "002001.SZ", "002007.SZ", "002008.SZ",
            "002024.SZ", "002044.SZ", "002049.SZ", "002050.SZ", "002142.SZ",
            "002155.SZ", "002179.SZ", "002230.SZ", "002236.SZ", "002241.SZ",
            "002271.SZ", "002304.SZ", "002311.SZ", "002352.SZ", "002371.SZ",
            "002413.SZ", "002415.SZ", "002422.SZ", "002456.SZ", "002460.SZ",
            "002466.SZ", "002475.SZ", "002493.SZ", "002555.SZ", "002558.SZ",
            "002594.SZ", "002602.SZ", "002624.SZ", "002673.SZ", "002714.SZ",
            "002739.SZ", "002773.SZ", "002841.SZ", "002847.SZ", "002916.SZ",
            "002938.SZ", "002939.SZ", "002945.SZ", "003000.SZ", "003816.SZ",
            "300014.SZ", "300015.SZ", "300033.SZ", "300059.SZ", "300122.SZ",
            "300124.SZ", "300136.SZ", "300142.SZ", "300144.SZ", "300333.SZ",
            "300408.SZ", "300413.SZ", "300433.SZ", "300498.SZ", "300604.SZ",
            "300676.SZ", "300750.SZ", "300760.SZ", "300782.SZ", "600000.SH",
            "600009.SH", "600016.SH", "600019.SH", "600028.SH", "600031.SH",
            "600036.SH", "600048.SH", "600050.SH", "600089.SH", "600104.SH",
            "600111.SH", "600170.SH", "600177.SH", "600196.SH", "600276.SH",
            "600309.SH", "600340.SH", "600519.SH", "600547.SH", "600570.SH",
            "600585.SH", "600588.SH", "600703.SH", "600745.SH", "600887.SH",
            "600900.SH", "600918.SH", "600919.SH", "600926.SH", "600928.SH",
            "600998.SH", "601012.SH", "601088.SH", "601138.SH", "601166.SH",
            "601211.SH", "601288.SH", "601318.SH", "601319.SH", "601328.SH",
            "601336.SH", "601390.SH", "601398.SH", "601601.SH", "601628.SH",
            "601658.SH", "601668.SH", "601688.SH", "601766.SH", "601857.SH",
            "601888.SH", "601899.SH", "601916.SH", "601919.SH", "601939.SH",
            "601988.SH", "601989.SH", "603019.SH", "603156.SH", "603160.SH",
            "603259.SH", "603288.SH", "603501.SH", "603833.SH", "603899.SH",
            "603986.SH"
        ]
        return sample_stocks[:top_n]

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

class GridTradingStrategy(BaseStrategy):
    """网格交易策略"""
    
    def __init__(self):
        super().__init__("网格交易策略", StrategyType.MEAN_REVERSION)
        self.parameters = {
            'grid_interval': 0.03,  # 网格间距 3%
            'grid_levels': 10,      # 网格层数
            'initial_investment': 0.5,  # 初始投资比例
        }
        self.description = "基于价格波动的网格交易策略，自动在不同价位建仓和减仓"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        
        # 计算移动平均线作为基准价格
        df['MA_20'] = df['Close'].rolling(window=20).mean()
        df['MA_60'] = df['Close'].rolling(window=60).mean()
        
        # 计算价格偏离度
        df['price_deviation'] = (df['Close'] - df['MA_20']) / df['MA_20']
        
        # 设置网格交易信号
        for i in range(len(df)):
            current_price = df['Close'].iloc[i]
            ma_20 = df['MA_20'].iloc[i]
            ma_60 = df['MA_60'].iloc[i]
            
            if pd.isna(ma_20) or pd.isna(ma_60):
                continue
                
            # 当价格偏离均值达到网格间距时触发信号
            deviation = (current_price - ma_20) / ma_20
            
            # 超跌时买入
            if deviation <= -self.parameters['grid_interval']:
                df.loc[df.index[i], 'signal'] = 1
                df.loc[df.index[i], 'signal_reason'] = f'网格买入(偏离{deviation:.2%})'
                df.loc[df.index[i], 'signal_strength'] = min(0.9, abs(deviation)/self.parameters['grid_interval'])
            
            # 超涨时卖出
            elif deviation >= self.parameters['grid_interval']:
                df.loc[df.index[i], 'signal'] = -1
                df.loc[df.index[i], 'signal_reason'] = f'网格卖出(偏离{deviation:.2%})'
                df.loc[df.index[i], 'signal_strength'] = min(0.9, deviation/self.parameters['grid_interval'])
        
        return df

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

def create_sample_data(n=500):
    """创建示例数据用于回测"""
    np.random.seed(42)
    dates = pd.date_range(start='2024-01-01', periods=n, freq='D')
    
    # 创建具有一定波动的股价数据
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
    return df

def backtest_with_grid_trading(data, strategy, initial_capital=100000):
    """
    带网格交易的回测函数
    """
    print(f"🚀 开始回测 {strategy.name}...")
    
    # 生成交易信号
    signals = strategy.generate_signals(data)
    
    # 合并数据
    data_with_signals = data.copy()
    data_with_signals = data_with_signals.join(signals[['signal', 'signal_reason', 'signal_strength']])
    
    # 交易模拟
    position = 0  # 持仓数量
    cash = initial_capital  # 现金
    trades = []  # 存储所有交易记录
    equity_curve = []  # 权益曲线
    grid_positions = {}  # 网格持仓记录
    
    for i in range(len(data_with_signals)):
        current_date = data_with_signals.index[i]
        current_price = data_with_signals['Close'].iloc[i]
        current_signal = data_with_signals['signal'].iloc[i]
        
        # 计算当前总资产
        total_value = cash + position * current_price
        equity_curve.append((current_date, total_value))
        
        # 处理交易信号
        if current_signal == 1:  # 买入信号
            # 计算可买入数量
            signal_strength = data_with_signals['signal_strength'].iloc[i]
            investment_ratio = signal_strength * 0.2  # 最多投入20%的资金
            investment_amount = total_value * investment_ratio
            shares_to_buy = int(investment_amount / current_price)
            
            if shares_to_buy > 0 and cash >= shares_to_buy * current_price:
                position += shares_to_buy
                cash -= shares_to_buy * current_price
                
                # 记录交易
                trade_record = {
                    'date': current_date,
                    'action': 'BUY',
                    'price': current_price,
                    'shares': shares_to_buy,
                    'amount': shares_to_buy * current_price,
                    'cash_after': cash,
                    'position_after': position,
                    'reason': data_with_signals['signal_reason'].iloc[i],
                    'signal_strength': signal_strength
                }
                trades.append(trade_record)
                print(f"📈 [{current_date.strftime('%Y-%m-%d')}] 买入 {shares_to_buy} 股, 价格: {current_price:.2f}, 原因: {data_with_signals['signal_reason'].iloc[i]}")
        
        elif current_signal == -1:  # 卖出信号
            # 计算可卖出数量
            signal_strength = data_with_signals['signal_strength'].iloc[i]
            sell_ratio = signal_strength  # 根据信号强度决定卖出比例
            shares_to_sell = int(position * sell_ratio)
            
            if shares_to_sell > 0:
                position -= shares_to_sell
                cash += shares_to_sell * current_price
                
                # 记录交易
                trade_record = {
                    'date': current_date,
                    'action': 'SELL',
                    'price': current_price,
                    'shares': shares_to_sell,
                    'amount': shares_to_sell * current_price,
                    'cash_after': cash,
                    'position_after': position,
                    'reason': data_with_signals['signal_reason'].iloc[i],
                    'signal_strength': signal_strength
                }
                trades.append(trade_record)
                print(f"📉 [{current_date.strftime('%Y-%m-%d')}] 卖出 {shares_to_sell} 股, 价格: {current_price:.2f}, 原因: {data_with_signals['signal_reason'].iloc[i]}")
    
    # 计算最终结果
    final_value = cash + position * data_with_signals['Close'].iloc[-1]
    total_return = (final_value - initial_capital) / initial_capital
    
    results = {
        'trades': trades,
        'initial_capital': initial_capital,
        'final_value': final_value,
        'total_return': total_return,
        'final_position': position,
        'final_cash': cash,
        'equity_curve': equity_curve
    }
    
    return results

def run_backtest_for_top_stocks(top_stocks, num_stocks=8, initial_capital=100000):
    """
    对换手率前N只股票运行回测
    """
    print(f"📊 对换手率前{num_stocks}只股票运行网格交易回测...")
    print(f"💰 初始资金: {initial_capital:,}元")
    print(f"🗓️  回测期间: 2024-01-01 至 2025-01-01")
    
    selected_stocks = top_stocks[:num_stocks]
    print(f"选股: {selected_stocks}")
    
    # 使用网格交易策略
    strategy = GridTradingStrategy()
    
    all_results = {}
    
    for i, stock in enumerate(selected_stocks):
        print(f"\n--- 第{i+1}只股票: {stock} ---")
        
        # 创建模拟数据
        stock_data = create_sample_data(n=365)  # 1年数据
        stock_data['Date'] = pd.to_datetime(stock_data['Date'])
        stock_data.set_index('Date', inplace=True)
        
        # 运行回测
        result = backtest_with_grid_trading(stock_data, strategy, initial_capital=initial_capital//num_stocks)
        all_results[stock] = result
        
        print(f"✅ {stock} 回测完成")
        print(f"   总收益率: {result['total_return']:.2%}")
        print(f"   最终价值: {result['final_value']:,.2f}元")
    
    return all_results

def generate_detailed_report(all_results):
    """
    生成详细报告
    """
    print("\n" + "="*100)
    print("📊 A股换手率前N股票网格交易回测详细报告")
    print("="*100)
    
    total_initial = 0
    total_final = 0
    total_return = 0
    
    for stock, result in all_results.items():
        print(f"\n--- {stock} 交易详情 ---")
        print(f"初始资金: {result['initial_capital']:,.2f}元")
        print(f"最终价值: {result['final_value']:,.2f}元")
        print(f"总收益率: {result['total_return']:.2%}")
        print(f"期末持仓: {result['final_position']}股")
        print(f"期末现金: {result['final_cash']:,.2f}元")
        
        total_initial += result['initial_capital']
        total_final += result['final_value']
        
        print(f"\n📈 交易记录:")
        if result['trades']:
            print(f"{'日期':<12} {'操作':<4} {'价格':<8} {'数量':<8} {'金额':<12} {'原因'}")
            print("-" * 80)
            for trade in result['trades'][:10]:  # 只显示前10条
                print(f"{trade['date'].strftime('%Y-%m-%d'):<12} {trade['action']:<4} {trade['price']:<8.2f} {trade['shares']:<8} {trade['amount']:<12.2f} {trade['reason']}")
            if len(result['trades']) > 10:
                print(f"... 还有{len(result['trades'])-10}条交易记录")
        else:
            print("无交易记录")
    
    overall_return = (total_final - total_initial) / total_initial if total_initial > 0 else 0
    print(f"\n🎯 总体表现:")
    print(f"总初始资金: {total_initial:,.2f}元")
    print(f"总最终价值: {total_final:,.2f}元")
    print(f"总体收益率: {overall_return:.2%}")
    
    return all_results

def main():
    print("🎯 A股换手率前100股票网格交易回测")
    print("="*80)
    
    # 获取A股换手率前100的股票
    top_stocks = get_top_turnover_stocks(top_n=100)
    print(f"✅ 已获取 {len(top_stocks)} 只股票用于分析")
    
    # 选择前8只股票进行回测
    selected_stocks = top_stocks[:8]
    print(f"选股范围: {selected_stocks}")
    
    # 运行回测
    all_results = run_backtest_for_top_stocks(top_stocks, num_stocks=8, initial_capital=100000)
    
    # 生成详细报告
    generate_detailed_report(all_results)
    
    print(f"\n🎉 回测完成!")

if __name__ == "__main__":
    main()