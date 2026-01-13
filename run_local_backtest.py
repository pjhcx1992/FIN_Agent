#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用本地A股数据运行回测框架
此脚本适配原有的回测框架以使用本地存储的A股数据
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import warnings
import json
import os
from pathlib import Path
import hashlib
import pickle
import itertools
from concurrent.futures import ProcessPoolExecutor, as_completed
# import yfinance as yf  # 不再需要，因为我们使用本地数据

warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================================
# 数据管理层 - 修改为使用本地数据
# ============================================================================

class LocalDataManager:
    """本地数据管理器 - 使用本地A股数据文件"""
    
    def __init__(self, data_dir: str = "data/all_a_stock_data_2years"):
        self.data_dir = Path(data_dir)
        if not self.data_dir.exists():
            raise FileNotFoundError(f"数据目录不存在: {data_dir}")
        self.data_cache = {}
        
    def get_stock_data(self, symbol: str, start_date: str, end_date: str, 
                       interval: str = "1d", force_download: bool = False) -> pd.DataFrame:
        """获取股票数据（从本地文件）"""
        # 标准化股票代码格式（移除交易所后缀如.SH、.SZ）
        if "." in symbol:
            symbol = symbol.split(".")[0]
        
        # 确保股票代码为6位数字格式
        if not symbol.isdigit():
            # 如果是其他格式，尝试转换
            if symbol.startswith("sh") or symbol.startswith("sz"):
                symbol = symbol[2:]  # 移除sh/sz前缀
        
        # 如果不足6位，补零
        symbol = symbol.zfill(6)
        
        # 构造数据文件路径
        csv_file = self.data_dir / f"{symbol}.csv"
        
        if not csv_file.exists():
            print(f"❌ 未找到股票 {symbol} 的数据文件: {csv_file}")
            return pd.DataFrame()
        
        try:
            # 读取CSV文件
            df = pd.read_csv(csv_file)
            
            # 确保日期列为datetime类型
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
                df.set_index('date', inplace=True)
            elif 'Date' in df.columns:
                df['Date'] = pd.to_datetime(df['Date'])
                df.set_index('Date', inplace=True)
            else:
                print(f"❌ 未找到日期列: {df.columns.tolist()}")
                return pd.DataFrame()
            
            # 按指定日期范围过滤
            start_dt = pd.to_datetime(start_date)
            end_dt = pd.to_datetime(end_date)
            df = df[(df.index >= start_dt) & (df.index <= end_dt)]
            
            if df.empty:
                print(f"❌ 在指定日期范围内未找到 {symbol} 的数据")
                return pd.DataFrame()
            
            # 确保列名符合标准格式
            column_mapping = {
                'open': 'Open', 'high': 'High', 'low': 'Low', 
                'close': 'Close', 'volume': 'Volume',
                'Open': 'Open', 'High': 'High', 'Low': 'Low', 
                'Close': 'Close', 'Volume': 'Volume'
            }
            
            # 重命名列
            rename_dict = {}
            for col in df.columns:
                if col.lower() in column_mapping:
                    rename_dict[col] = column_mapping[col.lower()]
            
            df.rename(columns=rename_dict, inplace=True)
            
            # 确保必需的列存在
            required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                print(f"❌ 缺少必要列: {missing_cols} 对于股票 {symbol}")
                return pd.DataFrame()
            
            # 删除包含NaN的行
            df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume'])
            
            print(f"✅ 成功加载 {len(df)} 条 {symbol} 数据，日期范围: {df.index.min()} 到 {df.index.max()}")
            return df
            
        except Exception as e:
            print(f"❌ 加载股票 {symbol} 数据时出错: {e}")
            return pd.DataFrame()
    
    def get_multiple_stocks(self, symbols: List[str], start_date: str, end_date: str, 
                           interval: str = "1d") -> Dict[str, pd.DataFrame]:
        """批量获取多只股票数据"""
        results = {}
        
        for symbol in symbols:
            df = self.get_stock_data(symbol, start_date, end_date, interval)
            if not df.empty:
                results[symbol] = df
        
        return results


# 从原文件复制其他必要类和函数
@dataclass
class TradeRecord:
    """交易记录"""
    trade_id: str
    symbol: str
    strategy_name: str
    entry_date: datetime
    exit_date: datetime
    entry_price: float
    exit_price: float
    shares: int
    position_value: float
    pnl: float
    pnl_percent: float
    holding_days: int
    status: str  # PositionStatus的字符串表示
    entry_signal: str
    exit_reason: str
    commission: float = 0.0
    
    def to_dict(self):
        return {
            '交易ID': self.trade_id,
            '股票': self.symbol,
            '策略': self.strategy_name,
            '买入日期': self.entry_date.strftime('%Y-%m-%d'),
            '卖出日期': self.exit_date.strftime('%Y-%m-%d'),
            '买入价格': round(self.entry_price, 2),
            '卖出价格': round(self.exit_price, 2),
            '数量': self.shares,
            '持仓价值': round(self.position_value, 2),
            '盈亏': round(self.pnl, 2),
            '盈亏比例': f"{self.pnl_percent:.2%}",
            '持有天数': self.holding_days,
            '状态': self.status,
            '买入信号': self.entry_signal,
            '卖出原因': self.exit_reason,
            '手续费': round(self.commission, 2)
        }

@dataclass 
class PerformanceMetrics:
    """策略绩效指标"""
    # 基本统计
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    # 收益指标
    total_return: float = 0.0
    annual_return: float = 0.0
    total_pnl: float = 0.0
    avg_return_per_trade: float = 0.0
    avg_winning_return: float = 0.0
    avg_losing_return: float = 0.0
    
    # 风险指标
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    volatility: float = 0.0
    
    # 其他指标
    profit_factor: float = 0.0
    recovery_factor: float = 0.0
    avg_holding_days: float = 0.0
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0
    
    def to_dict(self):
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, float):
                if 'rate' in key or 'ratio' in key or 'return' in key:
                    result[key] = f"{value:.2%}"
                elif 'drawdown' in key:
                    result[key] = f"{value:.2%}"
                elif 'factor' in key:
                    result[key] = f"{value:.2f}"
                else:
                    result[key] = round(value, 4)
            else:
                result[key] = value
        return result

from enum import Enum

class PositionStatus(Enum):
    """持仓状态"""
    OPEN = "开仓"
    CLOSED = "平仓"
    STOPPED_OUT = "止损"
    STOPPED_IN = "止盈"
    TIMEOUT = "超时平仓"

class StrategyType(Enum):
    """策略类型"""
    BREAKOUT = "突破策略"
    MEAN_REVERSION = "均值回归"
    TREND_FOLLOWING = "趋势跟踪"
    PATTERN_RECOGNITION = "形态识别"
    HYBRID = "混合策略"

# 策略基类
class BaseStrategy:
    """基础策略类"""
    
    def __init__(self, name: str, strategy_type: StrategyType):
        self.name = name
        self.strategy_type = strategy_type
        self.parameters = {}
        self.description = ""
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        df = df.copy()
        
        # 移动平均线
        for period in [5, 10, 20, 30, 60]:
            df[f'MA{period}'] = df['Close'].rolling(window=period).mean()
        
        # 指数移动平均线
        df['EMA12'] = df['Close'].ewm(span=12, adjust=False).mean()
        df['EMA26'] = df['Close'].ewm(span=26, adjust=False).mean()
        
        # MACD
        df['MACD'] = df['EMA12'] - df['EMA26']
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 布林带
        df['BB_Middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + 2 * bb_std
        df['BB_Lower'] = df['BB_Middle'] - 2 * bb_std
        df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']
        
        # 成交量指标
        df['Volume_MA5'] = df['Volume'].rolling(window=5).mean()
        df['Volume_MA20'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA20']
        
        # ATR（平均真实波幅）
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift())
        low_close = np.abs(df['Low'] - df['Close'].shift())
        df['TR'] = np.maximum(high_low, np.maximum(high_close, low_close))
        df['ATR'] = df['TR'].rolling(window=14).mean()
        df['ATR_Percent'] = df['ATR'] / df['Close']
        
        # 价格通道
        df['Channel_High'] = df['High'].rolling(window=20).max()
        df['Channel_Low'] = df['Low'].rolling(window=20).min()
        df['Channel_Mid'] = (df['Channel_High'] + df['Channel_Low']) / 2
        
        return df
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号 - 子类需要实现"""
        raise NotImplementedError("子类必须实现generate_signals方法")
    
    def backtest(self, df: pd.DataFrame, initial_capital: float = 100000) -> Tuple[List[TradeRecord], pd.DataFrame]:
        """回测方法 - 子类可以重写"""
        # 计算技术指标
        df = self.calculate_indicators(df)
        
        # 生成交易信号
        df = self.generate_signals(df)
        
        # 执行回测逻辑
        trades = []
        capital = initial_capital
        position = None  # 当前持仓
        
        for i in range(1, len(df)):
            current_bar = df.iloc[i]
            prev_bar = df.iloc[i-1]
            current_date = df.index[i]
            
            # 检查是否有买入信号且无持仓
            if position is None and current_bar.get('buy_signal', False):
                # 开仓
                entry_price = current_bar['Close']
                shares = int(capital * 0.95 // entry_price)  # 使用95%资金
                if shares > 0:
                    position = {
                        'entry_date': current_date,
                        'entry_price': entry_price,
                        'shares': shares,
                        'initial_capital': capital
                    }
            
            # 检查是否有卖出信号且有持仓
            elif position is not None and current_bar.get('sell_signal', False):
                # 平仓
                exit_price = current_bar['Close']
                pnl = (exit_price - position['entry_price']) * position['shares']
                capital += pnl
                
                trade_record = TradeRecord(
                    trade_id=f"{current_date.strftime('%Y%m%d')}_{len(trades)+1}",
                    symbol=df.name if hasattr(df, 'name') else 'Unknown',
                    strategy_name=self.name,
                    entry_date=position['entry_date'],
                    exit_date=current_date,
                    entry_price=position['entry_price'],
                    exit_price=exit_price,
                    shares=position['shares'],
                    position_value=position['entry_price'] * position['shares'],
                    pnl=pnl,
                    pnl_percent=pnl / (position['entry_price'] * position['shares']),
                    holding_days=(current_date - position['entry_date']).days,
                    status=PositionStatus.CLOSED.value,
                    entry_signal="买入信号",
                    exit_reason="卖出信号"
                )
                
                trades.append(trade_record)
                position = None
        
        return trades, df


class MovingAverageCrossover(BaseStrategy):
    """移动平均线交叉策略"""
    
    def __init__(self):
        super().__init__("移动平均线交叉", StrategyType.TREND_FOLLOWING)
        self.parameters = {
            'fast_period': 10,
            'slow_period': 30,
            'volume_threshold': 1.2
        }
        self.description = "当短期均线向上穿越长期均线时买入，反之卖出"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        fast_ma = f"MA{self.parameters['fast_period']}"
        slow_ma = f"MA{self.parameters['slow_period']}"
        
        if fast_ma in df.columns and slow_ma in df.columns:
            # 金叉：短期均线上穿长期均线
            df['ma_cross_up'] = ((df[fast_ma].shift(1) <= df[slow_ma].shift(1)) & 
                                 (df[fast_ma] > df[slow_ma]))
            
            # 死叉：短期均线下穿长期均线
            df['ma_cross_down'] = ((df[fast_ma].shift(1) >= df[slow_ma].shift(1)) & 
                                   (df[fast_ma] < df[slow_ma]))
            
            # 交易信号
            df['buy_signal'] = df['ma_cross_up'] & (df['Volume_Ratio'] > self.parameters['volume_threshold'])
            df['sell_signal'] = df['ma_cross_down']
        
        return df


class BreakoutStrategy(BaseStrategy):
    """横盘突破策略"""
    
    def __init__(self):
        super().__init__("横盘突破", StrategyType.BREAKOUT)
        self.parameters = {
            'consolidation_window': 20,
            'volatility_threshold': 0.12,
            'breakout_threshold': 0.02,
            'volume_ratio': 1.5,
            'confirmation_days': 2
        }
        self.description = "识别横盘整理后的突破方向进行交易"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        window = self.parameters['consolidation_window']
        vol_threshold = self.parameters['volatility_threshold']
        breakout_thresh = self.parameters['breakout_threshold']
        volume_ratio = self.parameters['volume_ratio']
        confirm_days = self.parameters['confirmation_days']
        
        # 计算价格波动率（作为横盘判断标准）
        df['price_range'] = (df['High'].rolling(window=window).max() - 
                             df['Low'].rolling(window=window).min()) / df['Close'].shift(1)
        
        # 识别横盘区域
        df['is_consolidating'] = df['price_range'] < vol_threshold
        
        # 计算突破点
        df['upper_channel'] = df['High'].rolling(window=window).max().shift(1)
        df['lower_channel'] = df['Low'].rolling(window=window).min().shift(1)
        
        # 突破信号
        df['breakout_up'] = (df['Close'] > df['upper_channel'] * (1 + breakout_thresh)) & \
                           (df['Volume'] > df['Volume_MA20'] * volume_ratio)
        df['breakout_down'] = (df['Close'] < df['lower_channel'] * (1 - breakout_thresh)) & \
                             (df['Volume'] > df['Volume_MA20'] * volume_ratio)
        
        # 确认信号（连续几天确认突破方向）
        df['breakout_up_confirmed'] = df['breakout_up'].rolling(window=confirm_days).sum() >= 1
        df['breakout_down_confirmed'] = df['breakout_down'].rolling(window=confirm_days).sum() >= 1
        
        # 交易信号
        df['buy_signal'] = df['breakout_up_confirmed'] & df['is_consolidating'].shift(confirm_days)
        df['sell_signal'] = df['breakout_down_confirmed'] | ((df['Close'] < df['Close'].shift(10) * 0.9) & (df['Close'] > df['Close'].shift(1) * 1.05))
        
        return df


class MorningSunriseStrategy(BaseStrategy):
    """旭日东升策略"""
    
    def __init__(self):
        super().__init__("旭日东升", StrategyType.PATTERN_RECOGNITION)
        self.parameters = {
            'engulfing_ratio': 0.7,
            'trend_period': 5,
            'rsi_oversold': 30
        }
        self.description = "基于K线形态的反转策略，寻找底部反转信号"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 计算实体大小
        df['body_size'] = abs(df['Close'] - df['Open'])
        df['body_pct'] = df['body_size'] / df['Open']
        
        # 阳线（收盘价高于开盘价）
        df['is_white'] = df['Close'] > df['Open']
        # 阴线（收盘价低于开盘价）
        df['is_black'] = df['Close'] < df['Open']
        
        # 判断是否为中阴线（前一日）
        prev_is_black = df['is_black'].shift(1)
        prev_large_body = df['body_pct'].shift(1) > 0.03  # 至少3%的实体
        
        # 判断是否为阳线且实体较大（当日）
        curr_is_white = df['is_white']
        curr_large_body = df['body_pct'] > 0.03
        
        # 判断是否为"吞噬"形态（当日阳线实体完全覆盖前日阴线实体）
        df['engulfing'] = (curr_is_white & prev_is_black & 
                          (df['Open'] < df['Close'].shift(1)) & 
                          (df['Close'] > df['Open'].shift(1)))
        
        # 趋势判断（寻找下跌趋势）
        df['trend_down'] = df['Close'] < df['Close'].rolling(window=self.parameters['trend_period']).mean().shift(1)
        
        # RSI超卖判断
        df['rsi_oversold'] = df['RSI'] < self.parameters['rsi_oversold']
        
        # 买入信号：下跌趋势中的吞没看涨形态，且RSI超卖
        df['buy_signal'] = (df['engulfing'] & 
                           df['trend_down'] & 
                           df['rsi_oversold'])
        
        # 卖出信号：一般在获得一定收益后卖出
        df['sell_signal'] = (df['Close'] > df['Close'].shift(1) * 1.08) | \
                           (df['Close'] < df['Close'].shift(1) * 0.95)  # 止损
        
        return df


class RSIStrategy(BaseStrategy):
    """RSI策略"""
    
    def __init__(self):
        super().__init__("RSI策略", StrategyType.MEAN_REVERSION)
        self.parameters = {
            'oversold_level': 30,
            'overbought_level': 70,
            'ma_period': 20
        }
        self.description = "基于RSI指标的超买超卖策略"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        oversold = self.parameters['oversold_level']
        overbought = self.parameters['overbought_level']
        
        # RSI超卖买入信号
        df['rsi_oversold'] = (df['RSI'].shift(1) <= oversold) & (df['RSI'] > oversold)
        # RSI超买卖出信号
        df['rsi_overbought'] = (df['RSI'].shift(1) >= overbought) & (df['RSI'] < overbought)
        
        # 确保在趋势方向上交易
        df['above_ma'] = df['Close'] > df[f"MA{self.parameters['ma_period']}"]
        
        # 买入信号：RSI从超卖区回升，且价格在均线上方
        df['buy_signal'] = df['rsi_oversold'] & df['above_ma']
        # 卖出信号：RSI从超买区回落
        df['sell_signal'] = df['rsi_overbought']
        
        return df


class CombinedStrategy(BaseStrategy):
    """复合策略 - 结合多种技术指标"""
    
    def __init__(self):
        super().__init__("复合策略", StrategyType.HYBRID)
        self.parameters = {
            'ma_confirmation': True,
            'volume_filter': True,
            'rsi_filter': True
        }
        self.description = "结合MA、RSI、成交量等多种指标的综合策略"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 使用多种指标确认信号
        # MA金叉确认
        ma_cross_up = ((df['MA10'].shift(1) <= df['MA30'].shift(1)) & 
                       (df['MA10'] > df['MA30'])) if all(col in df.columns for col in ['MA10', 'MA30']) else pd.Series([False] * len(df))
        
        # RSI确认（不在超买区）
        rsi_confirm = df['RSI'] < 75 if 'RSI' in df.columns else pd.Series([True] * len(df))
        
        # 成交量确认
        vol_confirm = df['Volume_Ratio'] > 1.2 if 'Volume_Ratio' in df.columns else pd.Series([True] * len(df))
        
        # 布林带确认（价格在中轨以上）
        bb_confirm = df['Close'] > df['BB_Middle'] if 'BB_Middle' in df.columns else pd.Series([True] * len(df))
        
        # 买入信号：多种条件同时满足
        df['buy_signal'] = ma_cross_up & rsi_confirm & vol_confirm & bb_confirm
        
        # 卖出信号：MA死叉或RSI超买
        ma_cross_down = ((df['MA10'].shift(1) >= df['MA30'].shift(1)) & 
                         (df['MA10'] < df['MA30'])) if all(col in df.columns for col in ['MA10', 'MA30']) else pd.Series([False] * len(df))
        
        rsi_overbought = df['RSI'] > 80 if 'RSI' in df.columns else pd.Series([False] * len(df))
        
        df['sell_signal'] = ma_cross_down | rsi_overbought
        
        return df


class EnhancedBacktester:
    """
    增强版回测引擎
    
    支持：
    1. 多策略同时回测
    2. 参数优化
    3. 高级风险控制
    4. 详细绩效分析
    5. 结果可视化
    """
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.strategies = {}
        self.results = {}
        self.data_manager = LocalDataManager()  # 使用本地数据管理器
    
    def add_strategy(self, strategy: BaseStrategy):
        """添加策略"""
        self.strategies[strategy.name] = strategy
        print(f"✅ 已添加策略: {strategy.name}")
    
    def run_backtest(self, symbol: str, start_date: str, end_date: str, 
                     strategy_name: str = None, **kwargs) -> Dict[str, Any]:
        """运行回测"""
        print(f"\n🚀 开始回测 {symbol} 从 {start_date} 到 {end_date}")
        
        # 获取数据
        df = self.data_manager.get_stock_data(symbol, start_date, end_date)
        if df.empty:
            print(f"❌ 无法获取 {symbol} 的数据，跳过回测")
            return {}
        
        print(f"📊 获取到 {len(df)} 条数据")
        
        # 确定要运行的策略
        strategies_to_run = {}
        if strategy_name and strategy_name in self.strategies:
            strategies_to_run = {strategy_name: self.strategies[strategy_name]}
        else:
            strategies_to_run = self.strategies
        
        # 更新参数（如果提供了kwargs）
        if kwargs and strategy_name in self.strategies:
            original_params = self.strategies[strategy_name].parameters.copy()
            self.strategies[strategy_name].parameters.update(kwargs)
        
        results = {}
        
        for name, strategy in strategies_to_run.items():
            print(f"\n📈 运行策略: {name}")
            
            try:
                trades, analyzed_df = strategy.backtest(df.copy(), self.initial_capital)
                
                if trades:
                    # 计算绩效指标
                    metrics = self._calculate_metrics(trades, analyzed_df, self.initial_capital)
                    
                    results[name] = {
                        'trades': trades,
                        'metrics': metrics,
                        'parameters': strategy.parameters.copy(),
                        'data': analyzed_df
                    }
                    
                    print(f"✅ {name} 完成: {len(trades)} 笔交易, 总收益: {metrics.total_return:.2%}")
                else:
                    print(f"⚠️ {name} 没有产生任何交易")
                    
            except Exception as e:
                print(f"❌ 策略 {name} 执行失败: {e}")
                import traceback
                traceback.print_exc()
        
        # 恢复原始参数
        if kwargs and strategy_name in self.strategies:
            self.strategies[strategy_name].parameters = original_params
        
        # 保存结果
        if symbol not in self.results:
            self.results[symbol] = {}
        self.results[symbol].update(results)
        
        return results
    
    def _calculate_metrics(self, trades: List[TradeRecord], df: pd.DataFrame, initial_capital: float) -> PerformanceMetrics:
        """计算绩效指标"""
        if not trades:
            return PerformanceMetrics()
        
        # 基本统计
        total_trades = len(trades)
        winning_trades = len([t for t in trades if t.pnl > 0])
        losing_trades = len([t for t in trades if t.pnl < 0])
        
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # 收益指标
        total_pnl = sum(t.pnl for t in trades)
        total_return = total_pnl / initial_capital
        
        # 年化收益率（假设252个交易日）
        trading_days = (df.index[-1] - df.index[0]).days
        years = trading_days / 252 if trading_days > 0 else 1
        annual_return = (1 + total_return) ** (1 / max(years, 0.1)) - 1 if years > 0 else 0
        
        avg_return_per_trade = total_pnl / total_trades if total_trades > 0 else 0
        
        winning_returns = [t.pnl_percent for t in trades if t.pnl > 0]
        avg_winning_return = np.mean(winning_returns) if winning_returns else 0
        
        losing_returns = [t.pnl_percent for t in trades if t.pnl < 0]
        avg_losing_return = np.mean(losing_returns) if losing_returns else 0
        
        # 风险指标
        daily_returns = []
        current_capital = initial_capital
        
        # 按时间排序交易
        sorted_trades = sorted(trades, key=lambda x: x.entry_date)
        
        for trade in sorted_trades:
            # 计算这笔交易结束后的资本变化
            daily_returns.append(trade.pnl / current_capital)
            current_capital += trade.pnl
        
        if daily_returns:
            volatility = np.std(daily_returns) * np.sqrt(252)  # 年化波动率
            downside_returns = [r for r in daily_returns if r < 0]
            downside_deviation = np.std(downside_returns) * np.sqrt(252) if downside_returns else 0
            
            # 夏普比率
            sharpe_ratio = (annual_return - 0.03) / volatility if volatility != 0 else 0  # 假设无风险利率3%
            
            # 索提诺比率
            sortino_ratio = (annual_return - 0.03) / downside_deviation if downside_deviation != 0 else 0
        else:
            volatility = 0
            sharpe_ratio = 0
            sortino_ratio = 0
        
        # 最大回撤
        cumulative_pnl = np.cumsum([t.pnl for t in sorted_trades])
        running_max = np.maximum.accumulate(cumulative_pnl)
        drawdowns = cumulative_pnl - running_max
        max_drawdown = abs(np.min(drawdowns)) / initial_capital if len(drawdowns) > 0 else 0
        
        # 盈亏比
        total_profit = sum(max(0, t.pnl) for t in trades)
        total_loss = abs(sum(min(0, t.pnl) for t in trades))
        profit_factor = total_profit / total_loss if total_loss != 0 else float('inf')
        
        recovery_factor = total_return / max_drawdown if max_drawdown != 0 else 0
        
        # 持仓天数
        avg_holding_days = np.mean([t.holding_days for t in trades]) if trades else 0
        
        # 连续盈亏
        consecutive_wins = 0
        consecutive_losses = 0
        max_consecutive_wins = 0
        max_consecutive_losses = 0
        
        for trade in trades:
            if trade.pnl > 0:
                consecutive_wins += 1
                consecutive_losses = 0
                max_consecutive_wins = max(max_consecutive_wins, consecutive_wins)
            else:
                consecutive_losses += 1
                consecutive_wins = 0
                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
        
        metrics = PerformanceMetrics(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            total_return=total_return,
            annual_return=annual_return,
            total_pnl=total_pnl,
            avg_return_per_trade=avg_return_per_trade,
            avg_winning_return=avg_winning_return,
            avg_losing_return=avg_losing_return,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            volatility=volatility,
            profit_factor=profit_factor,
            recovery_factor=recovery_factor,
            avg_holding_days=avg_holding_days,
            max_consecutive_wins=max_consecutive_wins,
            max_consecutive_losses=max_consecutive_losses
        )
        
        return metrics
    
    def compare_strategies(self, symbol: str) -> pd.DataFrame:
        """比较策略表现"""
        if symbol not in self.results or not self.results[symbol]:
            print(f"❌ 未找到 {symbol} 的回测结果")
            return pd.DataFrame()
        
        comparison_data = []
        
        for strategy_name, result in self.results[symbol].items():
            metrics = result['metrics']
            comparison_data.append({
                '策略名称': strategy_name,
                '总交易数': metrics.total_trades,
                '胜率': f"{metrics.win_rate:.2%}",
                '总收益率': f"{metrics.total_return:.2%}",
                '年化收益率': f"{metrics.annual_return:.2%}",
                '夏普比率': f"{metrics.sharpe_ratio:.2f}",
                '最大回撤': f"{metrics.max_drawdown:.2%}",
                '盈亏比': f"{metrics.profit_factor:.2f}",
                '平均持仓天数': f"{metrics.avg_holding_days:.1f}"
            })
        
        return pd.DataFrame(comparison_data)
    
    def visualize_results(self, symbol: str):
        """可视化结果"""
        if symbol not in self.results or not self.results[symbol]:
            print(f"❌ 未找到 {symbol} 的回测结果")
            return
        
        strategies_to_plot = [(name, result) for name, result in self.results[symbol].items() 
                              if result['trades']]
        
        if not strategies_to_plot:
            print(f"❌ {symbol} 没有任何交易记录可供可视化")
            return
        
        # 创建子图
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle(f'{symbol} 策略回测结果对比', fontsize=16)
        
        colors = plt.cm.Set3(np.linspace(0, 1, len(strategies_to_plot)))
        
        # 1. 净值曲线
        ax1 = axes[0, 0]
        
        for idx, (name, result) in enumerate(strategies_to_plot):
            trades = result['trades']
            if trades:
                # 按时间排序交易
                sorted_trades = sorted(trades, key=lambda x: x.exit_date)
                
                # 计算累计收益曲线
                dates = [trade.exit_date for trade in sorted_trades]
                cumulative_returns = np.cumsum([trade.pnl for trade in sorted_trades])
                equity_curve = self.initial_capital + cumulative_returns
                
                ax1.plot(dates, equity_curve, marker='o', label=name, color=colors[idx])
        
        ax1.set_title('净值曲线对比')
        ax1.set_xlabel('日期')
        ax1.set_ylabel('账户价值')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. 月度收益率热力图
        ax2 = axes[0, 1]
        
        if strategies_to_plot:
            # 获取第一个有交易的策略来构建时间轴
            first_strategy_name, first_result = strategies_to_plot[0]
            trades = first_result['trades']
            
            if trades:
                # 按月汇总收益率
                df_monthly = pd.DataFrame([(t.exit_date, t.pnl_percent) for t in trades], 
                                        columns=['date', 'return'])
                df_monthly['year'] = df_monthly['date'].dt.year
                df_monthly['month'] = df_monthly['date'].dt.month
                
                monthly_returns = df_monthly.groupby(['year', 'month'])['return'].sum().unstack(level=1, fill_value=0)
                
                im = ax2.imshow(monthly_returns.values, cmap='RdYlGn', aspect='auto', vmin=-0.2, vmax=0.2)
                ax2.set_xticks(range(len(monthly_returns.columns)))
                ax2.set_xticklabels(monthly_returns.columns)
                ax2.set_yticks(range(len(monthly_returns.index)))
                ax2.set_yticklabels([f"{year}" for year in monthly_returns.index.get_level_values(0).unique()])
                ax2.set_title('月度收益率热力图')
                plt.colorbar(im, ax=ax2, label='收益率 (%)')
        
        # 3. 交易分布
        ax3 = axes[1, 0]
        
        for idx, (name, result) in enumerate(strategies_to_plot):
            trades = result['trades']
            if trades:
                returns = [t.pnl_percent for t in trades]
                ax3.hist(returns, alpha=0.6, label=name, color=colors[idx], bins=20)
        
        ax3.set_title('交易收益率分布')
        ax3.set_xlabel('收益率')
        ax3.set_ylabel('频次')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 4. 关键指标对比
        ax4 = axes[1, 1]
        
        if strategies_to_plot:
            strategy_names = [name for name, _ in strategies_to_plot]
            win_rates = [result['metrics'].win_rate for _, result in strategies_to_plot]
            total_returns = [result['metrics'].total_return for _, result in strategies_to_plot]
            sharp_ratios = [result['metrics'].sharpe_ratio for _, result in strategies_to_plot]
            max_drawdowns = [result['metrics'].max_drawdown for _, result in strategies_to_plot]
            
            x = np.arange(len(strategy_names))
            width = 0.2
            
            ax4.bar(x - width*1.5, [wr*100 for wr in win_rates], width, label='胜率(%)', alpha=0.8)
            ax4.bar(x - width*0.5, [tr*100 for tr in total_returns], width, label='总收益率(%)', alpha=0.8)
            ax4.bar(x + width*0.5, sharp_ratios, width, label='夏普比率', alpha=0.8)
            ax4.bar(x + width*1.5, [md*100 for md in max_drawdowns], width, label='最大回撤(%)', alpha=0.8)
            
            ax4.set_xlabel('策略')
            ax4.set_ylabel('指标值')
            ax4.set_title('关键指标对比')
            ax4.set_xticks(x)
            ax4.set_xticklabels(strategy_names, rotation=45, ha='right')
            ax4.legend()
            ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
    
    def optimize_parameters(self, symbol: str, strategy_name: str, param_grid: Dict, 
                           start_date: str, end_date: str) -> Dict[str, Any]:
        """参数优化"""
        print(f"\n🔬 开始优化 {strategy_name} 参数")
        
        if strategy_name not in self.strategies:
            print(f"❌ 策略 {strategy_name} 不存在")
            return {}
        
        strategy = self.strategies[strategy_name]
        original_params = strategy.parameters.copy()
        
        # 生成参数组合
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())
        param_combinations = list(itertools.product(*param_values))
        
        print(f"⚙️ 总共 {len(param_combinations)} 种参数组合")
        
        best_score = float('-inf')
        best_params = None
        results = []
        
        for i, param_combo in enumerate(param_combinations):
            # 设置参数
            params = dict(zip(param_names, param_combo))
            strategy.parameters.update(params)
            
            # 运行回测
            test_results = self.run_backtest(symbol, start_date, end_date, strategy_name)
            
            if strategy_name in test_results:
                metrics = test_results[strategy_name]['metrics']
                
                # 使用综合评分（收益率 * (1-回撤权重) * 胜率）
                score = metrics.total_return * (1 - metrics.max_drawdown) * (metrics.win_rate + 0.1)
                
                results.append({
                    'params': params.copy(),
                    'score': score,
                    'total_return': metrics.total_return,
                    'win_rate': metrics.win_rate,
                    'max_drawdown': metrics.max_drawdown
                })
                
                if score > best_score:
                    best_score = score
                    best_params = params.copy()
                
                print(f"  进度: {i+1}/{len(param_combinations)}, "
                      f"参数: {params}, 得分: {score:.4f}, 收益: {metrics.total_return:.2%}")
        
        # 恢复原始参数
        strategy.parameters = original_params
        
        optimization_result = {
            'best_params': best_params,
            'best_score': best_score,
            'all_results': results,
            'strategy_name': strategy_name
        }
        
        print(f"\n🏆 最优参数: {best_params}")
        print(f"🏆 最优得分: {best_score:.4f}")
        
        return optimization_result
    
    def export_results(self, output_dir: str = "backtest_results"):
        """导出回测结果"""
        import json
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        for symbol, results in self.results.items():
            symbol_dir = output_path / symbol
            symbol_dir.mkdir(exist_ok=True)
            
            for strategy_name, result in results.items():
                # 保存交易记录
                trades_df = pd.DataFrame([t.to_dict() for t in result['trades']])
                trades_file = symbol_dir / f"{strategy_name}_trades_{timestamp}.csv"
                trades_df.to_csv(trades_file, index=False, encoding='utf-8-sig')
                
                # 保存绩效指标
                metrics_dict = result['metrics'].to_dict()
                metrics_dict['parameters'] = result['parameters']
                
                metrics_file = symbol_dir / f"{strategy_name}_metrics_{timestamp}.json"
                with open(metrics_file, 'w', encoding='utf-8') as f:
                    json.dump(metrics_dict, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 结果已导出到: {output_path}")


def get_dynamic_dates(years_back=2):
    """获取动态日期范围（使用本地数据，可以设置更长的时间范围）"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=years_back*365)
    
    # 格式化日期字符串
    end_str = end_date.strftime('%Y-%m-%d')
    start_str = start_date.strftime('%Y-%m-%d')
    
    return start_str, end_str


def main():
    """主函数 - 使用本地A股数据运行回测"""
    print("""
    ███████╗██╗  ██╗██████╗ ███████╗██████╗  ██████╗
    ██╔════╝╚██╗██╔╝██╔══██╗██╔════╝██╔══██╗██╔════╝
    █████╗   ╚███╔╝ ██████╔╝█████╗  ██████╔╝██║     
    ██╔══╝   ██╔██╗ ██╔═══╝ ██╔══╝  ██╔══██╗██║     
    ███████╗██╔╝ ██╗██║     ███████╗██║  ██╗╚██████╗
    ╚══════╝╚═╝  ╚═╝╚═╝     ╚══════╝╚═╝  ╚═╝ ╚═════╝
    
    基于本地A股数据的增强版历史回测框架
    """)
    
    print(f"📅 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 数据源: data/all_a_stock_data_2years/")
    
    # 获取动态时间范围（使用2年数据）
    start_date, end_date = get_dynamic_dates(years_back=2)
    print(f"📊 回测时间范围: {start_date} 到 {end_date}")
    
    # 创建回测引擎（使用本地数据管理器）
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加策略
    backtester.add_strategy(MovingAverageCrossover())
    backtester.add_strategy(BreakoutStrategy())
    backtester.add_strategy(MorningSunriseStrategy())
    backtester.add_strategy(RSIStrategy())
    backtester.add_strategy(CombinedStrategy())
    
    # 选择一些常见的A股股票进行测试
    test_stocks = ["000001", "000002", "600000", "600036", "000858", "002594"]  # 平安银行, 万科A, 浦发银行, 招商银行, 五粮液, 比亚迪
    
    print(f"\n📈 选择测试股票: {test_stocks}")
    
    # 运行回测
    all_results = {}
    for stock in test_stocks:
        print(f"\n🔍 开始回测 {stock}...")
        results = backtester.run_backtest(stock, start_date, end_date)
        if results:
            all_results[stock] = results
            print(f"✅ {stock} 回测完成")
            
            # 显示策略比较
            comparison_df = backtester.compare_strategies(stock)
            if not comparison_df.empty:
                print(f"\n📊 {stock} 策略表现对比:")
                print(comparison_df.to_string(index=False))
        else:
            print(f"❌ {stock} 回测失败或无数据")
    
    # 可视化第一个成功回测的股票结果
    if all_results:
        first_stock = next(iter(all_results))
        print(f"\n🖼️ 生成 {first_stock} 的可视化结果...")
        backtester.visualize_results(first_stock)
    
    # 参数优化示例（针对000001平安银行的移动平均线策略）
    print(f"\n🔬 运行参数优化示例...")
    param_grid = {
        'fast_period': [5, 10, 15],
        'slow_period': [20, 30, 40],
        'volume_threshold': [1.0, 1.2, 1.5]
    }
    
    optimization_result = backtester.optimize_parameters(
        "000001", "移动平均线交叉", param_grid, start_date, end_date
    )
    
    if optimization_result.get('best_params'):
        print(f"\n✅ 参数优化完成!")
        print(f"最优参数: {optimization_result['best_params']}")
    
    # 导出结果
    print(f"\n💾 导出回测结果...")
    backtester.export_results()
    
    print(f"\n🎉 所有回测任务完成！")
    print(f"📊 结果已保存到 backtest_results/ 目录")


if __name__ == "__main__":
    main()