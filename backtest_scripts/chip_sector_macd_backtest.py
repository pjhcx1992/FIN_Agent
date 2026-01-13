#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片板块股票MACD策略回测胜率分析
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
        (chip_stocks['最新价'] < 1000)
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
    if len(chip_stocks) > 0:
        print("部分芯片股票:")
        print(chip_stocks[['代码', '名称', '最新价']].head(10))
    
    return chip_stocks

def get_chip_stocks_by_concept():
    """通过概念板块获取芯片相关股票"""
    print("正在获取芯片概念板块股票...")
    
    try:
        # 获取概念板块
        concept_list = ak.stock_board_concept_name_em()
        
        # 查找包含芯片、半导体等关键词的概念板块
        chip_concepts = concept_list[
            concept_list['板块名称'].str.contains('芯片|半导体|集成电路|电子|科技', case=False, na=False)
        ]
        
        print(f"找到 {len(chip_concepts)} 个相关概念板块:")
        for _, row in chip_concepts.iterrows():
            print(f"  - {row['板块名称']} (代码: {row['板块代码']})")
        
        all_chip_stocks = pd.DataFrame()
        
        # 获取每个概念板块的成分股
        for _, row in chip_concepts.iterrows():
            try:
                print(f"正在获取 {row['板块名称']} 成分股...")
                stocks = ak.stock_board_concept_hist_em(symbol=row['板块代码'], adjust="hfq")
                
                # 获取最新的成分股列表
                latest_date = stocks['日期'].max()
                latest_stocks = ak.stock_board_concept_cons_em(symbol=row['板块代码'])
                
                if not latest_stocks.empty:
                    all_chip_stocks = pd.concat([all_chip_stocks, latest_stocks], ignore_index=True)
                
                time.sleep(0.5)  # 避免请求过于频繁
            except Exception as e:
                print(f"获取 {row['板块名称']} 成分股失败: {str(e)}")
                continue
        
        # 去重
        all_chip_stocks = all_chip_stocks.drop_duplicates(subset=['代码'])
        
        # 获取股票详细信息
        if not all_chip_stocks.empty:
            print(f"从概念板块获取到 {len(all_chip_stocks)} 只芯片相关股票")
            
            # 通过股票基本信息补充数据
            all_stocks_info = ak.stock_zh_a_spot_em()
            chip_stocks_info = all_stocks_info[
                all_stocks_info['代码'].isin(all_chip_stocks['代码'].tolist())
            ].copy()
            
            # 过滤掉ST股票和价格异常的股票
            chip_stocks_info = chip_stocks_info[
                (~chip_stocks_info['名称'].str.contains('ST')) & 
                (chip_stocks_info['最新价'] > 1) & 
                (chip_stocks_info['最新价'] < 1000)
            ].copy()
            
            # 生成股票代码（带市场后缀）
            def format_code(row):
                code = row['代码']
                if code.startswith('6'):
                    return f"{code}.SH"
                elif code.startswith('0') or code.startswith('3'):
                    return f"{code}.SZ"
                else:
                    return f"{code}.SH"
            
            chip_stocks_info['ts_code'] = chip_stocks_info.apply(format_code, axis=1)
            
            return chip_stocks_info
            
    except Exception as e:
        print(f"通过概念板块获取芯片股票失败: {str(e)}")
        print("尝试通过关键词搜索获取芯片股票...")
    
    # 如果概念板块方法失败，回退到关键词搜索
    return get_chip_stocks()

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

def chip_macd_backtest_analysis(n_stocks=10, start_date='20250101', end_date='20251231'):
    """
    芯片板块MACD策略回测分析
    :param n_stocks: 随机选取的股票数量
    :param start_date: 开始日期
    :param end_date: 结束日期
    """
    print(f"开始芯片板块MACD策略回测分析")
    print(f"时间范围: {start_date} 到 {end_date}")
    print(f"选取股票数量: {n_stocks}")
    
    # 获取芯片板块股票
    chip_stocks = get_chip_stocks_by_concept()
    
    if len(chip_stocks) == 0:
        print("未能获取到芯片板块股票，尝试关键词搜索方法...")
        chip_stocks = get_chip_stocks()
    
    if len(chip_stocks) == 0:
        print("未能获取到任何芯片相关股票")
        return None, 0
    
    # 随机选择指定数量的股票
    if len(chip_stocks) < n_stocks:
        print(f"警告: 只找到 {len(chip_stocks)} 只芯片股票，少于要求的 {n_stocks} 只")
        selected_stocks = chip_stocks.sample(n=len(chip_stocks), random_state=42)
    else:
        selected_stocks = chip_stocks.sample(n=n_stocks, random_state=42)
    
    print(f"已随机选取 {len(selected_stocks)} 只芯片股票进行回测:")
    for _, row in selected_stocks.iterrows():
        print(f"  - {row['代码']} {row['名称']}")
    
    # 执行回测
    results = []
    successful_backtests = 0
    
    print(f"\n开始MACD策略回测...")
    
    for _, row in selected_stocks.iterrows():
        result = backtest_single_chip_stock(row['ts_code'], row['名称'], start_date, end_date)
        if result and 'success' not in result or result.get('success', True):
            results.append(result)
            successful_backtests += 1
        else:
            print(f"  跳过失败的回测结果")
        
        # 避免请求过于频繁
        time.sleep(0.5)
    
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
        print("芯片板块MACD策略回测结果汇总")
        print("="*60)
        print(f"回测股票总数: {len(results)}")
        print(f"成功回测数量: {successful_backtests}")
        print(f"MACD策略胜率: {win_rate:.2%}")
        print(f"平均收益率: {avg_return:.2f}%")
        print(f"最高收益率: {max_return:.2f}%")
        print(f"最低收益率: {min_return:.2f}%")
        print(f"平均最大回撤: {avg_drawdown:.2f}%")
        
        # 显示盈利和亏损股票
        profitable_stocks = [r for r in results if r['is_profitable']]
        losing_stocks = [r for r in results if not r['is_profitable']]
        
        if profitable_stocks:
            print(f"\n盈利股票 ({len(profitable_stocks)} 只):")
            for stock in profitable_stocks:
                print(f"  {stock['ts_code']} {stock['name']}: {stock['total_return_pct']:.2f}% "
                      f"(交易次数: {stock['trades_count']})")
        
        if losing_stocks:
            print(f"\n亏损股票 ({len(losing_stocks)} 只):")
            for stock in losing_stocks:
                print(f"  {stock['ts_code']} {stock['name']}: {stock['total_return_pct']:.2f}% "
                      f"(交易次数: {stock['trades_count']})")
        
        # 保存结果
        output_file = f"chip_macd_backtest_results_{start_date}_to_{end_date}.csv"
        results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n详细结果已保存到: {output_file}")
        
        return results_df, win_rate
    else:
        print("没有成功回测任何股票")
        return None, 0

if __name__ == "__main__":
    print("芯片板块MACD策略回测分析工具")
    
    # 设置参数
    n_stocks = 10  # 随机选取10只股票
    start_date = '20250101'
    end_date = '20251231'
    
    print(f"将随机选取 {n_stocks} 只芯片板块股票进行MACD策略回测")
    print(f"回测时间范围: {start_date} 到 {end_date}")
    
    # 执行回测分析
    results, win_rate = chip_macd_backtest_analysis(n_stocks, start_date, end_date)
    
    if results is not None:
        print(f"\n芯片板块MACD策略回测完成！")
        print(f"在 {len(results)} 只股票中的胜率为: {win_rate:.2%}")
    else:
        print("\n回测失败")