#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量回测A股市场所有股票的MACD策略并计算胜率
"""

import akshare as ak
import pandas as pd
import time
from fin_agent.backtest import run_backtest
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

def get_all_a_stocks():
    """获取所有A股股票列表"""
    print("正在获取A股股票列表...")
    stock_info = ak.stock_zh_a_spot_em()
    # 过滤掉ST股票和价格异常的股票
    stock_info = stock_info[
        (~stock_info['名称'].str.contains('ST')) & 
        (stock_info['最新价'] > 0) & 
        (stock_info['最新价'] < 1000)  # 排除价格异常高的股票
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
    
    stock_info['ts_code'] = stock_info.apply(format_code, axis=1)
    print(f"获取到 {len(stock_info)} 只符合条件的股票")
    return stock_info

def backtest_single_stock(ts_code, name, start_date='20250101', end_date='20251231'):
    """对单个股票进行MACD策略回测"""
    try:
        result = run_backtest(ts_code, strategy='macd', start_date=start_date, end_date=end_date)
        parsed_result = json.loads(result)
        
        return {
            'ts_code': ts_code,
            'name': name,
            'total_return_pct': parsed_result.get('total_return_pct', 0),
            'final_value': parsed_result.get('final_value', 0),
            'initial_capital': parsed_result.get('initial_capital', 100000),
            'trades_count': parsed_result.get('trades_count', 0),
            'max_drawdown_pct': parsed_result.get('max_drawdown_pct', 0),
            'success': True
        }
    except Exception as e:
        print(f"回测失败 {ts_code} ({name}): {str(e)}")
        return {
            'ts_code': ts_code,
            'name': name,
            'total_return_pct': 0,
            'final_value': 0,
            'initial_capital': 100000,
            'trades_count': 0,
            'max_drawdown_pct': 0,
            'success': False,
            'error': str(e)
        }

def batch_backtest_macd(top_n=100, start_date='20250101', end_date='20251231', max_workers=5):
    """
    批量回测MACD策略
    :param top_n: 限制回测前N只股票（因为全部回测会非常耗时）
    :param start_date: 开始日期
    :param end_date: 结束日期
    :param max_workers: 最大并发线程数
    """
    print(f"开始批量回测MACD策略，回测前{top_n}只股票")
    print(f"时间范围: {start_date} 到 {end_date}")
    
    # 获取股票列表
    stock_list = get_all_a_stocks()
    # 限制数量以控制执行时间
    stock_list = stock_list.head(top_n)
    
    results = []
    successful_backtests = 0
    failed_backtests = 0
    
    print(f"开始对 {len(stock_list)} 只股票进行MACD策略回测...")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_stock = {
            executor.submit(
                backtest_single_stock, 
                row['ts_code'], 
                row['名称'], 
                start_date, 
                end_date
            ): (row['ts_code'], row['名称']) 
            for _, row in stock_list.iterrows()
        }
        
        # 处理完成的任务
        for future in as_completed(future_to_stock):
            result = future.result()
            results.append(result)
            
            if result['success']:
                successful_backtests += 1
                print(f"✓ {result['ts_code']} {result['name']}: {result['total_return_pct']:.2f}%")
            else:
                failed_backtests += 1
                print(f"✗ {result['ts_code']} {result['name']}: 失败 - {result.get('error', 'Unknown error')}")
            
            # 每处理10个就显示进度
            if (successful_backtests + failed_backtests) % 10 == 0:
                print(f"进度: {successful_backtests + failed_backtests}/{len(stock_list)} "
                      f"(成功: {successful_backtests}, 失败: {failed_backtests})")
            
            # 避免请求过于频繁
            time.sleep(0.1)
    
    # 分析结果
    results_df = pd.DataFrame(results)
    
    # 计算胜率
    profitable_trades = results_df[results_df['total_return_pct'] > 0]
    win_rate = len(profitable_trades) / len(results_df) if len(results_df) > 0 else 0
    
    # 计算其他统计信息
    avg_return = results_df['total_return_pct'].mean() if len(results_df) > 0 else 0
    max_return = results_df['total_return_pct'].max() if len(results_df) > 0 else 0
    min_return = results_df['total_return_pct'].min() if len(results_df) > 0 else 0
    successful_backtests = len(results_df[results_df['success']])
    
    print("\n" + "="*60)
    print("MACD策略回测结果汇总")
    print("="*60)
    print(f"回测股票总数: {len(results_df)}")
    print(f"成功回测数量: {successful_backtests}")
    print(f"失败回测数量: {len(results_df) - successful_backtests}")
    print(f"MACD策略胜率: {win_rate:.2%}")
    print(f"平均收益率: {avg_return:.2f}%")
    print(f"最高收益率: {max_return:.2f}%")
    print(f"最低收益率: {min_return:.2f}%")
    
    if len(profitable_trades) > 0:
        top_performers = profitable_trades.nlargest(10, 'total_return_pct')
        print(f"\n前10名盈利股票:")
        for idx, row in top_performers.iterrows():
            print(f"  {row['ts_code']} {row['name']}: {row['total_return_pct']:.2f}% "
                  f"(交易次数: {row['trades_count']})")
    
    if len(results_df[results_df['total_return_pct'] < 0]) > 0:
        worst_performers = results_df.nsmallest(10, 'total_return_pct')
        print(f"\n后10名亏损股票:")
        for idx, row in worst_performers.iterrows():
            print(f"  {row['ts_code']} {row['name']}: {row['total_return_pct']:.2f}% "
                  f"(交易次数: {row['trades_count']})")
    
    # 保存详细结果
    output_file = f"macd_backtest_results_{start_date}_to_{end_date}.csv"
    results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n详细结果已保存到: {output_file}")
    
    return results_df, win_rate

if __name__ == "__main__":
    print("A股MACD策略批量回测工具")
    print("注意：全部5000+只股票的回测将非常耗时，建议先用小样本测试")
    
    # 询问用户是否要回测全部股票或只回测部分
    print("\n选择回测范围:")
    print("1. 回测前100只股票（推荐用于测试）")
    print("2. 回测前500只股票")
    print("3. 回测前1000只股票")
    
    choice = input("请选择 (1-3, 默认为1): ").strip()
    if choice == "2":
        top_n = 500
    elif choice == "3":
        top_n = 1000
    else:
        top_n = 100
    
    start_date = input("请输入开始日期 (格式: YYYYMMDD, 默认: 20250101): ").strip()
    if not start_date:
        start_date = '20250101'
    
    end_date = input("请输入结束日期 (格式: YYYYMMDD, 默认: 20251231): ").strip()
    if not end_date:
        end_date = '20251231'
    
    # 执行批量回测
    results, win_rate = batch_backtest_macd(
        top_n=top_n,
        start_date=start_date,
        end_date=end_date,
        max_workers=5  # 限制并发数以避免请求过于频繁
    )
    
    print(f"\nMACD策略在A股市场的胜率为: {win_rate:.2%}")