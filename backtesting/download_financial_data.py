# -*- coding: utf-8 -*-
"""
下载A股财务数据到本地
包含：ROE、净利润增长率、资产负债率、营收增长率
"""

import akshare as ak
import pandas as pd
import os
from datetime import datetime
import time

# 数据保存目录
FINANCIAL_DATA_DIR = '/Users/hcx/Documents/股票工具/fin-agent/data/financial_data'

# 创建目录
if not os.path.exists(FINANCIAL_DATA_DIR):
    os.makedirs(FINANCIAL_DATA_DIR)
    print(f"✅ 创建目录: {FINANCIAL_DATA_DIR}")

def download_financial_indicators():
    """
    下载A股财务指标数据
    使用AKShare的东方财富接口批量下载
    """
    print("\n" + "="*60)
    print("📊 开始下载A股财务指标数据")
    print("="*60)
    
    try:
        # 使用东方财富接口获取全部A股财务指标
        print("\n1️⃣ 下载主要财务指标（ROE、净利润等）...")
        print("   接口：stock_financial_analysis_indicator")
        
        df_indicator = ak.stock_financial_analysis_indicator()
        
        if df_indicator is not None and not df_indicator.empty:
            # 保存原始数据
            save_path = f"{FINANCIAL_DATA_DIR}/all_stocks_financial_indicators.csv"
            df_indicator.to_csv(save_path, index=False, encoding='utf-8-sig')
            print(f"   ✅ 已保存 {len(df_indicator)} 条记录")
            print(f"   📁 文件路径: {save_path}")
            
            # 显示数据预览
            print(f"\n   📋 数据预览:")
            print(df_indicator.head(3))
            print(f"\n   📊 数据列: {list(df_indicator.columns)}")
            print(f"   📏 数据形状: {df_indicator.shape}")
            
            # 按股票代码分别保存（方便查询）
            if '股票代码' in df_indicator.columns or 'symbol' in df_indicator.columns:
                code_col = '股票代码' if '股票代码' in df_indicator.columns else 'symbol'
                print(f"\n   🗂️ 正在按股票代码拆分保存...")
                
                unique_stocks = df_indicator[code_col].unique()
                print(f"   共 {len(unique_stocks)} 只股票")
                
                for i, stock_code in enumerate(unique_stocks, 1):
                    if i % 500 == 0:
                        print(f"   进度: {i}/{len(unique_stocks)}")
                    
                    stock_data = df_indicator[df_indicator[code_col] == stock_code]
                    stock_file = f"{FINANCIAL_DATA_DIR}/{stock_code}_financial.csv"
                    stock_data.to_csv(stock_file, index=False, encoding='utf-8-sig')
                
                print(f"   ✅ 已拆分保存 {len(unique_stocks)} 个文件")
        else:
            print("   ⚠️ 未获取到数据")
            
    except Exception as e:
        print(f"   ❌ 下载财务指标失败: {e}")
        import traceback
        print(traceback.format_exc())

def download_alternative_data():
    """
    使用备选方案下载财务数据（东财）
    """
    print("\n" + "="*60)
    print("📊 使用备选方案下载财务数据（东财）")
    print("="*60)
    
    try:
        # 下载东方财富财务指标数据
        print("\n💡 下载东方财富财务指标...")
        df_em = ak.stock_financial_analysis_indicator()
        
        if df_em is not None and not df_em.empty:
            save_path = f"{FINANCIAL_DATA_DIR}/em_financial_indicators.csv"
            df_em.to_csv(save_path, index=False, encoding='utf-8-sig')
            print(f"   ✅ 已保存 {len(df_em)} 条记录")
            print(f"   📁 文件路径: {save_path}")
            
            # 显示前几行
            print("\n📋 数据预览:")
            print(df_em.head())
            print(f"\n📊 数据列: {list(df_em.columns)}")
        else:
            print("   ⚠️ 未获取到数据")
            
    except Exception as e:
        print(f"   ❌ 下载失败: {e}")

def create_financial_index():
    """
    创建财务数据索引文件，方便快速查询
    """
    print("\n" + "="*60)
    print("📑 创建财务数据索引")
    print("="*60)
    
    index_data = []
    
    # 遍历所有财务数据文件
    for filename in os.listdir(FINANCIAL_DATA_DIR):
        if filename.endswith('.csv'):
            file_path = os.path.join(FINANCIAL_DATA_DIR, filename)
            try:
                df = pd.read_csv(file_path)
                index_data.append({
                    'filename': filename,
                    'records': len(df),
                    'columns': ','.join(df.columns.tolist()[:5]),  # 前5列
                    'date': datetime.now().strftime('%Y-%m-%d')
                })
                print(f"   ✅ {filename}: {len(df)} 条记录")
            except Exception as e:
                print(f"   ❌ {filename}: 读取失败 - {e}")
    
    # 保存索引
    if index_data:
        df_index = pd.DataFrame(index_data)
        index_path = f"{FINANCIAL_DATA_DIR}/data_index.csv"
        df_index.to_csv(index_path, index=False, encoding='utf-8-sig')
        print(f"\n✅ 索引文件已保存: {index_path}")

if __name__ == "__main__":
    print("\n🚀 开始下载A股财务数据")
    print(f"📅 下载时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 方法1：下载分类财务指标
    download_financial_indicators()
    
    # 方法2：备选方案（东财全量数据）
    download_alternative_data()
    
    # 创建索引
    create_financial_index()
    
    print("\n" + "="*60)
    print("✅ 财务数据下载完成！")
    print("="*60)
    print(f"📁 数据目录: {FINANCIAL_DATA_DIR}")
    print("\n💡 提示:")
    print("   - 财务数据已保存到本地CSV文件")
    print("   - 可以使用 data_index.csv 查看数据概况")
    print("   - 建议定期（每季度）更新财务数据")
