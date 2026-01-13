import json
import os
from io import StringIO
from typing import Dict, List, Optional
import pandas as pd
from fin_agent.config import Config
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from sqlalchemy.orm import Session
from fin_agent.database import Portfolio, PortfolioHolding, Transaction, Stock
from fin_agent.db_operations import get_or_create_stock, create_portfolio_holding, update_holding_quantity_and_cost, create_transaction, get_holdings_by_portfolio, get_transactions_by_portfolio

class PortfolioManager:
    def __init__(self, file_path: str = None, db_session: Session = None):
        self.db_session = db_session
        
        if file_path:
            self.file_path = file_path
        else:
            # Default to user config directory (same as .env)
            config_dir = Config.get_config_dir()
            # Ensure directory exists
            os.makedirs(config_dir, exist_ok=True)
            self.file_path = os.path.join(config_dir, "portfolio.json")
            
        self.holdings = self._load_portfolio()

    def _load_portfolio(self) -> Dict:
        if not os.path.exists(self.file_path):
            return {"positions": {}}
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {"positions": {}}

    def _save_portfolio(self):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(self.holdings, f, ensure_ascii=False, indent=2)

    def add_position(self, ts_code: str, amount: int, price: float, user_id: int = 1, portfolio_id: int = 1):
        """
        Add a position (buy).
        :param ts_code: Stock code
        :param amount: Quantity (positive)
        :param price: Cost per share
        :param user_id: User ID for database storage
        :param portfolio_id: Portfolio ID for database storage
        """
        if amount <= 0 or price <= 0:
            return "Error: Amount and price must be positive."

        # Update in-memory holdings (for backward compatibility)
        positions = self.holdings.get("positions", {})
        
        if ts_code in positions:
            # Average cost
            current_amount = positions[ts_code]["amount"]
            current_cost = positions[ts_code]["cost"]
            total_cost = current_amount * current_cost + amount * price
            new_amount = current_amount + amount
            new_cost = total_cost / new_amount
            
            positions[ts_code]["amount"] = new_amount
            positions[ts_code]["cost"] = new_cost
        else:
            positions[ts_code] = {
                "amount": amount,
                "cost": price
            }
        
        self.holdings["positions"] = positions
        self._save_portfolio()
        
        # Save to database if session is available
        if self.db_session:
            # Get or create stock record
            from fin_agent.tools.akshare_tools import get_stock_basic
            try:
                stock_info = get_stock_basic(ts_code)
                if isinstance(stock_info, pd.DataFrame) and not stock_info.empty:
                    stock_name = stock_info.iloc[0]['name']
                    industry = stock_info.iloc[0].get('industry', None)
                    market = stock_info.iloc[0].get('market', None)
                else:
                    stock_name = ts_code  # fallback to code if no info
                    industry = None
                    market = None
            except:
                stock_name = ts_code
                industry = None
                market = None
            
            stock = get_or_create_stock(self.db_session, ts_code, stock_name, industry, market)
            
            # Check if holding already exists
            existing_holding = self.db_session.query(PortfolioHolding).filter(
                PortfolioHolding.portfolio_id == portfolio_id,
                PortfolioHolding.stock_id == stock.id
            ).first()
            
            if existing_holding:
                # Update existing holding
                total_shares = existing_holding.quantity + amount
                total_cost = (existing_holding.quantity * existing_holding.avg_cost) + (amount * price)
                new_avg_cost = total_cost / total_shares
                
                update_holding_quantity_and_cost(self.db_session, existing_holding.id, total_shares, new_avg_cost)
            else:
                # Create new holding
                create_portfolio_holding(self.db_session, portfolio_id, stock.id, amount, price)
            
            # Create transaction record
            create_transaction(self.db_session, portfolio_id, stock.id, 'buy', amount, price)
        
        return f"Successfully added {amount} shares of {ts_code} at {price:.2f}."

    def remove_position(self, ts_code: str, amount: int, price: float, user_id: int = 1, portfolio_id: int = 1):
        """
        Remove a position (sell).
        :param ts_code: Stock code
        :param amount: Quantity to sell
        :param price: Sell price
        :param user_id: User ID for database storage
        :param portfolio_id: Portfolio ID for database storage
        """
        positions = self.holdings.get("positions", {})
        
        if ts_code not in positions:
            return f"Error: You do not hold {ts_code}."
        
        current_amount = positions[ts_code]["amount"]
        
        if amount > current_amount:
            return f"Error: Insufficient shares. You have {current_amount}, trying to sell {amount}."
            
        # Update position
        if amount == current_amount:
            del positions[ts_code]
        else:
            positions[ts_code]["amount"] = current_amount - amount
            
        self.holdings["positions"] = positions
        self._save_portfolio()
        
        # Update database if session is available
        if self.db_session:
            # Get stock record
            from fin_agent.tools.akshare_tools import get_stock_basic
            try:
                stock_info = get_stock_basic(ts_code)
                if isinstance(stock_info, pd.DataFrame) and not stock_info.empty:
                    stock_name = stock_info.iloc[0]['name']
                else:
                    stock_name = ts_code  # fallback to code if no info
            except:
                stock_name = ts_code
            
            stock = get_or_create_stock(self.db_session, ts_code, stock_name)  # Use actual name if available
            
            # Find holding
            existing_holding = self.db_session.query(PortfolioHolding).filter(
                PortfolioHolding.portfolio_id == portfolio_id,
                PortfolioHolding.stock_id == stock.id
            ).first()
            
            if existing_holding:
                # Update holding quantity
                new_quantity = existing_holding.quantity - amount
                if new_quantity <= 0:
                    # Remove holding completely
                    self.db_session.delete(existing_holding)
                else:
                    update_holding_quantity_and_cost(self.db_session, existing_holding.id, new_quantity, existing_holding.avg_cost)
                
                # Commit changes
                self.db_session.commit()
            
            # Create transaction record
            create_transaction(self.db_session, portfolio_id, stock.id, 'sell', amount, price)
        
        return f"Successfully sold {amount} shares of {ts_code} at {price:.2f}."

    def get_portfolio_status(self):
        """
        Get current portfolio status with real-time valuation.
        """
        # Import here to avoid circular dependency
        from fin_agent.tools.akshare_tools import get_realtime_price
        
        positions = self.holdings.get("positions", {})
        if not positions:
            return "Portfolio is empty."
            
        report = []
        total_market_value = 0.0
        total_cost_value = 0.0

        # Helper: avoid hanging forever on realtime quote (network/provider can stall on Windows)
        def get_realtime_price_safe(code: str, timeout_sec: float = 3.0):
            with ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(get_realtime_price, code)
                try:
                    return fut.result(timeout=timeout_sec)
                except FuturesTimeoutError:
                    return "Error: Realtime quote timeout"
                except Exception as e:
                    return f"Error: {e}"
        
        for ts_code, data in positions.items():
            amount = data["amount"]
            cost = data["cost"]
            
            # Fetch real-time price
            # get_realtime_price returns a JSON string, we need to parse it
            try:
                price_json = get_realtime_price_safe(ts_code)
                if "Error" in price_json or "No realtime data" in price_json:
                    current_price = cost # Fallback to cost if fails? Or 0? Let's keep cost to avoid panic, but mark it
                    current_price_str = f"{cost} (Est.)"
                else:
                    df = pd.read_json(StringIO(price_json), orient='records')
                    if not df.empty:
                        # Tushare realtime returns 'price', 'bid', 'ask', etc.
                        # Sometimes 'price' is the current price.
                        current_price = float(df.iloc[0]['price'])
                        current_price_str = str(current_price)
                    else:
                        current_price = cost
                        current_price_str = f"{cost} (Est.)"
            except:
                current_price = cost
                current_price_str = f"{cost} (Est.)"
                
            market_value = amount * current_price
            cost_value = amount * cost
            pnl = market_value - cost_value
            pnl_pct = (pnl / cost_value) * 100 if cost_value != 0 else 0
            
            total_market_value += market_value
            total_cost_value += cost_value
            
            report.append({
                "ts_code": ts_code,
                "amount": amount,
                "cost": round(cost, 2),
                "current_price": round(current_price, 2),
                "market_value": round(market_value, 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl_pct, 2)
            })
            
        total_pnl = total_market_value - total_cost_value
        total_pnl_pct = (total_pnl / total_cost_value) * 100 if total_cost_value != 0 else 0
        
        summary = {
            "positions": report,
            "total_market_value": round(total_market_value, 2),
            "total_cost_value": round(total_cost_value, 2),
            "total_pnl": round(total_pnl, 2),
            "total_pnl_pct": round(total_pnl_pct, 2)
        }
        
        return summary

    def clear_portfolio(self):
        self.holdings = {"positions": {}}
        self._save_portfolio()
        return "Portfolio cleared."
