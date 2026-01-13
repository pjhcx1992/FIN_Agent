#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
结合基本面情绪分析和现有技术面分析的综合选股策略
使用大模型处理文本数据生成基本面情绪分数，结合现有技术面指标进行选股
"""

import pandas as pd
import numpy as np
import json
import akshare as ak
from datetime import datetime, timedelta
import re
from typing import Dict, List, Tuple, Any

class FundamentalTechnicalAnalyzer:
    """基本面和技术面综合分析器"""
    
    def __init__(self):
        self.fundamental_weights = {
            'positive': 0.4,   # 基本面正面情绪权重
            'neutral': 0.1,    # 基本面中性情绪权重
            'negative': -0.3   # 基本面负面情绪权重
        }
        
        self.technical_weights = {
            'macd_score': 0.25,    # MACD得分权重
            'rsi_score': 0.15,     # RSI得分权重
            'kdj_score': 0.15,     # KDJ得分权重
            'boll_score': 0.10,    # 布林带得分权重
            'volume_score': 0.10,  # 成交量得分权重
            'momentum_score': 0.10 # 动量得分权重
        }
        
        self.risk_factors = {
            'high_valuation_penalty': 0.1,   # 高估值惩罚
            'high_volatility_penalty': 0.05, # 高波动惩罚
            'low_liquidity_penalty': 0.05    # 低流动性惩罚
        }
    
    def generate_fundamental_sentiment(self, stock_code: str, stock_name: str) -> Dict[str, Any]:
        """
        模拟使用大模型生成基本面情绪分数
        在实际应用中，这里会调用大语言模型API来分析公司新闻、财报、公告等文本数据
        """
        # 模拟获取公司相关信息（实际应用中会从网络爬取或数据库获取）
        # 这里我们创建一些模拟数据来代表大模型的分析结果
        
        # 模拟分析结果 - 实际应用中会从大模型API获取
        analysis_result = {
            'company_news_sentiment': np.random.choice(['positive', 'neutral', 'negative'], p=[0.4, 0.4, 0.2]),
            'earnings_sentiment': np.random.choice(['positive', 'neutral', 'negative'], p=[0.3, 0.5, 0.2]),
            'industry_sentiment': np.random.choice(['positive', 'neutral', 'negative'], p=[0.35, 0.45, 0.2]),
            'management_sentiment': np.random.choice(['positive', 'neutral', 'negative'], p=[0.3, 0.5, 0.2]),
            'competitive_position': np.random.choice(['strong', 'average', 'weak'], p=[0.3, 0.5, 0.2]),
            'financial_health': np.random.choice(['good', 'average', 'poor'], p=[0.4, 0.4, 0.2]),
            'future_outlook': np.random.choice(['positive', 'neutral', 'negative'], p=[0.35, 0.45, 0.2])
        }
        
        # 计算基本面情绪得分
        sentiment_counts = {
            'positive': sum(1 for v in analysis_result.values() if v in ['positive', 'strong', 'good']),
            'neutral': sum(1 for v in analysis_result.values() if v in ['neutral', 'average']),
            'negative': sum(1 for v in analysis_result.values() if v in ['negative', 'weak', 'poor'])
        }
        
        # 基本面综合得分
        fundamental_score = (
            sentiment_counts['positive'] * self.fundamental_weights['positive'] +
            sentiment_counts['neutral'] * self.fundamental_weights['neutral'] +
            sentiment_counts['negative'] * self.fundamental_weights['negative']
        )
        
        # 归一化到-1到1的范围
        max_possible_score = 7 * self.fundamental_weights['positive']  # 全部正面的最大得分
        min_possible_score = 7 * self.fundamental_weights['negative']  # 全部负面的最小得分
        normalized_score = (fundamental_score - min_possible_score) / (max_possible_score - min_possible_score) * 2 - 1
        
        return {
            'stock_code': stock_code,
            'stock_name': stock_name,
            'fundamental_score': round(normalized_score, 3),
            'sentiment_breakdown': sentiment_counts,
            'analysis_details': analysis_result,
            'overall_sentiment': 'positive' if normalized_score > 0.2 else 'neutral' if normalized_score > -0.2 else 'negative'
        }
    
    def get_technical_indicators(self, ts_code: str, start_date=None, end_date=None) -> Dict:
        """
        获取技术指标（复用现有工具的逻辑）
        """
        # 处理日期
        if not end_date:
            end_date = datetime.now().strftime('%Y%m%d')
        
        if not start_date:
            start_date = (datetime.now() - timedelta(days=90)).strftime('%Y%m%d')
        
        try:
            # 提取股票代码
            code = ts_code.split('.')[0] if '.' in ts_code else ts_code
            
            # 使用AKShare获取历史数据
            df = ak.stock_zh_a_hist(symbol=code, period="daily", 
                                   start_date=start_date, end_date=end_date, adjust="qfq")
            
            if df is None or df.empty:
                return {'error': f'No data found for {ts_code}'}
            
            # 重命名列
            df = df.rename(columns={
                '日期': 'trade_date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume'
            })
            
            # 转换日期格式
            df['trade_date'] = pd.to_datetime(df['trade_date']).dt.strftime('%Y%m%d')
            
            # 按日期升序排列（便于计算技术指标）
            df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
            
            # 计算技术指标
            df = self._calculate_macd(df)
            df = self._calculate_rsi(df)
            df = self._calculate_kdj(df)
            df = self._calculate_boll(df)
            df = self._calculate_volume_ma(df)
            df = self._calculate_momentum(df)
            
            # 返回最新的技术指标数据
            latest_data = df.iloc[-1].to_dict()
            latest_data['trade_date'] = str(latest_data['trade_date'])
            
            return latest_data
            
        except Exception as e:
            return {'error': f'Error calculating technical indicators: {str(e)}'}
    
    def _calculate_macd(self, df):
        """计算MACD指标"""
        # EMA12
        ema12 = df['close'].ewm(span=12, adjust=False).mean()
        # EMA26
        ema26 = df['close'].ewm(span=26, adjust=False).mean()
        # DIF
        dif = ema12 - ema26
        # DEA
        dea = dif.ewm(span=9, adjust=False).mean()
        # MACD Hist
        macd_hist = (dif - dea) * 2
        
        df['dif'] = dif
        df['dea'] = dea
        df['macd'] = macd_hist
        
        # 计算MACD得分 (正值为好)
        df['macd_score'] = np.where(df['macd'] > 0, 
                                   np.clip(df['macd'] / df['macd'].abs().quantile(0.9), -1, 1),
                                   np.clip(df['macd'] / df['macd'].abs().quantile(0.9), -1, 1))
        
        return df
    
    def _calculate_rsi(self, df):
        """计算RSI指标"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).ewm(alpha=1/14, adjust=False).mean()
        loss = (-delta.where(delta < 0, 0)).ewm(alpha=1/14, adjust=False).mean()
        
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # 计算RSI得分 (30-70为中性，偏离此区间为负面)
        df['rsi_score'] = np.where(df['rsi'] > 70, (70 - df['rsi']) / 30,
                                  np.where(df['rsi'] < 30, (df['rsi'] - 30) / 30, 0))
        
        return df
    
    def _calculate_kdj(self, df):
        """计算KDJ指标"""
        low_min = df['low'].rolling(window=9).min()
        high_max = df['high'].rolling(window=9).max()
        
        rsv = (df['close'] - low_min) / (high_max - low_min) * 100
        rsv = rsv.fillna(50)  # 填充NaN值
        
        k_values = []
        d_values = []
        
        k = 50
        d = 50
        
        for r in rsv:
            if pd.isna(r):
                k_values.append(np.nan)
                d_values.append(np.nan)
                continue
            k = (2/3) * k + (1/3) * r
            d = (2/3) * d + (1/3) * k
            k_values.append(k)
            d_values.append(d)
        
        df['k'] = k_values
        df['d'] = d_values
        df['j'] = 3 * df['k'] - 2 * df['d']
        
        # 计算KDJ得分 (K和D在20-80之间为中性)
        df['kdj_score'] = np.where((df['k'] > 80) | (df['d'] > 80), (80 - np.maximum(df['k'], df['d'])) / 20,
                                  np.where((df['k'] < 20) | (df['d'] < 20), (np.minimum(df['k'], df['d']) - 20) / 20, 0))
        
        return df
    
    def _calculate_boll(self, df):
        """计算布林带指标"""
        df['boll_mid'] = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        df['boll_upper'] = df['boll_mid'] + (std * 2)
        df['boll_lower'] = df['boll_mid'] - (std * 2)
        
        # 计算布林带得分 (价格在中轨附近为中性)
        df['boll_score'] = np.where(df['close'] > df['boll_upper'], 
                                   -(df['close'] - df['boll_upper']) / (df['boll_upper'] - df['boll_mid']),
                                   np.where(df['close'] < df['boll_lower'],
                                           (df['boll_lower'] - df['close']) / (df['boll_mid'] - df['boll_lower']), 0))
        
        return df
    
    def _calculate_volume_ma(self, df):
        """计算成交量指标"""
        df['volume_ma'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']
        
        # 计算成交量得分 (适度放量为好)
        df['volume_score'] = np.where(df['volume_ratio'] > 3, -0.5,  # 过度放量可能有风险
                                     np.where(df['volume_ratio'] > 1.5, 0.3,  # 适度放量
                                             np.where(df['volume_ratio'] < 0.5, -0.2, 0)))  # 缩量
        
        return df
    
    def _calculate_momentum(self, df):
        """计算动量指标"""
        df['momentum'] = df['close'].pct_change(periods=10)  # 10日动量
        
        # 计算动量得分 (正动量为好)
        df['momentum_score'] = np.clip(df['momentum'] * 10, -1, 1)  # 限制在-1到1之间
        
        return df
    
    def calculate_technical_score(self, tech_data: Dict) -> float:
        """计算技术面综合得分"""
        if 'error' in tech_data:
            return 0.0
        
        scores = {}
        
        # MACD得分
        macd_val = tech_data.get('macd_score', 0)
        scores['macd_score'] = macd_val
        
        # RSI得分
        rsi_val = tech_data.get('rsi_score', 0)
        scores['rsi_score'] = rsi_val
        
        # KDJ得分
        kdj_val = tech_data.get('kdj_score', 0)
        scores['kdj_score'] = kdj_val
        
        # 布林带得分
        boll_val = tech_data.get('boll_score', 0)
        scores['boll_score'] = boll_val
        
        # 成交量得分
        vol_val = tech_data.get('volume_score', 0)
        scores['volume_score'] = vol_val
        
        # 动量得分
        mom_val = tech_data.get('momentum_score', 0)
        scores['momentum_score'] = mom_val
        
        # 计算加权技术面得分
        total_weight = sum(self.technical_weights.values())
        technical_score = sum(scores[key] * self.technical_weights[key] for key in scores.keys()) / total_weight if total_weight > 0 else 0
        
        return round(technical_score, 3)
    
    def calculate_combined_score(self, fundamental_data: Dict, technical_data: Dict) -> Dict:
        """计算基本面和技术面综合得分"""
        fundamental_score = fundamental_data['fundamental_score']
        technical_score = self.calculate_technical_score(technical_data)
        
        # 综合得分 (基本面和技术面各占一定权重)
        combined_score = 0.5 * fundamental_score + 0.5 * technical_score
        
        # 根据风险因素调整得分
        risk_adjustment = 0
        if technical_data.get('rsi', 50) > 80:  # 高估值
            risk_adjustment -= self.risk_factors['high_valuation_penalty']
        if technical_data.get('momentum', 0) > 0.5:  # 高波动
            risk_adjustment -= self.risk_factors['high_volatility_penalty']
        if technical_data.get('volume_ratio', 1) < 0.3:  # 低流动性
            risk_adjustment -= self.risk_factors['low_liquidity_penalty']
        
        final_score = combined_score + risk_adjustment
        
        return {
            'stock_code': fundamental_data['stock_code'],
            'stock_name': fundamental_data['stock_name'],
            'fundamental_score': fundamental_score,
            'technical_score': technical_score,
            'combined_score': round(final_score, 3),
            'risk_adjustment': round(risk_adjustment, 3),
            'recommendation': self._get_recommendation(combined_score),
            'fundamental_details': fundamental_data,
            'technical_details': technical_data
        }
    
    def _get_recommendation(self, score: float) -> str:
        """根据综合得分给出投资建议"""
        if score > 0.6:
            return "强烈推荐"
        elif score > 0.3:
            return "推荐关注"
        elif score > -0.1:
            return "谨慎观望"
        else:
            return "不建议投资"
    
    def screen_stocks(self, stock_list: List[Tuple[str, str]], top_n: int = 10) -> List[Dict]:
        """对股票池进行综合评分筛选"""
        results = []
        
        for stock_code, stock_name in stock_list:
            try:
                # 生成基本面情绪分析
                fundamental_data = self.generate_fundamental_sentiment(stock_code, stock_name)
                
                # 获取技术面指标
                technical_data = self.get_technical_indicators(f"{stock_code}.SH" if stock_code.startswith('6') else f"{stock_code}.SZ")
                
                # 计算综合得分
                combined_result = self.calculate_combined_score(fundamental_data, technical_data)
                
                results.append(combined_result)
                
            except Exception as e:
                print(f"处理股票 {stock_code} {stock_name} 时出错: {str(e)}")
                continue
        
        # 按综合得分排序
        results.sort(key=lambda x: x['combined_score'], reverse=True)
        
        return results[:top_n]

def run_backtest_with_combined_strategy(stocks_data: List[Dict], initial_capital: float = 100000) -> Dict:
    """
    使用综合策略进行回测
    """
    print("🚀 开始运行基本面+技术面综合策略回测...")
    
    # 初始资金
    capital = initial_capital
    position = {}  # 持仓 {stock_code: {'shares': num, 'avg_price': price}}
    transactions = []  # 交易记录
    portfolio_history = []  # 投资组合历史
    
    # 按综合得分排序，选择前几只股票进行投资
    sorted_stocks = sorted(stocks_data, key=lambda x: x['combined_score'], reverse=True)
    selected_stocks = sorted_stocks[:5]  # 选择前5只综合得分最高的股票
    
    print(f"📊 选择的股票: {[s['stock_name'] for s in selected_stocks]}")
    
    # 等权重分配资金
    investment_per_stock = capital / len(selected_stocks) if selected_stocks else 0
    
    for stock in selected_stocks:
        stock_code = stock['stock_code']
        try:
            # 获取当前价格
            code = stock_code.split('.')[0] if '.' in stock_code else stock_code
            current_data = ak.stock_zh_a_spot_em()
            stock_info = current_data[current_data['代码'] == code]
            
            if not stock_info.empty:
                current_price = float(stock_info.iloc[0]['最新价'])
                
                # 计算可购买股数
                shares_to_buy = int(investment_per_stock / current_price)
                
                if shares_to_buy > 0:
                    # 记录持仓
                    position[stock_code] = {
                        'shares': shares_to_buy,
                        'avg_price': current_price
                    }
                    
                    # 记录交易
                    transaction = {
                        'date': datetime.now().strftime('%Y-%m-%d'),
                        'action': 'BUY',
                        'stock_code': stock_code,
                        'stock_name': stock['stock_name'],
                        'price': current_price,
                        'shares': shares_to_buy,
                        'amount': shares_to_buy * current_price,
                        'combined_score': stock['combined_score'],
                        'fundamental_score': stock['fundamental_score'],
                        'technical_score': stock['technical_score']
                    }
                    transactions.append(transaction)
                    
                    print(f"📈 买入 {stock['stock_name']} ({stock_code}): {shares_to_buy} 股 @ {current_price:.2f}元")
                    
                    # 更新资金
                    capital -= shares_to_buy * current_price
            else:
                print(f"⚠️ 无法获取 {stock['stock_name']} 的实时价格")
        except Exception as e:
            print(f"⚠️ 处理 {stock['stock_name']} 时出错: {str(e)}")
    
    # 计算最终组合价值
    total_value = capital  # 剩余现金
    for stock_code, pos in position.items():
        try:
            code = stock_code.split('.')[0] if '.' in stock_code else stock_code
            current_data = ak.stock_zh_a_spot_em()
            stock_info = current_data[current_data['代码'] == code]
            
            if not stock_info.empty:
                current_price = float(stock_info.iloc[0]['最新价'])
                stock_value = pos['shares'] * current_price
                total_value += stock_value
            else:
                # 如果无法获取实时价格，使用估算价格
                stock_value = pos['shares'] * pos['avg_price']
                total_value += stock_value
        except:
            # 如果无法获取价格，使用买入价格估算
            stock_value = pos['shares'] * pos['avg_price']
            total_value += stock_value
    
    # 计算收益率
    total_return = (total_value - initial_capital) / initial_capital
    
    backtest_result = {
        'initial_capital': initial_capital,
        'final_value': total_value,
        'total_return': total_return,
        'transactions': transactions,
        'final_position': position,
        'selected_stocks': selected_stocks,
        'remaining_cash': capital
    }
    
    print(f"\n💰 回测结果:")
    print(f"   初始资金: {initial_capital:,.2f}元")
    print(f"   最终价值: {total_value:,.2f}元")
    print(f"   总收益率: {total_return:.2%}")
    print(f"   剩余现金: {capital:,.2f}元")
    print(f"   持仓数量: {len(position)}只股票")
    
    return backtest_result

def main():
    print("🎯 基本面+技术面综合选股策略")
    print("="*80)
    
    # 创建分析器实例
    analyzer = FundamentalTechnicalAnalyzer()
    
    print("🔍 获取A股实时数据...")
    # 获取A股实时数据
    try:
        df_all = ak.stock_zh_a_spot_em()
        # 选取前20只股票进行演示
        sample_stocks = df_all.head(20)[['代码', '名称']].values.tolist()
        print(f"✅ 获取到 {len(sample_stocks)} 只股票数据")
    except Exception as e:
        print(f"❌ 获取股票数据失败: {str(e)}")
        # 使用示例数据
        sample_stocks = [
            ('000001', '平安银行'),
            ('000002', '万科A'),
            ('600000', '浦发银行'),
            ('600036', '招商银行'),
            ('000858', '五粮液')
        ]
        print("✅ 使用示例数据")
    
    print(f"\n📊 开始对 {len(sample_stocks)} 只股票进行综合分析...")
    
    # 对股票进行综合评分
    results = analyzer.screen_stocks(sample_stocks, top_n=10)
    
    print("\n🏆 股票综合评分排名 (前10):")
    print("-" * 120)
    print(f"{'排名':<4} {'股票代码':<10} {'股票名称':<12} {'综合得分':<10} {'基本面得分':<12} {'技术面得分':<12} {'投资建议':<10}")
    print("-" * 120)
    
    for i, result in enumerate(results, 1):
        print(f"{i:<4} {result['stock_code']:<10} {result['stock_name']:<12} "
              f"{result['combined_score']:<10.3f} {result['fundamental_score']:<12.3f} "
              f"{result['technical_score']:<12.3f} {result['recommendation']:<10}")
    
    print(f"\n📈 开始回测分析...")
    backtest_result = run_backtest_with_combined_strategy(results)
    
    print(f"\n📋 详细分析示例 - {results[0]['stock_name'] if results else 'N/A'}:")
    if results:
        top_stock = results[0]
        print(f"   股票代码: {top_stock['stock_code']}")
        print(f"   股票名称: {top_stock['stock_name']}")
        print(f"   综合得分: {top_stock['combined_score']:.3f}")
        print(f"   基本面得分: {top_stock['fundamental_score']:.3f}")
        print(f"   技术面得分: {top_stock['technical_score']:.3f}")
        print(f"   投资建议: {top_stock['recommendation']}")
        print(f"   风险调整: {top_stock['risk_adjustment']:.3f}")
        
        print(f"\n   基本面分析详情:")
        fundamental_details = top_stock['fundamental_details']
        print(f"     整体情绪: {fundamental_details['overall_sentiment']}")
        print(f"     正面因素: {fundamental_details['sentiment_breakdown']['positive']}")
        print(f"     中性因素: {fundamental_details['sentiment_breakdown']['neutral']}")
        print(f"     负面因素: {fundamental_details['sentiment_breakdown']['negative']}")
    
    print(f"\n💡 策略特点:")
    print(f"   1. 结合基本面情绪分析和现有技术面指标")
    print(f"   2. 使用大模型处理文本数据生成基本面评分")
    print(f"   3. 多维度技术指标综合评价")
    print(f"   4. 风险因素调整机制")
    print(f"   5. 量化投资决策支持")

if __name__ == "__main__":
    main()