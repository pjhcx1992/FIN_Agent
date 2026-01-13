"""
集成回测系统
结合横盘突破预测工具和本地历史数据进行回测
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime
import sys
import warnings
warnings.filterwarnings('ignore')

# 添加项目路径
sys.path.insert(0, '/Users/hcx/Documents/股票工具/fin-agent/fin-agent')

from fin_agent.tools.horizontal_breakout_prediction_and_backtesting_tools_class import ConsolidationBreakoutBacktester

class IntegratedBacktestingSystem:
    """
    集成回测系统
    结合横盘突破预测工具和本地历史数据进行回测
    """
    
    def __init__(self, data_dir='all_a_stock_data_2years'):
        """
        初始化集成回测系统
        
        Args:
            data_dir: 本地数据目录
        """
        self.data_dir = data_dir
        self.backtester = ConsolidationBreakoutBacktester()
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
                    
                    # 预测突破
                    signals = self.backtester.predict_breakout(symbol, consolidation_periods)
                    
                    analyzed_count += 1
                    
                    if analyzed_count % 50 == 0:
                        print(f"已分析 {analyzed_count}/{len(symbols)} 只股票")
                        
            except Exception as e:
                print(f"分析 {symbol} 时出错: {str(e)}")
                continue
        
        print(f"横盘分析完成! 成功分析 {analyzed_count} 只股票")
        
    def run_backtesting(self, symbols=None, max_stocks=None, initial_capital_per_stock=100000):
        """
        运行回测
        
        Args:
            symbols: 要回测的股票代码列表
            max_stocks: 最大回测股票数量
            initial_capital_per_stock: 每只股票的初始资金
        """
        if symbols is None:
            symbols = self.loaded_symbols
        
        if max_stocks:
            symbols = symbols[:max_stocks]
        
        print(f"开始对 {len(symbols)} 只股票进行回测...")
        print(f"每只股票初始资金: {initial_capital_per_stock:,} 元")
        
        tested_count = 0
        for i, symbol in enumerate(symbols):
            try:
                if symbol in self.backtester.data and symbol in self.backtester.signals:
                    # 执行回测
                    result = self.backtester.backtest_single_stock(symbol, initial_capital_per_stock)
                    
                    tested_count += 1
                    
                    if tested_count % 50 == 0:
                        print(f"已回测 {tested_count}/{len(symbols)} 只股票")
                        
            except Exception as e:
                print(f"回测 {symbol} 时出错: {str(e)}")
                continue
        
        print(f"回测完成! 成功回测 {tested_count} 只股票")
        
    def generate_summary_report(self):
        """生成总体回测报告"""
        print("生成总体回测报告...")
        summary = self.backtester.generate_summary_report()
        
        if summary:
            print("\n" + "="*60)
            print("A股横盘突破策略总体回测报告")
            print("="*60)
            
            # 打印总体统计
            if '总体统计' in summary:
                overall_stats = summary['总体统计']
                print("\n【总体统计】")
                for key, value in overall_stats.items():
                    print(f"  {key}: {value}")
            
            # 打印表现最佳的股票
            if '股票表现排名' in summary:
                print("\n【表现最佳的前10只股票】")
                top_stocks = list(summary['股票表现排名'].items())[:10]
                for i, (symbol, perf) in enumerate(top_stocks, 1):
                    print(f"  {i:2d}. {symbol}: "
                          f"交易{perf['交易次数']}次, "
                          f"盈亏¥{perf['总盈亏']:,.2f}, "
                          f"胜率{perf['胜率']}, "
                          f"平均持有{perf['平均持有天数']}天")
            
            # 打印回测参数
            if '回测参数' in summary:
                print("\n【回测参数】")
                params = summary['回测参数']
                for key, value in params.items():
                    print(f"  {key}: {value}")
        
        return summary
    
    def export_results(self, output_dir='integrated_backtest_results'):
        """导出回测结果"""
        print(f"导出回测结果到: {output_dir}")
        self.backtester.export_results(output_dir)
        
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
        
        # 3. 运行回测
        self.run_backtesting(max_stocks=max_stocks)
        
        # 4. 生成报告
        summary = self.generate_summary_report()
        
        # 5. 导出结果
        self.export_results()
        
        print("="*60)
        print("完整分析流程完成!")

def main():
    """主函数"""
    print("集成回测系统 - 横盘突破策略分析")
    print("="*50)
    
    # 创建集成回测系统
    system = IntegratedBacktestingSystem()
    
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
        print("3. 仅运行回测")
        print("4. 生成报告")
        
        option = input("请选择功能 (1-4): ").strip()
        
        if option == "1":
            system.load_local_data()
        elif option == "2":
            system.load_local_data()
            max_stocks_input = input("请输入要分析的最大股票数量 (默认50): ").strip()
            max_stocks = int(max_stocks_input) if max_stocks_input.isdigit() else 50
            system.run_consolidation_analysis(max_stocks=max_stocks)
        elif option == "3":
            system.load_local_data()
            max_stocks_input = input("请输入要回测的最大股票数量 (默认50): ").strip()
            max_stocks = int(max_stocks_input) if max_stocks_input.isdigit() else 50
            system.run_backtesting(max_stocks=max_stocks)
        elif option == "4":
            system.generate_summary_report()
        else:
            print("无效选择")

if __name__ == "__main__":
    main()