#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agent 模拟交易系统，用于验证量化交易的可靠性
"""

import pandas as pd
import akshare as ak
import time
from datetime import datetime, timedelta
from fin_agent.agent.core import FinAgent
from fin_agent.tools.akshare_tools import get_realtime_price
import json

class PortfolioManager:
    """投资组合管理器"""
    def __init__(self, initial_capital=100000):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions = {}  # {ts_code: {'quantity': int, 'avg_price': float}}
        self.trade_history = []
        self.daily_performance = []
        self.current_date = datetime.now().strftime('%Y-%m-%d')
    
    def get_current_value(self):
        """获取当前总资产价值"""
        total_value = self.cash
        for ts_code, pos in self.positions.items():
            try:
                price_data = get_realtime_price(ts_code)
                if isinstance(price_data, str):
                    price_data = json.loads(price_data)
                if price_data and len(price_data) > 0:
                    current_price = price_data[0]['price']
                    total_value += pos['quantity'] * current_price
            except:
                # 如果无法获取实时价格，使用平均成本价
                total_value += pos['quantity'] * pos['avg_price']
        return total_value
    
    def buy(self, ts_code, quantity, price, date=None):
        """买入股票"""
        cost = quantity * price
        if cost > self.cash:
            print(f"资金不足，无法买入 {ts_code}")
            return False
        
        self.cash -= cost
        
        if ts_code in self.positions:
            # 增加现有持仓
            old_quantity = self.positions[ts_code]['quantity']
            old_avg_price = self.positions[ts_code]['avg_price']
            new_quantity = old_quantity + quantity
            new_avg_price = (old_quantity * old_avg_price + cost) / new_quantity
            self.positions[ts_code] = {
                'quantity': new_quantity,
                'avg_price': new_avg_price
            }
        else:
            # 新建持仓
            self.positions[ts_code] = {
                'quantity': quantity,
                'avg_price': price
            }
        
        trade_record = {
            'date': date or self.current_date,
            'action': 'BUY',
            'ts_code': ts_code,
            'quantity': quantity,
            'price': price,
            'amount': cost,
            'cash_after': self.cash
        }
        self.trade_history.append(trade_record)
        print(f"买入 {ts_code}: {quantity}股 x {price}元 = {cost}元")
        return True
    
    def sell(self, ts_code, quantity, price, date=None):
        """卖出股票"""
        if ts_code not in self.positions or self.positions[ts_code]['quantity'] < quantity:
            print(f"持仓不足，无法卖出 {ts_code}")
            return False
        
        revenue = quantity * price
        self.cash += revenue
        
        old_pos = self.positions[ts_code]
        if old_pos['quantity'] == quantity:
            # 完全清仓
            del self.positions[ts_code]
        else:
            # 部分卖出
            remaining_quantity = old_pos['quantity'] - quantity
            self.positions[ts_code] = {
                'quantity': remaining_quantity,
                'avg_price': old_pos['avg_price']
            }
        
        trade_record = {
            'date': date or self.current_date,
            'action': 'SELL',
            'ts_code': ts_code,
            'quantity': quantity,
            'price': price,
            'amount': revenue,
            'cash_after': self.cash
        }
        self.trade_history.append(trade_record)
        print(f"卖出 {ts_code}: {quantity}股 x {price}元 = {revenue}元")
        return True
    
    def get_performance_metrics(self):
        """获取绩效指标"""
        current_value = self.get_current_value()
        total_return = (current_value - self.initial_capital) / self.initial_capital
        total_return_pct = total_return * 100
        
        # 计算最大回撤（需要历史数据）
        peak_value = self.initial_capital
        max_drawdown = 0
        for record in self.daily_performance:
            if record['total_value'] > peak_value:
                peak_value = record['total_value']
            drawdown = (peak_value - record['total_value']) / peak_value
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        metrics = {
            'initial_capital': self.initial_capital,
            'current_value': current_value,
            'total_return_pct': total_return_pct,
            'cash': self.cash,
            'portfolio_value': current_value - self.cash,
            'max_drawdown_pct': max_drawdown * 100,
            'trade_count': len(self.trade_history),
            'winning_trades': len([t for t in self.trade_history if t['action'] == 'SELL']),
            'positions_count': len(self.positions)
        }
        
        return metrics

class AgentTradingSimulator:
    """Agent 交易模拟器"""
    def __init__(self, initial_capital=100000):
        self.agent = FinAgent()
        self.portfolio = PortfolioManager(initial_capital)
        self.risk_management = {
            'max_position_size': 0.2,  # 单只股票最大仓位20%
            'stop_loss_pct': 0.08,     # 止损8%
            'take_profit_pct': 0.20    # 止盈20%
        }
    
    def analyze_stock(self, ts_code):
        """使用 Agent 分析股票"""
        try:
            # 获取股票基本信息
            stock_info = get_realtime_price(ts_code)
            if isinstance(stock_info, str):
                stock_info = json.loads(stock_info)
            
            if not stock_info:
                return None
                
            stock_name = stock_info[0]['name']
            current_price = stock_info[0]['price']
            
            # 让 Agent 分析这只股票
            analysis_prompt = f"请分析 {stock_name}({ts_code}) 的当前技术面和基本面情况，给出投资建议（买入/持有/卖出）以及理由。"
            response = self.agent.run(analysis_prompt)
            
            return {
                'ts_code': ts_code,
                'name': stock_name,
                'price': current_price,
                'analysis': response
            }
        except Exception as e:
            print(f"分析股票 {ts_code} 失败: {str(e)}")
            return None
    
    def extract_trade_signal(self, analysis_result):
        """从分析结果中提取交易信号"""
        if not analysis_result:
            return None
            
        analysis = analysis_result['analysis'].lower()
        
        # 简单的关键词匹配来提取交易信号
        if '买入' in analysis or '推荐买入' in analysis or '值得投资' in analysis:
            return 'BUY'
        elif '卖出' in analysis or '建议卖出' in analysis or '风险较大' in analysis:
            return 'SELL'
        elif '持有' in analysis or '观望' in analysis or '谨慎' in analysis:
            return 'HOLD'
        else:
            return 'HOLD'  # 默认持有
    
    def execute_trade(self, signal, ts_code, price, quantity=None):
        """执行交易"""
        if signal == 'BUY':
            # 计算购买数量（不超过最大仓位限制）
            if quantity is None:
                max_investment = self.portfolio.initial_capital * self.risk_management['max_position_size']
                available_cash = self.portfolio.cash
                investment_amount = min(max_investment, available_cash)
                quantity = int(investment_amount // price)
            
            if quantity > 0:
                return self.portfolio.buy(ts_code, quantity, price)
            else:
                return False
        elif signal == 'SELL':
            # 卖出全部持仓
            if ts_code in self.portfolio.positions:
                quantity = self.portfolio.positions[ts_code]['quantity']
                return self.portfolio.sell(ts_code, quantity, price)
            else:
                return False
        else:
            return True  # HOLD 不需要操作
    
    def run_simulation(self, stock_list, num_days=30):
        """运行模拟交易"""
        print(f"开始模拟交易，初始资金: {self.portfolio.initial_capital}元")
        print(f"模拟天数: {num_days}天")
        print(f"股票池: {stock_list}")
        
        for day in range(num_days):
            print(f"\n--- 第 {day+1} 天 ---")
            self.portfolio.current_date = (datetime.now() - timedelta(days=num_days-day-1)).strftime('%Y-%m-%d')
            
            # 检查是否需要止损/止盈
            self.check_stop_orders()
            
            # 分析每只股票并决定是否交易
            for ts_code in stock_list:
                analysis_result = self.analyze_stock(ts_code)
                if not analysis_result:
                    continue
                
                signal = self.extract_trade_signal(analysis_result)
                current_price = analysis_result['price']
                
                print(f"股票: {analysis_result['name']}({ts_code})")
                print(f"价格: {current_price}元")
                print(f"信号: {signal}")
                
                # 执行交易
                success = self.execute_trade(signal, ts_code, current_price)
                if success:
                    print(f"交易执行成功")
                else:
                    print(f"交易执行失败")
                
                # 添加延迟避免请求过于频繁
                time.sleep(1)
            
            # 记录当日表现
            daily_value = self.portfolio.get_current_value()
            self.portfolio.daily_performance.append({
                'date': self.portfolio.current_date,
                'total_value': daily_value,
                'cash': self.portfolio.cash,
                'portfolio_value': daily_value - self.portfolio.cash
            })
            
            print(f"当日总资产: {daily_value}元")
        
        # 输出最终结果
        self.print_final_report()
    
    def check_stop_orders(self):
        """检查止损/止盈订单"""
        positions_to_check = list(self.portfolio.positions.keys())
        
        for ts_code in positions_to_check:
            pos = self.portfolio.positions[ts_code]
            current_price_data = get_realtime_price(ts_code)
            
            if isinstance(current_price_data, str):
                current_price_data = json.loads(current_price_data)
            
            if not current_price_data:
                continue
                
            current_price = current_price_data[0]['price']
            avg_cost = pos['avg_price']
            pct_change = (current_price - avg_cost) / avg_cost
            
            # 检查止损
            if pct_change <= -self.risk_management['stop_loss_pct']:
                print(f"触发止损: {ts_code} 价格下跌 {-pct_change*100:.2f}%")
                self.execute_trade('SELL', ts_code, current_price)
            
            # 检查止盈
            elif pct_change >= self.risk_management['take_profit_pct']:
                print(f"触发止盈: {ts_code} 价格上涨 {pct_change*100:.2f}%")
                self.execute_trade('SELL', ts_code, current_price)
    
    def print_final_report(self):
        """打印最终报告"""
        metrics = self.portfolio.get_performance_metrics()
        
        print("\n" + "="*60)
        print("模拟交易最终报告")
        print("="*60)
        print(f"初始资金: {metrics['initial_capital']:,.2f}元")
        print(f"最终资产: {metrics['current_value']:,.2f}元")
        print(f"总收益率: {metrics['total_return_pct']:+.2f}%")
        print(f"现金余额: {metrics['cash']:,.2f}元")
        print(f"持仓市值: {metrics['portfolio_value']:,.2f}元")
        print(f"最大回撤: {metrics['max_drawdown_pct']:.2f}%")
        print(f"总交易次数: {metrics['trade_count']}")
        print(f"持仓数量: {metrics['positions_count']}")
        print(f"盈利交易: {metrics['winning_trades']}")
        
        print(f"\n持仓详情:")
        for ts_code, pos in self.portfolio.positions.items():
            print(f"  {ts_code}: {pos['quantity']}股, 平均成本: {pos['avg_price']:.2f}元")
        
        print(f"\n交易历史 (最近5笔):")
        for trade in self.portfolio.trade_history[-5:]:
            print(f"  {trade['date']} {trade['action']} {trade['ts_code']} {trade['quantity']}股 "
                  f"@ {trade['price']:.2f}元")

def run_agent_trading_simulation():
    """运行 Agent 交易模拟"""
    print("Agent 量化交易可靠性验证系统")
    
    # 示例：使用芯片板块的几只股票进行模拟
    chip_stocks = [
        '002149.SZ',  # 西部材料
        '002709.SZ',  # 天赐材料
        '688525.SH',  # 佰维存储
        '688503.SH',  # 聚和材料
        '600850.SH'   # 电科数字
    ]
    
    simulator = AgentTradingSimulator(initial_capital=100000)
    simulator.run_simulation(chip_stocks, num_days=10)  # 模拟10天

if __name__ == "__main__":
    run_agent_trading_simulation()