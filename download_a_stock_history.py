"""
A股历史数据下载工具
下载过去2年A股所有股票的历史数据到本地
"""

import akshare as ak
import pandas as pd
import os
import time
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class AStockHistoryDownloader:
    """A股历史数据下载器"""
    
    def __init__(self, data_dir='a_stock_data'):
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
    
    def get_all_a_stock_codes(self):
        """
        获取所有A股股票代码
        
        Returns:
            股票代码列表
        """
        print("正在获取A股股票列表...")
        try:
            # 获取A股实时行情数据
            stock_list = ak.stock_zh_a_spot_em()
            
            # 获取股票代码列表
            codes = stock_list['代码'].tolist()
            print(f"获取到 {len(codes)} 只A股股票")
            
            return codes
        except Exception as e:
            print(f"获取股票列表失败: {str(e)}")
            # 返回一些常用的股票代码作为示例
            return ['000001', '000002', '600000', '600036', '000858']
    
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
    
    def download_all_stocks(self, max_stocks=None, delay=0.5):
        """
        下载所有股票历史数据
        
        Args:
            max_stocks: 最大下载股票数量 (用于测试)
            delay: 请求间隔时间 (秒)
        """
        # 计算日期范围（过去2年）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')
        
        print(f"开始下载过去2年A股历史数据...")
        print(f"日期范围: {start_date} 到 {end_date}")
        
        # 获取股票代码列表
        codes = self.get_all_a_stock_codes()
        
        if max_stocks:
            codes = codes[:max_stocks]
            print(f"限制下载数量: {max_stocks}")
        
        success_count = 0
        fail_count = 0
        
        for i, code in enumerate(codes):
            print(f"\n[{i+1}/{len(codes)}] 正在处理: {code}")
            
            # 下载数据
            df = self.download_single_stock(code, start_date, end_date)
            
            if df is not None:
                # 保存数据
                self.save_stock_data(df, code)
                success_count += 1
            else:
                fail_count += 1
            
            # 控制请求频率
            if delay > 0:
                time.sleep(delay)
        
        print(f"\n下载完成!")
        print(f"成功: {success_count} 只")
        print(f"失败: {fail_count} 只")
        print(f"数据保存目录: {self.data_dir}")
    
    def download_selected_stocks(self, codes, max_workers=5):
        """
        下载选定股票的历史数据
        
        Args:
            codes: 股票代码列表
            max_workers: 最大并发数
        """
        # 计算日期范围（过去2年）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')
        
        print(f"开始下载选定股票历史数据...")
        print(f"日期范围: {start_date} 到 {end_date}")
        print(f"股票数量: {len(codes)}")
        
        success_count = 0
        fail_count = 0
        
        for i, code in enumerate(codes):
            print(f"\n[{i+1}/{len(codes)}] 正在处理: {code}")
            
            # 下载数据
            df = self.download_single_stock(code, start_date, end_date)
            
            if df is not None:
                # 保存数据
                self.save_stock_data(df, code)
                success_count += 1
            else:
                fail_count += 1
            
            # 控制请求频率
            time.sleep(0.5)
        
        print(f"\n下载完成!")
        print(f"成功: {success_count} 只")
        print(f"失败: {fail_count} 只")
        print(f"数据保存目录: {self.data_dir}")

def main():
    """主函数"""
    print("A股历史数据下载工具")
    print("="*50)
    
    # 创建下载器
    downloader = AStockHistoryDownloader('a_stock_data_2years')
    
    # 询问用户下载选项
    print("\n请选择下载选项:")
    print("1. 下载所有A股股票（过去2年）")
    print("2. 下载部分股票用于测试")
    print("3. 下载自定义股票列表")
    
    choice = input("\n请输入选择 (1/2/3): ").strip()
    
    if choice == "1":
        # 下载所有股票（可能需要很长时间）
        print("\n注意: 下载所有A股股票可能需要数小时，请耐心等待...")
        confirm = input("确认继续? (y/n): ").strip().lower()
        if confirm == 'y':
            downloader.download_all_stocks()
    
    elif choice == "2":
        # 下载部分股票用于测试
        max_stocks = input("请输入要下载的股票数量 (默认10): ").strip()
        max_stocks = int(max_stocks) if max_stocks.isdigit() else 10
        downloader.download_all_stocks(max_stocks=max_stocks)
    
    elif choice == "3":
        # 下载自定义股票列表
        print("请输入股票代码，用逗号分隔 (例如: 000001,000002,600000):")
        codes_input = input().strip()
        if codes_input:
            codes = [code.strip() for code in codes_input.split(',')]
            downloader.download_selected_stocks(codes)
    
    else:
        print("无效选择，程序退出")

if __name__ == "__main__":
    main()