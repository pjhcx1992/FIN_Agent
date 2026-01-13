# -*- coding: utf-8 -*-
"""
下载A股实时市场数据（包含PE、PB、市值等基本面指标）
"""

import akshare as ak
import pandas as pd
import os
from datetime import datetime

# 数据保存目录
MARKET_DATA_DIR = '/Users/hcx/Documents/股票工具/fin-agent/data/market_data'

# 创建目录
if not os.path.exists(MARKET_DATA_DIR):
    os.makedirs(MARKET_DATA_DIR)
    print(f"✅ 创建目录: {MARKET_DATA_DIR}")

def download_market_data():
    """
    下载A股实时行情数据（东方财富）
    包含：代码、名称、最新价、涨跌幅、市盈率、市净率、总市值、流通市值、换手率等
    """
    print("\n" + "="*60)
    print("📊 开始下载A股市场数据")
    print("="*60)
    
    try:
        print("\n💡 使用 stock_zh_a_spot_em 接口...")
        print("   数据来源：东方财富")
        
        # 获取A股实时行情
        df = ak.stock_zh_a_spot_em()
        
        if df is not None and not df.empty:
            # 保存完整数据
            save_path = f"{MARKET_DATA_DIR}/a_stock_spot_data.csv"
            df.to_csv(save_path, index=False, encoding='utf-8-sig')
            print(f"\n✅ 成功下载 {len(df)} 只股票")
            print(f"📁 文件路径: {save_path}")
            
            # 显示数据预览
            print(f"\n📋 数据预览:")
            display_cols = ['代码', '名称', '最新价', '涨跌幅', '市盈率-动态', '市净率', '总市值', '换手率']
            available_cols = [col for col in display_cols if col in df.columns]
            print(df[available_cols].head(5))
            
            print(f"\n📊 可用列（共{len(df.columns)}列）:")
            for i, col in enumerate(df.columns, 1):
                print(f"  {i:2d}. {col}")
            
            print(f"\n📏 数据形状: {df.shape}")
            
            # 按股票代码保存（方便查询）
            print(f"\n🗂️ 正在按股票代码拆分保存...")
            stock_dir = f"{MARKET_DATA_DIR}/stocks"
            if not os.path.exists(stock_dir):
                os.makedirs(stock_dir)
            
            for i, row in df.iterrows():
                if i % 1000 == 0 and i > 0:
                    print(f"  进度: {i}/{len(df)}")
                
                stock_code = str(row['代码'])
                stock_data = row.to_frame().T
                stock_file = f"{stock_dir}/{stock_code}_market.csv"
                stock_data.to_csv(stock_file, index=False, encoding='utf-8-sig')
            
            print(f"✅ 已拆分保存 {len(df)} 个文件到 {stock_dir}")
            
            # 创建索引
            create_index(df)
            
            return True
        else:
            print("❌ 未获取到数据")
            return False
            
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        import traceback
        print(traceback.format_exc())
        return False

def create_index(df):
    """
    创建数据索引，统计基本面数据分布
    """
    print("\n" + "="*60)
    print("📑 创建数据索引")
    print("="*60)
    
    try:
        # 统计信息
        stats = {
            '总股票数': len(df),
            '有市盈率数据': df['市盈率-动态'].notna().sum() if '市盈率-动态' in df.columns else 0,
            '有市净率数据': df['市净率'].notna().sum() if '市净率' in df.columns else 0,
            '有总市值数据': df['总市值'].notna().sum() if '总市值' in df.columns else 0,
            '有换手率数据': df['换手率'].notna().sum() if '换手率' in df.columns else 0,
        }
        
        print("\n📊 数据完整性统计:")
        for key, value in stats.items():
            percentage = (value / stats['总股票数'] * 100) if stats['总股票数'] > 0 else 0
            print(f"  {key}: {value} ({percentage:.1f}%)")
        
        # 市盈率分布
        if '市盈率-动态' in df.columns:
            pe_data = df['市盈率-动态'].dropna()
            if len(pe_data) > 0:
                print(f"\n💰 市盈率(PE)分布:")
                print(f"  中位数: {pe_data.median():.2f}")
                print(f"  平均值: {pe_data.mean():.2f}")
                print(f"  PE < 30: {(pe_data < 30).sum()} 只 ({(pe_data < 30).sum()/len(pe_data)*100:.1f}%)")
                print(f"  PE < 20: {(pe_data < 20).sum()} 只 ({(pe_data < 20).sum()/len(pe_data)*100:.1f}%)")
        
        # 市净率分布
        if '市净率' in df.columns:
            pb_data = df['市净率'].dropna()
            if len(pb_data) > 0:
                print(f"\n📈 市净率(PB)分布:")
                print(f"  中位数: {pb_data.median():.2f}")
                print(f"  平均值: {pb_data.mean():.2f}")
                print(f"  PB < 3: {(pb_data < 3).sum()} 只 ({(pb_data < 3).sum()/len(pb_data)*100:.1f}%)")
                print(f"  PB < 2: {(pb_data < 2).sum()} 只 ({(pb_data < 2).sum()/len(pb_data)*100:.1f}%)")
        
        # 总市值分布
        if '总市值' in df.columns:
            mv_data = df['总市值'].dropna() / 100000000  # 转换为亿
            if len(mv_data) > 0:
                print(f"\n🏢 总市值分布:")
                print(f"  中位数: {mv_data.median():.2f}亿")
                print(f"  平均值: {mv_data.mean():.2f}亿")
                print(f"  > 50亿: {(mv_data > 50).sum()} 只 ({(mv_data > 50).sum()/len(mv_data)*100:.1f}%)")
                print(f"  > 100亿: {(mv_data > 100).sum()} 只 ({(mv_data > 100).sum()/len(mv_data)*100:.1f}%)")
        
        # 保存索引
        index_data = {
            'download_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_stocks': len(df),
            'data_completeness': stats
        }
        
        index_path = f"{MARKET_DATA_DIR}/data_index.txt"
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(f"数据下载时间: {index_data['download_time']}\n")
            f.write(f"股票总数: {index_data['total_stocks']}\n\n")
            f.write("数据完整性:\n")
            for key, value in stats.items():
                f.write(f"  {key}: {value}\n")
        
        print(f"\n✅ 索引文件已保存: {index_path}")
        
    except Exception as e:
        print(f"❌ 创建索引失败: {e}")

if __name__ == "__main__":
    print("\n🚀 开始下载A股市场数据")
    print(f"📅 下载时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    success = download_market_data()
    
    print("\n" + "="*60)
    if success:
        print("✅ 市场数据下载完成！")
        print("="*60)
        print(f"📁 数据目录: {MARKET_DATA_DIR}")
        print("\n💡 提示:")
        print("   - 市场数据包含PE、PB、市值、换手率等基本面指标")
        print("   - 数据已保存到本地CSV文件")
        print("   - 建议每天收盘后更新一次")
    else:
        print("❌ 市场数据下载失败！")
        print("="*60)
