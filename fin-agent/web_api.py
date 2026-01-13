#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fin-Agent Web API 服务
提供 RESTful API 接口供前端页面调用
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import json
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from fin_agent.agent.core import FinAgent
from fin_agent.tools.akshare_tools import (
    get_stock_basic, get_daily_price, get_realtime_price, 
    get_index_daily, get_technical_indicators
)
from fin_agent.backtest import run_backtest
from fin_agent.portfolio import PortfolioManager
from fin_agent.tools.akshare_tools import (
    get_stock_basic, get_daily_price, get_realtime_price, 
    get_index_daily, get_technical_indicators
)
# from fin_agent.notification import add_price_alert, list_alerts, remove_alert  # Currently not implemented

# 数据库相关导入
from fin_agent.database import init_db, get_db, engine
from fin_agent.db_operations import (
    create_user, get_user_by_username, get_stock_by_code, create_stock,
    create_portfolio, get_portfolios_by_user, get_holdings_by_portfolio,
    create_stock_price, get_stock_prices, create_backtest_result,
    create_technical_indicator, get_technical_indicators, create_fund_flow,
    get_fund_flows, get_or_create_stock, get_transactions_by_portfolio
)

# 数据更新服务导入
from fin_agent.data_updater import get_data_updater

# 确定静态文件目录
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
static_dir = os.path.join(parent_dir, 'frontend')

app = Flask(__name__, static_folder=static_dir, static_url_path='')
CORS(app)  # Enable CORS for all routes

# 初始化数据库
init_db()

# 全局实例
agent = FinAgent()
portfolio_manager = PortfolioManager()

@app.route('/')
def index():
    """提供前端页面访问入口"""
    return app.send_static_file('index.html')

@app.route('/api/health')
def health():
    """健康检查接口"""
    return jsonify({"status": "healthy", "message": "Fin-Agent API is running"})

# 股票基础信息接口
@app.route('/api/stock/basic', methods=['GET'])
def api_get_stock_basic():
    """获取股票基础信息"""
    try:
        ts_code = request.args.get('ts_code')
        if not ts_code:
            return jsonify({"error": "ts_code is required"}), 400
        
        result = get_stock_basic(ts_code)
        if isinstance(result, str):
            result = json.loads(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 实时价格接口
@app.route('/api/stock/realtime', methods=['GET'])
def api_get_realtime_price():
    """获取实时价格"""
    try:
        ts_code = request.args.get('ts_code')
        if not ts_code:
            return jsonify({"error": "ts_code is required"}), 400
        
        result = get_realtime_price(ts_code)
        if isinstance(result, str):
            result = json.loads(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 历史价格接口
@app.route('/api/stock/daily', methods=['GET'])
def api_get_daily_price():
    """获取历史价格"""
    try:
        ts_code = request.args.get('ts_code')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if not ts_code:
            return jsonify({"error": "ts_code is required"}), 400
        
        result = get_daily_price(ts_code, start_date, end_date)
        if isinstance(result, str):
            result = json.loads(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 技术指标接口
@app.route('/api/stock/technical', methods=['GET'])
def api_get_technical_indicators():
    """获取技术指标"""
    try:
        ts_code = request.args.get('ts_code')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if not ts_code:
            return jsonify({"error": "ts_code is required"}), 400
        
        result = get_technical_indicators(ts_code, start_date, end_date)
        if isinstance(result, str):
            result = json.loads(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 历史数据接口
@app.route('/api/index/history', methods=['GET'])
def api_get_index_history():
    """获取指数历史数据"""
    try:
        ts_code = request.args.get('ts_code', '000001.SH')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        result = get_index_daily(ts_code, start_date, end_date)
        if isinstance(result, str):
            result = json.loads(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 回测接口
@app.route('/api/backtest/run', methods=['POST'])
def api_run_backtest():
    """运行策略回测"""
    try:
        data = request.get_json()
        ts_code = data.get('ts_code')
        strategy = data.get('strategy', 'ma_cross')
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        params = data.get('params', {})
        
        if not ts_code:
            return jsonify({"error": "ts_code is required"}), 400
        
        result = run_backtest(ts_code, strategy, start_date, end_date, params)
        if isinstance(result, str):
            result = json.loads(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 投资组合接口
@app.route('/api/portfolio/status', methods=['GET'])
def api_get_portfolio_status():
    """获取投资组合状态"""
    try:
        result = portfolio_manager.get_portfolio_status()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/portfolio/add', methods=['POST'])
def api_add_position():
    """添加持仓"""
    try:
        data = request.get_json()
        ts_code = data.get('ts_code')
        quantity = data.get('quantity')
        price = data.get('price')
        user_id = data.get('user_id', 1)  # 默认用户ID
        portfolio_id = data.get('portfolio_id', 1)  # 默认投资组合ID
        
        if not all([ts_code, quantity, price]):
            return jsonify({"error": "ts_code, quantity, and price are required"}), 400
        
        # 使用数据库会话
        from sqlalchemy.orm import Session
        db_session = next(get_db())
        try:
            # 创建带数据库会话的PortfolioManager
            temp_portfolio_manager = PortfolioManager(db_session=db_session)
            result = temp_portfolio_manager.add_position(ts_code, quantity, price, user_id, portfolio_id)
            db_session.commit()  # 提交事务
        except Exception as e:
            db_session.rollback()  # 发生错误时回滚
            raise e
        finally:
            db_session.close()  # 确保关闭会话
        
        return jsonify({"message": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/portfolio/remove', methods=['POST'])
def api_remove_position():
    """移除持仓"""
    try:
        data = request.get_json()
        ts_code = data.get('ts_code')
        quantity = data.get('quantity')
        price = data.get('price', 0)  # 提供默认价格
        user_id = data.get('user_id', 1)  # 默认用户ID
        portfolio_id = data.get('portfolio_id', 1)  # 默认投资组合ID
        
        if not all([ts_code, quantity]):
            return jsonify({"error": "ts_code and quantity are required"}), 400
        
        # 使用数据库会话
        from sqlalchemy.orm import Session
        db_session = next(get_db())
        try:
            # 创建带数据库会话的PortfolioManager
            temp_portfolio_manager = PortfolioManager(db_session=db_session)
            result = temp_portfolio_manager.remove_position(ts_code, quantity, price, user_id, portfolio_id)
            db_session.commit()  # 提交事务
        except Exception as e:
            db_session.rollback()  # 发生错误时回滚
            raise e
        finally:
            db_session.close()  # 确保关闭会话
        
        return jsonify({"message": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# AI 分析接口
@app.route('/api/analyze', methods=['POST'])
def api_analyze_with_ai():
    """使用 AI 分析股票"""
    try:
        data = request.get_json()
        query = data.get('query')
        
        if not query:
            return jsonify({"error": "query is required"}), 400
        
        # 使用 Agent 进行分析
        response = agent.run(query)
        return jsonify({"result": response})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 市场数据接口
@app.route('/api/market/heat', methods=['GET'])
def api_get_market_heat():
    """获取市场热度数据"""
    try:
        # 这里应该从实际数据源获取市场热度数据
        # 为了演示，返回模拟数据
        heat_data = {
            "up_count": 1200,
            "down_count": 800,
            "limit_up_count": 45,
            "limit_down_count": 5,
            "total_count": 2000
        }
        return jsonify(heat_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/funds/flow', methods=['GET'])
def api_get_funds_flow():
    """获取资金流向数据"""
    try:
        # 这里应该从实际数据源获取资金流向数据
        # 为了演示，返回模拟数据
        funds_data = {
            "main_net": 500000000,  # 主力资金净流入
            "north_net": 200000000,  # 北向资金净流入
            "south_net": 100000000   # 南向资金净流入
        }
        return jsonify(funds_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/funds/ranking', methods=['GET'])
def api_get_funds_ranking():
    """获取资金流向排名"""
    try:
        funds_type = request.args.get('type', 'main')
        time_range = request.args.get('time_range', 'today')
        
        # 这里应该从实际数据源获取资金流向排名数据
        # 为了演示，返回模拟数据
        ranking_data = [
            {"name": "电子", "net_inflow": 1000000000, "net_inflow_rate": 15.5, "price_change": 3.2},
            {"name": "医药", "net_inflow": 800000000, "net_inflow_rate": 12.3, "price_change": 2.8},
            {"name": "计算机", "net_inflow": 600000000, "net_inflow_rate": 10.2, "price_change": 2.5},
            {"name": "食品饮料", "net_inflow": 500000000, "net_inflow_rate": 8.7, "price_change": 1.9},
            {"name": "新能源", "net_inflow": 400000000, "net_inflow_rate": 7.6, "price_change": 4.1}
        ]
        return jsonify(ranking_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/dragon_tiger/list', methods=['GET'])
def api_get_dragon_tiger():
    """获取龙虎榜数据"""
    try:
        date = request.args.get('date')
        dt_type = request.args.get('type', 'all')
        
        # 这里应该从实际数据源获取龙虎榜数据
        # 为了演示，返回模拟数据
        dragon_tiger_data = [
            {"ts_code": "000001.SZ", "name": "平安银行", "price_change": 5.2, "total_amount": 500000000, 
             "buy_amount": 300000000, "sell_amount": 200000000, "reason": "日涨幅偏离值达7%"},
            {"ts_code": "600519.SH", "name": "贵州茅台", "price_change": 3.8, "total_amount": 400000000, 
             "buy_amount": 250000000, "sell_amount": 150000000, "reason": "日涨幅偏离值达7%"},
            {"ts_code": "300750.SZ", "name": "宁德时代", "price_change": 4.5, "total_amount": 350000000, 
             "buy_amount": 200000000, "sell_amount": 150000000, "reason": "日涨幅偏离值达7%"}
        ]
        return jsonify(dragon_tiger_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/stock/screen', methods=['POST'])
def api_screen_stocks():
    """股票筛选"""
    try:
        filters = request.get_json()
        
        # 这里应该根据筛选条件从股票池中筛选股票
        # 为了演示，返回模拟数据
        screened_stocks = [
            {"ts_code": "000001.SZ", "name": "平安银行", "main_funds_rate": 5.2, "volume_ratio": 2.1, "rsi": 65.3, "price_change": 3.2},
            {"ts_code": "600519.SH", "name": "贵州茅台", "main_funds_rate": 4.8, "volume_ratio": 1.8, "rsi": 58.7, "price_change": 2.9},
            {"ts_code": "300750.SZ", "name": "宁德时代", "main_funds_rate": 6.1, "volume_ratio": 2.5, "rsi": 62.1, "price_change": 4.1}
        ]
        return jsonify(screened_stocks)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/stock/individual_funds', methods=['GET'])
def api_get_individual_funds():
    """获取个股资金指标"""
    try:
        ts_code = request.args.get('ts_code')
        
        # 这里应该从实际数据源获取个股资金指标
        # 为了演示，返回模拟数据
        funds_data = {
            "main_funds_rate": 4.5,
            "tail_large_orders": 2.3,
            "volume_ratio": 1.9,
            "rsi": 62.5
        }
        return jsonify(funds_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/stock/minute', methods=['GET'])
def api_get_minute_data():
    """获取分时数据"""
    try:
        ts_code = request.args.get('ts_code')
        
        # 这里应该从实际数据源获取分时数据
        # 为了演示，返回模拟数据
        minute_data = []
        for i in range(240):  # 4小时 * 60分钟
            minute_data.append({
                "time": f"{9 + i//60:02d}:{i%60:02d}",
                "price": 10 + (i/100),
                "volume": 1000 + (i * 10)
            })
        return jsonify(minute_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 价格提醒接口
alerts_storage = []  # 简单的内存存储，实际应用中应使用数据库

@app.route('/api/alerts/add', methods=['POST'])
def api_add_price_alert():
    """添加价格提醒"""
    try:
        data = request.get_json()
        ts_code = data.get('ts_code')
        target_price = data.get('target_price')
        condition = data.get('condition', 'above')  # 'above' or 'below'
        
        if not all([ts_code, target_price]):
            return jsonify({"error": "ts_code and target_price are required"}), 400
        
        # 创建提醒对象
        alert = {
            "id": len(alerts_storage) + 1,
            "ts_code": ts_code,
            "target_price": target_price,
            "condition": condition,
            "created_at": "2026-01-07T10:00:00Z"
        }
        alerts_storage.append(alert)
        
        return jsonify(alert)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/alerts/list', methods=['GET'])
def api_list_alerts():
    """列出价格提醒"""
    try:
        return jsonify(alerts_storage)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/alerts/remove', methods=['POST'])
def api_remove_alert():
    """移除价格提醒"""
    try:
        data = request.get_json()
        alert_id = data.get('alert_id')
        
        if not alert_id:
            return jsonify({"error": "alert_id is required"}), 400
        
        global alerts_storage
        alerts_storage = [alert for alert in alerts_storage if alert["id"] != alert_id]
        
        return jsonify({"message": "Alert removed successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 数据库相关API端点
@app.route('/api/portfolio/holdings', methods=['GET'])
def api_get_portfolio_holdings():
    """获取投资组合持仓详情"""
    try:
        portfolio_id = request.args.get('portfolio_id', 1, type=int)
        
        db_session = next(get_db())
        try:
            holdings = get_holdings_by_portfolio(db_session, portfolio_id)
            holdings_data = []
            for holding in holdings:
                holdings_data.append({
                    'id': holding.id,
                    'stock_code': holding.stock.ts_code,
                    'stock_name': holding.stock.name,
                    'quantity': holding.quantity,
                    'avg_cost': holding.avg_cost,
                    'current_price': holding.current_price,
                    'market_value': holding.market_value,
                    'profit_loss': holding.profit_loss
                })
            return jsonify(holdings_data)
        finally:
            db_session.close()
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/portfolio/transactions', methods=['GET'])
def api_get_portfolio_transactions():
    """获取投资组合交易记录"""
    try:
        portfolio_id = request.args.get('portfolio_id', 1, type=int)
        
        db_session = next(get_db())
        try:
            transactions = get_transactions_by_portfolio(db_session, portfolio_id)
            transactions_data = []
            for transaction in transactions:
                transactions_data.append({
                    'id': transaction.id,
                    'stock_code': transaction.stock.ts_code,
                    'stock_name': transaction.stock.name,
                    'transaction_type': transaction.transaction_type,
                    'quantity': transaction.quantity,
                    'price': transaction.price,
                    'total_amount': transaction.total_amount,
                    'timestamp': transaction.timestamp.isoformat() if transaction.timestamp else None
                })
            return jsonify(transactions_data)
        finally:
            db_session.close()
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 数据更新服务API端点
@app.route('/api/data_updater/start', methods=['POST'])
def api_start_data_updater():
    """启动数据更新服务"""
    try:
        updater = get_data_updater()
        updater.start()
        return jsonify({"message": "数据更新服务已启动"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/data_updater/stop', methods=['POST'])
def api_stop_data_updater():
    """停止数据更新服务"""
    try:
        updater = get_data_updater()
        updater.stop()
        return jsonify({"message": "数据更新服务已停止"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/data_updater/status', methods=['GET'])
def api_get_data_updater_status():
    """获取数据更新服务状态"""
    try:
        updater = get_data_updater()
        return jsonify({
            "is_running": updater.is_running,
            "update_interval": updater.update_interval,
            "watchlist": updater.watchlist
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 市场数据API端点
@app.route('/api/index/daily', methods=['GET'])
def api_get_market_indices():
    """获取市场指数数据"""
    try:
        import akshare as ak
        import pandas as pd
        from io import StringIO
        
        # 获取参数
        ts_code = request.args.get('ts_code')
        
        # 定义主要指数代码映射
        index_mapping = {
            '000001': '上证指数',
            '399001': '深证成指',
            '399006': '创业板指'
        }
        
        if ts_code:
            # 获取单个指数数据
            try:
                # 提取纯代码部分
                code_parts = ts_code.split('.')
                pure_code = code_parts[0]
                
                # 首先尝试从指数实时数据中获取
                all_index_data = ak.stock_zh_index_spot_em()
                matched_row = all_index_data[all_index_data['代码'] == pure_code]
                
                if not matched_row.empty:
                    row = matched_row.iloc[0]
                    result = [{
                        "ts_code": ts_code,
                        "name": row['名称'],
                        "close": float(row['最新价']),
                        "open": 0,
                        "high": 0,
                        "low": 0,
                        "volume": 0,
                        "amount": 0,
                        "change": float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                        "pct_chg": float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                        "trade_date": '',
                        "pre_close": 0
                    }]
                    return jsonify(result)
                else:
                    # 对于未在指数数据中找到的代码（如深证成指、创业板指），尝试获取股票数据作为备选
                    # 注意：这主要是为了应对AKShare数据源的限制
                    from fin_agent.tools.akshare_tools import get_realtime_price
                    data = get_realtime_price(ts_code)
                    if "Error" not in data and "No realtime data" not in data:
                        df = pd.read_json(StringIO(data), orient='records')
                        if not df.empty:
                            row = df.iloc[0]
                            result = [{
                                "ts_code": ts_code,
                                "name": row.get('name', ts_code),
                                "close": float(row.get('price', 0)),
                                "open": float(row.get('open', 0)),
                                "high": float(row.get('high', 0)),
                                "low": float(row.get('low', 0)),
                                "volume": int(row.get('volume', 0)),
                                "amount": float(row.get('amount', 0)) if 'amount' in row else 0,
                                "change": float(row.get('change', 0)) if 'change' in row else 0,
                                "pct_chg": float(row.get('pct_chg', 0)) if 'pct_chg' in row else 0,
                                "trade_date": row.get('trade_date', ''),
                                "pre_close": float(row.get('pre_close', 0)) if 'pre_close' in row else 0
                            }]
                            return jsonify(result)
            except Exception as e:
                print(f"获取单个指数数据失败 {ts_code}: {e}")
                return jsonify([])
        else:
            # 获取所有主要指数数据
            indices = ['000001.SH', '399001.SZ', '399006.SZ']
            results = []
            
            for ts_code in indices:
                try:
                    # 提取纯代码部分
                    code_parts = ts_code.split('.')
                    pure_code = code_parts[0]
                    
                    # 尝试从指数实时数据中获取
                    all_index_data = ak.stock_zh_index_spot_em()
                    matched_row = all_index_data[all_index_data['代码'] == pure_code]
                    
                    if not matched_row.empty:
                        # 找到了指数数据
                        row = matched_row.iloc[0]
                        results.append({
                            "ts_code": ts_code,
                            "name": row['名称'],
                            "close": float(row['最新价']),
                            "open": 0,
                            "high": 0,
                            "low": 0,
                            "volume": 0,
                            "amount": 0,
                            "change": float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                            "pct_chg": float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                            "trade_date": '',
                            "pre_close": 0
                        })
                    else:
                        # 如果在指数数据中没找到，尝试获取股票数据作为备选
                        # 这主要用于深证成指和创业板指，它们可能不在指数数据中
                        from fin_agent.tools.akshare_tools import get_realtime_price
                        data = get_realtime_price(ts_code)
                        if "Error" not in data and "No realtime data" not in data:
                            df = pd.read_json(StringIO(data), orient='records')
                            if not df.empty:
                                row = df.iloc[0]
                                results.append({
                                    "ts_code": ts_code,
                                    "name": row.get('name', ts_code),
                                    "close": float(row.get('price', 0)),
                                    "open": float(row.get('open', 0)),
                                    "high": float(row.get('high', 0)),
                                    "low": float(row.get('low', 0)),
                                    "volume": int(row.get('volume', 0)),
                                    "amount": float(row.get('amount', 0)) if 'amount' in row else 0,
                                    "change": float(row.get('change', 0)) if 'change' in row else 0,
                                    "pct_chg": float(row.get('pct_chg', 0)) if 'pct_chg' in row else 0,
                                    "trade_date": row.get('trade_date', ''),
                                    "pre_close": float(row.get('pre_close', 0)) if 'pre_close' in row else 0
                                })
                        else:
                            # 如果以上方法都失败，添加一个默认条目
                            results.append({
                                "ts_code": ts_code,
                                "name": index_mapping.get(pure_code, f"未知指数({ts_code})"),
                                "close": 0,
                                "open": 0,
                                "high": 0,
                                "low": 0,
                                "volume": 0,
                                "amount": 0,
                                "change": 0,
                                "pct_chg": 0,
                                "trade_date": '',
                                "pre_close": 0
                            })
                except Exception as e:
                    print(f"获取指数 {ts_code} 数据失败: {e}")
                    # 添加一个默认条目
                    results.append({
                        "ts_code": ts_code,
                        "name": index_mapping.get(pure_code, f"未知指数({ts_code})"),
                        "close": 0,
                        "open": 0,
                        "high": 0,
                        "low": 0,
                        "volume": 0,
                        "amount": 0,
                        "change": 0,
                        "pct_chg": 0,
                        "trade_date": '',
                        "pre_close": 0
                    })
                    continue
            
            return jsonify(results)
        
        return jsonify([])
    except Exception as e:
        print(f"获取市场指数数据时出错: {e}")
        return jsonify([])  # 返回空数组以避免前端错误


def init_web_api():
    """初始化 Web API 服务"""
    # 确保前端静态文件目录存在
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    static_dir = os.path.join(parent_dir, 'frontend')
    if not os.path.exists(static_dir):
        os.makedirs(static_dir)
    
    # 启动数据更新服务
    try:
        updater = get_data_updater()
        updater.start()
        print("数据更新服务已启动")
    except Exception as e:
        print(f"启动数据更新服务失败: {e}")
    
    return app

if __name__ == '__main__':
    app = init_web_api()
    print("Starting Fin-Agent Web API...")
    print("Frontend available at: http://localhost:5001")
    print("API available at: http://localhost:5001/api/health")
    app.run(debug=True, host='0.0.0.0', port=5001)