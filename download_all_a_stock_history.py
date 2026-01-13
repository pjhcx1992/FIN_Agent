"""
A股全量历史数据下载工具
下载所有A股股票过去2年的历史数据到本地
"""

import akshare as ak
import pandas as pd
import os
import time
from datetime import datetime, timedelta
import warnings
import threading
from queue import Queue
import concurrent.futures
from pathlib import Path

warnings.filterwarnings('ignore')

class AllAStockHistoryDownloader:
    """A股全量历史数据下载器"""
    
    def __init__(self, data_dir='all_a_stock_data'):
        """
        初始化下载器
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = data_dir
        self.ensure_directory()
        self.success_count = 0
        self.fail_count = 0
        self.lock = threading.Lock()
        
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
            return []
    
    def download_single_stock(self, code):
        """
        下载单只股票历史数据
        
        Args:
            code: 股票代码
            
        Returns:
            tuple: (code, success, df or None)
        """
        try:
            # 计算日期范围（过去2年）
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')
            
            # 根据股票代码确定市场
            if code.startswith('6'):
                symbol = f"{code}.SH"
            else:
                symbol = f"{code}.SZ"
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在下载 {symbol}")
            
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
                
                print(f"[{datetime.now().strftime('%H:%M:%S')}] {symbol} 数据下载完成: {len(df)} 条记录")
                return code, True, df
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] {symbol} 没有数据或数据为空")
                return code, False, None
                
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 下载 {code} 数据失败: {str(e)}")
            return code, False, None
    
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
            return True
        return False
    
    def worker(self, code_queue, result_queue):
        """
        工作线程函数
        
        Args:
            code_queue: 股票代码队列
            result_queue: 结果队列
        """
        while True:
            try:
                code = code_queue.get(timeout=1)
                if code is None:
                    break
                
                # 下载数据
                code, success, df = self.download_single_stock(code)
                
                # 保存数据
                if success and df is not None:
                    saved = self.save_stock_data(df, code)
                    if saved:
                        result_queue.put((code, True))
                        with self.lock:
                            self.success_count += 1
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] {code} 数据已保存")
                    else:
                        result_queue.put((code, False))
                        with self.lock:
                            self.fail_count += 1
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] {code} 保存失败")
                else:
                    result_queue.put((code, False))
                    with self.lock:
                        self.fail_count += 1
                
                # 控制请求频率
                time.sleep(0.5)
                
                code_queue.task_done()
            except Exception:
                break
    
    def download_all_stocks_parallel(self, max_workers=3):
        """
        并行下载所有股票历史数据
        
        Args:
            max_workers: 最大并发数
        """
        # 获取股票代码列表
        codes = self.get_all_a_stock_codes()
        
        if not codes:
            print("未能获取到股票代码列表")
            return
        
        print(f"开始并行下载 {len(codes)} 只股票的历史数据...")
        print(f"使用 {max_workers} 个并发线程")
        
        # 创建队列
        code_queue = Queue()
        result_queue = Queue()
        
        # 添加所有代码到队列
        for code in codes:
            code_queue.put(code)
        
        # 创建并启动工作线程
        threads = []
        for i in range(max_workers):
            t = threading.Thread(target=self.worker, args=(code_queue, result_queue))
            t.start()
            threads.append(t)
        
        # 等待所有任务完成
        code_queue.join()
        
        # 发送停止信号
        for i in range(max_workers):
            code_queue.put(None)
        
        # 等待所有线程结束
        for t in threads:
            t.join()
        
        print(f"\n下载完成!")
        print(f"成功: {self.success_count} 只")
        print(f"失败: {self.fail_count} 只")
        print(f"数据保存目录: {self.data_dir}")
    
    def download_all_stocks_sequential(self):
        """
        顺序下载所有股票历史数据（备用方案）
        """
        # 获取股票代码列表
        codes = self.get_all_a_stock_codes()
        
        if not codes:
            print("未能获取到股票代码列表")
            return
        
        print(f"开始顺序下载 {len(codes)} 只股票的历史数据...")
        
        success_count = 0
        fail_count = 0
        
        for i, code in enumerate(codes):
            print(f"\n[{i+1}/{len(codes)}] 正在处理: {code}")
            
            # 下载数据
            code, success, df = self.download_single_stock(code)
            
            if success and df is not None:
                # 保存数据
                saved = self.save_stock_data(df, code)
                if saved:
                    success_count += 1
                    print(f"{code} 数据已保存")
                else:
                    fail_count += 1
                    print(f"{code} 保存失败")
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
    print("A股全量历史数据下载工具")
    print("="*50)
    
    # 创建下载器
    downloader = AllAStockHistoryDownloader('all_a_stock_data_2years')
    
    print("\n即将开始下载所有A股股票过去2年的历史数据")
    print("这可能需要几个小时，请耐心等待...")
    print("下载的股票数量取决于A股市场的实际股票数量")
    
    confirm = input("\n确认继续? (y/n): ").strip().lower()
    if confirm == 'y':
        print("\n选择下载方式:")
        print("1. 并行下载 (更快，但可能对服务器造成压力)")
        print("2. 顺序下载 (较慢，但更稳定)")
        
        choice = input("请选择 (1/2): ").strip()
        
        if choice == "1":
            # 获取用户指定的并发数
            max_workers_input = input("请输入并发数 (建议1-5，默认3): ").strip()
            max_workers = int(max_workers_input) if max_workers_input.isdigit() else 3
            max_workers = min(max_workers, 10)  # 限制最大并发数
            downloader.download_all_stocks_parallel(max_workers=max_workers)
        else:
            downloader.download_all_stocks_sequential()
    
    print(f"\n任务完成!")
    print(f"数据已保存在目录: {downloader.data_dir}")

if __name__ == "__main__":
    main()