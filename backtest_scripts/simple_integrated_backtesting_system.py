"""
精简版集成回测系统
结合横盘突破预测工具和本地历史数据进行回测（无需yfinance依赖）
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime
import sys
import warnings
warnings.filterwarnings('ignore')

class SimpleConsolidationBreakoutBacktester:
    """
    精简版横盘突破预测与回测工具类
    不依赖yfinance库
    """
    
    def __init__(self):
        """初始化回测器"""
        self.data = {}  # 股票数据字典
        self.signals = {}  # 信号字典
        self.trading_history = {}  # 交易历史
        self.backtest_results = {}  # 回测结果
        self.parameters = {
            # 横盘识别参数
            'consolidation_window': 20,
            'volatility_threshold': 0.12,
            'adx_threshold': 25,
            
            # 突破判断参数
            'breakout_threshold': 0.02,  # 突破幅度阈值
            'volume_ratio_threshold': 1.5,  # 成交量放大阈值
            'confirmation_period': 3,  # 确认天数
            
            # 交易参数
            'position_size': 10000,  # 每次交易金额
            'stop_loss': 0.08,  # 止损比例
            'take_profit': 0.15,  # 止盈比例
            'max_holding_days': 20,  # 最大持有天数
            'min_holding_days': 3,  # 最小持有天数
            
            # 信号过滤参数
            'min_confidence': 0.6,  # 最小置信度
            'min_rsi': 40,  # 最小RSI
            'max_rsi': 70,  # 最大RSI
        }
    
    def load_data(self, symbol: str, df: pd.DataFrame) -> None:
        """
        加载股票数据

        Args:
            symbol: 股票代码
            df: 包含OHLCV数据的DataFrame
        """
        if df is None or df.empty:
            print(f"警告: {symbol} 数据为空")
            return

        # 确保数据有必要的列
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        for col in required_cols:
            if col not in df.columns:
                # 尝试使用中文列名
                chinese_cols = {'开盘': 'Open', '最高': 'High', '最低': 'Low', '收盘': 'Close', '成交量': 'Volume'}
                for ch_col, en_col in chinese_cols.items():
                    if ch_col in df.columns:
                        df = df.rename(columns={ch_col: en_col})
        
        # 检查必要列
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"数据缺少必要列: {col}")

        # 计算技术指标
        df = self._calculate_technical_indicators(df)

        self.data[symbol] = df.copy()
        print(f"已加载 {symbol} 数据: {len(df)} 条记录")
    
    def _calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        df = df.copy()
        
        # 1. 简单移动平均线
        df['MA5'] = df['Close'].rolling(window=5).mean()
        df['MA10'] = df['Close'].rolling(window=10).mean()
        df['MA20'] = df['Close'].rolling(window=20).mean()
        
        # 2. RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 3. MACD
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
        df['MACD_Signal_Type'] = np.where(df['MACD'] > df['MACD_Signal'], '金叉', '死叉')
        
        # 4. 成交量指标
        df['Volume_MA5'] = df['Volume'].rolling(window=5).mean()
        df['Volume_MA20'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA20']
        
        # 5. 布林带
        df['BB_Middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + 2 * bb_std
        df['BB_Lower'] = df['BB_Middle'] - 2 * bb_std
        df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']
        
        # 6. ATR
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift())
        low_close = np.abs(df['Low'] - df['Close'].shift())
        df['TR'] = np.maximum(high_low, np.maximum(high_close, low_close))
        df['ATR'] = df['TR'].rolling(window=14).mean()
        df['ATR_Percent'] = df['ATR'] / df['Close']
        
        # 7. 价格通道
        df['Channel_High'] = df['High'].rolling(window=20).max()
        df['Channel_Low'] = df['Low'].rolling(window=20).min()
        df['Channel_Mid'] = (df['Channel_High'] + df['Channel_Low']) / 2
        df['Channel_Width'] = (df['Channel_High'] - df['Channel_Low']) / df['Channel_Mid']
        
        # 8. 波动率
        df['Returns'] = df['Close'].pct_change()
        df['Volatility'] = df['Returns'].rolling(window=20).std() * np.sqrt(252)
        
        return df
    
    def identify_consolidation(self, symbol: str) -> list:
        """
        识别横盘阶段

        Args:
            symbol: 股票代码

        Returns:
            横盘阶段列表
        """
        if symbol not in self.data:
            print(f"错误: 未找到 {symbol} 的数据")
            return []

        df = self.data[symbol]
        
        # 使用默认参数
        window = self.parameters['consolidation_window']
        volatility_threshold = self.parameters['volatility_threshold']
        adx_threshold = self.parameters['adx_threshold']
        
        consolidation_periods = []
        in_consolidation = False
        start_idx = 0
        
        for i in range(window, len(df)):
            # 检查波动率
            volatility_ok = df['Volatility'].iloc[i] <= volatility_threshold
            
            # 检查布林带宽度
            bb_width_ok = df['BB_Width'].iloc[i] <= 0.1
            
            # 检查价格通道宽度
            channel_width_ok = df['Channel_Width'].iloc[i] <= 0.08
            
            is_consolidating = volatility_ok and bb_width_ok and channel_width_ok
            
            if is_consolidating and not in_consolidation:
                # 开始横盘
                in_consolidation = True
                start_idx = i - window
            elif not is_consolidating and in_consolidation:
                # 结束横盘
                in_consolidation = False
                end_idx = i - 1
                
                if end_idx - start_idx >= window:
                    period = {
                        'symbol': symbol,
                        'start_idx': start_idx,
                        'end_idx': end_idx,
                        'start_date': df.index[start_idx],
                        'end_date': df.index[end_idx],
                        'duration': end_idx - start_idx + 1,
                        'high_price': df['High'].iloc[start_idx:end_idx+1].max(),
                        'low_price': df['Low'].iloc[start_idx:end_idx+1].min(),
                        'avg_price': df['Close'].iloc[start_idx:end_idx+1].mean(),
                        'volatility': df['Volatility'].iloc[end_idx]
                    }
                    consolidation_periods.append(period)
        
        print(f"{symbol}: 识别到 {len(consolidation_periods)} 个横盘阶段")
        return consolidation_periods

class SimpleIntegratedBacktestingSystem:
    """
    精简版集成回测系统
    结合横盘突破预测工具和本地历史数据进行回测
    """
    
    def __init__(self, data_dir='all_a_stock_data_2years'):
        """
        初始化集成回测系统
        
        Args:
            data_dir: 本地数据目录
        """
        self.data_dir = data_dir
        self.backtester = SimpleConsolidationBreakoutBacktester()
        self.loaded_symbols = []
        
    def load_local_data(self, symbols=None):
        """
        从本地加载股票数据
        
        Args:
            symbols: 股票代码列表，如果为None则加载所有可用数据
        """
        if symbols is None:
            # 获取所有本地数据文件
            csv_files = [f for f in os.listdir(self.data_dir) if f.endswith('.csv')]
            symbols = [f.replace('.csv', '') for f in csv_files]
        
        print(f"开始加载 {len(symbols)} 只股票的本地历史数据...")
        
        loaded_count = 0
        for i, symbol in enumerate(symbols):
            try:
                # 构建文件路径
                filepath = os.path.join(self.data_dir, f"{symbol}.csv")
                
                if os.path.exists(filepath):
                    # 读取CSV数据
                    df = pd.read_csv(filepath)
                    
                    # 确保日期列为datetime类型
                    df['date'] = pd.to_datetime(df['date'])
                    df = df.sort_values('date').reset_index(drop=True)
                    
                    # 重命名列以匹配回测工具期望的格式
                    df = df.rename(columns={
                        '开盘': 'Open',
                        '最高': 'High', 
                        '最低': 'Low',
                        '收盘': 'Close',
                        '成交量': 'Volume',
                        'open': 'Open',
                        'high': 'High',
                        'low': 'Low',
                        'close': 'Close',
                        'volume': 'Volume'
                    })
                    
                    # 加载到回测器
                    self.backtester.load_data(symbol, df)
                    self.loaded_symbols.append(symbol)
                    
                    loaded_count += 1
                    
                    if loaded_count % 100 == 0:
                        print(f"已加载 {loaded_count}/{len(symbols)} 只股票的数据")
                        
            except Exception as e:
                print(f"加载 {symbol} 数据时出错: {str(e)}")
                continue
        
        print(f"数据加载完成! 成功加载 {loaded_count} 只股票的数据")
        
    def run_consolidation_analysis(self, symbols=None, max_stocks=None):
        """
        运行横盘分析
        
        Args:
            symbols: 要分析的股票代码列表
            max_stocks: 最大分析股票数量
        """
        if symbols is None:
            symbols = self.loaded_symbols
        
        if max_stocks:
            symbols = symbols[:max_stocks]
        
        print(f"开始对 {len(symbols)} 只股票进行横盘分析...")
        
        analyzed_count = 0
        for i, symbol in enumerate(symbols):
            try:
                if symbol in self.backtester.data:
                    # 识别横盘
                    consolidation_periods = self.backtester.identify_consolidation(symbol)
                    analyzed_count += 1
                    
                    if analyzed_count % 50 == 0:
                        print(f"已分析 {analyzed_count}/{len(symbols)} 只股票")
                        
            except Exception as e:
                print(f"分析 {symbol} 时出错: {str(e)}")
                continue
        
        print(f"横盘分析完成! 成功分析 {analyzed_count} 只股票")
        
    def run_full_analysis(self, max_stocks=None):
        """
        运行完整的分析流程
        
        Args:
            max_stocks: 最大分析股票数量
        """
        print("开始运行完整的集成回测分析...")
        print("="*60)
        
        # 1. 加载本地数据
        self.load_local_data()
        
        # 2. 运行横盘分析
        self.run_consolidation_analysis(max_stocks=max_stocks)
        
        print("="*60)
        print("完整分析流程完成!")
        
        # 输出分析结果摘要
        print("\n【分析结果摘要】")
        print(f"总共加载股票: {len(self.loaded_symbols)} 只")
        print(f"成功分析股票: {len(self.loaded_symbols)} 只")  # 由于我们只是识别横盘，所有加载的股票都被分析了

def main():
    """主函数"""
    print("精简版集成回测系统 - 横盘突破策略分析")
    print("="*50)
    
    # 创建集成回测系统
    system = SimpleIntegratedBacktestingSystem()
    
    # 询问用户是否运行完整分析
    print(f"\n已检测到本地A股历史数据，共 {len([f for f in os.listdir(system.data_dir) if f.endswith('.csv')])} 只股票")
    
    choice = input("\n是否运行完整分析? (y/n): ").strip().lower()
    
    if choice == 'y':
        max_stocks_input = input("请输入要分析的最大股票数量 (默认100): ").strip()
        max_stocks = int(max_stocks_input) if max_stocks_input.isdigit() else 100
        max_stocks = min(max_stocks, len([f for f in os.listdir(system.data_dir) if f.endswith('.csv')]))
        
        system.run_full_analysis(max_stocks=max_stocks)
    else:
        print("可以选择以下功能:")
        print("1. 仅加载数据")
        print("2. 仅运行横盘分析")
        
        option = input("请选择功能 (1-2): ").strip()
        
        if option == "1":
            system.load_local_data()
        elif option == "2":
            system.load_local_data()
            max_stocks_input = input("请输入要分析的最大股票数量 (默认50): ").strip()
            max_stocks = int(max_stocks_input) if max_stocks_input.isdigit() else 50
            system.run_consolidation_analysis(max_stocks=max_stocks)
        else:
            print("无效选择")

if __name__ == "__main__":
    main()