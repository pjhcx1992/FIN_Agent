import pandas as pd
import numpy as np
import akshare as ak
from fin_agent.config import Config
from datetime import datetime, timedelta
import json

def calculate_macd(df, fast_period=12, slow_period=26, signal_period=9):
    """
    Calculate MACD, Signal, and Hist.
    """
    # EMA12
    ema12 = df['close'].ewm(span=fast_period, adjust=False).mean()
    # EMA26
    ema26 = df['close'].ewm(span=slow_period, adjust=False).mean()
    # DIF
    dif = ema12 - ema26
    # DEA
    dea = dif.ewm(span=signal_period, adjust=False).mean()
    # MACD Hist
    macd_hist = (dif - dea) * 2
    
    df['dif'] = dif
    df['dea'] = dea
    df['macd'] = macd_hist
    return df

def calculate_rsi(df, period=14):
    """
    Calculate RSI.
    """
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.where(delta < 0, 0)).ewm(alpha=1/period, adjust=False).mean()
    
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    return df

def calculate_kdj(df, k_period=9, d_period=3, j_period=3):
    """
    Calculate KDJ.
    """
    low_min = df['low'].rolling(window=k_period).min()
    high_max = df['high'].rolling(window=k_period).max()
    
    rsv = (df['close'] - low_min) / (high_max - low_min) * 100
    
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

def calculate_boll(df, period=20, std_dev=2):
    """
    Calculate Bollinger Bands.
    """
    df['boll_mid'] = df['close'].rolling(window=period).mean()
    std = df['close'].rolling(window=period).std()
    df['boll_upper'] = df['boll_mid'] + (std * std_dev)
    df['boll_lower'] = df['boll_mid'] - (std * std_dev)
    return df

def detect_patterns(df):
    """
    Detect technical patterns from a dataframe containing indicators.
    Returns a dictionary of detected patterns for the latest date.
    """
    if df.empty or len(df) < 2:
        return {}
        
    # Ensure data is sorted by date ascending for calculation
    # (Though get_technical_indicators uses ascending for calculation, it returns descending or sorts it again inside)
    # Let's ensure we are working with the end of the series (latest data)
    
    # Check sort order. If the first date is newer than the last, it's descending.
    if df.iloc[0]['trade_date'] > df.iloc[-1]['trade_date']:
        # Descending, so row 0 is latest, row 1 is yesterday
        curr = df.iloc[0]
        prev = df.iloc[1]
    else:
        # Ascending, so last row is latest
        curr = df.iloc[-1]
        prev = df.iloc[-2]

    patterns = []
    
    # --- MACD Patterns ---
    # Golden Cross: Previous DIF < DEA and Current DIF > DEA
    if prev['dif'] < prev['dea'] and curr['dif'] > curr['dea']:
        patterns.append("MACD_Golden_Cross (MACD金叉)")
    # Dead Cross: Previous DIF > DEA and Current DIF < DEA
    if prev['dif'] > prev['dea'] and curr['dif'] < curr['dea']:
        patterns.append("MACD_Dead_Cross (MACD死叉)")
        
    # --- KDJ Patterns ---
    # Golden Cross: K crosses above D
    if prev['k'] < prev['d'] and curr['k'] > curr['d']:
        patterns.append("KDJ_Golden_Cross (KDJ金叉)")
    # Dead Cross: K crosses below D
    if prev['k'] > prev['d'] and curr['k'] < curr['d']:
        patterns.append("KDJ_Dead_Cross (KDJ死叉)")
    # Overbought/Oversold
    if curr['k'] > 80 or curr['d'] > 80:
         patterns.append("KDJ_Overbought (KDJ超买)")
    if curr['k'] < 20 or curr['d'] < 20:
         patterns.append("KDJ_Oversold (KDJ超卖)")

    # --- RSI Patterns ---
    if curr['rsi'] > 70:
        patterns.append("RSI_Overbought (RSI超买)")
    if curr['rsi'] < 30:
        patterns.append("RSI_Oversold (RSI超卖)")
        
    # --- Bollinger Bands ---
    if curr['close'] > curr['boll_upper']:
        patterns.append("BOLL_Upper_Break (突破布林上轨)")
    if curr['close'] < curr['boll_lower']:
        patterns.append("BOLL_Lower_Break (跌破布林下轨)")
        
    return {
        "trade_date": curr['trade_date'],
        "patterns": patterns,
        "signals": {
            "macd": "bullish" if curr['dif'] > curr['dea'] else "bearish",
            "rsi": curr['rsi'],
            "kdj": "bullish" if curr['k'] > curr['d'] else "bearish"
        }
    }

def get_technical_indicators(ts_code, start_date=None, end_date=None):
    """
    Get technical indicators (MACD, RSI, KDJ, BOLL) for a stock.
    Returns the last 5 records by default to save token usage, 
    but calculates based on a longer history to ensure accuracy.
    """
    import akshare as ak
    
    # Handle invalid date formats (like 'CURRENT_DATE', '%Y%m%d', etc.)
    if not end_date or end_date == 'CURRENT_DATE' or '%Y%m%d' in str(end_date) or not str(end_date).replace('-', '').isdigit():
        end_date = datetime.now().strftime('%Y%m%d')
    
    if start_date and (start_date == 'CURRENT_DATE' or '%Y%m%d' in str(start_date) or not str(start_date).replace('-', '').isdigit()):
        start_date = None
    
    # Logic: Fetch ~365 days of data to calculate indicators properly
    try:
        calc_start_date = (datetime.strptime(end_date, '%Y%m%d') - timedelta(days=365)).strftime('%Y%m%d')
    except:
        end_date = datetime.now().strftime('%Y%m%d')
        calc_start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    try:
        # Extract stock code
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # Use AKShare to get historical data
        df = ak.stock_zh_a_hist(symbol=code, period="daily", 
                               start_date=calc_start_date, end_date=end_date, adjust="qfq")
        
        if df is None or df.empty:
            return f"No daily data found for {ts_code} to calculate indicators."
        
        # Rename columns to match expected format
        df = df.rename(columns={
            '日期': 'trade_date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume'
        })
        
        # Convert trade_date to string format
        df['trade_date'] = pd.to_datetime(df['trade_date']).dt.strftime('%Y%m%d')
        
        # Sort ascending for calculation
        df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
        
        # Calculate Indicators
        df = calculate_macd(df)
        df = calculate_rsi(df)
        df = calculate_kdj(df)
        df = calculate_boll(df)
        
        # Format columns
        # Keep trade_date, close, and indicators
        cols = ['trade_date', 'close', 'dif', 'dea', 'macd', 'rsi', 'k', 'd', 'j', 'boll_upper', 'boll_mid', 'boll_lower']
        result_df = df[cols].copy()
        
        # Round values
        for col in cols:
            if col != 'trade_date':
                result_df[col] = result_df[col].round(3)
        
        # Sort descending again for display (newest first)
        result_df = result_df.sort_values('trade_date', ascending=False)
        
        # Filter by requested start_date if provided
        if start_date and str(start_date).isdigit():
             result_df = result_df[result_df['trade_date'] >= start_date]
        else:
             # Default return last 10 days to avoid token limit overflow
             result_df = result_df.head(10)
             
        return result_df.to_json(orient='records', force_ascii=False)
        
    except Exception as e:
        return f"Error calculating technical indicators: {str(e)}"

def get_technical_patterns(ts_code):
    """
    Identify technical patterns (Golden Cross, Overbought/Oversold, etc.) for a stock based on latest data.
    """
    import akshare as ak
    
    end_date = datetime.now().strftime('%Y%m%d')
    calc_start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    try:
        # Extract stock code
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # Use AKShare to get historical data
        df = ak.stock_zh_a_hist(symbol=code, period="daily", 
                               start_date=calc_start_date, end_date=end_date, adjust="qfq")
        
        if df is None or df.empty:
            return f"No daily data found for {ts_code}."
        
        # Rename columns to match expected format
        df = df.rename(columns={
            '日期': 'trade_date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume'
        })
        
        # Convert trade_date to string format
        df['trade_date'] = pd.to_datetime(df['trade_date']).dt.strftime('%Y%m%d')
            
        # Sort ascending for calculation
        df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
        
        # Calculate Indicators
        df = calculate_macd(df)
        df = calculate_rsi(df)
        df = calculate_kdj(df)
        df = calculate_boll(df)
        
        # Detect patterns
        result = detect_patterns(df)
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error identifying technical patterns: {str(e)}"

def find_macd_golden_cross_above_zero(ts_code):
    """
    Find if a stock has MACD golden cross today and the MACD is above zero.
    Returns detailed information about the MACD status.
    """
    import akshare as ak
    
    end_date = datetime.now().strftime('%Y%m%d')
    calc_start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    try:
        # Extract stock code
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # Use AKShare to get historical data
        df = ak.stock_zh_a_hist(symbol=code, period="daily", 
                               start_date=calc_start_date, end_date=end_date, adjust="qfq")
        
        if df is None or df.empty:
            return f"No daily data found for {ts_code}."
        
        # Rename columns to match expected format
        df = df.rename(columns={
            '日期': 'trade_date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume'
        })
        
        # Convert trade_date to string format
        df['trade_date'] = pd.to_datetime(df['trade_date']).dt.strftime('%Y%m%d')
            
        # Sort ascending for calculation
        df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
        
        # Calculate Indicators
        df = calculate_macd(df)
        
        # Check if we have at least 2 days of data for comparison
        if len(df) < 2:
            return f"Not enough data to determine MACD cross for {ts_code}."
        
        # Get the last two rows (today and yesterday)
        # Assuming the dataframe is sorted in ascending order by date
        curr = df.iloc[-1]  # Today
        prev = df.iloc[-2]  # Yesterday
        
        # Check for golden cross: yesterday DIF < DEA, today DIF > DEA
        golden_cross = (prev['dif'] < prev['dea'] and curr['dif'] > curr['dea'])
        
        # Check if current MACD (histogram) is above zero
        above_zero = curr['macd'] > 0
        
        # Return detailed information
        result = {
            'ts_code': ts_code,
            'trade_date': str(curr['trade_date']),
            'golden_cross_today': bool(golden_cross),
            'macd_above_zero': bool(above_zero),
            'both_conditions_met': bool(golden_cross and above_zero),
            'current_dif': float(curr['dif']) if not pd.isna(curr['dif']) else 0,
            'current_dea': float(curr['dea']) if not pd.isna(curr['dea']) else 0,
            'current_macd': float(curr['macd']) if not pd.isna(curr['macd']) else 0,
            'previous_dif': float(prev['dif']) if not pd.isna(prev['dif']) else 0,
            'previous_dea': float(prev['dea']) if not pd.isna(prev['dea']) else 0
        }
        
        return json.dumps(result, ensure_ascii=False, default=str)
    except Exception as e:
        return f"Error in find_macd_golden_cross_above_zero: {str(e)}"

def screen_macd_golden_cross_stocks(stock_list=None, limit=20):
    """
    Screen stocks to find those with MACD golden cross today and MACD above zero.
    """
    import akshare as ak
    
    try:
        # If no stock list provided, get all A shares
        if stock_list is None:
            # Get all A shares real-time data
            df_all = ak.stock_zh_a_spot_em()
            # Limit to common stocks (exclude ETFs, etc.)
            stock_list = df_all['代码'].tolist()[:200]  # Limit to first 200 stocks to avoid timeout
        
        results = []
        count = 0
        
        for code in stock_list:
            # Convert to ts_code format
            ts_code = f"{code}.SH" if code.startswith('6') else f"{code}.SZ"
            
            # Get MACD status for this stock
            result_str = find_macd_golden_cross_above_zero(ts_code)
            
            # Skip if error
            if result_str.startswith('Error'):
                continue
            
            result = json.loads(result_str)
            
            # Only include stocks that meet both conditions
            if result.get('both_conditions_met', False):
                results.append(result)
                count += 1
                
                # Limit results to avoid timeout
                if count >= limit:
                    break
        
        # Sort results by current MACD value (descending)
        results.sort(key=lambda x: x.get('current_macd', 0), reverse=True)
        
        return json.dumps(results, ensure_ascii=False)
    except Exception as e:
        return f"Error in screen_macd_golden_cross_stocks: {str(e)}"
