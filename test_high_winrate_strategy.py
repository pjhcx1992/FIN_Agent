#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试高胜率优化策略
该脚本将测试新添加的HighWinRateStrategy策略，并与其他策略进行比较
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'fin-agent'))

from fin_agent.tools.horizontal_breakout_prediction_and_backtesting_tools_class import (
    EnhancedBacktester, 
    MovingAverageCrossover, 
    HighWinRateStrategy,
    CombinedStrategy,
    RSIStrategy,
    BreakoutStrategy
)
import pandas as pd
import warnings
warnings.filterwarnings('ignore')

def test_high_winrate_strategy():
    """测试高胜率优化策略"""
    print("="*80)
    print("🎯 测试高胜率优化策略")
    print("="*80)
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加策略
    backtester.add_strategy(HighWinRateStrategy())  # 新的高胜率策略
    backtester.add_strategy(MovingAverageCrossover())  # 原始策略作为对比
    
    # 使用一些示例股票进行测试（注意：这些是国际股票代码，对于A股可能需要调整）
    # 为了兼容A股数据，我们也可以用通用代码
    symbols = ["AAPL", "MSFT", "GOOGL"]  # 可以替换为A股代码如 "000001.SZ"
    
    results_summary = []
    
    for symbol in symbols:
        print(f"\n📊 测试股票: {symbol}")
        print("-"*50)
        
        # 设置回测时间范围（最近1年）
        from datetime import datetime, timedelta
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        
        try:
            # 运行回测
            results = backtester.run_backtest(symbol, start_str, end_str)
            
            if results:
                for strategy_name, result in results.items():
                    metrics = result['metrics']
                    
                    print(f"\n📈 {strategy_name} 策略表现:")
                    print(f"   交易次数: {metrics.total_trades}")
                    print(f"   胜率: {metrics.win_rate:.2%}")
                    print(f"   总收益率: {metrics.total_return:.2%}")
                    print(f"   年化收益率: {metrics.annual_return:.2%}")
                    print(f"   最大回撤: {metrics.max_drawdown:.2%}")
                    print(f"   夏普比率: {metrics.sharpe_ratio:.2f}")
                    print(f"   盈亏比: {metrics.profit_factor:.2f}")
                    
                    # 汇总结果
                    results_summary.append({
                        '股票': symbol,
                        '策略': strategy_name,
                        '交易次数': metrics.total_trades,
                        '胜率': metrics.win_rate,
                        '总收益率': metrics.total_return,
                        '年化收益率': metrics.annual_return,
                        '最大回撤': metrics.max_drawdown,
                        '夏普比率': metrics.sharpe_ratio,
                        '盈亏比': metrics.profit_factor
                    })
            
        except Exception as e:
            print(f"❌ {symbol} 测试失败: {e}")
            continue
    
    # 汇总结果
    if results_summary:
        print("\n" + "="*100)
        print("📋 策略性能汇总对比")
        print("="*100)
        
        df_summary = pd.DataFrame(results_summary)
        print(df_summary.to_string(index=False, float_format='%.2%'))
        
        # 按策略分组统计平均表现
        print("\n📊 各策略平均表现:")
        strategy_avg = df_summary.groupby('策略').agg({
            '胜率': 'mean',
            '总收益率': 'mean',
            '年化收益率': 'mean',
            '夏普比率': 'mean',
            '盈亏比': 'mean'
        }).round(4)
        print(strategy_avg)
        
        # 找出高胜率策略相对于原始策略的改进
        print("\n💡 高胜率策略改进分析:")
        hw_results = df_summary[df_summary['策略'] == '高胜率优化策略']
        ma_results = df_summary[df_summary['策略'] == '移动平均线交叉']
        
        if not hw_results.empty and not ma_results.empty:
            avg_hw_winrate = hw_results['胜率'].mean()
            avg_ma_winrate = ma_results['胜率'].mean()
            winrate_improvement = avg_hw_winrate - avg_ma_winrate
            
            avg_hw_return = hw_results['总收益率'].mean()
            avg_ma_return = ma_results['总收益率'].mean()
            return_improvement = avg_hw_return - avg_ma_return
            
            print(f"   胜率提升: {winrate_improvement:.2%}")
            print(f"   收益率变化: {return_improvement:.2%}")
            print(f"   胜率相对提升: {(avg_hw_winrate/avg_ma_winrate - 1) if avg_ma_winrate != 0 else 0:.2%}")

def detailed_strategy_analysis():
    """详细分析高胜率策略的特点"""
    print("\n" + "="*80)
    print("🔍 高胜率策略特点分析")
    print("="*80)
    
    strategy = HighWinRateStrategy()
    print(f"策略名称: {strategy.name}")
    print(f"策略类型: {strategy.strategy_type.value}")
    print(f"策略描述: {strategy.description}")
    print("\n主要参数:")
    for param, value in strategy.parameters.items():
        print(f"  - {param}: {value}")
    
    print("\n策略核心特点:")
    print("  1. 多重技术指标确认: 结合MA、RSI、布林带、ATR、ADX等指标")
    print("  2. 严格入场条件: 需要满足多个条件才会发出买入信号")
    print("  3. 动态风险管理: 使用ATR动态设置止损止盈位")
    print("  4. 趋势过滤: 仅在趋势明确时进行交易")
    print("  5. 成交量确认: 确保交易有足够成交量支撑")
    print("  6. 动量验证: 确保价格具有持续上涨动力")

def run_single_stock_detailed_test():
    """对单个股票进行详细测试"""
    print("\n" + "="*80)
    print("📈 单股详细回测分析")
    print("="*80)
    
    # 创建回测引擎
    backtester = EnhancedBacktester(initial_capital=100000)
    
    # 添加多种策略进行对比
    backtester.add_strategy(HighWinRateStrategy())
    backtester.add_strategy(MovingAverageCrossover())
    backtester.add_strategy(CombinedStrategy())
    
    symbol = "AAPL"  # 可以替换为其他股票
    from datetime import datetime, timedelta
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')
    
    print(f"测试股票: {symbol}")
    print(f"回测期间: {start_str} 到 {end_str}")
    
    # 运行回测
    results = backtester.run_backtest(symbol, start_str, end_str)
    
    if results:
        print("\n各策略详细表现对比:")
        print("-" * 80)
        
        for strategy_name, result in results.items():
            metrics = result['metrics']
            trades = result['trades']
            
            print(f"\n【{strategy_name}】")
            print(f"  总交易数: {metrics.total_trades}")
            print(f"  胜率: {metrics.win_rate:.2%}")
            print(f"  总收益率: {metrics.total_return:.2%}")
            print(f"  年化收益率: {metrics.annual_return:.2%}")
            print(f"  最大回撤: {metrics.max_drawdown:.2%}")
            print(f"  夏普比率: {metrics.sharpe_ratio:.2f}")
            print(f"  平均持有天数: {metrics.avg_holding_days:.1f}")
            
            # 分析交易质量
            winning_trades = [t for t in trades if t.pnl_percent > 0]
            losing_trades = [t for t in trades if t.pnl_percent <= 0]
            
            if winning_trades:
                avg_win = sum(t.pnl_percent for t in winning_trades) / len(winning_trades)
                print(f"  平均盈利交易收益率: {avg_win:.2%}")
            
            if losing_trades:
                avg_loss = sum(t.pnl_percent for t in losing_trades) / len(losing_trades)
                print(f"  平均亏损交易收益率: {avg_loss:.2%}")
                
            if winning_trades and losing_trades and avg_loss != 0:
                profit_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else float('inf')
                print(f"  盈亏比: {profit_ratio:.2f}")

if __name__ == "__main__":
    print("🚀 开始测试高胜率优化策略")
    print("此脚本将测试新添加的高胜率策略与其他策略的性能对比")
    
    # 详细策略分析
    detailed_strategy_analysis()
    
    # 运行多股票测试
    test_high_winrate_strategy()
    
    # 运行单股票详细测试
    run_single_stock_detailed_test()
    
    print("\n" + "="*80)
    print("✅ 测试完成！")
    print("总结: 高胜率策略通过多重确认机制和严格的风险管理，旨在提高交易胜率")
    print("="*80)