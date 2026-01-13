"""
A股历史数据下载工具 - 样本版
下载过去2年A股部分股票的历史数据到本地
"""

import akshare as ak
import pandas as pd
import os
import time
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class SampleAStockHistoryDownloader:
    """A股历史数据下载器 - 样本版"""
    
    def __init__(self, data_dir='sample_a_stock_data'):
        """
        初始化下载器
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = data_dir
        self.ensure_directory()
        
    def ensure_directory(self):
        """确保数据目录存在"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
            print(f"创建数据目录: {self.data_dir}")
    
    def download_single_stock(self, code, start_date, end_date):
        """
        下载单只股票历史数据
        
        Args:
            code: 股票代码
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            DataFrame or None
        """
        try:
            # 根据股票代码确定市场
            if code.startswith('6'):
                symbol = f"{code}.SH"
            else:
                symbol = f"{code}.SZ"
            
            print(f"正在下载 {symbol} 历史数据...")
            
            # 获取历史数据
            df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"  # 前复权
            )
            
            if df is not None and not df.empty:
                # 重命名列以符合标准格式
                df = df.rename(columns={
                    '日期': 'date',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume',
                    '成交额': 'amount',
                    '振幅': 'amplitude',
                    '涨跌幅': 'pct_change',
                    '涨跌额': 'change',
                    '换手率': 'turnover'
                })
                
                # 确保日期列为datetime类型
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date').reset_index(drop=True)
                
                print(f"{symbol} 数据下载完成: {len(df)} 条记录")
                return df
            else:
                print(f"{symbol} 没有数据或数据为空")
                return None
                
        except Exception as e:
            print(f"下载 {code} 数据失败: {str(e)}")
            return None
    
    def save_stock_data(self, df, code):
        """
        保存股票数据到本地
        
        Args:
            df: 股票数据DataFrame
            code: 股票代码
        """
        if df is not None and not df.empty:
            # 确定文件路径
            filename = f"{code}.csv"
            filepath = os.path.join(self.data_dir, filename)
            
            # 保存数据
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            print(f"数据已保存到: {filepath}")
    
    def download_sample_stocks(self):
        """
        下载样本股票历史数据
        """
        # 计算日期范围（过去2年）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')
        
        print(f"开始下载样本股票过去2年历史数据...")
        print(f"日期范围: {start_date} 到 {end_date}")
        
        # 定义样本股票列表（涵盖不同行业）
        sample_codes = [
            # 金融板块
            '600036',  # 招商银行
            '601398',  # 工商银行
            '601939',  # 建设银行
            '000001',  # 平安银行
            
            # 消费板块
            '000858',  # 五粮液
            '000568',  # 泸州老窖
            '600519',  # 贵州茅台
            '002304',  # 洋河股份
            
            # 科技板块
            '002415',  # 海康威视
            '300750',  # 宁德时代
            '002594',  # 比亚迪
            '300059',  # 东方财富
            
            # 制造业
            '000002',  # 万科A
            '000651',  # 格力电器
            '002475',  # 立讯精密
            '002027',  # 分众传媒
            
            # 能源板块
            '601857',  # 中国石油
            '601288',  # 农业银行
            '600028',  # 中国石化
            '601088',  # 中国神华
        ]
        
        print(f"样本股票数量: {len(sample_codes)}")
        print("股票列表:", sample_codes)
        
        success_count = 0
        fail_count = 0
        
        for i, code in enumerate(sample_codes):
            print(f"\n[{i+1}/{len(sample_codes)}] 正在处理: {code}")
            
            # 下载数据
            df = self.download_single_stock(code, start_date, end_date)
            
            if df is not None:
                # 保存数据
                self.save_stock_data(df, code)
                success_count += 1
            else:
                fail_count += 1
            
            # 控制请求频率
            time.sleep(1)
        
        print(f"\n样本下载完成!")
        print(f"成功: {success_count} 只")
        print(f"失败: {fail_count} 只")
        print(f"数据保存目录: {self.data_dir}")
        
        return success_count, fail_count

def main():
    """主函数"""
    print("A股历史数据下载工具 - 样本版")
    print("="*50)
    
    # 创建下载器
    downloader = SampleAStockHistoryDownloader('sample_a_stock_data_2years')
    
    # 下载样本数据
    success_count, fail_count = downloader.download_sample_stocks()
    
    print(f"\n任务完成! 成功下载 {success_count} 只股票的数据")
    
    # 显示数据目录结构
    print(f"\n数据已保存在目录: {downloader.data_dir}")
    files = os.listdir(downloader.data_dir)
    print(f"共生成 {len(files)} 个CSV文件:")
    for file in files[:10]:  # 只显示前10个
        print(f"  - {file}")
    if len(files) > 10:
        print(f"  ... 还有 {len(files)-10} 个文件")

if __name__ == "__main__":
    main()