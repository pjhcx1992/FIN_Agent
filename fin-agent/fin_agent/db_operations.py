"""
数据库操作函数
提供常用的数据库增删改查操作
"""
from sqlalchemy.orm import Session
from typing import List, Optional
from .database import User, Stock, Portfolio, PortfolioHolding, Transaction, StockPrice, PriceAlert, BacktestResult, TechnicalIndicator, FundFlow
from datetime import datetime
import json


# 用户相关操作
def create_user(db: Session, username: str, email: Optional[str] = None):
    """创建新用户"""
    user = User(username=username, email=email)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_username(db: Session, username: str):
    """根据用户名获取用户"""
    return db.query(User).filter(User.username == username).first()


def get_user_by_id(db: Session, user_id: int):
    """根据ID获取用户"""
    return db.query(User).filter(User.id == user_id).first()


# 股票相关操作
def create_stock(db: Session, ts_code: str, name: str, industry: Optional[str] = None, 
                market: Optional[str] = None, listing_date: Optional[datetime] = None):
    """创建股票记录"""
    stock = Stock(
        ts_code=ts_code,
        name=name,
        industry=industry,
        market=market,
        listing_date=listing_date
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock


def get_stock_by_code(db: Session, ts_code: str):
    """根据股票代码获取股票"""
    return db.query(Stock).filter(Stock.ts_code == ts_code).first()


def get_or_create_stock(db: Session, ts_code: str, name: str, industry: Optional[str] = None, 
                       market: Optional[str] = None, listing_date: Optional[datetime] = None):
    """获取或创建股票记录"""
    stock = get_stock_by_code(db, ts_code)
    if stock is None:
        stock = create_stock(db, ts_code, name, industry, market, listing_date)
    return stock


# 投资组合相关操作
def create_portfolio(db: Session, user_id: int, name: str, description: Optional[str] = None):
    """创建投资组合"""
    portfolio = Portfolio(user_id=user_id, name=name, description=description)
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return portfolio


def get_portfolios_by_user(db: Session, user_id: int):
    """获取用户的所有投资组合"""
    return db.query(Portfolio).filter(Portfolio.user_id == user_id).all()


def get_portfolio_by_id(db: Session, portfolio_id: int):
    """根据ID获取投资组合"""
    return db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()


# 持仓相关操作
def create_portfolio_holding(db: Session, portfolio_id: int, stock_id: int, quantity: int, avg_cost: float):
    """创建持仓记录"""
    holding = PortfolioHolding(
        portfolio_id=portfolio_id,
        stock_id=stock_id,
        quantity=quantity,
        avg_cost=avg_cost
    )
    db.add(holding)
    db.commit()
    db.refresh(holding)
    return holding


def get_holdings_by_portfolio(db: Session, portfolio_id: int):
    """获取投资组合的持仓"""
    return db.query(PortfolioHolding).filter(PortfolioHolding.portfolio_id == portfolio_id).all()


def update_holding_quantity_and_cost(db: Session, holding_id: int, quantity: int, avg_cost: float):
    """更新持仓数量和成本"""
    holding = db.query(PortfolioHolding).filter(PortfolioHolding.id == holding_id).first()
    if holding:
        holding.quantity = quantity
        holding.avg_cost = avg_cost
        holding.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(holding)
    return holding


# 交易记录相关操作
def create_transaction(db: Session, portfolio_id: int, stock_id: int, transaction_type: str, 
                      quantity: int, price: float):
    """创建交易记录"""
    total_amount = quantity * price
    transaction = Transaction(
        portfolio_id=portfolio_id,
        stock_id=stock_id,
        transaction_type=transaction_type,
        quantity=quantity,
        price=price,
        total_amount=total_amount
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def get_transactions_by_portfolio(db: Session, portfolio_id: int):
    """获取投资组合的交易记录"""
    return db.query(Transaction).filter(Transaction.portfolio_id == portfolio_id).all()


# 股票价格相关操作
def create_stock_price(db: Session, stock_id: int, date: datetime, open: float, high: float, 
                      low: float, close: float, volume: int, turnover: Optional[float] = None):
    """创建股票价格记录"""
    price = StockPrice(
        stock_id=stock_id,
        date=date,
        open=open,
        high=high,
        low=low,
        close=close,
        volume=volume,
        turnover=turnover
    )
    db.add(price)
    db.commit()
    db.refresh(price)
    return price


def get_stock_prices(db: Session, stock_id: int, start_date: Optional[datetime] = None, 
                     end_date: Optional[datetime] = None, limit: Optional[int] = None):
    """获取股票价格记录"""
    query = db.query(StockPrice).filter(StockPrice.stock_id == stock_id)
    
    if start_date:
        query = query.filter(StockPrice.date >= start_date)
    if end_date:
        query = query.filter(StockPrice.date <= end_date)
    
    query = query.order_by(StockPrice.date.desc())
    
    if limit:
        query = query.limit(limit)
    
    return query.all()


# 价格提醒相关操作
def create_price_alert(db: Session, user_id: int, stock_id: int, alert_type: str, target_price: float):
    """创建价格提醒"""
    alert = PriceAlert(
        user_id=user_id,
        stock_id=stock_id,
        alert_type=alert_type,
        target_price=target_price
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def get_active_alerts(db: Session):
    """获取所有活跃的价格提醒"""
    return db.query(PriceAlert).filter(PriceAlert.is_active == True).all()


def deactivate_alert(db: Session, alert_id: int):
    """停用价格提醒"""
    alert = db.query(PriceAlert).filter(PriceAlert.id == alert_id).first()
    if alert:
        alert.is_active = False
        db.commit()
        db.refresh(alert)
    return alert


# 回测结果相关操作
def create_backtest_result(db: Session, user_id: int, stock_id: int, strategy_name: str,
                          start_date: datetime, end_date: datetime, initial_capital: float,
                          final_value: float, total_return: float, annual_return: float,
                          max_drawdown: float, sharpe_ratio: float, win_rate: float,
                          total_trades: int, profit_trades: int, loss_trades: int, notes: Optional[str] = None):
    """创建回测结果"""
    result = BacktestResult(
        user_id=user_id,
        stock_id=stock_id,
        strategy_name=strategy_name,
        start_date=start_date,
        end_date=end_date,
        initial_capital=initial_capital,
        final_value=final_value,
        total_return=total_return,
        annual_return=annual_return,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe_ratio,
        win_rate=win_rate,
        total_trades=total_trades,
        profit_trades=profit_trades,
        loss_trades=loss_trades,
        notes=notes
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


def get_backtest_results_by_user(db: Session, user_id: int):
    """获取用户的所有回测结果"""
    return db.query(BacktestResult).filter(BacktestResult.user_id == user_id).all()


def get_backtest_results_by_stock(db: Session, stock_id: int):
    """获取某只股票的所有回测结果"""
    return db.query(BacktestResult).filter(BacktestResult.stock_id == stock_id).all()


# 技术指标相关操作
def create_technical_indicator(db: Session, stock_id: int, date: datetime, indicator_name: str, 
                              value: Optional[float] = None, additional_data: Optional[dict] = None):
    """创建技术指标记录"""
    additional_data_str = json.dumps(additional_data) if additional_data else None
    
    indicator = TechnicalIndicator(
        stock_id=stock_id,
        date=date,
        indicator_name=indicator_name,
        value=value,
        additional_data=additional_data_str
    )
    db.add(indicator)
    db.commit()
    db.refresh(indicator)
    return indicator


def get_technical_indicators(db: Session, stock_id: int, indicator_name: str, 
                             start_date: Optional[datetime] = None, 
                             end_date: Optional[datetime] = None):
    """获取技术指标记录"""
    query = db.query(TechnicalIndicator).filter(
        TechnicalIndicator.stock_id == stock_id,
        TechnicalIndicator.indicator_name == indicator_name
    )
    
    if start_date:
        query = query.filter(TechnicalIndicator.date >= start_date)
    if end_date:
        query = query.filter(TechnicalIndicator.date <= end_date)
    
    query = query.order_by(TechnicalIndicator.date.desc())
    
    return query.all()


# 资金流向相关操作
def create_fund_flow(db: Session, stock_id: int, date: datetime, 
                     main_net_inflow: Optional[float] = None,
                     hgt_net_inflow: Optional[float] = None,
                     sgt_net_inflow: Optional[float] = None,
                     retail_net_inflow: Optional[float] = None):
    """创建资金流向记录"""
    fund_flow = FundFlow(
        stock_id=stock_id,
        date=date,
        main_net_inflow=main_net_inflow,
        hgt_net_inflow=hgt_net_inflow,
        sgt_net_inflow=sgt_net_inflow,
        retail_net_inflow=retail_net_inflow
    )
    db.add(fund_flow)
    db.commit()
    db.refresh(fund_flow)
    return fund_flow


def get_fund_flows(db: Session, stock_id: int, start_date: Optional[datetime] = None, 
                   end_date: Optional[datetime] = None):
    """获取资金流向记录"""
    query = db.query(FundFlow).filter(FundFlow.stock_id == stock_id)
    
    if start_date:
        query = query.filter(FundFlow.date >= start_date)
    if end_date:
        query = query.filter(FundFlow.date <= end_date)
    
    query = query.order_by(FundFlow.date.desc())
    
    return query.all()


# 通用查询辅助函数
def get_stock_performance_metrics(db: Session, stock_id: int, days: int = 30):
    """获取股票性能指标"""
    from datetime import timedelta
    start_date = datetime.utcnow() - timedelta(days=days)
    
    prices = get_stock_prices(db, stock_id, start_date=start_date, limit=days)
    
    if not prices:
        return {}
    
    # 计算基本指标
    recent_price = prices[0].close
    oldest_price = prices[-1].close
    
    price_change = recent_price - oldest_price
    price_change_pct = (price_change / oldest_price) * 100 if oldest_price != 0 else 0
    
    # 计算最高价和最低价
    high_prices = [p.high for p in prices]
    low_prices = [p.low for p in prices]
    
    highest_high = max(high_prices) if high_prices else recent_price
    lowest_low = min(low_prices) if low_prices else recent_price
    
    return {
        'current_price': recent_price,
        'price_change': price_change,
        'price_change_pct': price_change_pct,
        'highest_high': highest_high,
        'lowest_low': lowest_low,
        'volatility': sum(abs(p.close - p.open) for p in prices) / len(prices) if prices else 0
    }