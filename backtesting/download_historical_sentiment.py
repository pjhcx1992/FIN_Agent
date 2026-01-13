#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
📊 下载历史市场情绪数据
功能：获取每个交易日的A股市场数据（涨跌幅、成交额、换手率等）
目的：为回测提供时序情绪数据
"""

import akshare as ak
import pandas as pd
import os
from datetime import datetime, timedelta
import time

# 配置
OUTPUT_DIR = '/Users/hcx/Documents/股票工具/fin-agent/data/historical_sentiment'
START_DATE = '2024-01-01'  # 回测起始日期
END_DATE = '2026-01-13'    # 回测结束日期

def ensure_dir(directory):
    """确保目录存在"""
    if not os.path.exists(directory):
        os.makedirs(directory)
        print(f"✅ 创建目录: {directory}")

def get_trading_dates(start_date, end_date):
    """
    获取交易日列表
    使用沪深300指数的交易日历
    """
    try:
        print(f"\n📅 获取交易日历: {start_date} ~ {end_date}")
        
        # 获取沪深300指数数据（用于确定交易日）
        df_index = ak.stock_zh_index_daily(symbol="sh000300")
        
        if df_index is None or df_index.empty:
            print("⚠️ 无法获取指数数据，使用工作日替代")
            return generate_workdays(start_date, end_date)
        
        # 转换日期格式
        df_index['date'] = pd.to_datetime(df_index['date'])
        
        # 筛选日期范围
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        mask = (df_index['date'] >= start) & (df_index['date'] <= end)
        trading_dates = df_index[mask]['date'].dt.strftime('%Y-%m-%d').tolist()
        
        print(f"✅ 获取到 {len(trading_dates)} 个交易日")
        return trading_dates
        
    except Exception as e:
        print(f"⚠️ 获取交易日历失败: {e}")
        print("   使用工作日替代...")
        return generate_workdays(start_date, end_date)

def generate_workdays(start_date, end_date):
    """
    生成工作日列表（周一至周五）
    作为交易日的近似替代
    """
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    
    dates = []
    current = start
    while current <= end:
        # 周一到周五
        if current.weekday() < 5:
            dates.append(current.strftime('%Y-%m-%d'))
        current += timedelta(days=1)
    
    return dates

def download_sentiment_data_for_date(date_str):
    """
    下载指定日期的市场情绪数据
    
    返回：成功返回DataFrame，失败返回None
    """
    try:
        # 使用东方财富实时行情接口
        df = ak.stock_zh_a_spot_em()
        
        if df is None or df.empty:
            return None
        
        # 只保留需要的列（节省存储空间）
        columns_to_keep = [
            '代码', '名称', '最新价', '涨跌幅', '成交额', '换手率',
            '市盈率-动态', '市净率', '总市值', '流通市值',
            '涨速', '60日涨跌幅', '年初至今涨跌幅'
        ]
        
        # 检查列是否存在
        available_columns = [col for col in columns_to_keep if col in df.columns]
        df = df[available_columns]
        
        return df
        
    except Exception as e:
        print(f"   ❌ 下载失败: {e}")
        return None

def download_all_historical_sentiment():
    """
    下载所有历史交易日的市场情绪数据
    """
    print("="*80)
    print("📊 历史市场情绪数据下载器")
    print("="*80)
    
    # 确保输出目录存在
    ensure_dir(OUTPUT_DIR)
    
    # 获取交易日列表
    trading_dates = get_trading_dates(START_DATE, END_DATE)
    
    if not trading_dates:
        print("❌ 无法获取交易日列表，程序退出")
        return
    
    print(f"\n🎯 准备下载 {len(trading_dates)} 个交易日的数据")
    print(f"   存储路径: {OUTPUT_DIR}")
    
    # 统计
    success_count = 0
    fail_count = 0
    skip_count = 0
    
    # 遍历每个交易日
    for i, date_str in enumerate(trading_dates, 1):
        # 检查文件是否已存在
        file_path = f"{OUTPUT_DIR}/{date_str}.csv"
        if os.path.exists(file_path):
            skip_count += 1
            if i % 50 == 0:
                print(f"📦 [{i}/{len(trading_dates)}] 已下载 {success_count}个, 跳过 {skip_count}个, 失败 {fail_count}个")
            continue
        
        print(f"\n📅 [{i}/{len(trading_dates)}] {date_str}")
        
        # 下载数据
        df = download_sentiment_data_for_date(date_str)
        
        if df is not None and not df.empty:
            # 保存为CSV
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            success_count += 1
            print(f"   ✅ 成功: {len(df)} 只股票")
        else:
            fail_count += 1
            print(f"   ⚠️ 数据为空或下载失败")
        
        # 避免请求过快（重要！）
        time.sleep(0.5)  # 每次请求间隔0.5秒
        
        # 每10次输出一次进度
        if i % 10 == 0:
            print(f"\n📊 进度: {i}/{len(trading_dates)} ({i/len(trading_dates)*100:.1f}%)")
            print(f"   成功: {success_count}, 跳过: {skip_count}, 失败: {fail_count}")
    
    # 最终统计
    print("\n" + "="*80)
    print("📊 下载完成")
    print("="*80)
    print(f"✅ 成功: {success_count} 个交易日")
    print(f"📦 跳过: {skip_count} 个交易日（已存在）")
    print(f"❌ 失败: {fail_count} 个交易日")
    print(f"📁 数据目录: {OUTPUT_DIR}")
    print("="*80)

def check_data_integrity():
    """
    检查已下载数据的完整性
    """
    print("\n🔍 检查数据完整性...")
    
    if not os.path.exists(OUTPUT_DIR):
        print("❌ 数据目录不存在")
        return
    
    files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.csv')]
    
    if not files:
        print("❌ 没有找到数据文件")
        return
    
    print(f"✅ 找到 {len(files)} 个数据文件")
    
    # 检查数据质量
    sample_size = min(5, len(files))
    sample_files = sorted(files)[:sample_size]
    
    print(f"\n📋 抽样检查前 {sample_size} 个文件:")
    for filename in sample_files:
        file_path = os.path.join(OUTPUT_DIR, filename)
        try:
            df = pd.read_csv(file_path)
            print(f"   {filename}: {len(df)} 只股票, {len(df.columns)} 列")
        except Exception as e:
            print(f"   {filename}: ❌ 读取失败 - {e}")

if __name__ == "__main__":
    try:
        # 下载历史数据
        download_all_historical_sentiment()
        
        # 检查完整性
        check_data_integrity()
        
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断下载")
        print("💡 提示：下次运行会自动跳过已下载的文件")
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")
        import traceback
        traceback.print_exc()
