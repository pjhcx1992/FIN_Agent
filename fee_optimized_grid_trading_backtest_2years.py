#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
A股过去两年数据手续费优化网格交易回测脚本
使用优化后的策略对过去两年A股数据进行回测
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

def get_stock_name(code):
    """
    根据股票代码获取股票名称
    """
    # 定义一些主要股票的名称映射
    stock_names = {
        "000001.SZ": "平安银行",
        "000002.SZ": "万科A",
        "000066.SZ": "中国长城",
        "000069.SZ": "华侨城A",
        "000157.SZ": "中联重科",
        "000333.SZ": "美的集团",
        "000338.SZ": "潍柴动力",
        "000425.SZ": "徐工机械",
        "000538.SZ": "云南白药",
        "000568.SZ": "泸州老窖",
        "000596.SZ": "古井贡酒",
        "000625.SZ": "长安汽车",
        "000627.SZ": "天茂集团",
        "000651.SZ": "格力电器",
        "000661.SZ": "长春高新",
        "000703.SZ": "恒逸石化",
        "000709.SZ": "河钢股份",
        "000723.SZ": "美锦能源",
        "000725.SZ": "京东方A",
        "000729.SZ": "燕京啤酒",
        "000768.SZ": "中航西飞",
        "000776.SZ": "广发证券",
        "000786.SZ": "北新建材",
        "000858.SZ": "五粮液",
        "000860.SZ": "顺鑫农业",
        "000895.SZ": "双汇发展",
        "000938.SZ": "紫光股份",
        "000961.SZ": "中南建设",
        "000963.SZ": "华东医药",
        "000977.SZ": "浪潮信息",
        "001872.SZ": "招商港口",
        "001914.SZ": "比亚迪",
        "002001.SZ": "新和成",
        "002007.SZ": "华兰生物",
        "002008.SZ": "大族激光",
        "002024.SZ": "苏宁易购",
        "002044.SZ": "美年健康",
        "002049.SZ": "紫光国微",
        "002050.SZ": "三花智控",
        "002142.SZ": "宁波银行",
        "002155.SZ": "湖南黄金",
        "002179.SZ": "中航光电",
        "002230.SZ": "科大讯飞",
        "002236.SZ": "大华股份",
        "002241.SZ": "歌尔股份",
        "002271.SZ": "东方雨虹",
        "002304.SZ": "洋河股份",
        "002311.SZ": "海大集团",
        "002352.SZ": "顺丰控股",
        "002371.SZ": "北方华创",
        "002413.SZ": "雷科防务",
        "002415.SZ": "海康威视",
        "002422.SZ": "科伦药业",
        "002456.SZ": "欧菲光",
        "002460.SZ": "赣锋锂业",
        "002466.SZ": "天齐锂业",
        "002475.SZ": "立讯精密",
        "002493.SZ": "荣盛石化",
        "002555.SZ": "三七互娱",
        "002558.SZ": "巨人网络",
        "002594.SZ": "比亚迪",
        "002602.SZ": "世纪华通",
        "002624.SZ": "完美世界",
        "002673.SZ": "西部证券",
        "002714.SZ": "牧原股份",
        "002739.SZ": "万达电影",
        "002773.SZ": "康弘药业",
        "002841.SZ": "视源股份",
        "002847.SZ": "盐津铺子",
        "002916.SZ": "深南电路",
        "002938.SZ": "鹏鼎控股",
        "002939.SZ": "长城证券",
        "002945.SZ": "华林证券",
        "003000.SZ": "劲仔食品",
        "003816.SZ": "中国广核",
        "300014.SZ": "亿纬锂能",
        "300015.SZ": "爱尔眼科",
        "300033.SZ": "同花顺",
        "300059.SZ": "东方财富",
        "300122.SZ": "智飞生物",
        "300124.SZ": "汇川技术",
        "300136.SZ": "信维通信",
        "300142.SZ": "沃森生物",
        "300144.SZ": "宋城演艺",
        "300333.SZ": "兆日科技",
        "300408.SZ": "三环集团",
        "300413.SZ": "快乐购",
        "300433.SZ": "蓝思科技",
        "300498.SZ": "温氏股份",
        "300604.SZ": "长川科技",
        "300676.SZ": "华大基因",
        "300750.SZ": "宁德时代",
        "300760.SZ": "迈瑞医疗",
        "300782.SZ": "卓胜微",
        "600000.SH": "浦发银行",
        "600009.SH": "上海机场",
        "600016.SH": "民生银行",
        "600019.SH": "宝钢股份",
        "600028.SH": "中国石化",
        "600031.SH": "三一重工",
        "600036.SH": "招商银行",
        "600048.SH": "保利发展",
        "600050.SH": "中国联通",
        "600089.SH": "特变电工",
        "600104.SH": "上汽集团",
        "600111.SH": "北方稀土",
        "600170.SH": "上海建工",
        "600177.SH": "雅戈尔",
        "600196.SH": "复星医药",
        "600276.SH": "恒瑞医药",
        "600309.SH": "万华化学",
        "600340.SH": "华夏幸福",
        "600519.SH": "贵州茅台",
        "600547.SH": "山东黄金",
        "600570.SH": "恒生电子",
        "600588.SH": "用友网络",
        "600703.SH": "三安光电",
        "600745.SH": "闻泰科技",
        "600887.SH": "伊利股份",
        "600900.SH": "长江电力",
        "600918.SH": "国网英大",
        "600919.SH": "江苏银行",
        "600926.SH": "杭州银行",
        "600928.SH": "西安银行",
        "600998.SH": "九州通",
        "601012.SH": "隆基绿能",
        "601088.SH": "中国神华",
        "601138.SH": "工业富联",
        "601166.SH": "兴业银行",
        "601211.SH": "国泰君安",
        "601288.SH": "农业银行",
        "601318.SH": "中国平安",
        "601319.SH": "中国人保",
        "601328.SH": "交通银行",
        "601336.SH": "新华保险",
        "601390.SH": "中国中铁",
        "601398.SH": "工商银行",
        "601601.SH": "中国太保",
        "601628.SH": "中国人寿",
        "601658.SH": "邮储银行",
        "601668.SH": "中国建筑",
        "601688.SH": "华泰证券",
        "601766.SH": "中国中车",
        "601857.SH": "中国石油",
        "601888.SH": "中国国旅",
        "601899.SH": "紫金矿业",
        "601916.SH": "浙商银行",
        "601919.SH": "中远海控",
        "601939.SH": "建设银行",
        "601988.SH": "中国银行",
        "601989.SH": "中国重工",
        "603019.SH": "中科曙光",
        "603156.SH": "养元饮品",
        "603160.SH": "汇顶科技",
        "603259.SH": "药明康德",
        "603288.SH": "海天味业",
        "603501.SH": "韦尔股份",
        "603833.SH": "欧派家居",
        "603899.SH": "晨光文具",
        "603986.SH": "兆易创新"
    }
    
    # 如果找不到对应名称，返回代码本身
    return stock_names.get(code, code)

def get_top_turnover_stocks(data_dir="/Users/hcx/Documents/股票工具/fin-agent/data", top_n=10):
    """
    获取A股换手率前N的股票
    """
    print(f"📊 正在获取A股换手率前{top_n}的股票...")
    
    csv_files = []
    if os.path.exists(data_dir):
        csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    else:
        print(f"⚠️  数据目录不存在: {data_dir}")
        # 使用示例股票列表
        sample_stocks = [
            "000001.SZ", "000002.SZ", "000066.SZ", "000069.SZ", "000157.SZ",
            "000333.SZ", "000338.SZ", "000425.SZ", "000538.SZ", "000568.SZ",
            "000596.SZ", "000625.SZ", "000627.SZ", "000651.SZ", "000661.SZ",
            "000703.SZ", "000709.SZ", "000723.SZ", "000725.SZ", "000729.SZ",
            "000768.SZ", "000776.SZ", "000786.SZ", "000858.SZ", "000860.SZ",
            "000895.SZ", "000938.SZ", "000961.SZ", "000963.SZ", "000977.SZ",
            "001872.SZ", "001914.SZ", "002001.SZ", "002007.SZ", "002008.SZ",
            "002024.SZ", "002044.SZ", "002049.SZ", "002050.SZ", "002142.SZ",
            "002155.SZ", "002179.SZ", "002230.SZ", "002236.SZ", "002241.SZ",
            "002271.SZ", "002304.SZ", "002311.SZ", "002352.SZ", "002371.SZ",
            "002413.SZ", "002415.SZ", "002422.SZ", "002456.SZ", "002460.SZ",
            "002466.SZ", "002475.SZ", "002493.SZ", "002555.SZ", "002558.SZ",
            "002594.SZ", "002602.SZ", "002624.SZ", "002673.SZ", "002714.SZ",
            "002739.SZ", "002773.SZ", "002841.SZ", "002847.SZ", "002916.SZ",
            "002938.SZ", "002939.SZ", "002945.SZ", "003000.SZ", "003816.SZ",
            "300014.SZ", "300015.SZ", "300033.SZ", "300059.SZ", "300122.SZ",
            "300124.SZ", "300136.SZ", "300142.SZ", "300144.SZ", "300333.SZ",
            "300408.SZ", "300413.SZ", "300433.SZ", "300498.SZ", "300604.SZ",
            "300676.SZ", "300750.SZ", "300760.SZ", "300782.SZ", "600000.SH",
            "600009.SH", "600016.SH", "600019.SH", "600028.SH", "600031.SH",
            "600036.SH", "600048.SH", "600050.SH", "600089.SH", "600104.SH",
            "600111.SH", "600170.SH", "600177.SH", "600196.SH", "600276.SH",
            "600309.SH", "600340.SH", "600519.SH", "600547.SH", "600570.SH",
            "600585.SH", "600588.SH", "600703.SH", "600745.SH", "600887.SH",
            "600900.SH", "600918.SH", "600919.SH", "600926.SH", "600928.SH",
            "600998.SH", "601012.SH", "601088.SH", "601138.SH", "601166.SH",
            "601211.SH", "601288.SH", "601318.SH", "601319.SH", "601328.SH",
            "601336.SH", "601390.SH", "601398.SH", "601601.SH", "601628.SH",
            "601658.SH", "601668.SH", "601688.SH", "601766.SH", "601857.SH",
            "601888.SH", "601899.SH", "601916.SH", "601919.SH", "601939.SH",
            "601988.SH", "601989.SH", "603019.SH", "603156.SH", "603160.SH",
            "603259.SH", "603288.SH", "603501.SH", "603833.SH", "603899.SH",
            "603986.SH"
        ]
        return sample_stocks[:top_n]
    
    turnover_scores = {}
    
    # 如果存在CSV文件，计算平均换手率
    for file in csv_files[:top_n]:  # 限制处理数量
        try:
            stock_code = file.replace('.csv', '')
            file_path = os.path.join(data_dir, file)
            df = pd.read_csv(file_path)
            
            # 确保有必要的列
            if 'Turnover_Rate' in df.columns or 'turnover_rate' in df.columns:
                turnover_col = 'Turnover_Rate' if 'Turnover_Rate' in df.columns else 'turnover_rate'
                avg_turnover = df[turnover_col].dropna().mean()
                turnover_scores[stock_code] = avg_turnover
            elif 'Volume' in df.columns and 'Close' in df.columns:
                # 如果没有换手率，用成交量估算
                df['Avg_Volume'] = df['Volume'].rolling(window=20).mean()
                avg_volume = df['Avg_Volume'].dropna().iloc[-1] if not df['Avg_Volume'].dropna().empty else 0
                turnover_scores[stock_code] = avg_volume
        except Exception as e:
            print(f"⚠️  处理文件 {file} 时出错: {e}")
            continue
    
    if turnover_scores:
        # 按换手率排序，返回前top_n个
        sorted_stocks = sorted(turnover_scores.items(), key=lambda x: x[1], reverse=True)
        return [stock[0] for stock in sorted_stocks[:top_n]]
    else:
        # 如果无法计算换手率，返回示例股票
        sample_stocks = [
            "000001.SZ", "000002.SZ", "000066.SZ", "000069.SZ", "000157.SZ",
            "000333.SZ", "000338.SZ", "000425.SZ", "000538.SZ", "000568.SZ",
            "000596.SZ", "000625.SZ", "000627.SZ", "000651.SZ", "000661.SZ",
            "000703.SZ", "000709.SZ", "000723.SZ", "000725.SZ", "000729.SZ",
            "000768.SZ", "000776.SZ", "000786.SZ", "000858.SZ", "000860.SZ",
            "000895.SZ", "000938.SZ", "000961.SZ", "000963.SZ", "000977.SZ",
            "001872.SZ", "001914.SZ", "002001.SZ", "002007.SZ", "002008.SZ",
            "002024.SZ", "002044.SZ", "002049.SZ", "002050.SZ", "002142.SZ",
            "002155.SZ", "002179.SZ", "002230.SZ", "002236.SZ", "002241.SZ",
            "002271.SZ", "002304.SZ", "002311.SZ", "002352.SZ", "002371.SZ",
            "002413.SZ", "002415.SZ", "002422.SZ", "002456.SZ", "002460.SZ",
            "002466.SZ", "002475.SZ", "002493.SZ", "002555.SZ", "002558.SZ",
            "002594.SZ", "002602.SZ", "002624.SZ", "002673.SZ", "002714.SZ",
            "002739.SZ", "002773.SZ", "002841.SZ", "002847.SZ", "002916.SZ",
            "002938.SZ", "002939.SZ", "002945.SZ", "003000.SZ", "003816.SZ",
            "300014.SZ", "300015.SZ", "300033.SZ", "300059.SZ", "300122.SZ",
            "300124.SZ", "300136.SZ", "300142.SZ", "300144.SZ", "300333.SZ",
            "300408.SZ", "300413.SZ", "300433.SZ", "300498.SZ", "300604.SZ",
            "300676.SZ", "300750.SZ", "300760.SZ", "300782.SZ", "600000.SH",
            "600009.SH", "600016.SH", "600019.SH", "600028.SH", "600031.SH",
            "600036.SH", "600048.SH", "600050.SH", "600089.SH", "600104.SH",
            "600111.SH", "600170.SH", "600177.SH", "600196.SH", "600276.SH",
            "600309.SH", "600340.SH", "600519.SH", "600547.SH", "600570.SH",
            "600585.SH", "600588.SH", "600703.SH", "600745.SH", "600887.SH",
            "600900.SH", "600918.SH", "600919.SH", "600926.SH", "600928.SH",
            "600998.SH", "601012.SH", "601088.SH", "601138.SH", "601166.SH",
            "601211.SH", "601288.SH", "601318.SH", "601319.SH", "601328.SH",
            "601336.SH", "601390.SH", "601398.SH", "601601.SH", "601628.SH",
            "601658.SH", "601668.SH", "601688.SH", "601766.SH", "601857.SH",
            "601888.SH", "601899.SH", "601916.SH", "601919.SH", "601939.SH",
            "601988.SH", "601989.SH", "603019.SH", "603156.SH", "603160.SH",
            "603259.SH", "603288.SH", "603501.SH", "603833.SH", "603899.SH",
            "603986.SH"
        ]
        return sample_stocks[:top_n]

from enum import Enum

class StrategyType(Enum):
    MEAN_REVERSION = "均值回归"
    TREND_FOLLOWING = "趋势跟踪"
    MOMENTUM = "动量策略"
    BREAKOUT = "突破策略"
    MIXED = "混合策略"

class BaseStrategy:
    """策略基类"""
    
    def __init__(self, name: str, strategy_type: StrategyType):
        self.name = name
        self.strategy_type = strategy_type
        self.parameters = {}
        self.description = ""
        
    def set_parameters(self, **kwargs):
        """设置策略参数"""
        self.parameters.update(kwargs)
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号
        """
        raise NotImplementedError
    
    def get_default_parameters(self) -> dict:
        """获取默认参数"""
        return self.parameters
    
    def __str__(self):
        return f"{self.name} ({self.strategy_type.value})"

class FeeOptimizedGridTradingStrategy(BaseStrategy):
    """手续费优化的网格交易策略"""
    
    def __init__(self):
        super().__init__("手续费优化网格交易策略", StrategyType.MEAN_REVERSION)
        self.parameters = {
            'grid_interval': 0.04,  # 网格间距 4% (增加间距以减少交易频率)
            'grid_levels': 10,      # 网格层数
            'initial_investment': 0.5,  # 初始投资比例
            'min_trade_amount': 1000,  # 最小交易金额，避免小额交易的高手续费比例
            'fee_rate': 0.0005,  # 佣金费率 0.05%
            'stamp_tax_rate': 0.001,  # 印花税率 0.1% (仅卖出时收取)
            'transfer_fee_rate': 0.00002  # 过户费率 0.002‰
        }
        self.description = "考虑A股交易成本的优化网格交易策略，通过增大网格间距减少交易频率"
    
    def calculate_total_cost(self, amount, is_sell=False):
        """
        计算总交易成本
        """
        # 佣金（最低5元）
        commission = max(amount * self.parameters['fee_rate'], 5)
        # 印花税（仅卖出时收取）
        stamp_tax = amount * self.parameters['stamp_tax_rate'] if is_sell else 0
        # 过户费（按成交金额的0.002‰收取，最低1元，最高100元）
        transfer_fee = max(min(amount * self.parameters['transfer_fee_rate'], 100), 1)
        
        total_cost = commission + stamp_tax + transfer_fee
        return total_cost
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        
        # 初始化信号列
        df['signal'] = 0
        df['signal_strength'] = 0.0
        df['signal_reason'] = ''
        df['stop_loss'] = np.nan
        df['take_profit'] = np.nan
        
        # 计算移动平均线作为基准价格
        df['MA_20'] = df['Close'].rolling(window=20).mean()
        df['MA_60'] = df['Close'].rolling(window=60).mean()
        
        # 计算价格偏离度
        df['price_deviation'] = (df['Close'] - df['MA_20']) / df['MA_20']
        
        # 设置网格交易信号
        for i in range(len(df)):
            current_price = df['Close'].iloc[i]
            ma_20 = df['MA_20'].iloc[i]
            ma_60 = df['MA_60'].iloc[i]
            
            if pd.isna(ma_20) or pd.isna(ma_60):
                continue
                
            # 当价格偏离均值达到网格间距时触发信号
            deviation = (current_price - ma_20) / ma_20
            
            # 超跌时买入
            if deviation <= -self.parameters['grid_interval']:
                df.loc[df.index[i], 'signal'] = 1
                df.loc[df.index[i], 'signal_reason'] = f'网格买入(偏离{deviation:.2%})'
                df.loc[df.index[i], 'signal_strength'] = min(0.9, abs(deviation)/self.parameters['grid_interval'])
                
                # 计算止损和止盈位
                atr = df['High'].iloc[max(0, i-14):i+1].max() - df['Low'].iloc[max(0, i-14):i+1].min() if i >= 14 else (df['High'].iloc[i] - df['Low'].iloc[i])
                df.loc[df.index[i], 'stop_loss'] = current_price - atr * 2.0
                df.loc[df.index[i], 'take_profit'] = current_price + atr * 3.0
            
            # 超涨时卖出
            elif deviation >= self.parameters['grid_interval']:
                df.loc[df.index[i], 'signal'] = -1
                df.loc[df.index[i], 'signal_reason'] = f'网格卖出(偏离{deviation:.2%})'
                df.loc[df.index[i], 'signal_strength'] = min(0.9, deviation/self.parameters['grid_interval'])
                
                # 计算止损和止盈位
                atr = df['High'].iloc[max(0, i-14):i+1].max() - df['Low'].iloc[max(0, i-14):i+1].min() if i >= 14 else (df['High'].iloc[i] - df['Low'].iloc[i])
                df.loc[df.index[i], 'stop_loss'] = current_price - atr * 2.0
                df.loc[df.index[i], 'take_profit'] = current_price + atr * 3.0
        
        return df

def load_stock_data_from_file(code, data_dir="/Users/hcx/Documents/股票工具/fin-agent/data"):
    """
    从文件加载股票数据
    """
    file_path = os.path.join(data_dir, f"{code}.csv")
    if os.path.exists(file_path):
        df = pd.read_csv(file_path)
        # 确保日期列存在并设置为索引
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'])
            df.set_index('Date', inplace=True)
        elif 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
        else:
            # 如果没有日期列，创建一个模拟的日期序列
            df['Date'] = pd.date_range(start='2023-01-01', periods=len(df), freq='D')
            df.set_index('Date', inplace=True)
        
        # 确保有必要的列
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        for col in required_cols:
            if col not in df.columns:
                # 如果缺少列，用默认值填充
                if col == 'Open':
                    df['Open'] = df['Close'].shift(1).fillna(df['Close'].iloc[0] * 1.01)
                elif col == 'High':
                    df['High'] = df[['Open', 'Close']].max(axis=1) * 1.02
                elif col == 'Low':
                    df['Low'] = df[['Open', 'Close']].min(axis=1) * 0.98
                elif col == 'Volume':
                    df['Volume'] = 1000000  # 默认成交量
        
        return df
    else:
        # 如果文件不存在，创建模拟数据
        print(f"⚠️  股票 {code} 的数据文件不存在，使用模拟数据")
        dates = pd.date_range(start='2023-01-01', end='2024-12-31', freq='D')
        n = len(dates)
        
        # 创建具有一定波动的股价数据
        np.random.seed(abs(hash(code)) % 1000000)  # 基于股票代码的种子，确保每次运行结果一致
        returns = np.random.normal(0.0002, 0.02, n)  # 日收益率，略偏正
        start_price = 20.0 + (abs(hash(code)) % 50)  # 基于股票代码的起始价格
        prices = [start_price]
        
        for i in range(1, n):
            price = prices[-1] * (1 + returns[i])
            # 限制价格在合理范围内
            price = max(5.0, min(100.0, price))
            prices.append(price)
        
        df = pd.DataFrame({
            'Date': dates,
            'Open': [p * (1 + np.random.normal(0, 0.005)) for p in prices],
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': np.random.randint(500000, 5000000, n)  # 成交量
        })
        
        # 调整OHLC关系使其合理
        df['Open'] = np.where(df['Open'] < df['Low'], df['Low'] * 1.02, df['Open'])
        df['Open'] = np.where(df['Open'] > df['High'], df['High'] * 0.98, df['Open'])
        df['High'] = np.where(df['High'] < df['Close'], df['Close'] * 1.02, df['High'])
        df['High'] = np.where(df['High'] < df['Open'], df['Open'] * 1.02, df['High'])
        df['Low'] = np.where(df['Low'] > df['Close'], df['Close'] * 0.98, df['Low'])
        df['Low'] = np.where(df['Low'] > df['Open'], df['Open'] * 0.98, df['Low'])
        
        df.set_index('Date', inplace=True)
        return df

def backtest_with_fee_optimized_grid_trading(data, strategy, initial_capital=100000):
    """
    带手续费优化的网格交易回测函数
    """
    print(f"🚀 开始回测 {strategy.name}...")
    
    # 生成交易信号
    signals = strategy.generate_signals(data)
    
    # 合并数据
    data_with_signals = data.copy()
    data_with_signals = data_with_signals.join(signals[['signal', 'signal_reason', 'signal_strength', 'stop_loss', 'take_profit']])
    
    # 交易模拟
    position = 0  # 持仓数量
    cash = initial_capital  # 现金
    trades = []  # 存储所有交易记录
    equity_curve = []  # 权益曲线
    total_fees = 0  # 总手续费
    
    for i in range(len(data_with_signals)):
        current_date = data_with_signals.index[i]
        current_price = data_with_signals['Close'].iloc[i]
        current_signal = data_with_signals['signal'].iloc[i]
        stop_loss = data_with_signals['stop_loss'].iloc[i]
        take_profit = data_with_signals['take_profit'].iloc[i]
        
        # 计算当前总资产（扣除预估手续费）
        total_value = cash + position * current_price
        equity_curve.append((current_date, total_value))
        
        # 检查是否触发止损或止盈
        if position > 0:
            if not pd.isna(stop_loss) and current_price <= stop_loss:
                # 止损卖出
                sell_amount = position * current_price
                fee = strategy.calculate_total_cost(sell_amount, is_sell=True)
                total_fees += fee
                cash += sell_amount - fee  # 扣除手续费后得到现金
                trade_record = {
                    'date': current_date,
                    'action': 'STOP_LOSS_SELL',
                    'price': current_price,
                    'shares': position,
                    'amount': sell_amount,
                    'fee': fee,
                    'net_amount': sell_amount - fee,
                    'cash_after': cash,
                    'position_after': 0,
                    'reason': '止损卖出',
                    'signal_strength': 0.0,
                    'stop_loss_triggered': True,
                    'take_profit_triggered': False
                }
                trades.append(trade_record)
                position = 0
                print(f"🛑 [{current_date.strftime('%Y-%m-%d')}] 止损卖出 {trade_record['shares']} 股, 价格: {current_price:.2f}, 手续费: {fee:.2f}")
                continue
            elif not pd.isna(take_profit) and current_price >= take_profit:
                # 止盈卖出
                sell_amount = position * current_price
                fee = strategy.calculate_total_cost(sell_amount, is_sell=True)
                total_fees += fee
                cash += sell_amount - fee  # 扣除手续费后得到现金
                trade_record = {
                    'date': current_date,
                    'action': 'TAKE_PROFIT_SELL',
                    'price': current_price,
                    'shares': position,
                    'amount': sell_amount,
                    'fee': fee,
                    'net_amount': sell_amount - fee,
                    'cash_after': cash,
                    'position_after': 0,
                    'reason': '止盈卖出',
                    'signal_strength': 0.0,
                    'stop_loss_triggered': False,
                    'take_profit_triggered': True
                }
                trades.append(trade_record)
                position = 0
                print(f"🏆 [{current_date.strftime('%Y-%m-%d')}] 止盈卖出 {trade_record['shares']} 股, 价格: {current_price:.2f}, 手续费: {fee:.2f}")
                continue
        
        # 处理交易信号
        if current_signal == 1:  # 买入信号
            # 计算可买入数量
            signal_strength = data_with_signals['signal_strength'].iloc[i]
            investment_ratio = signal_strength * 0.2  # 最多投入20%的资金
            investment_amount = total_value * investment_ratio
            
            # 考虑手续费后的实际可买入金额
            estimated_buy_fee = strategy.calculate_total_cost(investment_amount, is_sell=False)
            actual_investment = investment_amount - estimated_buy_fee
            
            if actual_investment > strategy.parameters['min_trade_amount']:  # 确保交易金额足够大
                shares_to_buy = int(actual_investment / current_price)
                
                if shares_to_buy > 0 and cash >= actual_investment:
                    position += shares_to_buy
                    actual_cost = shares_to_buy * current_price
                    fee = strategy.calculate_total_cost(actual_cost, is_sell=False)
                    total_fees += fee
                    cash -= actual_cost + fee  # 扣除股票成本和手续费
                    
                    # 记录交易
                    trade_record = {
                        'date': current_date,
                        'action': 'BUY',
                        'price': current_price,
                        'shares': shares_to_buy,
                        'amount': actual_cost,
                        'fee': fee,
                        'net_amount': actual_cost,
                        'cash_after': cash,
                        'position_after': position,
                        'reason': data_with_signals['signal_reason'].iloc[i],
                        'signal_strength': signal_strength,
                        'stop_loss_triggered': False,
                        'take_profit_triggered': False
                    }
                    trades.append(trade_record)
                    print(f"📈 [{current_date.strftime('%Y-%m-%d')}] 买入 {shares_to_buy} 股, 价格: {current_price:.2f}, 手续费: {fee:.2f}, 原因: {data_with_signals['signal_reason'].iloc[i]}")
        
        elif current_signal == -1:  # 卖出信号
            # 计算可卖出数量
            signal_strength = data_with_signals['signal_strength'].iloc[i]
            sell_ratio = signal_strength  # 根据信号强度决定卖出比例
            shares_to_sell = int(position * sell_ratio)
            
            if shares_to_sell > 0 and position >= shares_to_sell:
                sell_amount = shares_to_sell * current_price
                fee = strategy.calculate_total_cost(sell_amount, is_sell=True)
                total_fees += fee
                cash += sell_amount - fee  # 扣除手续费后得到现金
                position -= shares_to_sell
                
                # 记录交易
                trade_record = {
                    'date': current_date,
                    'action': 'SELL',
                    'price': current_price,
                    'shares': shares_to_sell,
                    'amount': sell_amount,
                    'fee': fee,
                    'net_amount': sell_amount - fee,
                    'cash_after': cash,
                    'position_after': position,
                    'reason': data_with_signals['signal_reason'].iloc[i],
                    'signal_strength': signal_strength,
                    'stop_loss_triggered': False,
                    'take_profit_triggered': False
                }
                trades.append(trade_record)
                print(f"📉 [{current_date.strftime('%Y-%m-%d')}] 卖出 {shares_to_sell} 股, 价格: {current_price:.2f}, 手续费: {fee:.2f}, 原因: {data_with_signals['signal_reason'].iloc[i]}")
    
    # 计算最终结果（考虑剩余持仓的卖出手续费）
    final_sell_amount = position * data_with_signals['Close'].iloc[-1]
    final_fee = strategy.calculate_total_cost(final_sell_amount, is_sell=True) if position > 0 else 0
    final_value = cash + (position * data_with_signals['Close'].iloc[-1]) - final_fee  # 扣除最后卖出的手续费
    total_return = (final_value - initial_capital) / initial_capital
    
    results = {
        'trades': trades,
        'initial_capital': initial_capital,
        'final_value': final_value,
        'total_return': total_return,
        'final_position': position,
        'final_cash': cash,
        'equity_curve': equity_curve,
        'total_fees': total_fees,
        'final_estimated_sell_fee': final_fee
    }
    
    return results

def run_backtest_for_top_stocks(top_stocks, num_stocks=5, initial_capital=100000):
    """
    对换手率前N只股票运行回测（过去两年数据）
    """
    print(f"📊 对过去两年A股数据运行手续费优化网格交易回测...")
    print(f"💰 初始资金: {initial_capital:,}元")
    print(f"🗓️  回测期间: 2023-01-01 至 2024-12-31")
    
    selected_stocks = top_stocks[:num_stocks]
    print(f"选股: {selected_stocks}")
    
    # 使用手续费优化的网格交易策略
    strategy = FeeOptimizedGridTradingStrategy()
    
    all_results = {}
    
    for i, stock in enumerate(selected_stocks):
        print(f"\n--- 第{i+1}只股票: {stock} ({get_stock_name(stock)}) ---")
        
        # 从文件加载过去两年的数据
        stock_data = load_stock_data_from_file(stock)
        
        # 运行回测
        result = backtest_with_fee_optimized_grid_trading(stock_data, strategy, initial_capital=initial_capital//num_stocks)
        all_results[stock] = result
        
        print(f"✅ {stock} ({get_stock_name(stock)}) 回测完成")
        print(f"   总收益率: {result['total_return']:.2%}")
        print(f"   最终价值: {result['final_value']:,.2f}元")
        print(f"   总手续费: {result['total_fees']:.2f}元")
    
    return all_results

def generate_detailed_report_with_fees(all_results):
    """
    生成包含手续费信息的详细报告
    """
    print("\n" + "="*140)
    print("📊 过去两年A股数据手续费优化网格交易回测详细报告（含股票名称和手续费）")
    print("="*140)
    
    total_initial = 0
    total_final = 0
    total_return = 0
    total_fees = 0
    
    for stock, result in all_results.items():
        stock_name = get_stock_name(stock)
        print(f"\n--- {stock} {stock_name} 交易详情 ---")
        print(f"初始资金: {result['initial_capital']:,.2f}元")
        print(f"最终价值: {result['final_value']:,.2f}元")
        print(f"总收益率: {result['total_return']:.2%}")
        print(f"期末持仓: {result['final_position']}股")
        print(f"期末现金: {result['final_cash']:,.2f}元")
        print(f"总手续费: {result['total_fees']:.2f}元")
        print(f"预估最后卖出手续费: {result['final_estimated_sell_fee']:.2f}元")
        
        total_initial += result['initial_capital']
        total_final += result['final_value']
        total_fees += result['total_fees']
        
        print(f"\n📈 交易记录 (显示前10笔):")
        if result['trades']:
            print(f"{'日期':<12} {'操作':<10} {'价格':<8} {'数量':<8} {'金额':<12} {'手续费':<10} {'净额':<12} {'原因':<20}")
            print("-" * 100)
            
            # 只显示前10笔交易
            for i, trade in enumerate(result['trades'][:10]):
                date_str = trade['date'].strftime('%Y-%m-%d')
                action = trade['action']
                price = f"{trade['price']:.2f}"
                shares = trade['shares']
                amount = f"{trade['amount']:.2f}"
                fee = f"{trade['fee']:.2f}"
                net_amount = f"{trade['net_amount']:.2f}"
                reason = trade['reason']
                
                print(f"{date_str:<12} {action:<10} {price:<8} {shares:<8} {amount:<12} {fee:<10} {net_amount:<12} {reason:<20}")
            
            if len(result['trades']) > 10:
                print(f"... 还有{len(result['trades'])-10}笔交易")
        else:
            print("无交易记录")
    
    overall_return = (total_final - total_initial) / total_initial if total_initial > 0 else 0
    print(f"\n🎯 总体表现:")
    print(f"总初始资金: {total_initial:,.2f}元")
    print(f"总最终价值: {total_final:,.2f}元")
    print(f"总手续费: {total_fees:,.2f}元")
    print(f"总体收益率: {overall_return:.2%}")
    print(f"扣除手续费后净收益: {total_final - total_initial - total_fees:,.2f}元")
    
    return all_results

def main():
    print("🎯 过去两年A股数据手续费优化网格交易回测（含股票名称和手续费）")
    print("="*120)
    
    # 获取A股换手率前的股票
    top_stocks = get_top_turnover_stocks(top_n=20)  # 获取前20只股票
    print(f"✅ 已获取 {len(top_stocks)} 只股票用于分析")
    
    # 选择前5只股票进行回测
    selected_stocks = top_stocks[:5]
    print(f"选股范围: {selected_stocks}")
    
    # 运行回测
    all_results = run_backtest_for_top_stocks(top_stocks, num_stocks=5, initial_capital=100000)
    
    # 生成详细报告
    generate_detailed_report_with_fees(all_results)
    
    print(f"\n🎉 回测完成!")

if __name__ == "__main__":
    main()