#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试MACD策略批量回测功能
"""

import akshare as ak
import pandas as pd
import time
from fin_agent.backtest import run_backtest
import json

def get_all_a_stocks():
    """获取所有A股股票列表"""
    print("正在获取A股股票列表...")
    stock_info = ak.stock_zh_a_spot_em()
    # 过滤掉ST股票和价格异常的股票
    stock_info = stock_info[
        (~stock_info['名称'].str.contains('ST')) & 
        (stock_info['最新价'] > 1) & 
        (stock_info['最新价'] < 100)  # 排除价格异常高的股票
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

def test_single_stock():
    """测试单个股票的MACD回测"""
    # 获取前几只股票进行测试
    stock_list = get_all_a_stocks()
    test_stocks = stock_list.head(5)  # 只测试前5只股票
    
    results = []
    successful = 0
    
    print(f"\n开始测试前{len(test_stocks)}只股票的MACD策略...")
    
    for index, row in test_stocks.iterrows():
        ts_code = row['ts_code']
        name = row['名称']
        
        print(f"正在回测: {ts_code} {name}")
        
        try:
            result = run_backtest(ts_code, strategy='macd', start_date='20250101', end_date='20251231')
            parsed_result = json.loads(result)
            
            is_profitable = parsed_result['total_return_pct'] > 0
            
            result_data = {
                'ts_code': ts_code,
                'name': name,
                'total_return_pct': parsed_result['total_return_pct'],
                'is_profitable': is_profitable,
                'trades_count': parsed_result['trades_count']
            }
            
            results.append(result_data)
            successful += 1
            
            print(f"  ✓ 收益率: {parsed_result['total_return_pct']:.2f}%, 交易次数: {parsed_result['trades_count']}, 盈利: {is_profitable}")
            
        except Exception as e:
            print(f"  ✗ 失败: {str(e)}")
        
        # 避免请求过于频繁
        time.sleep(0.5)
    
    # 计算胜率
    if results:
        profitable_count = sum(1 for r in results if r['is_profitable'])
        win_rate = profitable_count / len(results)
        
        print(f"\n测试结果汇总:")
        print(f"成功回测: {successful}/{len(test_stocks)} 只股票")
        print(f"盈利股票: {profitable_count} 只")
        print(f"亏损股票: {len(results) - profitable_count} 只")
        print(f"MACD策略胜率: {win_rate:.2%}")
        
        return results, win_rate
    else:
        print("没有成功回测任何股票")
        return [], 0

if __name__ == "__main__":
    print("测试MACD策略批量回测功能")
    results, win_rate = test_single_stock()
    print(f"\n完成测试，MACD策略胜率为: {win_rate:.2%}")