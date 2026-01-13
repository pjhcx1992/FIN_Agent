#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
个股分析模板
结合基本面情绪分析和技术面指标的综合个股分析框架
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import json
from typing import Dict, List, Tuple, Any

class StockAnalysisTemplate:
    """个股分析模板类"""
    
    def __init__(self):
        self.analysis_template = {
            'core_highlights': [],      # 核心亮点
            'main_risks': [],          # 主要风险
            'technical_analysis': {},   # 技术面分析
            'fundamental_analysis': {}, # 基本面分析
            'valuation_metrics': {},    # 估值指标
            'operation_strategy': {},   # 操作策略
            'rating': '',              # 评级
            'summary': ''              # 总结
        }
    
    def get_stock_info(self, ts_code: str) -> Dict:
        """获取股票基本信息"""
        try:
            # 提取股票代码
            code = ts_code.split('.')[0] if '.' in ts_code else ts_code
            
            # 获取实时数据
            df = ak.stock_zh_a_spot_em()
            stock_info = df[df['代码'] == code]
            
            if stock_info.empty:
                return {'error': f'No data found for {ts_code}'}
            
            stock_row = stock_info.iloc[0]
            
            return {
                'ts_code': ts_code,
                'name': stock_row['名称'],
                'current_price': float(stock_row['最新价']),
                'change_percent': float(stock_row['涨跌幅']),
                'volume': float(stock_row['成交量']),
                'amount': float(stock_row['成交额']),
                'pe_ttm': float(stock_row['市盈率-动态']) if pd.notna(stock_row['市盈率-动态']) else 0,
                'pb': float(stock_row['市净率']) if pd.notna(stock_row['市净率']) else 0,
                'turnover_rate': float(stock_row['换手率']) if pd.notna(stock_row['换手率']) else 0,
                'volume_ratio': float(stock_row['量比']) if pd.notna(stock_row['量比']) else 0,
                'total_mv': float(stock_row['总市值']) / 100000000 if pd.notna(stock_row['总市值']) else 0,  # 亿元
                'circ_mv': float(stock_row['流通市值']) / 100000000 if pd.notna(stock_row['流通市值']) else 0  # 亿元
            }
        except Exception as e:
            return {'error': f'Error getting stock info: {str(e)}'}
    
    def get_technical_indicators(self, ts_code: str, days: int = 90) -> Dict:
        """获取技术指标"""
        try:
            # 提取股票代码
            code = ts_code.split('.')[0] if '.' in ts_code else ts_code
            
            # 获取历史数据 - 使用更稳定的方法，添加重试机制
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')
            
            # 尝试多次获取数据以应对网络波动
            df = None
            for attempt in range(3):
                try:
                    df = ak.stock_zh_a_hist(symbol=code, period="daily", 
                                           start_date=start_date, end_date=end_date, adjust="qfq")
                    if df is not None and not df.empty:
                        break
                except Exception as e:
                    if attempt == 2:  # 最后一次尝试也失败
                        raise e
                    continue  # 继续下一次尝试
            
            if df is None or df.empty:
                return {'error': f'No historical data for {ts_code}'}
            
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
            
            # 按日期升序排列
            df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
            
            # 计算各种技术指标
            df = self._calculate_ma(df)  # 均线
            df = self._calculate_macd(df)  # MACD
            df = self._calculate_rsi(df)  # RSI
            df = self._calculate_kdj(df)  # KDJ
            df = self._calculate_boll(df)  # 布林带
            df = self._calculate_support_resistance(df)  # 支撑阻力
            
            # 获取最新数据
            latest = df.iloc[-1]
            
            # 分析技术形态
            ma_status = self._analyze_ma_status(df)
            macd_status = self._analyze_macd_status(df)
            rsi_status = self._analyze_rsi_status(df)
            kdj_status = self._analyze_kdj_status(df)
            boll_status = self._analyze_boll_status(df)
            
            return {
                'current_price': latest['close'],
                'ma_status': ma_status,
                'macd_status': macd_status,
                'rsi_status': rsi_status,
                'kdj_status': kdj_status,
                'boll_status': boll_status,
                'support_level': latest.get('support', 0),
                'resistance_level': latest.get('resistance', 0),
                'trend_status': self._analyze_trend(df),
                'volatility': self._calculate_volatility(df),
                'momentum': self._calculate_momentum(df)
            }
        except Exception as e:
            return {'error': f'Error calculating technical indicators: {str(e)}'}
    
    def _calculate_ma(self, df):
        """计算移动平均线"""
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma10'] = df['close'].rolling(window=10).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()
        df['ma30'] = df['close'].rolling(window=30).mean()
        df['ma60'] = df['close'].rolling(window=60).mean()
        return df
    
    def _calculate_macd(self, df):
        """计算MACD"""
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
        return df
    
    def _calculate_rsi(self, df):
        """计算RSI"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).ewm(alpha=1/14, adjust=False).mean()
        loss = (-delta.where(delta < 0, 0)).ewm(alpha=1/14, adjust=False).mean()
        
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        return df
    
    def _calculate_kdj(self, df):
        """计算KDJ"""
        low_min = df['low'].rolling(window=9).min()
        high_max = df['high'].rolling(window=9).max()
        
        rsv = (df['close'] - low_min) / (high_max - low_min) * 100
        rsv = rsv.fillna(50)
        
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
        return df
    
    def _calculate_boll(self, df):
        """计算布林带"""
        df['boll_mid'] = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        df['boll_upper'] = df['boll_mid'] + (std * 2)
        df['boll_lower'] = df['boll_mid'] - (std * 2)
        return df
    
    def _calculate_support_resistance(self, df):
        """计算支撑阻力位"""
        # 简化的支撑阻力位计算
        window = 20
        df['support'] = df['low'].rolling(window=window).min()
        df['resistance'] = df['high'].rolling(window=window).max()
        return df
    
    def _analyze_ma_status(self, df):
        """分析均线状态"""
        latest = df.iloc[-1]
        current_price = latest['close']
        
        ma_status = {
            'price_vs_ma': {
                'above_ma5': current_price > latest['ma5'],
                'above_ma10': current_price > latest['ma10'],
                'above_ma20': current_price > latest['ma20'],
                'ma_alignment': self._check_ma_alignment(latest)
            }
        }
        return ma_status
    
    def _check_ma_alignment(self, row):
        """检查均线排列状态"""
        if row['ma5'] > row['ma10'] > row['ma20'] > row['ma30']:
            return '多头排列'
        elif row['ma5'] < row['ma10'] < row['ma20'] < row['ma30']:
            return '空头排列'
        else:
            return '均线纠缠'
    
    def _analyze_macd_status(self, df):
        """分析MACD状态"""
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        # 检查金叉死叉
        golden_cross = prev['dif'] < prev['dea'] and latest['dif'] > latest['dea']
        dead_cross = prev['dif'] > prev['dea'] and latest['dif'] < latest['dea']
        
        return {
            'dif': latest['dif'],
            'dea': latest['dea'],
            'macd': latest['macd'],
            'golden_cross': golden_cross,
            'dead_cross': dead_cross,
            'zero_axis': latest['dif'] > 0 and latest['dea'] > 0
        }
    
    def _analyze_rsi_status(self, df):
        """分析RSI状态"""
        latest = df.iloc[-1]
        rsi = latest['rsi']
        
        if rsi > 70:
            status = '超买'
        elif rsi < 30:
            status = '超卖'
        else:
            status = '中性'
        
        return {
            'rsi': rsi,
            'status': status
        }
    
    def _analyze_kdj_status(self, df):
        """分析KDJ状态"""
        latest = df.iloc[-1]
        k, d, j = latest['k'], latest['d'], latest['j']
        
        if k > 80 and d > 80:
            status = '超买'
        elif k < 20 and d < 20:
            status = '超卖'
        else:
            status = '中性'
        
        # 金叉死叉
        prev = df.iloc[-2] if len(df) > 1 else latest
        golden_cross = prev['k'] < prev['d'] and k > d
        dead_cross = prev['k'] > prev['d'] and k < d
        
        return {
            'k': k,
            'd': d,
            'j': j,
            'status': status,
            'golden_cross': golden_cross,
            'dead_cross': dead_cross
        }
    
    def _analyze_boll_status(self, df):
        """分析布林带状态"""
        latest = df.iloc[-1]
        current_price = latest['close']
        
        if current_price > latest['boll_upper']:
            position = '突破上轨'
        elif current_price < latest['boll_lower']:
            position = '跌破下轨'
        elif current_price > latest['boll_mid']:
            position = '中轨上方'
        else:
            position = '中轨下方'
        
        return {
            'position': position,
            'upper': latest['boll_upper'],
            'middle': latest['boll_mid'],
            'lower': latest['boll_lower']
        }
    
    def _analyze_trend(self, df):
        """分析趋势"""
        recent_prices = df['close'].tail(10).values
        trend = "上升" if recent_prices[-1] > recent_prices[0] else "下降" if recent_prices[-1] < recent_prices[0] else "横盘"
        return trend
    
    def _calculate_volatility(self, df):
        """计算波动率"""
        returns = df['close'].pct_change().dropna()
        return returns.std() * np.sqrt(252)  # 年化波动率
    
    def _calculate_momentum(self, df):
        """计算动量"""
        if len(df) > 10:
            momentum = df['close'].iloc[-1] / df['close'].iloc[-11] - 1
        else:
            momentum = 0
        return momentum
    
    def generate_fundamental_sentiment(self, stock_info: Dict) -> Dict:
        """生成基本面情绪分析（模拟大模型分析）"""
        # 这里模拟大模型的分析结果，在实际应用中会调用大模型API
        stock_name = stock_info.get('name', 'Unknown')
        
        # 根据基本面指标生成情绪分析
        pe_ttm = stock_info.get('pe_ttm', 0)
        pb = stock_info.get('pb', 0)
        turnover_rate = stock_info.get('turnover_rate', 0)
        volume_ratio = stock_info.get('volume_ratio', 0)
        
        # 估值分析
        valuation_concerns = []
        if pe_ttm > 50:
            valuation_concerns.append(f"市盈率({pe_ttm:.2f})过高，存在估值风险")
        elif pe_ttm < 0:
            valuation_concerns.append("市盈率为负，公司可能亏损")
        elif pe_ttm < 10:
            valuation_concerns.append(f"市盈率({pe_ttm:.2f})较低，可能存在价值")
        
        # 流动性分析
        liquidity_assessment = "流动性良好" if turnover_rate > 3 else "流动性一般" if turnover_rate > 1 else "流动性较低"
        
        # 量能分析
        volume_assessment = "量能放大" if volume_ratio > 1.5 else "量能适中" if volume_ratio > 0.8 else "量能萎缩"
        
        # 生成概念题材分析（模拟）
        concept_topics = self._generate_concept_topics(stock_name)
        
        return {
            'valuation_analysis': valuation_concerns,
            'liquidity_assessment': liquidity_assessment,
            'volume_assessment': volume_assessment,
            'concept_topics': concept_topics,
            'financial_health': self._assess_financial_health(stock_info),
            'growth_potential': self._assess_growth_potential(stock_info),
            'risk_factors': self._identify_risk_factors(stock_info)
        }
    
    def _generate_concept_topics(self, stock_name: str) -> List[str]:
        """生成概念题材分析（模拟）"""
        # 这里可以根据股票名称生成相关的概念题材
        # 在实际应用中，这会通过大模型分析新闻、公告等文本数据
        import random
        
        all_topics = [
            "新能源汽车", "光伏", "半导体", "人工智能", "机器人", 
            "生物医药", "新材料", "5G通信", "军工", "消费升级",
            "碳中和", "专精特新", "国企改革", "一带一路", "数字经济"
        ]
        
        # 随机选择3-5个热门概念
        selected_topics = random.sample(all_topics, min(5, random.randint(3, 5)))
        return selected_topics
    
    def _assess_financial_health(self, stock_info: Dict) -> str:
        """评估财务健康度"""
        pe_ttm = stock_info.get('pe_ttm', 0)
        pb = stock_info.get('pb', 0)
        
        if pe_ttm < 0 or pb < 0:
            return "财务状况需关注"
        elif pe_ttm < 20 and pb < 1.5:
            return "财务状况良好"
        elif pe_ttm > 50 or pb > 3:
            return "估值较高，需谨慎"
        else:
            return "财务状况一般"
    
    def _assess_growth_potential(self, stock_info: Dict) -> str:
        """评估增长潜力"""
        # 这里会基于更多财务指标评估增长潜力
        # 简化评估
        pe_ttm = stock_info.get('pe_ttm', 0)
        turnover_rate = stock_info.get('turnover_rate', 0)
        
        if pe_ttm > 0 and pe_ttm < 30 and turnover_rate > 2:
            return "增长潜力较好"
        elif pe_ttm > 50:
            return "增长潜力存疑"
        else:
            return "增长潜力一般"
    
    def _identify_risk_factors(self, stock_info: Dict) -> List[str]:
        """识别风险因素"""
        risks = []
        
        pe_ttm = stock_info.get('pe_ttm', 0)
        turnover_rate = stock_info.get('turnover_rate', 0)
        
        if pe_ttm > 50:
            risks.append("估值过高风险")
        if turnover_rate < 0.5:
            risks.append("流动性风险")
        if pe_ttm < 0:
            risks.append("盈利风险")
            
        return risks
    
    def generate_analysis_report(self, ts_code: str) -> Dict:
        """生成完整的个股分析报告"""
        print(f"🔍 正在分析股票: {ts_code}")
        
        # 获取股票基本信息
        stock_info = self.get_stock_info(ts_code)
        if 'error' in stock_info:
            return stock_info
        
        print(f"   股票名称: {stock_info['name']}")
        print(f"   当前价格: {stock_info['current_price']:.2f}元")
        print(f"   涨跌幅: {stock_info['change_percent']:.2f}%")
        
        # 获取技术指标
        tech_indicators = self.get_technical_indicators(ts_code)
        if 'error' in tech_indicators:
            return tech_indicators
        
        # 生成基本面情绪分析
        fundamental_analysis = self.generate_fundamental_sentiment(stock_info)
        
        # 构建分析报告
        report = {
            'stock_info': stock_info,
            'technical_analysis': tech_indicators,
            'fundamental_analysis': fundamental_analysis,
            'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'core_highlights': self._generate_core_highlights(stock_info, tech_indicators, fundamental_analysis),
            'main_risks': self._generate_main_risks(stock_info, tech_indicators, fundamental_analysis),
            'operation_strategy': self._generate_operation_strategy(stock_info, tech_indicators, fundamental_analysis),
            'investment_rating': self._generate_investment_rating(stock_info, tech_indicators, fundamental_analysis),
            'summary': self._generate_summary(stock_info, tech_indicators, fundamental_analysis)
        }
        
        return report
    
    def _generate_core_highlights(self, stock_info: Dict, tech_indicators: Dict, fundamental_analysis: Dict) -> List[str]:
        """生成核心亮点"""
        highlights = []
        
        # 技术面亮点
        if tech_indicators['ma_status']['price_vs_ma']['above_ma5']:
            highlights.append(f"价格站稳{tech_indicators['current_price']:.2f}元，突破短期均线")
        
        if tech_indicators['macd_status']['golden_cross']:
            highlights.append("MACD出现金叉，短期看多信号")
        
        if tech_indicators['rsi_status']['status'] == '中性' and tech_indicators['rsi_status']['rsi'] < 60:
            highlights.append("RSI处于合理区间，未出现超买")
        
        # 基本面亮点
        if fundamental_analysis['growth_potential'] == "增长潜力较好":
            highlights.append("具备较好增长潜力")
        
        if len(fundamental_analysis['concept_topics']) > 0:
            topics_str = "、".join(fundamental_analysis['concept_topics'][:3])
            highlights.append(f"涉及热门概念：{topics_str}")
        
        # 量能亮点
        if fundamental_analysis['volume_assessment'] == "量能放大":
            highlights.append("成交量放大，资金关注度提升")
        
        return highlights
    
    def _generate_main_risks(self, stock_info: Dict, tech_indicators: Dict, fundamental_analysis: Dict) -> List[str]:
        """生成主要风险"""
        risks = []
        
        # 估值风险
        pe_ttm = stock_info.get('pe_ttm', 0)
        if pe_ttm > 50:
            risks.append(f"市盈率{pe_ttm:.2f}倍过高，存在估值风险")
        
        # 技术风险
        if tech_indicators['resistance_level'] > 0 and abs(tech_indicators['current_price'] - tech_indicators['resistance_level']) / tech_indicators['resistance_level'] < 0.05:
            risks.append(f"接近重要阻力位{tech_indicators['resistance_level']:.2f}元，存在回调风险")
        
        # 基本面风险
        if len(fundamental_analysis['risk_factors']) > 0:
            risks.extend(fundamental_analysis['risk_factors'])
        
        # 市场风险
        if tech_indicators['volatility'] > 0.5:
            risks.append("波动率较高，价格波动大")
        
        return risks
    
    def _generate_operation_strategy(self, stock_info: Dict, tech_indicators: Dict, fundamental_analysis: Dict) -> Dict:
        """生成操作策略"""
        current_price = stock_info['current_price']
        resistance = tech_indicators.get('resistance_level', current_price * 1.1)
        support = tech_indicators.get('support_level', current_price * 0.9)
        
        strategy = {
            'position': '观望' if current_price > resistance * 0.95 else '关注',
            'entry_point': f"{support * 0.98:.2f} - {support * 1.02:.2f}" if support > 0 else "待确定",
            'exit_point': f"{resistance * 0.98:.2f} - {resistance * 1.02:.2f}" if resistance > 0 else "待确定",
            'stop_loss': f"{support * 0.95:.2f}" if support > 0 else f"{current_price * 0.95:.2f}",
            'recommendation': self._get_recommendation(stock_info, tech_indicators, fundamental_analysis)
        }
        
        return strategy
    
    def _get_recommendation(self, stock_info: Dict, tech_indicators: Dict, fundamental_analysis: Dict) -> str:
        """获取投资建议"""
        score = 0
        
        # 技术面评分
        if tech_indicators['ma_status']['price_vs_ma']['above_ma5']:
            score += 1
        if tech_indicators['macd_status']['golden_cross']:
            score += 1
        if tech_indicators['rsi_status']['status'] in ['中性', '超卖']:
            score += 1
        
        # 基本面评分
        if fundamental_analysis['growth_potential'] == "增长潜力较好":
            score += 1
        if len(fundamental_analysis['concept_topics']) >= 3:
            score += 1
        
        # 风险扣分
        pe_ttm = stock_info.get('pe_ttm', 0)
        if pe_ttm > 50:
            score -= 2
        
        if len(fundamental_analysis['risk_factors']) > 2:
            score -= 1
        
        if score >= 4:
            return "强烈推荐"
        elif score >= 2:
            return "推荐关注"
        elif score >= 0:
            return "谨慎观望"
        else:
            return "不建议投资"
    
    def _generate_investment_rating(self, stock_info: Dict, tech_indicators: Dict, fundamental_analysis: Dict) -> str:
        """生成投资评级"""
        # 综合各项指标生成评级
        tech_score = 0
        fundamental_score = 0
        
        # 技术面评分
        if tech_indicators['ma_status']['price_vs_ma']['above_ma5']:
            tech_score += 1
        if tech_indicators['macd_status']['golden_cross']:
            tech_score += 1
        if tech_indicators['rsi_status']['status'] in ['中性', '超卖']:
            tech_score += 1
        if tech_indicators['trend_status'] == '上升':
            tech_score += 1
        
        # 基本面评分
        pe_ttm = stock_info.get('pe_ttm', 0)
        if 10 < pe_ttm < 30:
            fundamental_score += 1
        elif pe_ttm > 0 and pe_ttm < 10:
            fundamental_score += 2
        elif pe_ttm > 50:
            fundamental_score -= 1
            
        if fundamental_analysis['growth_potential'] == "增长潜力较好":
            fundamental_score += 1
        if len(fundamental_analysis['concept_topics']) >= 3:
            fundamental_score += 1
        
        total_score = tech_score + fundamental_score
        
        if total_score >= 6:
            return "★★★★★ 强烈推荐"
        elif total_score >= 4:
            return "★★★★ 推荐关注"
        elif total_score >= 2:
            return "★★★ 谨慎观望"
        elif total_score >= 0:
            return "★★ 注意风险"
        else:
            return "★ 规避风险"
    
    def _generate_summary(self, stock_info: Dict, tech_indicators: Dict, fundamental_analysis: Dict) -> str:
        """生成总结"""
        current_price = stock_info['current_price']
        pe_ttm = stock_info.get('pe_ttm', 0)
        
        summary_parts = [
            f"{stock_info['name']}({stock_info['ts_code']})是一只",
        ]
        
        # 概念描述
        if len(fundamental_analysis['concept_topics']) > 0:
            topics_str = "、".join(fundamental_analysis['concept_topics'][:2])
            summary_parts.append(f"涉及{topics_str}等热门概念的股票，")
        else:
            summary_parts.append("股票，")
        
        # 技术面描述
        if tech_indicators['trend_status'] == '上升':
            summary_parts.append("技术面呈现上升趋势，")
        elif tech_indicators['trend_status'] == '下降':
            summary_parts.append("技术面呈下降趋势，")
        else:
            summary_parts.append("技术面呈横盘整理，")
        
        # 基本面描述
        if pe_ttm > 50:
            summary_parts.append("但估值偏高，需注意风险。")
        elif pe_ttm > 0:
            summary_parts.append(f"当前市盈率{pe_ttm:.2f}倍，估值合理。")
        else:
            summary_parts.append("市盈率为负，需关注盈利能力。")
        
        # 投资建议
        recommendation = self._get_recommendation(stock_info, tech_indicators, fundamental_analysis)
        summary_parts.append(f"投资建议：{recommendation}")
        
        return "".join(summary_parts)
    
    def print_analysis_report(self, report: Dict):
        """打印分析报告"""
        if 'error' in report:
            print(f"❌ {report['error']}")
            return
        
        stock_info = report['stock_info']
        
        print("\n" + "="*80)
        print(f"📊 {stock_info['name']}({stock_info['ts_code']}) 个股分析报告")
        print(f"📅 分析时间: {report['analysis_date']}")
        print("="*80)
        
        print(f"\n💰 基本信息:")
        print(f"   当前价格: {stock_info['current_price']:.2f}元 ({stock_info['change_percent']:+.2f}%)")
        print(f"   市盈率(TTM): {stock_info['pe_ttm']:.2f}")
        print(f"   市净率: {stock_info['pb']:.2f}")
        print(f"   换手率: {stock_info['turnover_rate']:.2f}%")
        print(f"   量比: {stock_info['volume_ratio']:.2f}")
        print(f"   总市值: {stock_info['total_mv']:.2f}亿元")
        
        print(f"\n🌟 核心亮点:")
        for i, highlight in enumerate(report['core_highlights'], 1):
            print(f"   {i}. {highlight}")
        
        print(f"\n⚠️  主要风险:")
        for i, risk in enumerate(report['main_risks'], 1):
            print(f"   {i}. {risk}")
        
        print(f"\n📈 技术面分析:")
        tech = report['technical_analysis']
        print(f"   当前价位: {tech['current_price']:.2f}元")
        print(f"   趋势状态: {tech['trend_status']}")
        print(f"   均线状态: {tech['ma_status']['ma_alignment']}")
        print(f"   MACD: {'金叉' if tech['macd_status']['golden_cross'] else '非金叉'} (DIF:{tech['macd_status']['dif']:.2f}, DEA:{tech['macd_status']['dea']:.2f})")
        print(f"   RSI: {tech['rsi_status']['rsi']:.2f} ({tech['rsi_status']['status']})")
        print(f"   支撑位: {tech.get('support_level', 0):.2f}元")
        print(f"   阻力位: {tech.get('resistance_level', 0):.2f}元")
        print(f"   波动率: {tech['volatility']:.4f}")
        
        print(f"\n🏢 基本面分析:")
        fund = report['fundamental_analysis']
        print(f"   概念题材: {', '.join(fund['concept_topics'][:5])}")
        print(f"   财务健康: {fund['financial_health']}")
        print(f"   增长潜力: {fund['growth_potential']}")
        print(f"   量能状况: {fund['volume_assessment']}")
        if fund['valuation_analysis']:
            print(f"   估值分析: {', '.join(fund['valuation_analysis'])}")
        if fund['risk_factors']:
            print(f"   风险因素: {', '.join(fund['risk_factors'])}")
        
        print(f"\n🎯 操作策略:")
        op = report['operation_strategy']
        print(f"   当前仓位: {op['position']}")
        print(f"   建议入场: {op['entry_point']}")
        print(f"   建议出场: {op['exit_point']}")
        print(f"   止损位置: {op['stop_loss']}")
        print(f"   投资建议: {op['recommendation']}")
        
        print(f"\n🏆 投资评级: {report['investment_rating']}")
        
        print(f"\n📋 总结: {report['summary']}")
        print("="*80)

def analyze_single_stock(ts_code: str = "002838.SZ"):
    """分析单个股票的便捷函数"""
    analyzer = StockAnalysisTemplate()
    report = analyzer.generate_analysis_report(ts_code)
    analyzer.print_analysis_report(report)
    return report

def main():
    print("🎯 个股分析模板 - 综合基本面与技术面分析")
    print("💡 输入股票代码开始分析，例如：002838.SZ (道恩股份)")
    
    # 示例：分析道恩股份
    print("\n🔍 开始分析示例股票：道恩股份(002838.SZ)")
    analyze_single_stock("002838.SZ")

if __name__ == "__main__":
    main()