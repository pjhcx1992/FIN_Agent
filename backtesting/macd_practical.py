"""
实用MACD策略类
基于现有工具构建的实用MACD信号检测系统
"""
import pandas as pd
import numpy as np
import akshare as ak
from typing import Dict, List, Tuple, Optional, Any
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'fin-agent'))
from fin_agent.tools.technical_indicators import find_macd_golden_cross_above_zero
import json


class MACDStrategyPractical:
    """
    实用MACD策略类
    基于现有工具构建，专注于实用的信号检测
    """
    
    def __init__(self, preset: str = 'moderate'):
        """
        初始化策略
        
        参数:
        preset: 预设配置 ('strict', 'moderate', 'loose')
        """
        presets = {
            'strict': {
                'min_upside_potential': 0.08,  # 最小上涨空间8%
                'min_volume_ratio': 1.2,       # 最小量比1.2
                'max_pct_change': 6.0,         # 最大涨幅6%
                'min_pct_change': 1.0,         # 最小涨幅1%
                'score_threshold': 6.0,        # 评分阈值
            },
            'moderate': {
                'min_upside_potential': 0.05,  # 最小上涨空间5%
                'min_volume_ratio': 1.0,       # 最小量比1.0
                'max_pct_change': 8.0,         # 最大涨幅8%
                'min_pct_change': 0.5,         # 最小涨幅0.5%
                'score_threshold': 5.0,        # 评分阈值
            },
            'loose': {
                'min_upside_potential': 0.03,  # 最小上涨空间3%
                'min_volume_ratio': 0.8,       # 最小量比0.8
                'max_pct_change': 10.0,        # 最大涨幅10%
                'min_pct_change': 0.0,         # 最小涨幅0%
                'score_threshold': 4.0,        # 评分阈值
            }
        }
        
        self.config = presets.get(preset, presets['moderate']).copy()
        self.signals_history = []
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算MACD指标
        
        参数:
        df: 包含OHLCV数据的DataFrame
        
        返回:
        包含MACD指标的DataFrame
        """
        # 计算EMA
        df['EMA12'] = df['close'].ewm(span=12, adjust=False).mean()
        df['EMA26'] = df['close'].ewm(span=26, adjust=False).mean()
        
        # 计算DIF
        df['DIF'] = df['EMA12'] - df['EMA26']
        
        # 计算DEA
        df['DEA'] = df['DIF'].ewm(span=9, adjust=False).mean()
        
        # 计算MACD柱状图
        df['MACD_hist'] = (df['DIF'] - df['DEA']) * 2
        
        # 计算金叉状态
        df['is_golden_cross'] = (df['DIF'] > df['DEA']) & (df['DIF'].shift(1) <= df['DEA'].shift(1))
        
        return df
    
    def calculate_simple_score(self, signal_data: Dict) -> float:
        """
        计算简化的信号评分
        
        参数:
        signal_data: 信号数据字典
        
        返回:
        信号评分 (0-10)
        """
        score = 5.0  # 基础分
        
        # MACD柱状图强度加分
        macd_strength = abs(signal_data['current_macd'])
        if macd_strength > 0.2:
            score += 2.0
        elif macd_strength > 0.1:
            score += 1.0
        elif macd_strength > 0.05:
            score += 0.5
        
        # DIF与DEA差距加分
        diff_gap = abs(signal_data['current_dif'] - signal_data['current_dea'])
        if diff_gap > 0.1:
            score += 1.0
        elif diff_gap > 0.05:
            score += 0.5
        
        # 金叉新鲜度加分（如果是今天刚发生的金叉）
        # 这里简化处理，实际上需要比较历史数据
        score += 1.0  # 金叉本身就有一定价值
        
        # 限制最大分数
        return min(score, 10.0)
    
    def find_signals_today(self, df: pd.DataFrame = None, top_n: int = 15) -> pd.DataFrame:
        """
        寻找今日信号
        
        参数:
        df: 股票数据（如果为None，则使用内部方法）
        top_n: 返回前N个信号
        
        返回:
        信号DataFrame
        """
        # 如果没有传入数据，我们遍历一些股票来找信号
        if df is None:
            return self._find_signals_from_market(top_n)
        
        # 计算指标
        df = self.calculate_indicators(df)
        
        # 检查是否为金叉
        if len(df) >= 2:
            current = df.iloc[-1]
            prev = df.iloc[-2]
            
            # 检查是否为金叉且MACD在零轴以上
            is_golden_cross = (prev['DIF'] <= prev['DEA'] and current['DIF'] > current['DEA'])
            is_above_zero = current['MACD_hist'] > 0
            
            if is_golden_cross and is_above_zero:
                # 计算评分
                signal_data = {
                    'current_macd': current['MACD_hist'],
                    'current_dif': current['DIF'],
                    'current_dea': current['DEA']
                }
                score = self.calculate_simple_score(signal_data)
                
                # 检查是否符合配置条件
                if score >= self.config['score_threshold']:
                    signal_df = pd.DataFrame([{
                        'date': current.name,
                        'price': current['close'],
                        'macd_hist': current['MACD_hist'],
                        'dif': current['DIF'],
                        'dea': current['DEA'],
                        'score': score
                    }])
                    return signal_df
        
        return pd.DataFrame()
    
    def _find_signals_from_market(self, top_n: int = 15) -> pd.DataFrame:
        """
        从市场中寻找信号
        """
        try:
            # 获取A股实时数据
            stock_list = ak.stock_zh_a_spot_em()
            sample_stocks = stock_list.head(200)  # 使用前200只股票
            
            signals = []
            
            for index, row in sample_stocks.iterrows():
                ts_code = f"{row['代码']}.SH" if row['代码'].startswith('6') else f"{row['代码']}.SZ"
                name = row['名称']
                
                try:
                    # 使用我们之前创建的函数检查金叉
                    result = find_macd_golden_cross_above_zero(ts_code)
                    
                    if not result.startswith('Error'):
                        result_dict = json.loads(result)
                        
                        if result_dict['both_conditions_met']:  # 今日金叉且MACD在零轴以上
                            # 获取实时数据以检查其他条件
                            current_realtime = ak.stock_zh_a_spot_em()
                            current_stock = current_realtime[current_realtime['代码'] == row['代码']]
                            
                            if not current_stock.empty:
                                current_pct_chg = current_stock.iloc[0]['涨跌幅']
                                current_volume_ratio = current_stock.iloc[0]['量比']
                                
                                # 检查是否符合配置条件
                                if (current_pct_chg <= self.config['max_pct_change'] and
                                    current_pct_chg >= self.config['min_pct_change'] and
                                    current_volume_ratio >= self.config['min_volume_ratio']):
                                    
                                    # 计算简化的评分
                                    simple_score = self.calculate_simple_score(result_dict)
                                    
                                    if simple_score >= self.config['score_threshold']:
                                        signals.append({
                                            'ts_code': ts_code,
                                            'name': name,
                                            'score': simple_score,
                                            'macd_hist': result_dict['current_macd'],
                                            'dif': result_dict['current_dif'],
                                            'dea': result_dict['current_dea'],
                                            'pct_change': current_pct_chg,
                                            'volume_ratio': current_volume_ratio
                                        })
                except Exception as e:
                    continue
                
                if len(signals) >= top_n:
                    break
            
            # 按评分排序
            signals.sort(key=lambda x: x['score'], reverse=True)
            
            if signals:
                return pd.DataFrame(signals)
            else:
                return pd.DataFrame()
                
        except Exception as e:
            print(f"从市场寻找信号时出错: {str(e)}")
            return pd.DataFrame()
    
    def print_summary(self, signals_df: pd.DataFrame):
        """
        打印信号摘要
        """
        print("=" * 100)
        print("MACD信号摘要")
        print("=" * 100)
        print(f"{'股票代码':<12} {'股票名称':<15} {'评分':<6} {'MACD柱':<10} {'涨幅%':<8} {'量比':<8} {'DIF':<10} {'DEA':<10}")
        print("-" * 100)
        
        for _, row in signals_df.iterrows():
            print(f"{row.get('ts_code', 'N/A'):<12} {row.get('name', 'N/A'):<15} {row['score']:<6.2f} {row['macd_hist']:<10.4f} {row.get('pct_change', 0):<8.2f} {row.get('volume_ratio', 0):<8.2f} {row['dif']:<10.4f} {row['dea']:<10.4f}")
    
    def update_config(self, new_config: Dict):
        """
        更新配置
        """
        self.config.update(new_config)


def demo_usage():
    """
    演示如何使用
    """
    print("实用MACD策略类演示")
    print("=" * 50)
    
    # 1. 创建宽松配置的策略
    strategy = MACDStrategyPractical(preset='loose')
    
    print(f"当前配置: {strategy.config}")
    print()
    
    # 2. 寻找今日信号
    print("正在寻找今日信号...")
    today_signals = strategy.find_signals_today(top_n=15)
    
    # 3. 查看结果
    if not today_signals.empty:
        print(f"找到 {len(today_signals)} 个今日信号")
        strategy.print_summary(today_signals)
    else:
        print("今日无符合条件信号")
        
        # 尝试更宽松的条件
        print("\n尝试更宽松的条件...")
        strategy.update_config({
            'min_upside_potential': 0.01,  # 仅需1%上涨空间
            'score_threshold': 3.0,        # 进一步降低阈值
        })
        
        # 重新分析
        today_signals = strategy.find_signals_today(top_n=15)
        
        if not today_signals.empty:
            print(f"找到 {len(today_signals)} 个宽松条件下的信号")
            strategy.print_summary(today_signals)
        else:
            print("即使在宽松条件下也没有找到信号")


if __name__ == "__main__":
    demo_usage()