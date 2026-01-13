"""
数据库模型定义
使用SQLAlchemy ORM实现
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

Base = declarative_base()

class User(Base):
    """用户表"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    portfolios = relationship("Portfolio", back_populates="user")
    alerts = relationship("PriceAlert", back_populates="user")
    backtest_results = relationship("BacktestResult", back_populates="user")


class Stock(Base):
    """股票表"""
    __tablename__ = 'stocks'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), unique=True, nullable=False)  # 股票代码
    name = Column(String(100), nullable=False)  # 股票名称
    industry = Column(String(100), nullable=True)  # 所属行业
    market = Column(String(20), nullable=True)  # 市场板块
    listing_date = Column(DateTime, nullable=True)  # 上市日期
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    prices = relationship("StockPrice", back_populates="stock")
    backtest_results = relationship("BacktestResult", back_populates="stock")


class Portfolio(Base):
    """投资组合表"""
    __tablename__ = 'portfolios'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    name = Column(String(100), nullable=False)  # 组合名称
    description = Column(Text, nullable=True)  # 组合描述
    total_value = Column(Float, default=0.0)  # 总价值
    cash_balance = Column(Float, default=0.0)  # 现金余额
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="portfolios")
    holdings = relationship("PortfolioHolding", back_populates="portfolio")
    transactions = relationship("Transaction", back_populates="portfolio")


class PortfolioHolding(Base):
    """投资组合持仓表"""
    __tablename__ = 'portfolio_holdings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    portfolio_id = Column(Integer, ForeignKey('portfolios.id'), nullable=False)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    quantity = Column(Integer, nullable=False)  # 持仓数量
    avg_cost = Column(Float, nullable=False)  # 平均成本
    current_price = Column(Float, nullable=True)  # 当前价格
    market_value = Column(Float, nullable=True)  # 市值
    profit_loss = Column(Float, nullable=True)  # 盈亏
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    portfolio = relationship("Portfolio", back_populates="holdings")
    stock = relationship("Stock")


class Transaction(Base):
    """交易记录表"""
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    portfolio_id = Column(Integer, ForeignKey('portfolios.id'), nullable=False)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    transaction_type = Column(String(10), nullable=False)  # 'buy' 或 'sell'
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    portfolio = relationship("Portfolio", back_populates="transactions")
    stock = relationship("Stock")


class StockPrice(Base):
    """股票价格表"""
    __tablename__ = 'stock_prices'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    date = Column(DateTime, nullable=False)  # 日期
    open = Column(Float, nullable=False)  # 开盘价
    high = Column(Float, nullable=False)  # 最高价
    low = Column(Float, nullable=False)  # 最低价
    close = Column(Float, nullable=False)  # 收盘价
    volume = Column(Integer, nullable=False)  # 成交量
    turnover = Column(Float, nullable=True)  # 成交额
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    stock = relationship("Stock", back_populates="prices")


class PriceAlert(Base):
    """价格提醒表"""
    __tablename__ = 'price_alerts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    alert_type = Column(String(10), nullable=False)  # 'above' 或 'below'
    target_price = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)
    triggered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    triggered_at = Column(DateTime, nullable=True)
    
    # 关系
    user = relationship("User", back_populates="alerts")
    stock = relationship("Stock")


class BacktestResult(Base):
    """回测结果表"""
    __tablename__ = 'backtest_results'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    strategy_name = Column(String(100), nullable=False)  # 策略名称
    start_date = Column(DateTime, nullable=False)  # 开始日期
    end_date = Column(DateTime, nullable=False)  # 结束日期
    initial_capital = Column(Float, nullable=False)  # 初始资金
    final_value = Column(Float, nullable=False)  # 最终价值
    total_return = Column(Float, nullable=False)  # 总收益
    annual_return = Column(Float, nullable=False)  # 年化收益
    max_drawdown = Column(Float, nullable=False)  # 最大回撤
    sharpe_ratio = Column(Float, nullable=False)  # 夏普比率
    win_rate = Column(Float, nullable=False)  # 胜率
    total_trades = Column(Integer, nullable=False)  # 总交易次数
    profit_trades = Column(Integer, nullable=False)  # 盈利交易次数
    loss_trades = Column(Integer, nullable=False)  # 亏损交易次数
    notes = Column(Text, nullable=True)  # 备注
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="backtest_results")
    stock = relationship("Stock", back_populates="backtest_results")


class TechnicalIndicator(Base):
    """技术指标表"""
    __tablename__ = 'technical_indicators'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    date = Column(DateTime, nullable=False)  # 日期
    indicator_name = Column(String(50), nullable=False)  # 指标名称，如 'MACD', 'RSI', 'KDJ' 等
    value = Column(Float, nullable=True)  # 指标值
    additional_data = Column(Text, nullable=True)  # 额外数据，JSON格式存储
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    stock = relationship("Stock")


class FundFlow(Base):
    """资金流向表"""
    __tablename__ = 'fund_flows'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_id = Column(Integer, ForeignKey('stocks.id'), nullable=False)
    date = Column(DateTime, nullable=False)  # 日期
    main_net_inflow = Column(Float, nullable=True)  # 主力净流入
    hgt_net_inflow = Column(Float, nullable=True)  # 沪股通净流入
    sgt_net_inflow = Column(Float, nullable=True)  # 深股通净流入
    retail_net_inflow = Column(Float, nullable=True)  # 散户净流入
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    stock = relationship("Stock")


# 数据库配置
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///fin_agent.db')

# 创建引擎
engine = create_engine(DATABASE_URL, echo=False)

# 创建会话
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":
    # 如果直接运行此文件，创建数据库表
    init_db()
    print("数据库表创建完成！")