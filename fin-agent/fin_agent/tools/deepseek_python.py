"""
高性能MACD多策略回测系统
支持：严格/中等/宽松三种策略，批量回测，性能优化
版本：v3.0
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
import warnings
from datetime import datetime, timedelta
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import time
warnings.filterwarnings('ignore')


@dataclass
class TradeRecord:
    """交易记录数据类"""
    stock_code: str
    entry_date: datetime
    exit_date: datetime
    entry_price: float
    exit_price: float
    shares: float
    position_value: float
    profit_pct: float
    profit_amount: float
    signal_score: float
    signal_strength: str
    strategy: str
    reason: str


@dataclass
class StrategyConfig:
    """策略配置数据类"""
    name: str
    description: str
    # 涨停过滤
    limit_up_threshold: float = 0.095
    limit_up_days: int = 1
    filter_limit_up: bool = True
    # 金叉要求
    min_cross_gap: float = 0.02
    max_cross_gap: float = 0.15
    golden_cross_age: int = 3
    # 上涨空间
    min_upside_potential: float = 0.05
    resistance_distance: float = 0.08
    # 成交量
    volume_ratio_min: float = 1.2
    volume_ratio_optimal: float = 1.5
    volume_ratio_max: float = 3.0
    # 价格要求
    min_price_change: float = 0.00
    max_price_change: float = 0.10
    # 均线要求
    require_above_ma5: bool = True
    require_above_ma10: bool = False
    require_above_ma20: bool = False
    # 评分阈值
    score_strong_buy: float = 7.0
    score_buy: float = 5.5
    score_show: float = 4.0
    # 仓位管理
    position_strong_buy: float = 0.6
    position_buy: float = 0.4
    position_neutral: float = 0.1
    # 风险管理
    stop_loss_pct: float = 0.05
    take_profit_pct: float = 0.15
    max_holding_days: int = 20
    # 回测参数
    initial_capital: float = 100000.0
    transaction_cost: float = 0.001  # 交易成本0.1%


class MACDMultiStrategyBacktest:
    """
    高性能MACD多策略回测系统
    特点：
    1. 支持三种策略级别
    2. 高性能向量化计算
    3. 批量股票回测
    4. 详细的绩效分析
    5. 并行处理支持
    """
    
    def __init__(self, config: Union[str, StrategyConfig] = 'MODERATE'):
        """
        初始化回测系统
        
        参数:
        config: 策略配置，可以是 'STRICT'/'MODERATE'/'LOOSE' 或 StrategyConfig 对象
        """
        # 预设策略配置
        self._init_preset_configs()
        
        # 设置当前策略
        if isinstance(config, str):
            if config in self.preset_configs:
                self.config = self.preset_configs[config]
            else:
                print(f"警告: 预设配置 '{config}' 不存在，使用 'MODERATE'")
                self.config = self.preset_configs['MODERATE']
        elif isinstance(config, StrategyConfig):
            self.config = config
        else:
            raise ValueError("config 必须是字符串或 StrategyConfig 对象")
        
        # 初始化状态
        self.data_cache = {}
        self.results = {}
        self.trades = []
        self.performance_metrics = {}
        
        # 性能统计
        self.performance_stats = {
            'calc_time': 0,
            'backtest_time': 0,
            'signals_found': 0
        }
    
    def _init_preset_configs(self):
        """初始化预设策略配置"""
        # 严格策略
        self.preset_configs = {
            'STRICT': StrategyConfig(
                name='STRICT',
                description='严格策略 - 高质量信号，数量少，胜率高',
                limit_up_threshold=0.095,
                limit_up_days=1,
                filter_limit_up=True,
                min_cross_gap=0.03,
                max_cross_gap=0.10,
                golden_cross_age=2,
                min_upside_potential=0.08,
                resistance_distance=0.12,
                volume_ratio_min=1.5,
                volume_ratio_optimal=2.0,
                score_strong_buy=8.0,
                score_buy=6.5,
                score_show=5.0,
                stop_loss_pct=0.03,
                take_profit_pct=0.10,
                max_holding_days=15
            ),
            # 中等策略
            'MODERATE': StrategyConfig(
                name='MODERATE',
                description='中等策略 - 平衡质量与数量，推荐使用',
                limit_up_threshold=0.095,
                limit_up_days=2,
                filter_limit_up=True,
                min_cross_gap=0.02,
                max_cross_gap=0.15,
                golden_cross_age=3,
                min_upside_potential=0.05,
                resistance_distance=0.08,
                volume_ratio_min=1.2,
                volume_ratio_optimal=1.5,
                score_strong_buy=7.0,
                score_buy=5.5,
                score_show=4.0,
                stop_loss_pct=0.05,
                take_profit_pct=0.15,
                max_holding_days=20
            ),
            # 宽松策略
            'LOOSE': StrategyConfig(
                name='LOOSE',
                description='宽松策略 - 高信号发现率，适合震荡市',
                limit_up_threshold=0.10,
                limit_up_days=3,
                filter_limit_up=False,
                min_cross_gap=0.01,
                max_cross_gap=0.20,
                golden_cross_age=5,
                min_upside_potential=0.03,
                resistance_distance=0.05,
                volume_ratio_min=0.8,
                volume_ratio_optimal=1.2,
                score_strong_buy=6.0,
                score_buy=4.0,
                score_show=3.0,
                stop_loss_pct=0.08,
                take_profit_pct=0.20,
                max_holding_days=30
            )
        }
    
    def switch_strategy(self, strategy_name: str) -> None:
        """切换策略"""
        if strategy_name not in self.preset_configs:
            raise ValueError(f"策略 '{strategy_name}' 不存在，可选: {list(self.preset_configs.keys())}")
        
        self.config = self.preset_configs[strategy_name]
        print(f"策略已切换为: {self.config.name} - {self.config.description}")
    
    # ==================== 高性能指标计算 ====================
    
    def calculate_indicators_vectorized(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        向量化计算所有技术指标
        
        参数:
        df: 包含OHLCV的DataFrame
        
        返回:
        包含所有指标的DataFrame
        """
        start_time = time.time()
        
        # 复制数据
        data = df.copy()
        
        # 1. 基础指标
        data['pct_change'] = data['close'].pct_change()
        data['is_limit_up'] = data['pct_change'] >= self.config.limit_up_threshold
        
        # 2. MACD指标（向量化计算）
        data['EMA_fast'] = data['close'].ewm(span=12, adjust=False).mean()
        data['EMA_slow'] = data['close'].ewm(span=26, adjust=False).mean()
        data['DIFF'] = data['EMA_fast'] - data['EMA_slow']
        data['DEA'] = data['DIFF'].ewm(span=9, adjust=False).mean()
        data['MACD_hist'] = data['DIFF'] - data['DEA']
        
        # 3. 均线系统
        data['MA5'] = data['close'].rolling(window=5).mean()
        data['MA10'] = data['close'].rolling(window=10).mean()
        data['MA20'] = data['close'].rolling(window=20).mean()
        data['MA60'] = data['close'].rolling(window=60).mean()
        
        # 4. 成交量指标
        data['Volume_MA5'] = data['volume'].rolling(window=5).mean()
        data['volume_ratio'] = data['volume'] / data['Volume_MA5']
        
        # 5. 支撑阻力
        data['resistance_20'] = data['high'].rolling(window=20).max()
        data['support_20'] = data['low'].rolling(window=20).min()
        data['upside_potential'] = (data['resistance_20'] - data['close']) / data['close']
        
        # 6. 波动率指标
        data['daily_range'] = (data['high'] - data['low']) / data['close']
        
        # 7. 金叉检测（向量化）
        data['is_golden_cross'] = (data['DIFF'] > data['DEA']) & (data['DIFF'].shift(1) <= data['DEA'].shift(1))
        data['is_death_cross'] = (data['DIFF'] < data['DEA']) & (data['DIFF'].shift(1) >= data['DEA'].shift(1))
        data['cross_gap'] = data['DIFF'] - data['DEA']
        
        # 计算时间
        calc_time = time.time() - start_time
        self.performance_stats['calc_time'] += calc_time
        
        return data
    
    def detect_signals_vectorized(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        向量化检测MACD信号
        
        参数:
        data: 包含指标的DataFrame
        
        返回:
        信号DataFrame
        """
        # 筛选金叉信号
        golden_cross_mask = data['is_golden_cross'] == True
        if not golden_cross_mask.any():
            return pd.DataFrame()
        
        # 获取金叉信号
        signals = data[golden_cross_mask].copy()
        
        # 计算信号质量评分
        signals = self._score_signals_vectorized(signals)
        
        # 筛选符合策略要求的信号
        filtered_signals = self._filter_signals_vectorized(signals)
        
        # 记录信号数量
        self.performance_stats['signals_found'] += len(filtered_signals)
        
        return filtered_signals
    
    def _score_signals_vectorized(self, signals: pd.DataFrame) -> pd.DataFrame:
        """向量化计算信号评分"""
        # 基础评分
        signals['base_score'] = 5.0
        
        # 1. 位置评分
        position_mask = (signals['DIFF'] > 0) & (signals['DEA'] > 0)
        signals.loc[position_mask, 'position_score'] = 2.0
        signals.loc[~position_mask, 'position_score'] = 1.0
        
        # 2. 金叉质量评分
        gap_mask_good = (signals['cross_gap'] >= self.config.min_cross_gap) & \
                       (signals['cross_gap'] <= self.config.max_cross_gap)
        gap_mask_small = signals['cross_gap'] < self.config.min_cross_gap
        
        signals.loc[gap_mask_good, 'cross_score'] = 2.0
        signals.loc[gap_mask_small, 'cross_score'] = 1.0
        signals.loc[~gap_mask_good & ~gap_mask_small, 'cross_score'] = 0.5
        
        # 3. 成交量评分
        vol_mask_optimal = signals['volume_ratio'] >= self.config.volume_ratio_optimal
        vol_mask_good = signals['volume_ratio'] >= self.config.volume_ratio_min
        
        signals.loc[vol_mask_optimal, 'volume_score'] = 2.0
        signals.loc[~vol_mask_optimal & vol_mask_good, 'volume_score'] = 1.5
        signals.loc[~vol_mask_good, 'volume_score'] = 1.0
        
        # 4. 上涨空间评分
        upside_mask_good = signals['upside_potential'] >= self.config.resistance_distance
        upside_mask_ok = signals['upside_potential'] >= self.config.min_upside_potential
        
        signals.loc[upside_mask_good, 'upside_score'] = 2.0
        signals.loc[~upside_mask_good & upside_mask_ok, 'upside_score'] = 1.5
        signals.loc[~upside_mask_ok, 'upside_score'] = 1.0
        
        # 5. 价格行为评分
        price_change_mask = (signals['pct_change'] >= 0.01) & (signals['pct_change'] <= 0.05)
        signals.loc[price_change_mask, 'price_score'] = 2.0
        signals.loc[~price_change_mask, 'price_score'] = 1.0
        
        # 涨停股扣分
        if self.config.filter_limit_up:
            limit_up_mask = signals['is_limit_up'] == True
            signals.loc[limit_up_mask, 'limit_up_penalty'] = -3.0
        
        # 计算总分
        signals['total_score'] = (
            signals['base_score'] +
            signals['position_score'] * 0.2 +
            signals['cross_score'] * 0.25 +
            signals['volume_score'] * 0.15 +
            signals['upside_score'] * 0.15 +
            signals['price_score'] * 0.15
        )
        
        # 涨停股扣分
        if self.config.filter_limit_up:
            signals.loc[limit_up_mask, 'total_score'] += signals['limit_up_penalty']
        
        # 限制分数范围
        signals['total_score'] = signals['total_score'].clip(0, 10)
        
        # 确定信号强度
        signals['signal_strength'] = 'NEUTRAL'
        signals.loc[signals['total_score'] >= self.config.score_strong_buy, 'signal_strength'] = 'STRONG_BUY'
        signals.loc[(signals['total_score'] >= self.config.score_buy) & 
                   (signals['total_score'] < self.config.score_strong_buy), 'signal_strength'] = 'BUY'
        
        return signals
    
    def _filter_signals_vectorized(self, signals: pd.DataFrame) -> pd.DataFrame:
        """向量化筛选信号"""
        # 基础筛选条件
        mask = pd.Series(True, index=signals.index)
        
        # 1. 评分要求
        mask &= signals['total_score'] >= self.config.score_show
        
        # 2. 涨停过滤
        if self.config.filter_limit_up:
            mask &= signals['is_limit_up'] == False
        
        # 3. 上涨空间要求
        mask &= signals['upside_potential'] >= self.config.min_upside_potential
        
        # 4. 成交量要求
        mask &= signals['volume_ratio'] >= self.config.volume_ratio_min
        
        # 5. 金叉开口要求
        mask &= signals['cross_gap'] >= self.config.min_cross_gap
        
        # 6. 均线要求
        if self.config.require_above_ma5:
            mask &= signals['close'] > signals['MA5']
        if self.config.require_above_ma10:
            mask &= signals['close'] > signals['MA10']
        if self.config.require_above_ma20:
            mask &= signals['close'] > signals['MA20']
        
        # 应用筛选
        filtered = signals[mask].copy()
        
        # 添加额外信息
        filtered['signal_date'] = filtered.index
        filtered['signal_type'] = 'GOLDEN_CROSS'
        
        return filtered
    
    # ==================== 高性能回测引擎 ====================
    
    def run_backtest_single(self, df: pd.DataFrame, stock_code: str = 'TEST') -> Dict[str, Any]:
        """
        单只股票回测
        
        参数:
        df: 股票数据
        stock_code: 股票代码
        
        返回:
        回测结果字典
        """
        start_time = time.time()
        
        # 计算指标
        data = self.calculate_indicators_vectorized(df)
        
        # 检测信号
        signals = self.detect_signals_vectorized(data)
        
        if signals.empty:
            return {
                'stock_code': stock_code,
                'trades': [],
                'equity_curve': pd.DataFrame(),
                'metrics': {},
                'signals_found': 0
            }
        
        # 执行回测
        trades, equity_curve = self._execute_backtest_vectorized(
            data, signals, stock_code
        )
        
        # 计算绩效指标
        metrics = self._calculate_performance_metrics(trades, equity_curve)
        
        # 更新性能统计
        backtest_time = time.time() - start_time
        self.performance_stats['backtest_time'] += backtest_time
        
        return {
            'stock_code': stock_code,
            'trades': trades,
            'equity_curve': equity_curve,
            'metrics': metrics,
            'signals_found': len(signals)
        }
    
    def _execute_backtest_vectorized(self, data: pd.DataFrame, 
                                   signals: pd.DataFrame,
                                   stock_code: str) -> Tuple[List[TradeRecord], pd.DataFrame]:
        """向量化执行回测"""
        trades = []
        equity_curve = []
        
        # 初始资金
        capital = self.config.initial_capital
        current_position = 0.0
        entry_price = 0.0
        entry_date = None
        shares = 0.0
        
        # 按日期迭代
        for date_idx in range(len(data)):
            current_date = data.index[date_idx]
            current_price = data['close'].iloc[date_idx]
            
            # 检查是否有信号
            signal_today = signals[signals.index == current_date]
            
            # 如果空仓且有信号
            if current_position == 0 and not signal_today.empty:
                signal = signal_today.iloc[0]
                
                # 确定仓位大小
                if signal['signal_strength'] == 'STRONG_BUY':
                    position_pct = self.config.position_strong_buy
                elif signal['signal_strength'] == 'BUY':
                    position_pct = self.config.position_buy
                else:
                    position_pct = self.config.position_neutral
                
                # 计算购买数量
                position_value = capital * position_pct
                shares = position_value / current_price
                
                # 记录交易
                entry_price = current_price
                entry_date = current_date
                current_position = position_value
                capital -= position_value
                
                trade_reason = f"MACD金叉，评分:{signal['total_score']:.1f}"
            
            # 如果有持仓
            elif current_position > 0:
                # 计算当前持仓价值
                current_value = shares * current_price
                
                # 检查止损
                stop_loss_price = entry_price * (1 - self.config.stop_loss_pct)
                if current_price <= stop_loss_price:
                    # 止损平仓
                    profit_pct = (current_price - entry_price) / entry_price
                    profit_amount = current_value - (shares * entry_price)
                    
                    trade = TradeRecord(
                        stock_code=stock_code,
                        entry_date=entry_date,
                        exit_date=current_date,
                        entry_price=entry_price,
                        exit_price=current_price,
                        shares=shares,
                        position_value=current_value,
                        profit_pct=profit_pct,
                        profit_amount=profit_amount,
                        signal_score=0,  # 可以从信号中获取，这里简化
                        signal_strength='N/A',
                        strategy=self.config.name,
                        reason='止损'
                    )
                    trades.append(trade)
                    
                    # 更新资金
                    capital += current_value
                    current_position = 0
                    entry_date = None
                
                # 检查止盈
                take_profit_price = entry_price * (1 + self.config.take_profit_pct)
                if current_price >= take_profit_price:
                    # 止盈平仓
                    profit_pct = (current_price - entry_price) / entry_price
                    profit_amount = current_value - (shares * entry_price)
                    
                    trade = TradeRecord(
                        stock_code=stock_code,
                        entry_date=entry_date,
                        exit_date=current_date,
                        entry_price=entry_price,
                        exit_price=current_price,
                        shares=shares,
                        position_value=current_value,
                        profit_pct=profit_pct,
                        profit_amount=profit_amount,
                        signal_score=0,
                        signal_strength='N/A',
                        strategy=self.config.name,
                        reason='止盈'
                    )
                    trades.append(trade)
                    
                    # 更新资金
                    capital += current_value
                    current_position = 0
                    entry_date = None
                
                # 检查持有时间
                elif entry_date and (current_date - entry_date).days >= self.config.max_holding_days:
                    # 超时平仓
                    profit_pct = (current_price - entry_price) / entry_price
                    profit_amount = current_value - (shares * entry_price)
                    
                    trade = TradeRecord(
                        stock_code=stock_code,
                        entry_date=entry_date,
                        exit_date=current_date,
                        entry_price=entry_price,
                        exit_price=current_price,
                        shares=shares,
                        position_value=current_value,
                        profit_pct=profit_pct,
                        profit_amount=profit_amount,
                        signal_score=0,
                        signal_strength='N/A',
                        strategy=self.config.name,
                        reason='超时'
                    )
                    trades.append(trade)
                    
                    # 更新资金
                    capital += current_value
                    current_position = 0
                    entry_date = None
            
            # 记录权益曲线
            total_equity = capital + current_position
            equity_curve.append({
                'date': current_date,
                'equity': total_equity,
                'capital': capital,
                'position_value': current_position
            })
        
        # 如果有未平仓的头寸，在最后一天平仓
        if current_position > 0:
            last_date = data.index[-1]
            last_price = data['close'].iloc[-1]
            current_value = shares * last_price
            
            profit_pct = (last_price - entry_price) / entry_price
            profit_amount = current_value - (shares * entry_price)
            
            trade = TradeRecord(
                stock_code=stock_code,
                entry_date=entry_date,
                exit_date=last_date,
                entry_price=entry_price,
                exit_price=last_price,
                shares=shares,
                position_value=current_value,
                profit_pct=profit_pct,
                profit_amount=profit_amount,
                signal_score=0,
                signal_strength='N/A',
                strategy=self.config.name,
                reason='最后平仓'
            )
            trades.append(trade)
            
            capital += current_value
        
        # 转换为DataFrame
        equity_df = pd.DataFrame(equity_curve)
        
        return trades, equity_df
    
    # ==================== 批量回测（并行处理） ====================
    
    def run_backtest_batch(self, stocks_data: Dict[str, pd.DataFrame], 
                          parallel: bool = False,
                          max_workers: int = 4) -> Dict[str, Any]:
        """
        批量回测多只股票
        
        参数:
        stocks_data: 字典，键为股票代码，值为DataFrame
        parallel: 是否启用并行处理
        max_workers: 并行工作进程数
        
        返回:
        批量回测结果
        """
        start_time = time.time()
        
        if parallel and len(stocks_data) > 1:
            results = self._run_backtest_parallel(stocks_data, max_workers)
        else:
            results = {}
            for stock_code, df in stocks_data.items():
                print(f"正在回测: {stock_code}")
                result = self.run_backtest_single(df, stock_code)
                results[stock_code] = result
        
        # 汇总结果
        summary = self._summarize_batch_results(results)
        
        total_time = time.time() - start_time
        print(f"批量回测完成，耗时: {total_time:.2f}秒")
        print(f"共分析 {len(stocks_data)} 只股票，发现 {summary['total_signals']} 个信号")
        
        self.results = results
        return summary
    
    def _run_backtest_parallel(self, stocks_data: Dict[str, pd.DataFrame], 
                              max_workers: int = 4) -> Dict[str, Any]:
        """并行回测"""
        results = {}
        
        # 使用ThreadPoolExecutor进行I/O密集型任务
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交任务
            future_to_stock = {}
            for stock_code, df in stocks_data.items():
                future = executor.submit(self.run_backtest_single, df.copy(), stock_code)
                future_to_stock[future] = stock_code
            
            # 收集结果
            for future in future_to_stock:
                stock_code = future_to_stock[future]
                try:
                    result = future.result()
                    results[stock_code] = result
                    print(f"✓ {stock_code}: {result['signals_found']}个信号")
                except Exception as e:
                    print(f"✗ {stock_code}: 回测失败 - {str(e)}")
        
        return results
    
    def _summarize_batch_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """汇总批量回测结果"""
        all_trades = []
        all_equity_curves = []
        
        # 合并所有交易和权益曲线
        for stock_code, result in results.items():
            all_trades.extend(result['trades'])
            
            if not result['equity_curve'].empty:
                equity_df = result['equity_curve'].copy()
                equity_df['stock_code'] = stock_code
                all_equity_curves.append(equity_df)
        
        # 计算总体绩效
        if all_trades:
            trades_df = pd.DataFrame([asdict(t) for t in all_trades])
            total_metrics = self._calculate_portfolio_metrics(trades_df)
        else:
            total_metrics = {}
        
        # 计算总信号数
        total_signals = sum(r['signals_found'] for r in results.values())
        
        return {
            'total_stocks': len(results),
            'total_trades': len(all_trades),
            'total_signals': total_signals,
            'portfolio_metrics': total_metrics,
            'individual_results': results
        }
    
    # ==================== 绩效分析 ====================
    
    def _calculate_performance_metrics(self, trades: List[TradeRecord], 
                                     equity_curve: pd.DataFrame) -> Dict[str, float]:
        """计算绩效指标"""
        if not trades or equity_curve.empty:
            return {}
        
        # 转换为DataFrame
        trades_df = pd.DataFrame([asdict(t) for t in trades])
        equity_series = equity_curve.set_index('date')['equity']
        
        # 基础指标
        total_trades = len(trades_df)
        
        if total_trades == 0:
            return {}
        
        # 1. 胜率
        winning_trades = len(trades_df[trades_df['profit_pct'] > 0])
        win_rate = winning_trades / total_trades * 100
        
        # 2. 平均收益率
        avg_return = trades_df['profit_pct'].mean() * 100
        
        # 3. 总收益率
        initial_equity = equity_series.iloc[0]
        final_equity = equity_series.iloc[-1]
        total_return = (final_equity / initial_equity - 1) * 100
        
        # 4. 年化收益率（假设252个交易日）
        if len(equity_series) > 1:
            years = len(equity_series) / 252
            annual_return = (final_equity / initial_equity) ** (1 / max(years, 0.1)) - 1
            annual_return_pct = annual_return * 100
        else:
            annual_return_pct = 0
        
        # 5. 最大回撤
        cumulative_max = equity_series.cummax()
        drawdown = (equity_series - cumulative_max) / cumulative_max
        max_drawdown = drawdown.min() * 100 if len(drawdown) > 0 else 0
        
        # 6. 夏普比率（简化版）
        returns = equity_series.pct_change().dropna()
        if len(returns) > 0 and returns.std() > 0:
            sharpe_ratio = np.sqrt(252) * returns.mean() / returns.std()
        else:
            sharpe_ratio = 0
        
        # 7. 盈亏比
        if winning_trades > 0:
            avg_win = trades_df[trades_df['profit_pct'] > 0]['profit_pct'].mean()
            avg_loss = abs(trades_df[trades_df['profit_pct'] < 0]['profit_pct'].mean())
            if avg_loss > 0:
                profit_loss_ratio = avg_win / avg_loss
            else:
                profit_loss_ratio = float('inf')
        else:
            profit_loss_ratio = 0
        
        return {
            '总交易次数': total_trades,
            '胜率_%': round(win_rate, 2),
            '平均收益率_%': round(avg_return, 2),
            '总收益率_%': round(total_return, 2),
            '年化收益率_%': round(annual_return_pct, 2),
            '最大回撤_%': round(max_drawdown, 2),
            '夏普比率': round(sharpe_ratio, 2),
            '盈亏比': round(profit_loss_ratio, 2)
        }
    
    def _calculate_portfolio_metrics(self, trades_df: pd.DataFrame) -> Dict[str, float]:
        """计算组合绩效指标"""
        if trades_df.empty:
            return {}
        
        # 1. 总交易次数
        total_trades = len(trades_df)
        
        # 2. 胜率
        winning_trades = len(trades_df[trades_df['profit_pct'] > 0])
        win_rate = winning_trades / total_trades * 100
        
        # 3. 平均收益率
        avg_return = trades_df['profit_pct'].mean() * 100
        
        # 4. 总收益金额
        total_profit = trades_df['profit_amount'].sum()
        
        # 5. 盈亏比
        if winning_trades > 0:
            avg_win = trades_df[trades_df['profit_pct'] > 0]['profit_pct'].mean()
            avg_loss = abs(trades_df[trades_df['profit_pct'] < 0]['profit_pct'].mean())
            if avg_loss > 0:
                profit_loss_ratio = avg_win / avg_loss
            else:
                profit_loss_ratio = float('inf')
        else:
            profit_loss_ratio = 0
        
        return {
            '组合总交易次数': total_trades,
            '组合胜率_%': round(win_rate, 2),
            '组合平均收益率_%': round(avg_return, 2),
            '组合总收益': round(total_profit, 2),
            '组合盈亏比': round(profit_loss_ratio, 2)
        }
    
    # ==================== 结果展示 ====================
    
    def print_performance_report(self, results: Dict[str, Any] = None):
        """打印绩效报告"""
        if results is None:
            results = self.results
        
        print("\n" + "="*80)
        print(f"MACD策略回测绩效报告 - {self.config.name}")
        print("="*80)
        
        # 策略配置摘要
        print("\n策略配置:")
        print(f"  名称: {self.config.name}")
        print(f"  描述: {self.config.description}")
        print(f"  涨停过滤: {'是' if self.config.filter_limit_up else '否'}")
        print(f"  最小上涨空间: {self.config.min_upside_potential*100:.1f}%")
        print(f"  最小量比: {self.config.volume_ratio_min:.1f}")
        print(f"  止损: {self.config.stop_loss_pct*100:.1f}%")
        print(f"  止盈: {self.config.take_profit_pct*100:.1f}%")
        
        # 批量回测汇总
        if 'total_stocks' in results:
            print(f"\n批量回测汇总:")
            print(f"  分析股票数: {results['total_stocks']}")
            print(f"  总信号数: {results['total_signals']}")
            print(f"  总交易次数: {results['total_trades']}")
            
            # 组合绩效
            if 'portfolio_metrics' in results and results['portfolio_metrics']:
                print("\n组合绩效:")
                for key, value in results['portfolio_metrics'].items():
                    print(f"  {key}: {value}")
        
        # 单只股票绩效
        elif len(results) == 1:
            stock_code = list(results.keys())[0]
            metrics = results[stock_code]['metrics']
            
            print(f"\n股票 {stock_code} 绩效:")
            for key, value in metrics.items():
                print(f"  {key}: {value}")
        
        # 性能统计
        print(f"\n性能统计:")
        print(f"  指标计算时间: {self.performance_stats['calc_time']:.2f}秒")
        print(f"  回测执行时间: {self.performance_stats['backtest_time']:.2f}秒")
        print(f"  总信号数: {self.performance_stats['signals_found']}")
        
        print("="*80)
    
    def get_trades_dataframe(self) -> pd.DataFrame:
        """获取所有交易的DataFrame"""
        all_trades = []
        
        for stock_code, result in self.results.items():
            for trade in result['trades']:
                all_trades.append(asdict(trade))
        
        if all_trades:
            return pd.DataFrame(all_trades)
        else:
            return pd.DataFrame()
    
    def get_top_performing_stocks(self, top_n: int = 10) -> pd.DataFrame:
        """获取表现最佳的股票"""
        performance_data = []
        
        for stock_code, result in self.results.items():
            metrics = result['metrics']
            if metrics:
                performance_data.append({
                    'stock_code': stock_code,
                    '总收益率_%': metrics.get('总收益率_%', 0),
                    '胜率_%': metrics.get('胜率_%', 0),
                    '交易次数': metrics.get('总交易次数', 0),
                    '信号数': result['signals_found']
                })
        
        if performance_data:
            df = pd.DataFrame(performance_data)
            df = df.sort_values('总收益率_%', ascending=False)
            return df.head(top_n)
        else:
            return pd.DataFrame()
    
    # ==================== 多策略比较 ====================
    
    def compare_strategies(self, df: pd.DataFrame, 
                          strategies: List[str] = None) -> pd.DataFrame:
        """
        比较不同策略在同一股票上的表现
        
        参数:
        df: 股票数据
        strategies: 策略列表，默认为所有预设策略
        
        返回:
        策略比较结果
        """
        if strategies is None:
            strategies = ['STRICT', 'MODERATE', 'LOOSE']
        
        comparison_results = []
        original_config = self.config
        
        for strategy_name in strategies:
            if strategy_name not in self.preset_configs:
                continue
            
            # 切换策略
            self.config = self.preset_configs[strategy_name]
            
            # 运行回测
            result = self.run_backtest_single(df, 'COMPARE')
            metrics = result['metrics']
            
            if metrics:
                row = {
                    '策略': strategy_name,
                    '描述': self.config.description,
                    '交易次数': metrics.get('总交易次数', 0),
                    '胜率_%': metrics.get('胜率_%', 0),
                    '总收益率_%': metrics.get('总收益率_%', 0),
                    '最大回撤_%': metrics.get('最大回撤_%', 0),
                    '夏普比率': metrics.get('夏普比率', 0)
                }
                comparison_results.append(row)
        
        # 恢复原始配置
        self.config = original_config
        
        if comparison_results:
            return pd.DataFrame(comparison_results)
        else:
            return pd.DataFrame()


# ==================== 使用示例 ====================

def main():
    """主函数示例"""
    print("MACD多策略回测系统 v3.0")
    print("="*60)
    
    # 创建回测实例
    backtester = MACDMultiStrategyBacktest('MODERATE')
    
    print("\n可用策略:")
    for strategy_name, config in backtester.preset_configs.items():
        print(f"  {strategy_name}: {config.description}")
    
    print("\n" + "="*60)
    print("使用说明:")
    print("="*60)
    print("""
# 1. 创建回测器
backtester = MACDMultiStrategyBacktest('MODERATE')  # 中等策略

# 2. 准备股票数据
# df需要包含列: ['open', 'high', 'low', 'close', 'volume']
# df.index应为日期时间类型

# 3. 单只股票回测
# result = backtester.run_backtest_single(df, '000001')
# backtester.print_performance_report({'000001': result})

# 4. 批量回测多只股票
# stocks_data = {'000001': df1, '000002': df2, ...}
# summary = backtester.run_backtest_batch(stocks_data, parallel=True)
# backtester.print_performance_report(summary)

# 5. 比较不同策略
# comparison = backtester.compare_strategies(df)
# print(comparison)

# 6. 获取交易记录
# trades_df = backtester.get_trades_dataframe()

# 7. 获取最佳表现股票
# top_stocks = backtester.get_top_performing_stocks(10)
    """)
    
    return backtester


if __name__ == "__main__":
    # 运行示例
    backtester = main()
    
    # 显示性能提示
    print("\n" + "="*60)
    print("性能优化提示:")
    print("="*60)
    print("""
1. 对于大量股票回测，使用批量回测并开启并行处理:
   backtester.run_backtest_batch(stocks_data, parallel=True, max_workers=8)

2. 数据预处理:
   - 确保数据格式正确
   - 提前计算常用指标
   - 使用适当的数据类型（float32代替float64）

3. 内存优化:
   - 批量处理时及时释放不再需要的数据
   - 使用分块处理大数据集

4. 策略优化:
   - 先使用宽松策略快速筛选
   - 再对筛选出的股票使用严格策略详细分析
    """)

# ==================== 数据预处理辅助函数 ====================

def prepare_stock_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    预处理股票数据
    
    参数:
    df: 原始股票数据
    
    返回:
    预处理后的DataFrame
    """
    # 确保列名正确
    required_columns = ['open', 'high', 'low', 'close', 'volume']
    
    # 重命名列
    column_mapping = {
        'Open': 'open', '开盘价': 'open',
        'High': 'high', '最高价': 'high',
        'Low': 'low', '最低价': 'low',
        'Close': 'close', '收盘价': 'close',
        'Volume': 'volume', '成交量': 'volume',
        '成交额': 'amount'
    }
    
    df = df.rename(columns=column_mapping)
    
    # 检查必需列
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise ValueError(f"缺少必需列: {missing_cols}")
    
    # 确保索引是日期时间类型
    if not isinstance(df.index, pd.DatetimeIndex):
        if 'date' in df.columns:
            df = df.set_index('date')
            df.index = pd.to_datetime(df.index)
        elif 'Date' in df.columns:
            df = df.set_index('Date')
            df.index = pd.to_datetime(df.index)
    
    # 按日期排序
    df = df.sort_index()
    
    # 处理缺失值
    df = df.ffill()
    
    # 数据类型优化
    for col in ['open', 'high', 'low', 'close']:
        df[col] = df[col].astype('float32')
    
    df['volume'] = df['volume'].astype('int64')
    
    return df


def create_sample_data(days: int = 500) -> pd.DataFrame:
    """
    创建示例数据用于测试
    
    参数:
    days: 数据天数
    
    返回:
    示例DataFrame
    """
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    
    # 生成随机价格
    np.random.seed(42)
    base_price = 100
    
    returns = np.random.normal(0.0005, 0.02, days)
    prices = base_price * np.exp(np.cumsum(returns))
    
    # 添加一些趋势
    trend = np.linspace(0, 0.2, days)
    prices = prices * (1 + trend)
    
    # 生成OHLCV
    df = pd.DataFrame(index=dates)
    df['close'] = prices
    
    # 生成高低价
    df['high'] = df['close'] * (1 + np.random.uniform(0, 0.03, days))
    df['low'] = df['close'] * (1 - np.random.uniform(0, 0.03, days))
    df['open'] = df['close'].shift(1) * (1 + np.random.normal(0, 0.01, days))
    df['open'] = df['open'].fillna(df['close'])
    
    # 确保高低价合理
    df['high'] = df[['open', 'close', 'high']].max(axis=1)
    df['low'] = df[['open', 'close', 'low']].min(axis=1)
    
    # 成交量
    df['volume'] = np.random.lognormal(10, 1, days).astype('int64')
    
    return df