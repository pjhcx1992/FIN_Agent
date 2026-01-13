"""
增强版历史数据分析与回测框架
专注于策略开发、验证和优化
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import warnings
import json
import os
from pathlib import Path
from enum import Enum
import hashlib
import pickle
import itertools
from concurrent.futures import ProcessPoolExecutor, as_completed
import yfinance as yf

warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================================
# 时间计算函数
# ============================================================================

def get_dynamic_dates(years_back=1, days_back=365):
    """获取动态时间范围"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=years_back*days_back)
    
    # 格式化日期字符串
    end_str = end_date.strftime('%Y-%m-%d')
    start_str = start_date.strftime('%Y-%m-%d')
    
    return start_str, end_str

def get_quarterly_dates():
    """获取最近四个季度的时间范围"""
    end_date = datetime.now()
    quarterly_ranges = []
    
    for i in range(4):
        quarter_end = end_date - timedelta(days=i*90)
        quarter_start = quarter_end - timedelta(days=90)
        quarterly_ranges.append({
            'name': f'Q{4-i}',
            'start': quarter_start.strftime('%Y-%m-%d'),
            'end': quarter_end.strftime('%Y-%m-%d')
        })
    
    return quarterly_ranges

def get_weekday_range(days_back=30):
    """获取最近的交易日范围（排除周末）"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    # 如果今天是周末，调整到最近的周五
    if end_date.weekday() >= 5:  # 5=Saturday, 6=Sunday
        days_to_friday = (end_date.weekday() - 4) % 7
        end_date = end_date - timedelta(days=days_to_friday)
    
    return end_date.strftime('%Y-%m-%d'), start_date.strftime('%Y-%m-%d')

# ============================================================================
# 核心数据结构
# ============================================================================

class StrategyType(Enum):
    """策略类型"""
    BREAKOUT = "突破策略"
    MEAN_REVERSION = "均值回归"
    TREND_FOLLOWING = "趋势跟踪"
    PATTERN_RECOGNITION = "形态识别"
    HYBRID = "混合策略"

class PositionStatus(Enum):
    """持仓状态"""
    HOLDING = "持有中"
    CLOSED = "已平仓"
    STOP_LOSS = "止损平仓"
    TAKE_PROFIT = "止盈平仓"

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
    status: PositionStatus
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
            '买入价格': round(self.entry_price, 3),
            '卖出价格': round(self.exit_price, 3),
            '股数': self.shares,
            '持仓市值': round(self.position_value, 2),
            '盈亏金额': round(self.pnl, 2),
            '盈亏比例': f"{self.pnl_percent:.2%}",
            '持有天数': self.holding_days,
            '状态': self.status.value,
            '买入信号': self.entry_signal,
            '卖出原因': self.exit_reason,
            '手续费': round(self.commission, 2)
        }

@dataclass 
class StrategyMetrics:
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

# ============================================================================
# 数据管理层
# ============================================================================

class DataManager:
    """数据管理器 - 负责数据的获取、缓存和预处理"""
    
    def __init__(self, cache_dir: str = "data_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.data_cache = {}
        
    def get_stock_data(self, symbol: str, start_date: str, end_date: str, 
                       interval: str = "1d", force_download: bool = False) -> pd.DataFrame:
        """获取股票数据（带缓存）"""
        # 生成缓存键
        cache_key = f"{symbol}_{start_date}_{end_date}_{interval}"
        cache_file = self.cache_dir / f"{hashlib.md5(cache_key.encode()).hexdigest()}.pkl"
        
        # 检查缓存
        if not force_download and cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    df = pickle.load(f)
                print(f"📂 从缓存加载 {symbol} 数据")
                return df
            except:
                pass
        
        # 下载数据
        print(f"📡 下载 {symbol} 数据 ({start_date} 到 {end_date})...")
        
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date, end=end_date, interval=interval)
            
            if df.empty:
                # 尝试另一种方式
                df = yf.download(symbol, start=start_date, end=end_date, progress=False)
            
            if df.empty:
                raise ValueError(f"无法获取 {symbol} 数据")
            
            # 预处理
            df = self._preprocess_data(df)
            
            # 缓存数据
            with open(cache_file, 'wb') as f:
                pickle.dump(df, f)
            
            self.data_cache[cache_key] = df.copy()
            
            print(f"✅ 成功获取 {len(df)} 条 {symbol} 数据")
            return df
            
        except Exception as e:
            print(f"❌ 获取 {symbol} 数据失败: {e}")
            return pd.DataFrame()
    
    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据预处理"""
        if df.empty:
            return df
        
        df = df.copy()
        
        # 确保列名正确
        if 'Close' not in df.columns and 'close' in df.columns:
            df.columns = [col.capitalize() for col in df.columns]
        
        # 删除缺失值
        df = df.dropna()
        
        # 确保索引是DatetimeIndex
        if not isinstance(df.index, pd.DatetimeIndex):
            try:
                df.index = pd.to_datetime(df.index)
            except:
                pass
        
        return df
    
    def get_multiple_stocks(self, symbols: List[str], start_date: str, end_date: str, 
                           interval: str = "1d") -> Dict[str, pd.DataFrame]:
        """批量获取多只股票数据"""
        results = {}
        
        for symbol in symbols:
            df = self.get_stock_data(symbol, start_date, end_date, interval)
            if not df.empty:
                results[symbol] = df
        
        return results
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        if df.empty:
            return df
        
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
        
        # 收益率和波动率
        df['Returns'] = df['Close'].pct_change()
        df['Volatility'] = df['Returns'].rolling(window=20).std() * np.sqrt(252)
        
        return df
    
    def detect_consolidation(self, df: pd.DataFrame, window: int = 20, 
                            volatility_threshold: float = 0.12) -> pd.Series:
        """检测横盘阶段"""
        if len(df) < window:
            return pd.Series([False] * len(df), index=df.index)
        
        # 计算滚动波动率
        returns = df['Close'].pct_change()
        rolling_volatility = returns.rolling(window=window).std() * np.sqrt(252)
        
        # 波动率低于阈值视为横盘
        is_consolidating = rolling_volatility < volatility_threshold
        
        # 确保横盘阶段至少持续window/2天
        is_consolidating = is_consolidating.rolling(window=window//2).min().fillna(False)
        
        return is_consolidating

# ============================================================================
# 策略基类与策略库
# ============================================================================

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
        
        返回的DataFrame应包含：
        - 'signal': 1=买入, -1=卖出, 0=无信号
        - 'signal_strength': 信号强度 (0-1)
        - 'signal_reason': 信号原因
        """
        raise NotImplementedError
    
    def get_default_parameters(self) -> Dict:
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
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        
        # 检测横盘阶段
        window = self.parameters['consolidation_window']
        volatility_threshold = self.parameters['volatility_threshold']
        
        # 计算滚动波动率
        returns = df['Close'].pct_change()
        rolling_vol = returns.rolling(window=window).std() * np.sqrt(252)
        
        # 标记横盘阶段
        df['is_consolidating'] = rolling_vol < volatility_threshold
        
        # 寻找突破点
        for i in range(window, len(df)):
            if not df['is_consolidating'].iloc[i]:
                continue
            
            # 检查当前是否在横盘区间末端
            if i + 1 < len(df) and not df['is_consolidating'].iloc[i + 1]:
                # 横盘结束，检查突破
                consolidation_start = i - window + 1
                consolidation_data = df.iloc[consolidation_start:i+1]
                
                if len(consolidation_data) < 10:
                    continue
                
                consolidation_high = consolidation_data['High'].max()
                consolidation_low = consolidation_data['Low'].min()
                current_price = df['Close'].iloc[i]
                
                # 检查向上突破
                if current_price > consolidation_high * (1 + self.parameters['breakout_threshold']):
                    # 检查成交量
                    if 'Volume' in df.columns:
                        volume_ok = df['Volume'].iloc[i] > df['Volume'].rolling(20).mean().iloc[i] * self.parameters['volume_ratio']
                    else:
                        volume_ok = True
                    
                    if volume_ok:
                        # 等待确认
                        if i + self.parameters['confirmation_days'] < len(df):
                            confirmed = all(df['Close'].iloc[i+1:i+self.parameters['confirmation_days']+1] > consolidation_high)
                            if confirmed:
                                df.loc[df.index[i+self.parameters['confirmation_days']], 'signal'] = 1
                                df.loc[df.index[i+self.parameters['confirmation_days']], 'signal_strength'] = 0.75
                                df.loc[df.index[i+self.parameters['confirmation_days']], 'signal_reason'] = '横盘向上突破'
                
                # 检查向下跌破
                elif current_price < consolidation_low * (1 - self.parameters['breakout_threshold']):
                    df.loc[df.index[i], 'signal'] = -1
                    df.loc[df.index[i], 'signal_strength'] = 0.65
                    df.loc[df.index[i], 'signal_reason'] = '横盘向下跌破'
        
        return df

class MorningSunriseStrategy(BaseStrategy):
    """旭日东升策略"""
    
    def __init__(self):
        super().__init__("旭日东升", StrategyType.PATTERN_RECOGNITION)
        self.parameters = {
            'min_body_ratio': 0.01,
            'min_penetration': 0.5,
            'min_confidence': 0.6,
            'volume_ratio': 1.5
        }
        self.description = "识别旭日东升形态进行买入"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        
        for i in range(1, len(df)):
            prev_open = df['Open'].iloc[i-1]
            prev_close = df['Close'].iloc[i-1]
            curr_open = df['Open'].iloc[i]
            curr_close = df['Close'].iloc[i]
            
            # 前一日是阴线
            prev_is_bearish = prev_close < prev_open
            
            # 当日是阳线
            curr_is_bullish = curr_close > curr_open
            
            # 跳空高开
            gap_up = curr_open > prev_close
            
            # 计算实体大小
            prev_body_ratio = abs(prev_close - prev_open) / prev_close
            curr_body_ratio = abs(curr_close - curr_open) / curr_close
            
            body_size_ok = (prev_body_ratio >= self.parameters['min_body_ratio'] and 
                          curr_body_ratio >= self.parameters['min_body_ratio'])
            
            # 计算穿透比例
            if prev_is_bearish:
                prev_body = prev_open - prev_close
                penetration = (curr_close - prev_close) / prev_body if prev_body > 0 else 0
            else:
                penetration = 0
            
            has_penetration = penetration >= self.parameters['min_penetration']
            
            # 检查成交量
            if 'Volume' in df.columns and i > 0:
                volume_ok = df['Volume'].iloc[i] > df['Volume'].iloc[i-1] * self.parameters['volume_ratio']
            else:
                volume_ok = True
            
            # 综合判断
            if (prev_is_bearish and curr_is_bullish and gap_up and 
                has_penetration and body_size_ok and volume_ok):
                
                confidence = min(0.9, penetration * 1.5)
                
                if confidence >= self.parameters['min_confidence']:
                    df.loc[df.index[i], 'signal'] = 1
                    df.loc[df.index[i], 'signal_strength'] = confidence
                    df.loc[df.index[i], 'signal_reason'] = '旭日东升形态'
        
        return df

class RSIStrategy(BaseStrategy):
    """RSI超买超卖策略"""
    
    def __init__(self):
        super().__init__("RSI策略", StrategyType.MEAN_REVERSION)
        self.parameters = {
            'rsi_period': 14,
            'oversold_level': 30,
            'overbought_level': 70,
            'confirmation_bars': 2,
            'use_divergence': False
        }
        self.description = "在RSI超卖时买入，超买时卖出"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 计算RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.parameters['rsi_period']).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.parameters['rsi_period']).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        
        # 生成信号
        oversold = df['RSI'] < self.parameters['oversold_level']
        overbought = df['RSI'] > self.parameters['overbought_level']
        
        # RSI从超卖区域回升
        for i in range(1, len(df)):
            if oversold.iloc[i-1] and df['RSI'].iloc[i] > df['RSI'].iloc[i-1]:
                # 确认回升趋势
                confirmed = True
                for j in range(1, min(self.parameters['confirmation_bars'], i)):
                    if df['RSI'].iloc[i-j] >= df['RSI'].iloc[i-j-1]:
                        confirmed = False
                        break
                
                if confirmed:
                    df.loc[df.index[i], 'signal'] = 1
                    strength = (self.parameters['oversold_level'] - df['RSI'].iloc[i-1]) / self.parameters['oversold_level']
                    df.loc[df.index[i], 'signal_strength'] = min(0.8, strength)
                    df.loc[df.index[i], 'signal_reason'] = f'RSI超卖回升 ({df["RSI"].iloc[i]:.1f})'
            
            # RSI从超买区域回落
            elif overbought.iloc[i-1] and df['RSI'].iloc[i] < df['RSI'].iloc[i-1]:
                confirmed = True
                for j in range(1, min(self.parameters['confirmation_bars'], i)):
                    if df['RSI'].iloc[i-j] <= df['RSI'].iloc[i-j-1]:
                        confirmed = False
                        break
                
                if confirmed:
                    df.loc[df.index[i], 'signal'] = -1
                    strength = (df['RSI'].iloc[i-1] - self.parameters['overbought_level']) / (100 - self.parameters['overbought_level'])
                    df.loc[df.index[i], 'signal_strength'] = min(0.8, strength)
                    df.loc[df.index[i], 'signal_reason'] = f'RSI超买回落 ({df["RSI"].iloc[i-1]:.1f})'
        
        return df

class CombinedStrategy(BaseStrategy):
    """复合策略 - 结合多个技术指标"""
    
    def __init__(self):
        super().__init__("复合策略", StrategyType.HYBRID)
        self.parameters = {
            'ma_fast': 10,
            'ma_slow': 30,
            'rsi_oversold': 35,
            'rsi_overbought': 65,
            'bb_period': 20,
            'bb_std': 2,
            'min_confidence': 0.6
        }
        self.description = "结合MA、RSI、布林带等多个指标的复合策略"
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        
        # 计算技术指标
        # MA交叉
        df['MA_Fast'] = df['Close'].rolling(window=self.parameters['ma_fast']).mean()
        df['MA_Slow'] = df['Close'].rolling(window=self.parameters['ma_slow']).mean()
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 布林带
        df['BB_Middle'] = df['Close'].rolling(window=self.parameters['bb_period']).mean()
        bb_std = df['Close'].rolling(window=self.parameters['bb_period']).std()
        df['BB_Upper'] = df['BB_Middle'] + self.parameters['bb_std'] * bb_std
        df['BB_Lower'] = df['BB_Middle'] - self.parameters['bb_std'] * bb_std
        
        # 生成信号
        for i in range(1, len(df)):
            signals = []
            strengths = []
            reasons = []
            
            # 信号1: MA金叉 + RSI超卖
            ma_bullish = df['MA_Fast'].iloc[i] > df['MA_Slow'].iloc[i] and df['MA_Fast'].iloc[i-1] <= df['MA_Slow'].iloc[i-1]
            rsi_oversold = df['RSI'].iloc[i] < self.parameters['rsi_oversold']
            
            if ma_bullish and rsi_oversold:
                signals.append(1)
                strength = min(0.8, (self.parameters['rsi_oversold'] - df['RSI'].iloc[i]) / self.parameters['rsi_oversold'])
                strengths.append(strength)
                reasons.append("MA金叉+RSI超卖")
            
            # 信号2: 价格触及布林带下轨 + RSI超卖
            near_bb_lower = df['Close'].iloc[i] <= df['BB_Lower'].iloc[i] * 1.02
            if near_bb_lower and rsi_oversold:
                signals.append(1)
                strength = min(0.7, (self.parameters['rsi_oversold'] - df['RSI'].iloc[i]) / self.parameters['rsi_oversold'])
                strengths.append(strength)
                reasons.append("布林带下轨+RSI超卖")
            
            # 卖出信号: MA死叉 + RSI超买
            ma_bearish = df['MA_Fast'].iloc[i] < df['MA_Slow'].iloc[i] and df['MA_Fast'].iloc[i-1] >= df['MA_Slow'].iloc[i-1]
            rsi_overbought = df['RSI'].iloc[i] > self.parameters['rsi_overbought']
            
            if ma_bearish and rsi_overbought:
                signals.append(-1)
                strength = min(0.7, (df['RSI'].iloc[i] - self.parameters['rsi_overbought']) / (100 - self.parameters['rsi_overbought']))
                strengths.append(strength)
                reasons.append("MA死叉+RSI超买")
            
            # 综合所有信号
            if signals:
                # 如果有多个信号，取平均值
                avg_signal = np.mean(signals)
                avg_strength = np.mean(strengths)
                
                if avg_strength >= self.parameters['min_confidence']:
                    df.loc[df.index[i], 'signal'] = 1 if avg_signal > 0 else -1
                    df.loc[df.index[i], 'signal_strength'] = avg_strength
                    df.loc[df.index[i], 'signal_reason'] = '|'.join(reasons)
        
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

# ============================================================================
# 回测引擎（核心）
# ============================================================================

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
        self.data_manager = DataManager()
        self.strategies = {}
        self.results = {}
        
        # 交易设置
        self.trading_settings = {
            'commission_rate': 0.0003,  # 佣金费率
            'slippage': 0.001,  # 滑点
            'min_trade_amount': 10000,  # 最小交易金额
            'position_sizing': 'fixed',  # 'fixed', 'percentage', 'kelly'
            'max_position_per_stock': 0.1,  # 单只股票最大仓位
            'stop_loss': 0.08,  # 止损比例
            'take_profit': 0.15,  # 止盈比例
            'max_holding_days': 60,  # 最大持有天数
        }
        
        print(f"🎯 增强版回测引擎初始化完成")
        print(f"初始资金: ¥{initial_capital:,.2f}")
    
    def add_strategy(self, strategy: BaseStrategy):
        """添加策略"""
        self.strategies[strategy.name] = strategy
        print(f"✅ 添加策略: {strategy.name}")
    
    def run_backtest(self, symbol: str, start_date: str, end_date: str, 
                    strategy_name: str = None, **strategy_params) -> Dict:
        """
        运行回测
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            strategy_name: 策略名称（如果为None，则使用所有策略）
            strategy_params: 策略参数
        
        Returns:
            回测结果字典
        """
        print(f"\n{'='*60}")
        print(f"开始回测 {symbol} ({start_date} 到 {end_date})")
        print(f"{'='*60}")
        
        # 获取数据
        df = self.data_manager.get_stock_data(symbol, start_date, end_date)
        if df.empty:
            print(f"❌ 无法获取 {symbol} 数据")
            return {}
        
        # 计算技术指标
        df = self.data_manager.calculate_technical_indicators(df)
        
        results = {}
        
        # 确定要测试的策略
        strategies_to_test = []
        if strategy_name:
            if strategy_name in self.strategies:
                strategies_to_test = [self.strategies[strategy_name]]
            else:
                print(f"❌ 未找到策略: {strategy_name}")
                return {}
        else:
            strategies_to_test = list(self.strategies.values())
        
        if not strategies_to_test:
            print("❌ 没有可测试的策略")
            return {}
        
        # 对每个策略进行回测
        for strategy in strategies_to_test:
            print(f"\n📊 测试策略: {strategy.name}")
            
            # 设置策略参数
            if strategy_params:
                strategy.set_parameters(**strategy_params)
            
            # 生成交易信号
            signal_df = strategy.generate_signals(df.copy())
            
            # 执行回测
            result = self._execute_backtest(symbol, signal_df, strategy)
            
            # 计算绩效指标
            metrics = self._calculate_performance_metrics(result)
            
            # 存储结果
            results[strategy.name] = {
                'trades': result,
                'metrics': metrics,
                'strategy': strategy,
                'parameters': strategy.parameters.copy()
            }
            
            # 打印简要结果
            self._print_summary(strategy.name, metrics)
        
        # 存储到实例变量
        self.results[symbol] = results
        
        return results
    
    def _execute_backtest(self, symbol: str, signal_df: pd.DataFrame, 
                         strategy: BaseStrategy) -> List[TradeRecord]:
        """执行回测交易逻辑"""
        trades = []
        capital = self.initial_capital
        position = None
        trade_id = 1
        
        for i in range(len(signal_df)):
            current_date = signal_df.index[i]
            current_price = signal_df['Close'].iloc[i]
            signal = signal_df['signal'].iloc[i]
            
            # 检查是否有持仓
            if position is not None:
                # 更新持仓信息
                position['current_price'] = current_price
                position['current_value'] = position['shares'] * current_price
                position['pnl'] = position['current_value'] - position['cost']
                position['pnl_percent'] = position['pnl'] / position['cost'] if position['cost'] > 0 else 0
                position['holding_days'] = (current_date - position['entry_date']).days
                
                # 检查是否应该平仓
                should_close = False
                close_reason = ""
                
                # 1. 检查止损
                if position['pnl_percent'] <= -self.trading_settings['stop_loss']:
                    should_close = True
                    close_reason = f"止损 ({position['pnl_percent']:.2%})"
                
                # 2. 检查止盈
                elif position['pnl_percent'] >= self.trading_settings['take_profit']:
                    should_close = True
                    close_reason = f"止盈 ({position['pnl_percent']:.2%})"
                
                # 3. 检查最大持有天数
                elif position['holding_days'] >= self.trading_settings['max_holding_days']:
                    should_close = True
                    close_reason = f"达到最大持有天数 ({position['holding_days']}天)"
                
                # 4. 检查卖出信号（如果持仓是做多且出现卖出信号）
                elif signal == -1 and position['side'] == 'LONG':
                    should_close = True
                    close_reason = "卖出信号"
                
                if should_close:
                    # 平仓
                    exit_price = current_price * (1 - self.trading_settings['slippage'])
                    commission = position['shares'] * exit_price * self.trading_settings['commission_rate']
                    
                    trade_record = TradeRecord(
                        trade_id=f"{symbol}_{trade_id}",
                        symbol=symbol,
                        strategy_name=strategy.name,
                        entry_date=position['entry_date'],
                        exit_date=current_date,
                        entry_price=position['entry_price'],
                        exit_price=exit_price,
                        shares=position['shares'],
                        position_value=position['cost'],
                        pnl=position['shares'] * (exit_price - position['entry_price']) - commission,
                        pnl_percent=(exit_price - position['entry_price']) / position['entry_price'],
                        holding_days=position['holding_days'],
                        status=PositionStatus.STOP_LOSS if "止损" in close_reason else 
                               PositionStatus.TAKE_PROFIT if "止盈" in close_reason else 
                               PositionStatus.CLOSED,
                        entry_signal=position['entry_reason'],
                        exit_reason=close_reason,
                        commission=commission
                    )
                    
                    trades.append(trade_record)
                    
                    # 更新资金
                    capital += position['shares'] * exit_price - commission
                    
                    # 重置持仓
                    position = None
                    trade_id += 1
            
            # 检查是否有买入信号（且没有持仓）
            if position is None and signal == 1:
                # 确定买入数量
                position_size = self._calculate_position_size(capital, current_price)
                
                if position_size > 0:
                    # 计算买入价格（考虑滑点）
                    entry_price = current_price * (1 + self.trading_settings['slippage'])
                    commission = position_size * entry_price * self.trading_settings['commission_rate']
                    
                    # 确保有足够资金
                    cost = position_size * entry_price + commission
                    if cost <= capital:
                        # 开仓
                        position = {
                            'entry_date': current_date,
                            'entry_price': entry_price,
                            'shares': position_size,
                            'cost': cost,
                            'side': 'LONG',
                            'entry_reason': signal_df['signal_reason'].iloc[i]
                        }
                        
                        # 更新资金
                        capital -= cost
        
        # 如果回测结束时还有持仓，强制平仓
        if position is not None:
            last_price = signal_df['Close'].iloc[-1]
            commission = position['shares'] * last_price * self.trading_settings['commission_rate']
            
            trade_record = TradeRecord(
                trade_id=f"{symbol}_{trade_id}",
                symbol=symbol,
                strategy_name=strategy.name,
                entry_date=position['entry_date'],
                exit_date=signal_df.index[-1],
                entry_price=position['entry_price'],
                exit_price=last_price,
                shares=position['shares'],
                position_value=position['cost'],
                pnl=position['shares'] * (last_price - position['entry_price']) - commission,
                pnl_percent=(last_price - position['entry_price']) / position['entry_price'],
                holding_days=(signal_df.index[-1] - position['entry_date']).days,
                status=PositionStatus.CLOSED,
                entry_signal=position['entry_reason'],
                exit_reason="回测结束强制平仓",
                commission=commission
            )
            
            trades.append(trade_record)
        
        return trades
    
    def _calculate_position_size(self, capital: float, price: float) -> int:
        """计算仓位大小"""
        sizing_method = self.trading_settings['position_sizing']
        
        if sizing_method == 'fixed':
            # 固定金额
            trade_amount = self.trading_settings['min_trade_amount']
        elif sizing_method == 'percentage':
            # 固定比例
            trade_amount = capital * self.trading_settings['max_position_per_stock']
        else:
            # 默认使用固定金额
            trade_amount = min(self.trading_settings['min_trade_amount'], 
                             capital * self.trading_settings['max_position_per_stock'])
        
        # 计算股数
        shares = int(trade_amount / price)
        
        # 确保最小交易单位
        if shares * price < self.trading_settings['min_trade_amount']:
            return 0
        
        return shares
    
    def _calculate_performance_metrics(self, trades: List[TradeRecord]) -> StrategyMetrics:
        """计算策略绩效指标"""
        metrics = StrategyMetrics()
        
        if not trades:
            return metrics
        
        # 基本统计
        metrics.total_trades = len(trades)
        metrics.winning_trades = len([t for t in trades if t.pnl > 0])
        metrics.losing_trades = len([t for t in trades if t.pnl <= 0])
        metrics.win_rate = metrics.winning_trades / metrics.total_trades if metrics.total_trades > 0 else 0
        
        # 收益统计
        total_pnl = sum(t.pnl for t in trades)
        metrics.total_pnl = total_pnl
        metrics.total_return = total_pnl / self.initial_capital if self.initial_capital > 0 else 0
        
        # 计算年化收益率（假设一年250个交易日）
        if trades:
            first_date = min(t.entry_date for t in trades)
            last_date = max(t.exit_date for t in trades)
            total_days = (last_date - first_date).days
            if total_days > 0:
                years = total_days / 365
                metrics.annual_return = (1 + metrics.total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # 单笔交易统计
        if metrics.winning_trades > 0:
            winning_returns = [t.pnl_percent for t in trades if t.pnl > 0]
            metrics.avg_winning_return = np.mean(winning_returns)
        else:
            metrics.avg_winning_return = 0
        
        if metrics.losing_trades > 0:
            losing_returns = [t.pnl_percent for t in trades if t.pnl <= 0]
            metrics.avg_losing_return = np.mean(losing_returns)
        else:
            metrics.avg_losing_return = 0
        
        metrics.avg_return_per_trade = np.mean([t.pnl_percent for t in trades]) if trades else 0
        
        # 持有天数统计
        metrics.avg_holding_days = np.mean([t.holding_days for t in trades]) if trades else 0
        
        # 盈亏比
        total_profit = sum(t.pnl for t in trades if t.pnl > 0)
        total_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
        metrics.profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
        
        # 计算最大回撤（简化版）
        equity_curve = []
        equity = self.initial_capital
        for trade in trades:
            equity += trade.pnl
            equity_curve.append(equity)
        
        if equity_curve:
            peak = equity_curve[0]
            max_dd = 0
            for value in equity_curve:
                if value > peak:
                    peak = value
                dd = (peak - value) / peak
                if dd > max_dd:
                    max_dd = dd
            metrics.max_drawdown = max_dd
        
        # 计算夏普比率（简化版）
        returns = [t.pnl_percent for t in trades]
        if len(returns) > 1:
            metrics.volatility = np.std(returns) * np.sqrt(252 / metrics.avg_holding_days) if metrics.avg_holding_days > 0 else 0
            if metrics.volatility > 0:
                metrics.sharpe_ratio = metrics.annual_return / metrics.volatility
            else:
                metrics.sharpe_ratio = 0
        
        # 计算最大连续盈利/亏损
        current_streak = 0
        max_win_streak = 0
        max_loss_streak = 0
        
        for trade in trades:
            if trade.pnl > 0:
                if current_streak >= 0:
                    current_streak += 1
                else:
                    max_loss_streak = max(max_loss_streak, -current_streak)
                    current_streak = 1
            else:
                if current_streak <= 0:
                    current_streak -= 1
                else:
                    max_win_streak = max(max_win_streak, current_streak)
                    current_streak = -1
        
        if current_streak > 0:
            max_win_streak = max(max_win_streak, current_streak)
        else:
            max_loss_streak = max(max_loss_streak, -current_streak)
        
        metrics.max_consecutive_wins = max_win_streak
        metrics.max_consecutive_losses = max_loss_streak
        
        return metrics
    
    def _print_summary(self, strategy_name: str, metrics: StrategyMetrics):
        """打印策略摘要"""
        print(f"\n📈 策略: {strategy_name}")
        print(f"   总交易次数: {metrics.total_trades}")
        print(f"   盈利次数: {metrics.winning_trades}")
        print(f"   亏损次数: {metrics.losing_trades}")
        print(f"   胜率: {metrics.win_rate:.2%}")
        print(f"   总收益率: {metrics.total_return:.2%}")
        print(f"   年化收益率: {metrics.annual_return:.2%}")
        print(f"   夏普比率: {metrics.sharpe_ratio:.2f}")
        print(f"   最大回撤: {metrics.max_drawdown:.2%}")
        print(f"   盈亏比: {metrics.profit_factor:.2f}")
        print(f"   平均持有天数: {metrics.avg_holding_days:.1f}")
    
    def compare_strategies(self, symbol: str):
        """比较不同策略的表现"""
        if symbol not in self.results:
            print(f"❌ 没有 {symbol} 的回测结果")
            return
        
        results = self.results[symbol]
        
        print(f"\n{'='*80}")
        print(f"策略对比 - {symbol}")
        print(f"{'='*80}")
        
        # 创建对比表格
        comparison_data = []
        
        for strategy_name, result in results.items():
            metrics = result['metrics']
            
            comparison_data.append({
                '策略': strategy_name,
                '交易次数': metrics.total_trades,
                '胜率': f"{metrics.win_rate:.2%}",
                '总收益率': f"{metrics.total_return:.2%}",
                '年化收益率': f"{metrics.annual_return:.2%}",
                '最大回撤': f"{metrics.max_drawdown:.2%}",
                '夏普比率': f"{metrics.sharpe_ratio:.2f}",
                '盈亏比': f"{metrics.profit_factor:.2f}",
                '平均持有天数': f"{metrics.avg_holding_days:.1f}"
            })
        
        # 打印表格
        df_comparison = pd.DataFrame(comparison_data)
        print(df_comparison.to_string(index=False))
        
        return df_comparison
    
    def optimize_parameters(self, symbol: str, strategy_name: str, 
                           param_grid: Dict, start_date: str, end_date: str) -> Dict:
        """
        参数优化
        
        Args:
            symbol: 股票代码
            strategy_name: 策略名称
            param_grid: 参数网格
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            最佳参数和结果
        """
        if strategy_name not in self.strategies:
            print(f"❌ 未找到策略: {strategy_name}")
            return {}
        
        strategy = self.strategies[strategy_name]
        
        print(f"\n{'='*80}")
        print(f"参数优化 - {strategy_name} ({symbol})")
        print(f"{'='*80}")
        
        # 生成所有参数组合
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())
        param_combinations = list(itertools.product(*param_values))
        
        best_score = -float('inf')
        best_params = None
        best_result = None
        all_results = []
        
        print(f"测试 {len(param_combinations)} 种参数组合...")
        
        for i, combination in enumerate(param_combinations):
            params = dict(zip(param_names, combination))
            
            # 设置参数
            strategy.set_parameters(**params)
            
            # 运行回测
            try:
                result = self.run_backtest(symbol, start_date, end_date, strategy_name)
                
                if result and strategy_name in result:
                    metrics = result[strategy_name]['metrics']
                    
                    # 评分函数：综合考虑多个指标
                    score = self._calculate_strategy_score(metrics)
                    
                    all_results.append({
                        'params': params.copy(),
                        'score': score,
                        'total_return': metrics.total_return,
                        'win_rate': metrics.win_rate,
                        'max_drawdown': metrics.max_drawdown,
                        'sharpe_ratio': metrics.sharpe_ratio
                    })
                    
                    if score > best_score:
                        best_score = score
                        best_params = params.copy()
                        best_result = result[strategy_name]
                    
                    if (i + 1) % 10 == 0 or i + 1 == len(param_combinations):
                        print(f"  进度: {i+1}/{len(param_combinations)} | 当前最佳得分: {best_score:.4f}")
            
            except Exception as e:
                print(f"参数组合 {params} 测试失败: {e}")
                continue
        
        # 输出优化结果
        if best_params:
            print(f"\n✅ 参数优化完成")
            print(f"最佳参数: {best_params}")
            print(f"最佳得分: {best_score:.4f}")
            
            # 按得分排序
            all_results.sort(key=lambda x: x['score'], reverse=True)
            
            print(f"\nTop 5 参数组合:")
            for i, r in enumerate(all_results[:5]):
                print(f"{i+1}. 得分: {r['score']:.4f}, "
                      f"收益率: {r['total_return']:.2%}, "
                      f"胜率: {r['win_rate']:.2%}, "
                      f"回撤: {r['max_drawdown']:.2%}, "
                      f"参数: {r['params']}")
        
        return {
            'best_params': best_params,
            'best_score': best_score,
            'best_result': best_result,
            'all_results': all_results
        }
    
    def _calculate_strategy_score(self, metrics: StrategyMetrics) -> float:
        """计算策略综合评分"""
        # 综合考虑收益率、胜率、回撤和夏普比率
        return_score = metrics.total_return * 0.3
        win_rate_score = metrics.win_rate * 0.2
        drawdown_score = (1 - metrics.max_drawdown) * 0.3 if metrics.max_drawdown < 1 else 0
        sharpe_score = metrics.sharpe_ratio * 0.2 if metrics.sharpe_ratio > 0 else 0
        
        total_score = return_score + win_rate_score + drawdown_score + sharpe_score
        return total_score
    
    def visualize_results(self, symbol: str, strategy_name: str = None):
        """可视化回测结果"""
        if symbol not in self.results:
            print(f"❌ 没有 {symbol} 的回测结果")
            return
        
        results = self.results[symbol]
        
        # 确定要可视化的策略
        if strategy_name:
            if strategy_name not in results:
                print(f"❌ 没有 {strategy_name} 的回测结果")
                return
            strategies_to_plot = [(strategy_name, results[strategy_name])]
        else:
            strategies_to_plot = list(results.items())
        
        # 创建图表
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle(f'{symbol} 回测结果分析', fontsize=16, fontweight='bold')
        
        # 1. 收益率曲线对比
        ax1 = axes[0, 0]
        colors = plt.cm.Set1(np.linspace(0, 1, len(strategies_to_plot)))
        
        for idx, (name, result) in enumerate(strategies_to_plot):
            trades = result['trades']
            if not trades:
                continue
            
            # 构建收益率曲线
            dates = []
            returns = []
            cumulative_return = 0
            
            for trade in trades:
                dates.append(trade.exit_date)
                cumulative_return += trade.pnl_percent
                returns.append(cumulative_return)
            
            ax1.plot(dates, returns, label=name, color=colors[idx], linewidth=2)
        
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax1.set_title('累计收益率曲线')
        ax1.set_xlabel('日期')
        ax1.set_ylabel('累计收益率')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. 单笔交易盈亏分布
        ax2 = axes[0, 1]
        
        for idx, (name, result) in enumerate(strategies_to_plot):
            trades = result['trades']
            if not trades:
                continue
            
            pnl_values = [t.pnl_percent * 100 for t in trades]
            
            # 使用箱线图显示分布
            positions = [idx]
            box = ax2.boxplot(pnl_values, positions=positions, widths=0.6, 
                             patch_artist=True, showfliers=False)
            box['boxes'][0].set_facecolor(colors[idx])
        
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax2.set_title('单笔交易盈亏分布')
        ax2.set_xlabel('策略')
        ax2.set_ylabel('盈亏百分比 (%)')
        ax2.set_xticks(range(len(strategies_to_plot)))
        ax2.set_xticklabels([name for name, _ in strategies_to_plot])
        ax2.grid(True, alpha=0.3)
        
        # 3. 月度收益率热力图
        ax3 = axes[1, 0]
        
        if strategies_to_plot:
            name, result = strategies_to_plot[0]  # 只显示第一个策略
            trades = result['trades']
            
            if trades:
                # 按月份统计收益
                monthly_data = {}
                for trade in trades:
                    year_month = trade.exit_date.strftime('%Y-%m')
                    if year_month not in monthly_data:
                        monthly_data[year_month] = []
                    monthly_data[year_month].append(trade.pnl_percent)
                
                # 计算月度平均收益
                months = sorted(monthly_data.keys())
                monthly_returns = [np.mean(monthly_data[m]) * 100 for m in months]
                
                # 创建热力图数据
                years = sorted(set(m[:4] for m in months))
                monthly_matrix = []
                
                for year in years:
                    row = []
                    for month in range(1, 13):
                        key = f"{year}-{month:02d}"
                        if key in monthly_data:
                            row.append(np.mean(monthly_data[key]) * 100)
                        else:
                            row.append(np.nan)
                    monthly_matrix.append(row)
                
                im = ax3.imshow(monthly_matrix, cmap='RdYlGn', aspect='auto')
                ax3.set_title('月度收益率热力图')
                ax3.set_xlabel('月份')
                ax3.set_ylabel('年份')
                ax3.set_xticks(range(12))
                ax3.set_xticklabels(['1月', '2月', '3月', '4月', '5月', '6月', 
                                   '7月', '8月', '9月', '10月', '11月', '12月'])
                ax3.set_yticks(range(len(years)))
                ax3.set_yticklabels(years)
                plt.colorbar(im, ax=ax3, label='收益率 (%)')
        
        # 4. 关键指标雷达图
        ax4 = axes[1, 1]
        
        if len(strategies_to_plot) > 0:
            # 选择要显示的指标
            indicators = ['胜率', '总收益率', '盈亏比', '夏普比率', '最大回撤']
            
            # 为每个策略计算标准化指标值
            for idx, (name, result) in enumerate(strategies_to_plot):
                metrics = result['metrics']
                
                # 指标值（已标准化）
                values = [
                    metrics.win_rate * 100,  # 胜率
                    metrics.total_return * 100,  # 总收益率
                    min(metrics.profit_factor * 10, 100),  # 盈亏比
                    min(metrics.sharpe_ratio * 10, 100),  # 夏普比率
                    (1 - metrics.max_drawdown) * 100  # 最大回撤（反向）
                ]
                
                # 雷达图需要闭合
                values = values + [values[0]]
                
                # 计算角度
                angles = np.linspace(0, 2 * np.pi, len(indicators), endpoint=False).tolist()
                angles = angles + [angles[0]]
                
                ax4.plot(angles, values, 'o-', linewidth=2, label=name, color=colors[idx])
                ax4.fill(angles, values, alpha=0.1, color=colors[idx])
            
            ax4.set_xticks(angles[:-1])
            ax4.set_xticklabels(indicators)
            ax4.set_title('策略指标雷达图')
            ax4.legend(loc='upper right')
            ax4.grid(True)
        
        plt.tight_layout()
        plt.show()
    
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

# ============================================================================
# 示例函数（使用动态时间）
# ============================================================================

def main_example():
    """主示例函数 - 使用动态时间范围"""
    print("🎯 增强版历史回测框架示例（动态时间范围）")
    print("="*60)
    
    # 获取动态时间范围（过去一年）
    start_date, end_date = get_dynamic_dates(years_back=1)
    print(f"时间范围: {start_date} 到 {end_date}")
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加策略
    backtester.add_strategy(MovingAverageCrossover())
    backtester.add_strategy(BreakoutStrategy())
    backtester.add_strategy(MorningSunriseStrategy())
    backtester.add_strategy(RSIStrategy())
    
    # 选择股票
    symbol = "AAPL"  # 苹果公司
    # symbol = "000001.SS"  # 上证指数
    # symbol = "TSLA"  # 特斯拉
    
    # 运行所有策略的回测
    print(f"\n运行 {symbol} 回测...")
    results = backtester.run_backtest(symbol, start_date, end_date)
    
    # 比较策略表现
    if results:
        comparison_df = backtester.compare_strategies(symbol)
        
        # 可视化结果
        backtester.visualize_results(symbol)
        
        # 参数优化示例
        print("\n进行参数优化...")
        param_grid = {
            'fast_period': [5, 10, 15],
            'slow_period': [20, 30, 40],
            'volume_threshold': [1.0, 1.2, 1.5]
        }
        
        optimization_result = backtester.optimize_parameters(
            symbol, "移动平均线交叉", param_grid, start_date, end_date
        )
        
        # 使用优化后的参数重新运行
        if optimization_result.get('best_params'):
            print(f"\n使用优化参数重新测试...")
            best_params = optimization_result['best_params']
            
            # 使用优化参数重新测试
            optimized_results = backtester.run_backtest(
                symbol, start_date, end_date, 
                strategy_name="移动平均线交叉", 
                **best_params
            )
            
            # 导出结果
            backtester.export_results()
            
            # 分析优化后的表现
            if optimized_results and "移动平均线交叉" in optimized_results:
                optimized_metrics = optimized_results["移动平均线交叉"]['metrics']
                
                print(f"\n✅ 优化后表现：")
                print(f"   总收益率: {optimized_metrics.total_return:.2%}")
                print(f"   胜率: {optimized_metrics.win_rate:.2%}")
                print(f"   夏普比率: {optimized_metrics.sharpe_ratio:.2f}")
                print(f"   最大回撤: {optimized_metrics.max_drawdown:.2%}")
        
        # 详细分析旭日东升策略的交易记录
        print(f"\n{'='*60}")
        print("详细交易分析 - 旭日东升策略")
        print(f"{'='*60}")
        
        if "旭日东升" in results:
            sunrise_result = results["旭日东升"]
            trades = sunrise_result['trades']
            metrics = sunrise_result['metrics']
            
            if trades:
                # 创建交易记录DataFrame
                trades_df = pd.DataFrame([t.to_dict() for t in trades])
                
                print(f"\n📋 旭日东升策略交易记录 (共{len(trades)}笔):")
                print(trades_df[['买入日期', '卖出日期', '买入价格', '卖出价格', 
                               '盈亏比例', '持有天数', '状态', '卖出原因']].to_string())
                
                # 分析最佳和最差交易
                best_trade = max(trades, key=lambda x: x.pnl_percent)
                worst_trade = min(trades, key=lambda x: x.pnl_percent)
                
                print(f"\n🏆 最佳交易:")
                print(f"   买入: {best_trade.entry_date.strftime('%Y-%m-%d')} 价格: {best_trade.entry_price:.2f}")
                print(f"   卖出: {best_trade.exit_date.strftime('%Y-%m-%d')} 价格: {best_trade.exit_price:.2f}")
                print(f"   收益率: {best_trade.pnl_percent:.2%}")
                print(f"   持有天数: {best_trade.holding_days}天")
                print(f"   卖出原因: {best_trade.exit_reason}")
                
                print(f"\n⚠️ 最差交易:")
                print(f"   买入: {worst_trade.entry_date.strftime('%Y-%m-%d')} 价格: {worst_trade.entry_price:.2f}")
                print(f"   卖出: {worst_trade.exit_date.strftime('%Y-%m-%d')} 价格: {worst_trade.exit_price:.2f}")
                print(f"   收益率: {worst_trade.pnl_percent:.2%}")
                print(f"   持有天数: {worst_trade.holding_days}天")
                print(f"   卖出原因: {worst_trade.exit_reason}")
                
                # 分析按月份的表现
                monthly_returns = {}
                for trade in trades:
                    month_key = trade.exit_date.strftime('%Y-%m')
                    if month_key not in monthly_returns:
                        monthly_returns[month_key] = []
                    monthly_returns[month_key].append(trade.pnl_percent)
                
                print(f"\n📅 月度表现分析:")
                for month in sorted(monthly_returns.keys()):
                    month_returns = monthly_returns[month]
                    avg_return = np.mean(month_returns) if month_returns else 0
                    win_rate = len([r for r in month_returns if r > 0]) / len(month_returns) if month_returns else 0
                    print(f"   {month}: {len(month_returns)}笔交易, 平均收益: {avg_return:.2%}, 胜率: {win_rate:.2%}")

def multi_stock_analysis():
    """多股票分析示例 - 使用动态时间范围"""
    print("\n" + "="*60)
    print("多股票策略分析示例")
    print("="*60)
    
    # 获取动态时间范围
    start_date, end_date = get_dynamic_dates(years_back=2)
    print(f"时间范围: {start_date} 到 {end_date}")
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加策略
    backtester.add_strategy(MovingAverageCrossover())
    
    # 股票列表
    stocks = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NFLX", "NVDA", "PYPL"]
    
    all_results = {}
    
    for stock in stocks:
        print(f"\n分析 {stock}...")
        try:
            results = backtester.run_backtest(
                stock, start_date, end_date, 
                strategy_name="移动平均线交叉"
            )
            if results and "移动平均线交叉" in results:
                all_results[stock] = results["移动平均线交叉"]['metrics']
                print(f"  ✓ 完成: {len(results['移动平均线交叉']['trades'])}笔交易")
        except Exception as e:
            print(f"  ✗ {stock} 分析失败: {e}")
    
    # 汇总分析
    if all_results:
        print(f"\n{'='*80}")
        print("多股票策略表现汇总")
        print(f"{'='*80}")
        
        summary_data = []
        for stock, metrics in all_results.items():
            summary_data.append({
                '股票': stock,
                '交易次数': metrics.total_trades,
                '胜率': f"{metrics.win_rate:.2%}",
                '总收益率': f"{metrics.total_return:.2%}",
                '年化收益率': f"{metrics.annual_return:.2%}",
                '最大回撤': f"{metrics.max_drawdown:.2%}",
                '夏普比率': f"{metrics.sharpe_ratio:.2f}",
                '盈亏比': f"{metrics.profit_factor:.2f}"
            })
        
        df_summary = pd.DataFrame(summary_data)
        print(df_summary.to_string(index=False))
        
        # 计算整体统计
        avg_return = np.mean([metrics.total_return for metrics in all_results.values()])
        avg_win_rate = np.mean([metrics.win_rate for metrics in all_results.values()])
        avg_sharpe = np.mean([metrics.sharpe_ratio for metrics in all_results.values()])
        
        print(f"\n📊 整体统计:")
        print(f"   平均收益率: {avg_return:.2%}")
        print(f"   平均胜率: {avg_win_rate:.2%}")
        print(f"   平均夏普比率: {avg_sharpe:.2f}")
        
        # 找出表现最好和最差的股票
        best_stock = max(all_results.items(), key=lambda x: x[1].total_return)
        worst_stock = min(all_results.items(), key=lambda x: x[1].total_return)
        
        print(f"\n🏆 表现最佳: {best_stock[0]} (收益率: {best_stock[1].total_return:.2%})")
        print(f"⚠️  表现最差: {worst_stock[0]} (收益率: {worst_stock[1].total_return:.2%})")

def advanced_strategy_test():
    """高级策略测试示例 - 使用动态时间范围"""
    print("\n" + "="*60)
    print("高级策略组合测试")
    print("="*60)
    
    # 获取动态时间范围
    start_date, end_date = get_dynamic_dates(years_back=1.5)
    print(f"时间范围: {start_date} 到 {end_date}")
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加复合策略
    combined_strategy = CombinedStrategy()
    backtester.add_strategy(combined_strategy)
    
    # 运行测试
    symbols_to_test = ["AAPL", "MSFT", "GOOGL"]
    
    for symbol in symbols_to_test:
        print(f"\n测试复合策略在 {symbol} 上的表现...")
        results = backtester.run_backtest(symbol, start_date, end_date, strategy_name="复合策略")
        
        if results and "复合策略" in results:
            metrics = results["复合策略"]['metrics']
            
            print(f"\n📊 {symbol} 复合策略表现:")
            print(f"   总交易次数: {metrics.total_trades}")
            print(f"   胜率: {metrics.win_rate:.2%}")
            print(f"   总收益率: {metrics.total_return:.2%}")
            print(f"   年化收益率: {metrics.annual_return:.2%}")
            print(f"   最大回撤: {metrics.max_drawdown:.2%}")
            print(f"   夏普比率: {metrics.sharpe_ratio:.2f}")
            
            # 分析交易质量
            trades = results["复合策略"]['trades']
            if trades:
                winning_returns = [t.pnl_percent for t in trades if t.pnl_percent > 0]
                losing_returns = [t.pnl_percent for t in trades if t.pnl_percent <= 0]
                
                avg_win = np.mean(winning_returns) if winning_returns else 0
                avg_loss = np.mean(losing_returns) if losing_returns else 0
                
                print(f"   平均盈利: {avg_win:.2%}")
                print(f"   平均亏损: {avg_loss:.2%}")
                if avg_loss != 0:
                    print(f"   盈亏比: {abs(avg_win/avg_loss):.2f}")
                else:
                    print("   盈亏比: N/A")

def parameter_sensitivity_analysis():
    """参数敏感性分析 - 使用动态时间范围"""
    print("\n" + "="*60)
    print("参数敏感性分析示例")
    print("="*60)
    
    # 获取动态时间范围
    start_date, end_date = get_dynamic_dates(years_back=1)
    print(f"时间范围: {start_date} 到 {end_date}")
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加RSI策略
    rsi_strategy = RSIStrategy()
    backtester.add_strategy(rsi_strategy)
    
    symbol = "AAPL"
    
    # 测试不同RSI参数
    print("测试RSI超买超卖参数敏感性...")
    
    oversold_levels = [25, 30, 35]
    overbought_levels = [65, 70, 75]
    
    sensitivity_results = []
    
    for oversold in oversold_levels:
        for overbought in overbought_levels:
            if oversold < overbought:
                # 设置参数
                params = {
                    'oversold_level': oversold,
                    'overbought_level': overbought
                }
                
                # 运行回测
                results = backtester.run_backtest(
                    symbol, start_date, end_date, 
                    strategy_name="RSI策略",
                    **params
                )
                
                if results and "RSI策略" in results:
                    metrics = results["RSI策略"]['metrics']
                    
                    sensitivity_results.append({
                        '超卖水平': oversold,
                        '超买水平': overbought,
                        '交易次数': metrics.total_trades,
                        '胜率': metrics.win_rate,
                        '总收益率': metrics.total_return,
                        '夏普比率': metrics.sharpe_ratio,
                        '最大回撤': metrics.max_drawdown
                    })
    
    # 显示敏感性分析结果
    if sensitivity_results:
        df_sensitivity = pd.DataFrame(sensitivity_results)
        
        print(f"\n📈 RSI参数敏感性分析结果:")
        print(df_sensitivity.to_string())
        
        # 找出最佳参数组合
        best_combo = max(sensitivity_results, key=lambda x: x['总收益率'])
        print(f"\n✅ 最佳参数组合:")
        print(f"   超卖水平: {best_combo['超卖水平']}")
        print(f"   超买水平: {best_combo['超买水平']}")
        print(f"   收益率: {best_combo['总收益率']:.2%}")
        print(f"   胜率: {best_combo['胜率']:.2%}")

def quarterly_analysis():
    """季度分析示例"""
    print("\n" + "="*60)
    print("季度表现分析")
    print("="*60)
    
    # 获取最近四个季度的时间范围
    quarterly_ranges = get_quarterly_dates()
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加策略
    backtester.add_strategy(MovingAverageCrossover())
    
    symbol = "AAPL"
    
    quarterly_results = []
    
    for quarter in quarterly_ranges:
        print(f"\n分析 {quarter['name']}: {quarter['start']} 到 {quarter['end']}")
        
        results = backtester.run_backtest(
            symbol, quarter['start'], quarter['end'], 
            strategy_name="移动平均线交叉"
        )
        
        if results and "移动平均线交叉" in results:
            metrics = results["移动平均线交叉"]['metrics']
            trades = results["移动平均线交叉"]['trades']
            
            quarterly_results.append({
                '季度': quarter['name'],
                '时间段': f"{quarter['start']} 到 {quarter['end']}",
                '交易次数': len(trades),
                '胜率': metrics.win_rate,
                '收益率': metrics.total_return,
                '最大回撤': metrics.max_drawdown
            })
    
    # 显示季度分析结果
    if quarterly_results:
        print(f"\n📅 {symbol} 季度表现分析:")
        for result in quarterly_results:
            print(f"  {result['季度']}: {result['交易次数']}笔交易, "
                  f"收益率: {result['收益率']:.2%}, "
                  f"胜率: {result['胜率']:.2%}, "
                  f"最大回撤: {result['最大回撤']:.2%}")
        
        # 找出最佳和最差季度
        best_quarter = max(quarterly_results, key=lambda x: x['收益率'])
        worst_quarter = min(quarterly_results, key=lambda x: x['收益率'])
        
        print(f"\n🏆 最佳季度: {best_quarter['季度']} (收益率: {best_quarter['收益率']:.2%})")
        print(f"⚠️  最差季度: {worst_quarter['季度']} (收益率: {worst_quarter['收益率']:.2%})")

def real_time_monitoring_example():
    """实时监控示例"""
    print("\n" + "="*60)
    print("实时市场监控示例")
    print("="*60)
    
    # 获取最近30个交易日的范围
    end_date, start_date = get_weekday_range(days_back=30)
    print(f"监控时间范围: {start_date} 到 {end_date}")
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加策略
    backtester.add_strategy(MovingAverageCrossover())
    backtester.add_strategy(RSIStrategy())
    
    # 监控股票列表
    watchlist = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    
    print(f"\n监控股票列表: {', '.join(watchlist)}")
    
    for symbol in watchlist:
        print(f"\n📈 分析 {symbol}:")
        
        try:
            results = backtester.run_backtest(symbol, start_date, end_date)
            
            if results:
                for strategy_name, result in results.items():
                    metrics = result['metrics']
                    trades = result['trades']
                    
                    if trades:
                        # 获取最近一次交易
                        latest_trade = max(trades, key=lambda x: x.exit_date)
                        
                        print(f"  {strategy_name}:")
                        print(f"    累计收益: {metrics.total_return:.2%}")
                        print(f"    近期交易: {latest_trade.pnl_percent:.2%} "
                              f"({latest_trade.exit_date.strftime('%m-%d')})")
                        
                        # 检查是否有最近的买入信号
                        if len(trades) > 0:
                            days_since_last = (datetime.now() - latest_trade.exit_date).days
                            if days_since_last <= 5:
                                print(f"    ⚡ 近期有交易信号 ({days_since_last}天前)")
                    else:
                        print(f"  {strategy_name}: 无交易信号")
        except Exception as e:
            print(f"  {symbol} 分析失败: {e}")

# ============================================================================
# 主程序入口
# ============================================================================

if __name__ == "__main__":
    """
    增强版历史数据分析与回测框架主程序
    
    主要功能：
    1. 策略开发与测试
    2. 参数优化
    3. 多股票分析
    4. 敏感性分析
    5. 结果可视化与导出
    """
    
    print("""
    ███████╗██╗  ██╗██████╗ ███████╗██████╗  ██████╗
    ██╔════╝╚██╗██╔╝██╔══██╗██╔════╝██╔══██╗██╔════╝
    █████╗   ╚███╔╝ ██████╔╝█████╗  ██████╔╝██║     
    ██╔══╝   ██╔██╗ ██╔═══╝ ██╔══╝  ██╔══██╗██║     
    ███████╗██╔╝ ██╗██║     ███████╗██║  ██╗╚██████╗
    ╚══════╝╚═╝  ╚═╝╚═╝     ╚══════╝╚═╝  ╚═╝ ╚═════╝
    
    增强版历史数据分析与回测框架
    """)
    
    print(f"📅 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # 显示可用示例
        print("\n请选择要运行的示例:")
        print("1. 主示例（完整策略测试）")
        print("2. 多股票分析")
        print("3. 高级策略测试")
        print("4. 参数敏感性分析")
        print("5. 季度表现分析")
        print("6. 实时监控示例")
        print("7. 运行所有示例")
        
        choice = input("\n请输入选择 (1-7): ").strip()
        
        if choice == "1":
            main_example()
        elif choice == "2":
            multi_stock_analysis()
        elif choice == "3":
            advanced_strategy_test()
        elif choice == "4":
            parameter_sensitivity_analysis()
        elif choice == "5":
            quarterly_analysis()
        elif choice == "6":
            real_time_monitoring_example()
        elif choice == "7":
            main_example()
            multi_stock_analysis()
            advanced_strategy_test()
            parameter_sensitivity_analysis()
            quarterly_analysis()
            real_time_monitoring_example()
        else:
            print("无效选择，运行主示例...")
            main_example()
        
        print("\n" + "="*60)
        print("✅ 测试完成！")
        print("="*60)
        
        # 提示用户导出结果
        export = input("\n是否导出结果到文件？ (y/n): ").strip().lower()
        if export == 'y':
            # 创建回测引擎并运行一个示例
            backtester = EnhancedBacktester(initial_capital=100000)
            backtester.add_strategy(MovingAverageCrossover())
            start_date, end_date = get_dynamic_dates(years_back=1)
            results = backtester.run_backtest("AAPL", start_date, end_date)
            backtester.export_results()
        
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断执行")
    except Exception as e:
        print(f"\n\n❌ 执行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n感谢使用增强版历史数据分析与回测框架！")
    print("如需进一步分析，请查看生成的结果文件。")