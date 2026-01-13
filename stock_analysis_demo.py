#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
个股分析模板 - 演示版
结合基本面情绪分析和技术面指标的综合个股分析框架
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json
from typing import Dict, List, Any

class StockAnalysisDemo:
    """个股分析演示版"""
    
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
    
    def generate_mock_stock_data(self, ts_code: str = "002838.SZ", stock_name: str = "道恩股份") -> Dict:
        """生成模拟股票数据"""
        # 模拟当前市场数据
        current_price = 27.31
        change_percent = 9.99
        
        return {
            'ts_code': ts_code,
            'name': stock_name,
            'current_price': current_price,
            'change_percent': change_percent,
            'volume': 85000000,  # 成交量
            'amount': 2300000000,  # 成交额
            'pe_ttm': 75.38,  # 市盈率
            'pb': 3.21,  # 市净率
            'turnover_rate': 4.25,  # 换手率
            'volume_ratio': 2.05,  # 量比
            'total_mv': 112.5,  # 总市值(亿元)
            'circ_mv': 89.3  # 流通市值(亿元)
        }
    
    def generate_mock_technical_data(self) -> Dict:
        """生成模拟技术指标数据"""
        return {
            'current_price': 27.31,
            'ma_status': {
                'price_vs_ma': {
                    'above_ma5': True,
                    'above_ma10': True,
                    'above_ma20': True
                },
                'ma_alignment': '多头排列'
            },
            'macd_status': {
                'dif': 0.85,
                'dea': 0.62,
                'macd': 0.46,
                'golden_cross': True,
                'dead_cross': False,
                'zero_axis': True
            },
            'rsi_status': {
                'rsi': 62.5,
                'status': '中性'
            },
            'kdj_status': {
                'k': 68.3,
                'd': 65.1,
                'j': 74.7,
                'status': '中性',
                'golden_cross': False,
                'dead_cross': False
            },
            'boll_status': {
                'position': '中轨上方',
                'upper': 28.5,
                'middle': 25.8,
                'lower': 23.1
            },
            'support_level': 24.8,
            'resistance_level': 29.42,
            'trend_status': '上升',
            'volatility': 0.32,
            'momentum': 0.15
        }
    
    def generate_mock_fundamental_analysis(self, stock_name: str = "道恩股份") -> Dict:
        """生成模拟基本面分析"""
        return {
            'valuation_analysis': ["市盈率(75.38)过高，存在估值风险"],
            'liquidity_assessment': "流动性良好",
            'volume_assessment': "量能放大",
            'concept_topics': ["PEEK材料", "机器人", "航天", "新材料", "新质生产力"],
            'financial_health': "估值较高，需谨慎",
            'growth_potential': "增长潜力较好",
            'risk_factors': ["估值过高风险", "题材炒作风险"]
        }
    
    def generate_analysis_report(self, ts_code: str = "002838.SZ", stock_name: str = "道恩股份") -> Dict:
        """生成完整的个股分析报告"""
        print(f"🔍 正在分析股票: {ts_code} ({stock_name})")
        
        # 生成模拟数据
        stock_info = self.generate_mock_stock_data(ts_code, stock_name)
        tech_indicators = self.generate_mock_technical_data()
        fundamental_analysis = self.generate_mock_fundamental_analysis(stock_name)
        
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
        
        if tech_indicators['rsi_status']['status'] == '中性' and tech_indicators['rsi_status']['rsi'] < 65:
            highlights.append("RSI处于合理区间，未出现严重超买")
        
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
        resistance = tech_indicators.get('resistance_level', stock_info['current_price'] * 1.1)
        current_price = stock_info['current_price']
        if resistance > 0 and abs(current_price - resistance) / resistance < 0.05:
            risks.append(f"接近重要阻力位{resistance:.2f}元，存在回调风险")
        
        # 基本面风险
        if len(fundamental_analysis['risk_factors']) > 0:
            risks.extend(fundamental_analysis['risk_factors'])
        
        # 市场风险
        if tech_indicators['volatility'] > 0.3:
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
        if 30 < tech_indicators['rsi_status']['rsi'] < 70:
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
        if 30 < tech_indicators['rsi_status']['rsi'] < 70:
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
        print(f"   布林带: {tech['boll_status']['position']} (上轨:{tech['boll_status']['upper']:.2f}, 中轨:{tech['boll_status']['middle']:.2f}, 下轨:{tech['boll_status']['lower']:.2f})")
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

def analyze_stock_demo(ts_code: str = "002838.SZ", stock_name: str = "道恩股份"):
    """分析股票演示"""
    analyzer = StockAnalysisDemo()
    report = analyzer.generate_analysis_report(ts_code, stock_name)
    analyzer.print_analysis_report(report)
    return report

def main():
    print("🎯 个股分析模板 - 综合基本面与技术面分析演示")
    print("💡 以下为模拟数据，展示分析框架和模板结构")
    
    # 分析道恩股份
    print("\n🔍 开始分析示例股票：道恩股份(002838.SZ)")
    analyze_stock_demo("002838.SZ", "道恩股份")

if __name__ == "__main__":
    main()