#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
MACD金叉筛选工具使用示例
此脚本演示如何使用新创建的函数来筛选今天发生金叉且金叉位于零轴以上的股票
"""

import json
from fin_agent.tools.technical_indicators import find_macd_golden_cross_above_zero, screen_macd_golden_cross_stocks
from fin_agent.tools.akshare_tools import execute_tool_call

def example_usage():
    """演示如何使用MACD金叉筛选功能"""
    print("=== MACD金叉筛选工具使用示例 ===\n")
    
    # 示例1: 检查单个股票
    print("1. 检查单个股票的MACD状态:")
    ts_code = "000001.SZ"  # 平安银行
    result = execute_tool_call("find_macd_golden_cross_above_zero", {"ts_code": ts_code})
    
    if not result.startswith("Error"):
        result_dict = json.loads(result)
        print(f"   股票代码: {result_dict['ts_code']}")
        print(f"   日期: {result_dict['trade_date']}")
        print(f"   今天发生金叉: {'是' if result_dict['golden_cross_today'] else '否'}")
        print(f"   MACD在零轴以上: {'是' if result_dict['macd_above_zero'] else '否'}")
        print(f"   同时满足条件: {'是' if result_dict['both_conditions_met'] else '否'}")
        print(f"   当前DIF: {result_dict['current_dif']:.4f}")
        print(f"   当前DEA: {result_dict['current_dea']:.4f}")
        print(f"   当前MACD: {result_dict['current_macd']:.4f}")
    else:
        print(f"   错误: {result}")
    
    print("\n" + "="*60 + "\n")
    
    # 示例2: 批量筛选股票
    print("2. 批量筛选满足条件的股票:")
    print("   注意: 由于数据获取需要时间，这里仅演示如何调用函数")
    
    # 可以通过execute_tool_call来调用批量筛选功能
    # result = execute_tool_call("screen_macd_golden_cross_stocks", {"limit": 10})
    
    print("   函数已准备就绪，可通过以下方式调用:")
    print("   execute_tool_call('screen_macd_golden_cross_stocks', {'limit': 10})")
    
    print("\n" + "="*60 + "\n")
    
    # 示例3: 解释筛选条件
    print("3. 筛选条件说明:")
    print("   - 金叉定义: 昨日DIF < DEA 且 今日DIF > DEA")
    print("   - 零轴以上: 当前MACD柱状图(Histogram)值 > 0")
    print("   - 满足条件: 同时符合上述两个条件")
    print("\n   这种组合通常被认为是强势金叉信号，表明:")
    print("   - 多头力量增强 (金叉)")
    print("   - 动量为正 (MACD柱状图在零轴以上)")

def explain_macd():
    """解释MACD指标"""
    print("\n" + "="*60)
    print("MACD指标基础知识:")
    print("="*60)
    print("MACD由三部分组成:")
    print("  - DIF线 (快线): 短期EMA - 长期EMA (通常是EMA12 - EMA26)")
    print("  - DEA线 (慢线): DIF的平滑移动平均 (通常是DIF的9日EMA)")
    print("  - MACD柱状图: (DIF - DEA) × 2")
    print("\n交易信号:")
    print("  - 金叉: DIF线上穿DEA线，通常视为买入信号")
    print("  - 死叉: DIF线下穿DEA线，通常视为卖出信号")
    print("  - 零轴之上: 整体趋势偏多头")
    print("  - 零轴之下: 整体趋势偏空头")
    print("\n强势金叉: 在零轴之上发生的金叉，通常代表更强的上涨动能")

if __name__ == "__main__":
    example_usage()
    explain_macd()
    print("\n工具已成功集成到金融分析系统中！")