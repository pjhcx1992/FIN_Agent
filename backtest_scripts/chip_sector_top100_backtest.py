#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片板块涨幅前100股票MACD策略回测分析
"""

import akshare as ak
import pandas as pd
import time
from fin_agent.backtest import run_backtest
import json
import random

def get_chip_stocks():
    """获取芯片板块相关股票"""
    print("正在获取A股股票列表...")
    stock_info = ak.stock_zh_a_spot_em()
    
    # 查找芯片相关概念的股票
    chip_keywords = [
        '芯片', '半导体', '集成电路', 'IC', '晶圆', '封测', '设计', 
        '制造', '设备', '材料', '功率', '射频', '模拟', '数字', '存储',
        'NAND', 'DRAM', 'FPGA', 'EDA', '光刻', '刻蚀', '溅射', 'CMP'
    ]
    
    # 过滤芯片相关股票，只基于名称
    chip_stocks = stock_info[
        stock_info['名称'].str.contains('|'.join(chip_keywords), case=False, na=False)
    ].copy()
    
    # 过滤掉ST股票和价格异常的股票
    chip_stocks = chip_stocks[
        (~chip_stocks['名称'].str.contains('ST')) & 
        (chip_stocks['最新价'] > 1) & 
        (chip_stocks['最新价'] < 1000) &
        (pd.notna(chip_stocks['年初至今涨跌幅']))  # 确保有涨跌幅数据
    ].copy()
    
    # 生成股票代码（带市场后缀）
    def format_code(row):
        code = row['代码']
        if code.startswith('6'):
            return f"{code}.SH"
        elif code.startswith('0') or code.startswith('3'):
            return f"{code}.SZ"
        else:
            return f"{code}.SH"  # 默认上海
    
    chip_stocks['ts_code'] = chip_stocks.apply(format_code, axis=1)
    
    print(f"找到 {len(chip_stocks)} 只芯片相关股票")
    
    return chip_stocks

def get_top_chip_stocks(n_stocks=100):
    """获取芯片板块涨幅前N的股票"""
    print(f"正在获取芯片板块涨幅前{n_stocks}的股票...")
    
    # 获取芯片板块股票
    chip_stocks = get_chip_stocks()
    
    if len(chip_stocks) == 0:
        print("未能获取到任何芯片相关股票")
        return pd.DataFrame()
    
    # 按年初至今涨跌幅排序，取前N只
    chip_stocks_sorted = chip_stocks.sort_values('年初至今涨跌幅', ascending=False)
    top_n_stocks = chip_stocks_sorted.head(n_stocks).copy()
    
    print(f"获取到 {len(top_n_stocks)} 只芯片板块涨幅前{n_stocks}的股票")
    print("前10只股票:")
    print(top_n_stocks[['代码', '名称', '最新价', '年初至今涨跌幅']].head(10))
    
    return top_n_stocks

def backtest_single_chip_stock(ts_code, name, start_date='20250101', end_date='20251231'):
    """对单个芯片股票进行MACD策略回测"""
    print(f"正在回测: {ts_code} {name}")
    
    try:
        result = run_backtest(ts_code, strategy='macd', start_date=start_date, end_date=end_date)
        parsed_result = json.loads(result)
        
        is_profitable = parsed_result['total_return_pct'] > 0
        
        result_data = {
            'ts_code': ts_code,
            'name': name,
            'total_return_pct': parsed_result['total_return_pct'],
            'is_profitable': is_profitable,
            'trades_count': parsed_result['trades_count'],
            'final_value': parsed_result['final_value'],
            'max_drawdown_pct': parsed_result['max_drawdown_pct']
        }
        
        status = "盈利" if is_profitable else "亏损"
        print(f"  ✓ {status}: {parsed_result['total_return_pct']:.2f}%, 最大回撤: {parsed_result['max_drawdown_pct']:.2f}%, 交易次数: {parsed_result['trades_count']}")
        
        return result_data
        
    except Exception as e:
        print(f"  ✗ 失败: {str(e)}")
        return {
            'ts_code': ts_code,
            'name': name,
            'total_return_pct': 0,
            'is_profitable': False,
            'trades_count': 0,
            'final_value': 0,
            'max_drawdown_pct': 0,
            'success': False,
            'error': str(e)
        }

def chip_top100_macd_backtest_analysis(n_stocks=100, start_date='20250101', end_date='20251231'):
    """
    芯片板块涨幅前N股票MACD策略回测分析
    :param n_stocks: 选取的股票数量
    :param start_date: 开始日期
    :param end_date: 结束日期
    """
    print(f"开始芯片板块涨幅前{n_stocks}股票MACD策略回测分析")
    print(f"时间范围: {start_date} 到 {end_date}")
    
    # 获取芯片板块涨幅前N的股票
    top_chip_stocks = get_top_chip_stocks(n_stocks)
    
    if len(top_chip_stocks) == 0:
        print("未能获取到任何芯片板块股票")
        return None, 0
    
    print(f"将对 {len(top_chip_stocks)} 只芯片板块涨幅前{min(n_stocks, len(top_chip_stocks))}股票进行回测")
    
    # 执行回测
    results = []
    successful_backtests = 0
    
    print(f"\n开始MACD策略回测...")
    
    for index, row in top_chip_stocks.iterrows():
        result = backtest_single_chip_stock(row['ts_code'], row['名称'], start_date, end_date)
        if result and 'success' not in result or result.get('success', True):
            results.append(result)
            successful_backtests += 1
        else:
            print(f"  跳过失败的回测结果")
        
        # 避免请求过于频繁
        time.sleep(0.3)
    
    # 分析结果
    if results:
        results_df = pd.DataFrame(results)
        
        # 计算胜率
        profitable_count = sum(1 for r in results if r['is_profitable'])
        win_rate = profitable_count / len(results) if len(results) > 0 else 0
        
        # 计算其他统计信息
        avg_return = results_df['total_return_pct'].mean() if len(results) > 0 else 0
        max_return = results_df['total_return_pct'].max() if len(results) > 0 else 0
        min_return = results_df['total_return_pct'].min() if len(results) > 0 else 0
        avg_drawdown = results_df['max_drawdown_pct'].mean() if len(results) > 0 else 0
        
        print("\n" + "="*60)
        print(f"芯片板块涨幅前{len(results)}股票MACD策略回测结果汇总")
        print("="*60)
        print(f"回测股票总数: {len(results)}")
        print(f"成功回测数量: {successful_backtests}")
        print(f"MACD策略胜率: {win_rate:.2%}")
        print(f"平均收益率: {avg_return:.2f}%")
        print(f"最高收益率: {max_return:.2f}%")
        print(f"最低收益率: {min_return:.2f}%")
        print(f"平均最大回撤: {avg_drawdown:.2f}%")
        
        # 计算总体收益
        initial_total = len(results) * 100000  # 假设每只股票初始资金10万
        final_total = results_df['final_value'].sum()
        total_return = ((final_total - initial_total) / initial_total) * 100
        print(f"总投资额: {initial_total/10000:.0f}万元")
        print(f"总收益额: {(final_total - initial_total)/10000:.0f}万元")
        print(f"总体收益率: {total_return:.2f}%")
        
        # 显示盈利和亏损股票
        profitable_stocks = [r for r in results if r['is_profitable']]
        losing_stocks = [r for r in results if not r['is_profitable']]
        
        print(f"\n盈利股票 ({len(profitable_stocks)} 只):")
        for i, stock in enumerate(profitable_stocks[:10]):  # 显示前10只
            print(f"  {stock['ts_code']} {stock['name']}: {stock['total_return_pct']:.2f}% "
                  f"(交易次数: {stock['trades_count']})")
        if len(profitable_stocks) > 10:
            print(f"  ... 还有 {len(profitable_stocks)-10} 只盈利股票")
        
        print(f"\n亏损股票 ({len(losing_stocks)} 只):")
        for i, stock in enumerate(losing_stocks[:10]):  # 显示前10只
            print(f"  {stock['ts_code']} {stock['name']}: {stock['total_return_pct']:.2f}% "
                  f"(交易次数: {stock['trades_count']})")
        if len(losing_stocks) > 10:
            print(f"  ... 还有 {len(losing_stocks)-10} 只亏损股票")
        
        # 按收益率排序显示表现最好的和最差的股票
        print(f"\n表现最好的10只股票:")
        best_performers = results_df.nlargest(10, 'total_return_pct')
        for idx, row in best_performers.iterrows():
            print(f"  {row['ts_code']} {row['name']}: {row['total_return_pct']:.2f}% "
                  f"(交易次数: {row['trades_count']}, 最大回撤: {row['max_drawdown_pct']:.2f}%)")
        
        print(f"\n表现最差的10只股票:")
        worst_performers = results_df.nsmallest(10, 'total_return_pct')
        for idx, row in worst_performers.iterrows():
            print(f"  {row['ts_code']} {row['name']}: {row['total_return_pct']:.2f}% "
                  f"(交易次数: {row['trades_count']}, 最大回撤: {row['max_drawdown_pct']:.2f}%)")
        
        # 保存结果
        output_file = f"chip_top{n_stocks}_macd_backtest_results_{start_date}_to_{end_date}.csv"
        results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n详细结果已保存到: {output_file}")
        
        return results_df, win_rate
    else:
        print("没有成功回测任何股票")
        return None, 0

if __name__ == "__main__":
    print("芯片板块涨幅前100股票MACD策略回测分析工具")
    
    # 设置参数
    n_stocks = 100  # 选取前100只股票
    start_date = '20250101'
    end_date = '20251231'
    
    print(f"将对芯片板块涨幅前{n_stocks}的股票进行MACD策略回测")
    print(f"回测时间范围: {start_date} 到 {end_date}")
    
    # 执行回测分析
    results, win_rate = chip_top100_macd_backtest_analysis(n_stocks, start_date, end_date)
    
    if results is not None:
        print(f"\n芯片板块涨幅前{n_stocks}股票MACD策略回测完成！")
        print(f"在 {len(results)} 只股票中的胜率为: {win_rate:.2%}")
    else:
        print("\n回测失败")