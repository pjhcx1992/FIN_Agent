import akshare as ak
import pandas as pd
from fin_agent.config import Config
import json
from datetime import datetime, timedelta
from fin_agent.tools.technical_indicators import get_technical_indicators, get_technical_patterns, screen_macd_golden_cross_stocks, find_macd_golden_cross_above_zero
from fin_agent.backtest import run_backtest
from fin_agent.tools.portfolio_tools import (
    PORTFOLIO_TOOLS_SCHEMA, 
    add_portfolio_position, 
    remove_portfolio_position, 
    get_portfolio_status, 
    clear_portfolio
)
from fin_agent.tools.scheduler_tools import (
    SCHEDULER_TOOLS_SCHEMA,
    add_price_alert,
    list_alerts,
    remove_alert,
    update_alert,
    reset_email_config
)
from fin_agent.tools.profile_tools import (
    PROFILE_TOOLS_SCHEMA,
    update_user_profile,
    get_user_profile
)

def get_current_time():
    """Get current date and time."""
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")

def convert_code_to_akshare(ts_code):
    """
    Convert Tushare code format to AKShare format.
    Tushare: 000001.SZ, 600000.SH
    AKShare: sz000001, sh600000
    """
    if not ts_code or '.' not in ts_code:
        return ts_code
    
    code, market = ts_code.split('.')
    market = market.lower()
    return f"{market}{code}"

def convert_code_from_akshare(ak_code):
    """
    Convert AKShare code format to Tushare format.
    AKShare: sz000001, sh600000
    Tushare: 000001.SZ, 600000.SH
    """
    if not ak_code:
        return ak_code
    
    if ak_code.startswith('sz'):
        return f"{ak_code[2:]}.SZ"
    elif ak_code.startswith('sh'):
        return f"{ak_code[2:]}.SH"
    return ak_code

def get_stock_basic(ts_code=None, name=None):
    """
    Get basic stock information using AKShare.
    :param ts_code: Stock code (e.g., 000001.SZ)
    :param name: Stock name (e.g., 平安银行)
    :return: DataFrame or dict string
    """
    try:
        # 获取股票基本信息
        df = ak.stock_info_a_code_name()
        
        if name and not ts_code:
            # 根据名称查找
            df = df[df['name'] == name]
            if df.empty:
                return f"Error: Stock with name '{name}' not found."
            # 转换代码格式
            result = []
            for _, row in df.iterrows():
                result.append({
                    'ts_code': row['code'],
                    'symbol': row['code'].split('.')[0] if '.' in str(row['code']) else row['code'],
                    'name': row['name'],
                    'area': '',
                    'industry': '',
                    'list_date': ''
                })
            return json.dumps(result, ensure_ascii=False)
        
        if not ts_code:
            return "Error: Please provide either ts_code or name."
        
        # 根据代码查找
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        df = df[df['code'].str.contains(code)]
        
        if df.empty:
            return f"Error: Stock code '{ts_code}' not found."
        
        result = []
        for _, row in df.iterrows():
            result.append({
                'ts_code': ts_code,
                'symbol': code,
                'name': row['name'],
                'area': '',
                'industry': '',
                'list_date': ''
            })
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching stock basic info: {str(e)}"

def get_daily_price(ts_code, start_date=None, end_date=None):
    """
    Get daily stock price using AKShare.
    :param ts_code: Stock code
    :param start_date: Start date (YYYYMMDD or YYYY-MM-DD)
    :param end_date: End date (YYYYMMDD or YYYY-MM-DD)
    :return: JSON string
    """
    # Handle invalid or overly old dates
    current_date = datetime.now()
    
    # Validate and fix end_date - check for template strings or invalid formats
    if not end_date or end_date == 'CURRENT_DATE' or '%Y%m%d' in str(end_date) or not str(end_date).replace('-', '').isdigit():
        end_date = current_date.strftime('%Y%m%d')
    else:
        # Convert to YYYYMMDD format
        if '-' in str(end_date):
            end_date = end_date.replace('-', '')
        # Check if date is in the future or too far in the past (before 2020)
        try:
            end_dt = datetime.strptime(end_date, '%Y%m%d')
            if end_dt > current_date or end_dt.year < 2020:
                end_date = current_date.strftime('%Y%m%d')
        except:
            end_date = current_date.strftime('%Y%m%d')
    
    # Validate and fix start_date - check for template strings or invalid formats
    if not start_date or start_date == 'CURRENT_DATE' or '%Y%m%d' in str(start_date) or not str(start_date).replace('-', '').isdigit():
        start_date = (current_date - timedelta(days=90)).strftime('%Y%m%d')
    else:
        # Convert to YYYYMMDD format
        if '-' in str(start_date):
            start_date = start_date.replace('-', '')
        # Check if start_date is too old (more than 2 years ago) or after end_date
        try:
            start_dt = datetime.strptime(start_date, '%Y%m%d')
            end_dt = datetime.strptime(end_date, '%Y%m%d')
            
            # If start_date is more than 2 years old, reset to 90 days ago
            if (current_date - start_dt).days > 730:
                start_date = (current_date - timedelta(days=90)).strftime('%Y%m%d')
            # If start_date is after end_date, swap them or reset
            elif start_dt > end_dt:
                start_date = (end_dt - timedelta(days=90)).strftime('%Y%m%d')
        except:
            start_date = (current_date - timedelta(days=90)).strftime('%Y%m%d')
    
    try:
        # 提取股票代码（去掉市场后缀）
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # 使用AKShare接口获取历史数据
        df = ak.stock_zh_a_hist(symbol=code, period="daily", 
                               start_date=start_date, end_date=end_date, adjust="qfq")
        
        if df is None or df.empty:
            return f"No data found for {ts_code} between {start_date} and {end_date}."
        
        # 转换为Tushare格式
        result = []
        for _, row in df.iterrows():
            result.append({
                'ts_code': ts_code,
                'trade_date': str(row['日期']).replace('-', ''),
                'open': float(row['开盘']),
                'high': float(row['最高']),
                'low': float(row['最低']),
                'close': float(row['收盘']),
                'vol': float(row['成交量']),
                'amount': float(row['成交额'])
            })
        
        # 按日期降序排序
        result.sort(key=lambda x: x['trade_date'], reverse=True)
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching daily price: {str(e)}"

def get_realtime_price(ts_code):
    """
    Get realtime stock price using AKShare.
    :param ts_code: Stock code (e.g., 000001.SZ)
    :return: JSON string
    """
    try:
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # 获取实时行情
        df = ak.stock_zh_a_spot_em()
        df = df[df['代码'] == code]
        
        if df.empty:
            return f"No realtime data found for {ts_code}."
        
        result = []
        for _, row in df.iterrows():
            result.append({
                'ts_code': ts_code,
                'name': row['名称'],
                'price': row['最新价'],
                'change': row['涨跌幅'],
                'open': row['今开'],
                'high': row['最高'],
                'low': row['最低'],
                'volume': row['成交量'],
                'amount': row['成交额']
            })
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching realtime price: {str(e)}"

def get_daily_basic(ts_code, start_date=None, end_date=None):
    """
    Get daily basic indicators (PE, PB, turnover, etc.) using AKShare.
    """
    if not start_date:
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
    if not end_date:
        end_date = datetime.now().strftime('%Y%m%d')
    
    try:
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # 获取个股信息
        df_spot = ak.stock_zh_a_spot_em()
        df_spot = df_spot[df_spot['代码'] == code]
        
        if df_spot.empty:
            return f"No daily basic data found for {ts_code}."
        
        row = df_spot.iloc[0]
        result = [{
            'ts_code': ts_code,
            'trade_date': datetime.now().strftime('%Y%m%d'),
            'close': row['最新价'],
            'turnover_rate': row['换手率'],
            'volume_ratio': row.get('量比', 0),
            'pe': row['市盈率-动态'],
            'pe_ttm': row['市盈率-动态'],
            'pb': row['市净率'],
            'total_mv': row['总市值'] / 10000,  # 转换为万元
            'circ_mv': row['流通市值'] / 10000
        }]
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching daily basic info: {str(e)}"

def get_income_statement(ts_code, start_date=None, end_date=None):
    """
    Get income statement data using AKShare.
    """
    try:
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # 尝试使用更稳定的AKShare财务数据接口
        try:
            # 获取年度财务数据
            df = ak.stock_financial_abstract_ths(symbol=code)
            if df is not None and not df.empty:
                # 转换格式
                result = []
                for _, row in df.iterrows():
                    result.append({
                        'ts_code': ts_code,
                        'end_date': str(row.get('截止日期', '')),
                        'total_revenue': row.get('营业总收入', 0),
                        'revenue': row.get('营业收入', 0),
                        'total_profit': row.get('利润总额', 0),
                        'n_income': row.get('净利润', 0),
                        'n_income_attr_p': row.get('归属于母公司所有者的净利润', 0)
                    })
                return json.dumps(result, ensure_ascii=False)
        except:
            pass
        
        # 如果上面的方法失败，尝试其他接口
        try:
            df = ak.stock_financial_analysis_indicator(symbol=code)
            if df is not None and not df.empty:
                # 获取最近的数据
                df = df.sort_index(ascending=False).head(4)  # 获取最近4个季度
                result = []
                for idx, row in df.iterrows():
                    result.append({
                        'ts_code': ts_code,
                        'end_date': str(idx),
                        'total_revenue': row.get('营业总收入', 0),
                        'revenue': row.get('营业收入', 0),
                        'total_profit': row.get('利润总额', 0),
                        'n_income': row.get('净利润', 0),
                        'n_income_attr_p': row.get('归属于母公司所有者的净利润', 0)
                    })
                return json.dumps(result, ensure_ascii=False)
        except:
            pass
        
        # 如果所有方法都失败，返回说明
        return f"No income statement data found for {ts_code}. Financial data interfaces may be temporarily unavailable."
        
    except Exception as e:
        return f"Error fetching income statement: {str(e)}"

def get_index_daily(ts_code, start_date=None, end_date=None):
    """
    Get daily index market data using AKShare.
    """
    # Handle invalid or overly old dates
    current_date = datetime.now()
    
    # Validate and fix end_date - check for template strings or invalid formats
    if not end_date or end_date == 'CURRENT_DATE' or not str(end_date).replace('-', '').isdigit() or '%Y%m%d' in str(end_date):
        end_date = current_date.strftime('%Y%m%d')
    else:
        # Convert to YYYYMMDD format
        if '-' in str(end_date):
            end_date = end_date.replace('-', '')
        # Check if date is in the future or too far in the past (before 2020)
        try:
            end_dt = datetime.strptime(end_date, '%Y%m%d')
            if end_dt > current_date or end_dt.year < 2020:
                end_date = current_date.strftime('%Y%m%d')
        except:
            end_date = current_date.strftime('%Y%m%d')
    
    # Validate and fix start_date - check for template strings or invalid formats
    if not start_date or start_date == 'CURRENT_DATE' or not str(start_date).replace('-', '').isdigit() or '%Y%m%d' in str(start_date):
        start_date = (current_date - timedelta(days=30)).strftime('%Y%m%d')
    else:
        # Convert to YYYYMMDD format
        if '-' in str(start_date):
            start_date = start_date.replace('-', '')
        # Check if start_date is too old (more than 2 years ago) or after end_date
        try:
            start_dt = datetime.strptime(start_date, '%Y%m%d')
            end_dt = datetime.strptime(end_date, '%Y%m%d')
            
            # If start_date is more than 2 years old, reset to 30 days ago
            if (current_date - start_dt).days > 730:
                start_date = (current_date - timedelta(days=30)).strftime('%Y%m%d')
            # If start_date is after end_date, swap them or reset
            elif start_dt > end_dt:
                start_date = (end_dt - timedelta(days=30)).strftime('%Y%m%d')
        except:
            start_date = (current_date - timedelta(days=30)).strftime('%Y%m%d')
    
    try:
        # 根据代码判断指数类型
        if '000001.SH' in ts_code:  # 上证指数
            df = ak.stock_zh_index_daily(symbol="sh000001")
        elif '399001.SZ' in ts_code:  # 深证成指
            df = ak.stock_zh_index_daily(symbol="sz399001")
        elif '399006.SZ' in ts_code:  # 创业板指
            df = ak.stock_zh_index_daily(symbol="sz399006")
        else:
            # 尝试通用获取
            code = ts_code.split('.')[0] if '.' in ts_code else ts_code
            market = 'sh' if '.SH' in ts_code else 'sz'
            df = ak.stock_zh_index_daily(symbol=f"{market}{code}")
        
        if df.empty:
            return f"No index data found for {ts_code}."
        
        # 筛选日期范围 - 使用 YYYY-MM-DD 格式进行比较
        df['date'] = pd.to_datetime(df['date'])
        start_dt = datetime.strptime(start_date, '%Y%m%d')
        end_dt = datetime.strptime(end_date, '%Y%m%d')
        df_filtered = df[(df['date'] >= start_dt) & (df['date'] <= end_dt)]
        
        # 如果指定日期范围内没有数据，使用最近的数据
        if df_filtered.empty:
            df_filtered = df  # 使用所有可用数据
        
        # 转换格式
        df_result = pd.DataFrame({
            'ts_code': ts_code,
            'trade_date': df_filtered['date'].dt.strftime('%Y%m%d'),
            'close': df_filtered['close'],
            'open': df_filtered['open'],
            'high': df_filtered['high'],
            'low': df_filtered['low'],
            'vol': df_filtered['volume'],
            'amount': df_filtered.get('amount', 0)
        })
        
        df_result = df_result.sort_values('trade_date', ascending=False)
        return df_result.to_json(orient='records', force_ascii=False)
    except Exception as e:
        return f"Error fetching index daily: {str(e)}"

def get_moneyflow(ts_code, start_date=None, end_date=None):
    """
    Get stock money flow using AKShare.
    """
    try:
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # 获取个股资金流
        df = ak.stock_individual_fund_flow(stock=code, market="全部")
        
        if df.empty:
            return f"No money flow data found for {ts_code}."
        
        # 转换格式
        result = []
        for _, row in df.head(10).iterrows():
            result.append({
                'ts_code': ts_code,
                'trade_date': row['日期'].replace('-', '') if '日期' in row else '',
                'net_mf_amount': row.get('主力净流入-净额', 0),
                'net_mf_vol': row.get('主力净流入-净占比', 0)
            })
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching money flow: {str(e)}"

def get_hsgt_top10(trade_date=None):
    """
    Get Northbound/Southbound top 10 turnover using AKShare.
    """
    try:
        # 获取沪深港通资金流向
        df = ak.stock_hsgt_fund_flow_summary_em()
        
        if df.empty:
            return f"No HSGT top 10 data found."
        
        return df.head(10).to_json(orient='records', force_ascii=False)
    except Exception as e:
        return f"Error fetching HSGT top 10: {str(e)}"

def get_limit_list(trade_date=None):
    """
    Get daily limit up/down list using AKShare.
    """
    try:
        if not trade_date:
            trade_date = datetime.now().strftime('%Y%m%d')
        
        # 获取涨停板数据
        df_up = ak.stock_zt_pool_em(date=trade_date)
        
        if df_up.empty:
            return f"No limit list data found for {trade_date}."
        
        # 转换格式
        result = []
        for _, row in df_up.iterrows():
            result.append({
                'ts_code': f"{row['代码']}.SH" if row['代码'].startswith('6') else f"{row['代码']}.SZ",
                'name': row['名称'],
                'close': row['最新价'],
                'pct_chg': row['涨跌幅'],
                'limit_type': 'U'  # U表示涨停
            })
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching limit list: {str(e)}"

def get_top_list(trade_date=None):
    """
    Get daily dragon and tiger list using AKShare.
    """
    try:
        if not trade_date:
            trade_date = datetime.now().strftime('%Y%m%d')
        
        # 转换日期格式
        if len(trade_date) == 8:
            trade_date = f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}"
        
        # 获取龙虎榜数据
        df = ak.stock_lhb_detail_daily_sina(date=trade_date)
        
        if df.empty:
            return f"No top list data found for {trade_date}."
        
        return df.to_json(orient='records', force_ascii=False)
    except Exception as e:
        return f"Error fetching top list: {str(e)}"

def get_forecast(ts_code, start_date=None, end_date=None):
    """
    Get financial forecast using AKShare.
    """
    try:
        code = ts_code.split('.')[0] if '.' in ts_code else ts_code
        
        # AKShare暂无直接的业绩预告接口，返回提示
        return f"AKShare currently does not provide forecast data for {ts_code}. Please use other data sources."
    except Exception as e:
        return f"Error fetching forecast: {str(e)}"

def get_concept_detail(concept_name=None, ts_code=None):
    """
    Get stocks in a concept or concepts of a stock using AKShare.
    """
    try:
        if ts_code:
            # 获取个股所属概念
            code = ts_code.split('.')[0] if '.' in ts_code else ts_code
            df = ak.stock_board_concept_name_em()
            
            # 这里需要更复杂的查询，暂时返回提示
            return f"Concept query for specific stock {ts_code} requires additional API calls in AKShare."
        
        if concept_name:
            # 获取概念板块成分股
            df = ak.stock_board_concept_cons_em(symbol=concept_name)
            
            if df.empty:
                return f"No concept data found for '{concept_name}'."
            
            return df.to_json(orient='records', force_ascii=False)
        
        return "Error: Please provide either concept_name or ts_code."
    except Exception as e:
        return f"Error fetching concept detail: {str(e)}"

def get_long_tail_stocks(min_mv=10, max_mv=200, max_pe=40, max_pb=5, 
                        max_turnover=3.0, check_consolidation=False, 
                        check_volume_spike=False, limit=20):
    """
    Discovery of long-tail/neglected stocks using AKShare.
    """
    try:
        # 获取所有A股实时行情
        df = ak.stock_zh_a_spot_em()
        
        if df.empty:
            return "Error: Could not fetch stock data."
        
        # 基本筛选
        # 市值转换：AKShare的市值单位是元，需要转换为亿
        df['total_mv_yi'] = df['总市值'] / 100000000
        
        mask = (df['total_mv_yi'] >= min_mv) & \
               (df['total_mv_yi'] <= max_mv) & \
               (df['市盈率-动态'] > 0) & (df['市盈率-动态'] <= max_pe) & \
               (df['市净率'] > 0) & (df['市净率'] <= max_pb) & \
               (df['换手率'] <= max_turnover)
        
        candidates = df[mask].copy()
        
        if candidates.empty:
            return "No stocks found matching the basic long-tail criteria."
        
        # 按换手率排序，取前limit个
        candidates = candidates.sort_values('换手率').head(limit)
        
        # 转换为Tushare格式的输出
        result = []
        for _, row in candidates.iterrows():
            code = row['代码']
            ts_code = f"{code}.SH" if code.startswith('6') else f"{code}.SZ"
            result.append({
                'ts_code': ts_code,
                'name': row['名称'],
                'close': row['最新价'],
                'pct_chg': row['涨跌幅'],
                'pe_ttm': row['市盈率-动态'],
                'pb': row['市净率'],
                'total_mv': row['total_mv_yi'],
                'turnover_rate': row['换手率']
            })
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error in long tail stock discovery: {str(e)}"

def get_global_index_comparison():
    """
    Get global index comparison using AKShare.
    """
    try:
        # 获取全球主要指数
        result = {}
        
        # 上证指数
        try:
            df_sh = ak.stock_zh_index_spot_em()
            sh_data = df_sh[df_sh['代码'] == '000001']
            if not sh_data.empty:
                result['上证指数'] = {
                    'close': sh_data.iloc[0]['最新价'],
                    'change': sh_data.iloc[0]['涨跌幅']
                }
        except:
            pass
        
        # 深证成指
        try:
            sz_data = df_sh[df_sh['代码'] == '399001']
            if not sz_data.empty:
                result['深证成指'] = {
                    'close': sz_data.iloc[0]['最新价'],
                    'change': sz_data.iloc[0]['涨跌幅']
                }
        except:
            pass
        
        if not result:
            return "No global index data found."
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error fetching global indices: {str(e)}"

# Simple stock screening function
def screen_stocks(pe_min=None, pe_max=None, pb_min=None, pb_max=None,
                 mv_min=None, mv_max=None, dv_min=None,
                 turnover_min=None, turnover_max=None,
                 net_profit_min=None, industry=None, limit=20):
    """
    Smart stock screening using AKShare.
    """
    try:
        # 获取所有A股实时行情
        df = ak.stock_zh_a_spot_em()
        
        if df.empty:
            return "Error: Could not fetch stock data."
        
        # 市值转换
        df['total_mv_yi'] = df['总市值'] / 100000000
        
        # 应用筛选条件
        mask = pd.Series([True] * len(df))
        
        if pe_min is not None:
            mask &= df['市盈率-动态'] >= pe_min
        if pe_max is not None:
            mask &= (df['市盈率-动态'] > 0) & (df['市盈率-动态'] <= pe_max)
        if pb_min is not None:
            mask &= df['市净率'] >= pb_min
        if pb_max is not None:
            mask &= (df['市净率'] > 0) & (df['市净率'] <= pb_max)
        if mv_min is not None:
            mask &= df['total_mv_yi'] >= mv_min
        if mv_max is not None:
            mask &= df['total_mv_yi'] <= mv_max
        if turnover_min is not None:
            mask &= df['换手率'] >= turnover_min
        if turnover_max is not None:
            mask &= df['换手率'] <= turnover_max
        
        candidates = df[mask].copy()
        
        if candidates.empty:
            return "No stocks found matching the criteria."
        
        # 按市值排序取前N个
        candidates = candidates.sort_values('total_mv_yi', ascending=False).head(limit)
        
        # 转换格式
        result = []
        for _, row in candidates.iterrows():
            code = row['代码']
            ts_code = f"{code}.SH" if code.startswith('6') else f"{code}.SZ"
            result.append({
                'ts_code': ts_code,
                'name': row['名称'],
                'close': row['最新价'],
                'pct_chg': row['涨跌幅'],
                'pe_ttm': row['市盈率-动态'],
                'pb': row['市净率'],
                'total_mv': row['total_mv_yi'],
                'turnover_rate': row['换手率']
            })
        
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return f"Error in stock screening: {str(e)}"

# Tool schema definitions
BASE_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current system date and time.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock_basic",
            "description": "Get basic information about a stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string", "description": "Stock code (e.g., '000001.SZ')."},
                    "name": {"type": "string", "description": "Stock name (e.g., '平安银行')."}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_daily_price",
            "description": "Get historical daily price data for a stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string", "description": "Stock code."},
                    "start_date": {"type": "string", "description": "Start date (YYYYMMDD)."},
                    "end_date": {"type": "string", "description": "End date (YYYYMMDD)."}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_realtime_price",
            "description": "Get the latest real-time stock price data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string", "description": "Stock code."}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_daily_basic",
            "description": "Get daily basic indicators (PE, PB, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string", "description": "Stock code."},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_income_statement",
            "description": "Get income statement data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_index_daily",
            "description": "Get daily index market data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string", "description": "Index code (e.g., '000001.SH')."},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_moneyflow",
            "description": "Get stock money flow data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_hsgt_top10",
            "description": "Get Northbound top 10 turnover stocks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "trade_date": {"type": "string"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_limit_list",
            "description": "Get daily limit up/down list.",
            "parameters": {
                "type": "object",
                "properties": {
                    "trade_date": {"type": "string"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_list",
            "description": "Get dragon and tiger list.",
            "parameters": {
                "type": "object",
                "properties": {
                    "trade_date": {"type": "string"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_forecast",
            "description": "Get financial forecast.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_concept_detail",
            "description": "Get stocks in a concept or concepts of a stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "concept_name": {"type": "string"},
                    "ts_code": {"type": "string"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_technical_indicators",
            "description": "Calculate technical indicators (MACD, RSI, KDJ, BOLL).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_technical_patterns",
            "description": "Identify technical patterns automatically.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "screen_stocks",
            "description": "Smart stock screener with multiple criteria.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pe_min": {"type": "number"},
                    "pe_max": {"type": "number"},
                    "pb_min": {"type": "number"},
                    "pb_max": {"type": "number"},
                    "mv_min": {"type": "number"},
                    "mv_max": {"type": "number"},
                    "limit": {"type": "integer"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_long_tail_stocks",
            "description": "Discover long-tail, neglected stocks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "min_mv": {"type": "number"},
                    "max_mv": {"type": "number"},
                    "max_pe": {"type": "number"},
                    "max_pb": {"type": "number"},
                    "max_turnover": {"type": "number"},
                    "limit": {"type": "integer"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_backtest",
            "description": "Run historical backtest for a trading strategy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string"},
                    "strategy": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "params": {"type": "object"}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_global_index_comparison",
            "description": "Compare global market indices.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_macd_golden_cross_above_zero",
            "description": "Check if a stock has MACD golden cross today and MACD histogram is above zero.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ts_code": {"type": "string", "description": "Stock code (e.g., '000001.SZ')."}
                },
                "required": ["ts_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "screen_macd_golden_cross_stocks",
            "description": "Screen stocks to find those with MACD golden cross today and MACD histogram above zero.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "Maximum number of results to return (default 20)."}
                },
                "required": []
            }
        }
    }
]

# Combine all tools
TOOLS_SCHEMA = BASE_TOOLS_SCHEMA + PORTFOLIO_TOOLS_SCHEMA + SCHEDULER_TOOLS_SCHEMA + PROFILE_TOOLS_SCHEMA

# Tool execution dispatcher
def execute_tool_call(tool_name, arguments):
    if isinstance(arguments, str):
        if not arguments.strip():
            arguments = {}
        else:
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                try:
                    import ast
                    val = ast.literal_eval(arguments)
                    if isinstance(val, dict):
                        arguments = val
                    else:
                        return "Error: Invalid JSON arguments."
                except:
                    return "Error: Invalid JSON arguments."
    
    if arguments is None:
        arguments = {}
    
    # Map tool names to functions
    tool_map = {
        "get_current_time": get_current_time,
        "get_stock_basic": get_stock_basic,
        "get_daily_price": get_daily_price,
        "get_realtime_price": get_realtime_price,
        "get_daily_basic": get_daily_basic,
        "get_income_statement": get_income_statement,
        "get_index_daily": get_index_daily,
        "get_moneyflow": get_moneyflow,
        "get_hsgt_top10": get_hsgt_top10,
        "get_limit_list": get_limit_list,
        "get_top_list": get_top_list,
        "get_forecast": get_forecast,
        "get_concept_detail": get_concept_detail,
        "get_technical_indicators": get_technical_indicators,
        "get_technical_patterns": get_technical_patterns,
        "find_macd_golden_cross_above_zero": find_macd_golden_cross_above_zero,
        "screen_macd_golden_cross_stocks": screen_macd_golden_cross_stocks,
        "screen_stocks": screen_stocks,
        "get_long_tail_stocks": get_long_tail_stocks,
        "run_backtest": run_backtest,
        "get_global_index_comparison": get_global_index_comparison,
        # Portfolio tools
        "add_portfolio_position": add_portfolio_position,
        "remove_portfolio_position": remove_portfolio_position,
        "get_portfolio_status": get_portfolio_status,
        "clear_portfolio": clear_portfolio,
        # Scheduler tools
        "add_price_alert": add_price_alert,
        "list_alerts": list_alerts,
        "remove_alert": remove_alert,
        "update_alert": update_alert,
        "reset_email_config": reset_email_config,
        # Profile tools
        "update_user_profile": update_user_profile,
        "get_user_profile": get_user_profile
    }
    
    if tool_name in tool_map:
        try:
            return tool_map[tool_name](**arguments)
        except Exception as e:
            return f"Error executing {tool_name}: {str(e)}"
    else:
        return f"Error: Tool '{tool_name}' not found."
