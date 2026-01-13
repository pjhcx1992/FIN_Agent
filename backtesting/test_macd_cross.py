#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试MACD金叉筛选功能
"""
import json
from fin_agent.tools.technical_indicators import find_macd_golden_cross_above_zero, screen_macd_golden_cross_stocks

def test_single_stock():
    """测试单个股票的MACD金叉检测"""
    print("测试单个股票MACD金叉检测功能...")
    
    # 测试一个常见的股票代码
    ts_code = "000001.SZ"  # 平安银行
    
    result = find_macd_golden_cross_above_zero(ts_code)
    print(f"股票 {ts_code} 的MACD状态:")
    print(result)
    
    if not result.startswith("Error"):
        result_dict = json.loads(result)
        print(f"  今天是否发生金叉: {result_dict['golden_cross_today']}")
        print(f"  MACD是否在零轴以上: {result_dict['macd_above_zero']}")
        print(f"  是否同时满足两个条件: {result_dict['both_conditions_met']}")
        print(f"  当前DIF: {result_dict['current_dif']:.4f}")
        print(f"  当前DEA: {result_dict['current_dea']:.4f}")
        print(f"  当前MACD: {result_dict['current_macd']:.4f}")
        print(f"  日期: {result_dict['trade_date']}")
    
    print("-" * 60)

def test_stock_screening():
    """测试股票筛选功能"""
    print("测试股票筛选功能 (仅测试前10只股票以节省时间)...")
    
    # 由于获取所有股票数据可能很慢，我们测试少量股票
    # 这里我们手动指定一些股票代码进行测试
    test_stocks = [
        "000001.SZ",  # 平安银行
        "600036.SH",  # 招商银行
        "000002.SZ",  # 万科A
        "601398.SH",  # 工商银行
        "601998.SH",  # 中信银行
    ]
    
    # 限制测试数量以节省时间
    results = screen_macd_golden_cross_stocks(stock_list=test_stocks[:5], limit=10)
    print("股票筛选结果:")
    print(results)
    
    if not results.startswith("Error"):
        results_list = json.loads(results)
        if results_list:
            print(f"找到 {len(results_list)} 只满足条件的股票:")
            for result in results_list:
                print(f"  - {result['ts_code']}: 金叉={result['golden_cross_today']}, 零轴以上={result['macd_above_zero']}, MACD={result['current_macd']:.4f}")
        else:
            print("没有找到满足条件的股票")
    
    print("-" * 60)

if __name__ == "__main__":
    print("开始测试MACD金叉筛选功能...")
    print("=" * 60)
    
    test_single_stock()
    test_stock_screening()
    
    print("测试完成!")