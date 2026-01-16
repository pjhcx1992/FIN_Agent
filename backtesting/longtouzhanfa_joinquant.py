# -*- coding: utf-8 -*-
"""
📈 龙头战法策略 - JoinQuant版本
🚀 捕捉热点板块 + 强势龙头股 + 高仓位运作
📦 数据源: JoinQuant API
"""
import jqdata
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import math

# ========== 策略初始化和参数设置 ==========
def initialize_parameters():
    """
    初始化策略参数到全局变量 g
    """
    # 热门板块列表
    g.hot_sectors = []
    
    # 龙头股池（动态更新）
    g.leader_stocks = []
    g.leader_stock_cache = {}  # 缓存龙头股评分
    g.last_update_date = None  # 上次更新日期
    
    # 板块字典（用于快速查询）
    g.sector_stocks = {}  # {板块名: [股票列表]}
    g.stock_sector_map = {}  # {股票代码: 板块名}
    
    # 策略参数
    g.ma_short = 5
    g.ma_mid = 10
    g.ma_long = 20
    
    # 仓位管理 - 高胜率版
    g.max_position_ratio = 0.30  # 单只最大仓位30%（提升收益能力）
    g.max_stock_num = 3          # 保持3只（集中优质股）
    g.min_position_ratio = 0.25  # 最小仓位25%
    
    # 风险控制 - 高胜率版
    g.stop_loss_ratio = 0.065    # 止损6.5%（快速止损）
    g.use_momentum_profit = True  # 启用动能止盈策略
    g.limit_up_threshold = 0.095  # 涨停判定阈值9.5%
    g.momentum_weak_threshold = -0.03  # 单日跌3%即动能减弱（更敏感）
    g.profit_take_after_limit = 0.12  # 涨停后回落12%止盈（更早）
    g.min_profit_for_pullback = 0.06  # 回撤止盈最低收益6%（更早获利）
    g.drawdown_threshold = 0.10  # 回撤触发阈值10%（更严格）
    g.min_profit_target = 0.10  # 最低目标收益10%（更早获利）
    g.trailing_profit_start = 0.10  # 启动跟踪止盈的收益阈值10%（更早启动）
    
    # 市场状态
    g.market_trend = 'neutral'
    g.market_score = 0.5
    
    # 交易统计
    g.trade_count = 0
    g.buy_count = 0
    g.sell_count = 0
    g.win_trades = 0
    g.loss_trades = 0
    
    # 缓存
    g.sector_performance = {}
    g.sector_update_interval = 5  # 板块更新间隔（天）
    g.market_data_cache = {}  # 市场数据缓存（PE、PB、市值等）
    g.sentiment_data_cache = {}  # 情绪数据缓存
    
    # 动态选股参数
    g.update_interval = 5  # 股票池更新间隔（天）
    g.max_stock_pool_size = 30  # 股票池最大规模
    
    # 夏普比率计算相关
    g.daily_returns = []  # 每日收益率列表
    
    # 基本面筛选（使用市场数据：PE、PB、市值、换手率）
    g.use_fundamental_filter = True  # 启用基本面筛选
    g.fundamental_weight = 0.20  # 基本面权重20%（技术面80%）
    # 基本面评分标准（总分20分）
    g.pe_threshold = 30  # 市盈率 < 30，得5分
    g.pb_threshold = 3   # 市净率 < 3，得5分
    g.mv_threshold = 50  # 总市值 > 50亿，得5分（单位：亿）
    g.turnover_threshold = 10  # 换手率 < 10%，得5分（筹码稳定）
    
    # 市场情绪评分（新增，总分10分）
    g.use_sentiment_filter = True  # 启用市场情绪筛选
    g.sentiment_weight = 0.10  # 情绪权重10%（技术75%+基本20%+情绪10%=105分）
    # 情绪评分标准（总分10分）
    g.momentum_threshold = 5  # 短期涨跌幅 > 5%，得3分（强势动量）
    g.volume_ratio_threshold = 1.5  # 成交额比 > 1.5倍，得3分（资金关注）
    g.relative_strength_days = 60  # 相对强度周期60日
    g.price_momentum_positive = True  # 当日涨速 > 0，得2分（持续上涨）
    
    # 资金流入配置（平衡版）
    g.use_money_flow = True  # 启用资金流入筛选
    g.min_money_flow_days = 4  # 连续4天资金流入（适度要求）
    g.min_flow_ratio = 0.05  # 净流入占比≥5%（适度要求）
    
    # 动态板块配置（龙头带动小市值版）
    g.use_dynamic_sectors = True  # 保持动态板块识别
    g.min_sector_stocks = 6  # 板块最少股票数量
    g.max_sectors = 2  # 只选前2个最热门板块
    g.sector_top_n = 5  # 每个板块只选前5只龙头（总池约10只）
    
    # 跟随者策略（纯技术指标版）
    g.use_small_cap_follow = True  # 开启跟随者策略
    g.market_cap_min = 10  # 市值下限10亿（仅用于显示）
    g.market_cap_max = 100  # 市值上限100亿（仅用于显示）
    g.small_cap_ratio = 0.2  # 跟随者股票占比20%（3只中0.6只，实际约1只）
    g.follow_leader_sectors = True  # 限制在龙头板块内
    g.select_middle_range = True  # 从中段选股（剩除前10%龙头）
    
    g.debug_mode = True  # 开启调试模式
    g.verbose = False  # 关闭详细日志，减少输出


# ========== JoinQuant API 适配函数 ==========
def get_stock_data_jq(stock_code, start_date, end_date, fields=['open', 'close', 'high', 'low', 'volume', 'money']):
    """
    从JoinQuant获取股票历史数据
    """
    try:
        # 使用get_bars获取数据
        df = get_bars(
            security=stock_code,
            count=(pd.to_datetime(end_date) - pd.to_datetime(start_date)).days + 1,
            unit='1d',
            fields=fields,
            include_now=False,
            end_dt=end_date
        )
        # JoinQuant的get_bars返回numpy数组，转换为DataFrame以兼容后续代码
        if df is not None:
            return pd.DataFrame(df)
        return None
    except Exception as e:
        if g.debug_mode:
            print(f"获取{stock_code}数据失败: {str(e)}")
        return None

def get_all_stocks_jq(date=None):
    """
    获取所有A股股票列表
    """
    try:
        # 获取所有股票
        stocks = list(get_all_securities(types=['stock'], date=date).index)
        return stocks
    except Exception as e:
        if g.debug_mode:
            print(f"获取股票列表失败: {str(e)}")
        return []

def get_valuation_data_jq(stock_codes, start_date, end_date):
    """
    获取股票估值数据（PE、PB、市值等）
    """
    try:
        q = query(
            valuation.code,
            valuation.pe_ratio,
            valuation.pb_ratio,
            valuation.circulating_market_cap,
            valuation.turnover_ratio
        ).filter(
            valuation.code.in_(stock_codes)
        )
        
        df = get_fundamentals(q, date=end_date)
        return df
    except Exception as e:
        if g.debug_mode:
            print(f"获取估值数据失败: {str(e)}")
        return None

def get_money_flow_jq(stock_code, start_date, end_date):
    """
    获取资金流向数据
    """
    try:
        # 获取资金流向（通过价格和成交量分析）
        df = get_stock_data_jq(stock_code, start_date, end_date, ['close', 'volume', 'money'])
        if df is None or len(df) < 2:
            return None
            
        # 计算资金流向指标
        df['money_flow'] = 0.0
        for i in range(1, len(df)):
            price_change = (df['close'][i] - df['close'][i-1]) / df['close'][i-1]
            volume_ratio = df['volume'][i] / df['volume'][i-1] if df['volume'][i-1] > 0 else 1
            
            # 简化模型：价涨量增为正，价跌量增为负
            if price_change > 0 and volume_ratio > 1:
                df.iloc[i, df.columns.get_loc('money_flow')] = price_change * volume_ratio * 100
            elif price_change < 0 and volume_ratio > 1:
                df.iloc[i, df.columns.get_loc('money_flow')] = price_change * volume_ratio * 100
            else:
                df.iloc[i, df.columns.get_loc('money_flow')] = price_change * 50
                
        return df
    except Exception as e:
        if g.debug_mode:
            print(f"获取{stock_code}资金流向失败: {str(e)}")
        return None

def calculate_ma_jq(data, period):
    """
    计算移动平均线
    """
    if len(data) < period:
        return None
    return pd.Series(data).rolling(window=period).mean()

def get_sector_stocks_jq(context):
    """
    获取板块成分股（JoinQuant版本）
    """
    try:
        sectors = {}
        stock_sector_map = {}
        
        # 使用行业分类获取板块
        all_stocks = get_all_stocks_jq()
        
        # 按申万行业分类
        for stock in all_stocks[:1000]:  # 限制数量避免过慢
            try:
                industry = get_industry(stock, date=context.current_dt.date())
                if industry:
                    sector_name = industry.get(stock, {}).get('sw_l1', {}).get('industry_name', '未知')
                    if sector_name != '未知':
                        if sector_name not in sectors:
                            sectors[sector_name] = []
                        sectors[sector_name].append(stock)
                        stock_sector_map[stock] = sector_name
            except:
                continue
                
        return sectors, stock_sector_map
    except Exception as e:
        if g.debug_mode:
            print(f"获取板块数据失败: {str(e)}")
        return {}, {}

# ========== 市场数据和情绪数据加载 ==========
def load_market_data_jq(current_date):
    """
    加载市场数据（JoinQuant版本）
    从JoinQuant获取基本面数据
    """
    try:
        print(f"\n📊 从JoinQuant获取市场数据...")
        
        # 获取所有股票列表
        all_stocks = get_all_stocks_jq()
        if not all_stocks:
            print("❌ 无法获取股票列表")
            return False
            
        # 获取估值数据
        batch_size = 100  # 分批获取，避免超出限制
        total_stocks = len(all_stocks)
        
        # 使用当前日期获取估值
        date_str = current_date.strftime('%Y-%m-%d')
        
        for i in range(0, total_stocks, batch_size):
            batch_stocks = all_stocks[i:i+batch_size]
            
            try:
                valuation_df = get_valuation_data_jq(batch_stocks, date_str, date_str)
                
                if valuation_df is not None and not valuation_df.empty:
                    for _, row in valuation_df.iterrows():
                        stock_code = row['code']
                        g.market_data_cache[stock_code] = {
                            # 基本面指标
                            'pe': row['pe_ratio'] if not pd.isna(row['pe_ratio']) else None,
                            'pb': row['pb_ratio'] if not pd.isna(row['pb_ratio']) else None,
                            'total_mv': row['circulating_market_cap'] if not pd.isna(row['circulating_market_cap']) else None,  # 流通市值
                            'turnover': row['turnover_ratio'] if not pd.isna(row['turnover_ratio']) else None,
                            'name': stock_code  # 使用代码作为名称
                        }
                        
            except Exception as e:
                if g.debug_mode:
                    print(f"获取批次数据失败: {str(e)}")
                continue
        
        print(f"\n✅ 市场数据加载成功: {len(g.market_data_cache)} 只股票")
        
        # 统计数据完整性
        pe_count = sum(1 for v in g.market_data_cache.values() if v['pe'] is not None)
        pb_count = sum(1 for v in g.market_data_cache.values() if v['pb'] is not None)
        mv_count = sum(1 for v in g.market_data_cache.values() if v['total_mv'] is not None)
        
        print(f"   📊 基本面数据:")
        print(f"      PE: {pe_count}/{len(g.market_data_cache)} ({pe_count/len(g.market_data_cache)*100:.1f}%)")
        print(f"      PB: {pb_count}/{len(g.market_data_cache)} ({pb_count/len(g.market_data_cache)*100:.1f}%)")
        print(f"      市值: {mv_count}/{len(g.market_data_cache)} ({mv_count/len(g.market_data_cache)*100:.1f}%)")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 加载市场数据失败: {e}")
        return False

def load_sentiment_data_for_date_jq(date):
    """
    从JoinQuant加载指定日期的情绪数据
    """
    if not g.use_sentiment_filter:
        return False
    
    try:
        # 转换日期格式
        if isinstance(date, str):
            date_str = date
            date_obj = pd.to_datetime(date)
        else:
            date_str = date.strftime('%Y-%m-%d')
            date_obj = date
        
        # 检查缓存
        if date_str in g.sentiment_data_cache:
            return True
        
        # 获取当天所有股票的行情数据
        all_stocks = get_all_stocks_jq(date=date_obj)
        if not all_stocks:
            return False
            
        # 分批获取数据
        batch_size = 100
        sentiment_dict = {}
        
        for i in range(0, min(len(all_stocks), 1000), batch_size):  # 限制数量
            batch_stocks = all_stocks[i:i+batch_size]
            
            try:
                # 遍历批次中的股票获取情绪数据
                for stock_code in batch_stocks:
                    try:
                        # 获取该股票的详细数据（包含历史数据以计算涨跌幅）
                        stock_data = get_stock_data_jq(stock_code, 
                                                     (pd.to_datetime(date_str) - pd.Timedelta(days=60)).strftime('%Y-%m-%d'), 
                                                     date_str, 
                                                     ['close', 'volume', 'money'])
                        
                        if stock_data is not None and len(stock_data) >= 2:
                            # 使用 values[-1] 替代 iloc[-1] 确保兼容性
                            current_close = stock_data['close'].values[-1]
                            
                            # 计算当日涨跌幅
                            prev_close = stock_data['close'].values[-2]
                            change_pct = ((current_close - prev_close) / prev_close) * 100 if prev_close != 0 else 0
                                
                            # 计算60日涨跌幅
                            if len(stock_data) >= 60:
                                sixty_day_ago = stock_data['close'].values[0]
                                change_60d = ((current_close - sixty_day_ago) / sixty_day_ago) * 100 if sixty_day_ago != 0 else 0
                            else:
                                change_60d = 0
                                
                            # 获取当日成交额
                            current_money = stock_data['money'].values[-1] if 'money' in stock_data.columns else 0
                            
                            # 估算涨速（当日价格变化速度）
                            price_speed = change_pct  # 简化为当日涨跌幅
                            
                            sentiment_dict[stock_code] = {
                                'change_pct': change_pct,
                                'money': current_money,
                                'change_60d': change_60d,
                                'change_ytd': change_pct,  # 简化为当日涨跌幅
                                'price_speed': price_speed,
                            }
                    except:
                        continue
                            
            except Exception as e:
                if g.debug_mode:
                    print(f"获取批次情绪数据失败: {str(e)}")
                continue
        
        # 存入缓存
        g.sentiment_data_cache[date_str] = sentiment_dict
        
        return True
        
    except Exception as e:
        if g.debug_mode:
            print(f"   ⚠️ 加载{date_str}情绪数据失败: {e}")
        return False

# ========== 评分函数 ==========
def get_fundamental_score_jq(stock_code):
    """
    计算股票的基本面评分（总分20分）- JoinQuant版本
    评分标准：
    1. 市盈率(PE) < 30 且 > 0：+5分
    2. 市净率(PB) < 3：+5分
    3. 总市值 > 50亿：+5分
    4. 换手率 < 10%：+5分
    """
    if not g.use_fundamental_filter or stock_code not in g.market_data_cache:
        return 0
    
    data = g.market_data_cache[stock_code]
    score = 0
    
    # 1. 市盈率评分（5分）
    if data['pe'] is not None:
        if 0 < data['pe'] < g.pe_threshold:
            score += 5
    
    # 2. 市净率评分（5分）
    if data['pb'] is not None:
        if data['pb'] < g.pb_threshold:
            score += 5
    
    # 3. 总市值评分（5分）
    if data['total_mv'] is not None:
        if data['total_mv'] > g.mv_threshold:
            score += 5
    
    # 4. 换手率评分（5分）
    if data['turnover'] is not None:
        if data['turnover'] < g.turnover_threshold:
            score += 5
    
    return score

def get_sentiment_score_jq(stock_code, current_date=None):
    """
    计算股票的市场情绪评分（总分10分）- JoinQuant版本
    评分标准：
    1. 短期动量强势：当日涨跌幅 > 5%，+3分
    2. 资金关注度高：成交额大（假设 > 5亿），+3分
    3. 相对强度领先：60日涨跌幅 > 10%，+2分
    4. 情绪持续性好：当日涨速 > 0，+2分
    
    参数:
        stock_code: 股票代码
        current_date: 当前日期（用于加载历史情绪数据）
    """
    if not g.use_sentiment_filter:
        return 0
    
    # 从JoinQuant获取实时数据
    if current_date is not None:
        # 尝试从缓存获取
        if isinstance(current_date, str):
            date_str = current_date
        else:
            date_str = current_date.strftime('%Y-%m-%d')
        
        # 检查缓存
        if date_str in g.sentiment_data_cache:
            if stock_code in g.sentiment_data_cache[date_str]:
                data = g.sentiment_data_cache[date_str][stock_code]
            else:
                return 0  # 股票不在当日数据中
        else:
            # 尝试加载该日期的数据
            if load_sentiment_data_for_date_jq(current_date):
                if stock_code in g.sentiment_data_cache.get(date_str, {}):
                    data = g.sentiment_data_cache[date_str][stock_code]
                else:
                    return 0
            else:
                return 0  # 无法加载数据
    else:
        # 降级：使用market_data_cache（如果有）
        if stock_code not in g.market_data_cache:
            return 0
        data = g.market_data_cache[stock_code]
    
    score = 0
    
    # 1. 短期动量评分（3分）
    if data.get('change_pct') is not None:
        if data['change_pct'] > g.momentum_threshold:
            score += 3
    
    # 2. 资金关注度评分（3分）
    if data.get('money') is not None:
        # 成交额 > 5亿（500000000）
        if data['money'] > 500000000:
            score += 3
    
    # 3. 相对强度评分（2分）
    if data.get('change_60d') is not None:
        if data['change_60d'] > 10:  # 60日涨幅 > 10%
            score += 2
    
    # 4. 情绪持续性评分（2分）
    if data.get('price_speed') is not None:
        if data['price_speed'] > 0:  # 当日涨速为正
            score += 2
    
    return score

# ========== 选股函数 ==========
def find_leader_stocks_jq(current_date):
    """
    寻找龙头股（JoinQuant版本）
    """
    try:
        print(f"\n🔍 寻找龙头股: {current_date.strftime('%Y-%m-%d')}")
        
        # 获取所有股票
        all_stocks = get_all_stocks_jq(current_date)
        if not all_stocks:
            return []
        
        strong_stocks = []
        
        # 限制扫描数量，避免超时
        scan_stocks = all_stocks[:min(500, len(all_stocks))]
        
        for stock in scan_stocks:
            try:
                # 获取股票数据
                end_date = current_date
                start_date = current_date - timedelta(days=60)
                
                df = get_stock_data_jq(stock, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
                
                if df is None or len(df) < 20:
                    continue
                
                closes = df['close'].values
                volumes = df['volume'].values
                current_price = closes[-1]
                
                if current_price < 5:  # 过滤低价股
                    continue
                
                # 计算技术指标
                strength_score = 0
                
                # 1. 短期动量
                if len(closes) >= 5:
                    momentum_5 = (closes[-1] / closes[-5] - 1) * 100
                    if momentum_5 > 5:  # 5日涨5%以上
                        strength_score += 20
                
                # 2. 放量上涨
                if len(volumes) >= 20:
                    vol_ma20 = np.mean(volumes[-20:])
                    if volumes[-1] > vol_ma20 * 1.5:  # 放量1.5倍
                        strength_score += 25
                
                # 3. 均线多头排列
                if len(closes) >= 20:
                    ma5_series = calculate_ma_jq(closes, 5)
                    ma10_series = calculate_ma_jq(closes, 10)
                    ma20_series = calculate_ma_jq(closes, 20)
                    
                    ma5 = ma5_series.values[-1] if ma5_series is not None else 0
                    ma10 = ma10_series.values[-1] if ma10_series is not None else 0
                    ma20 = ma20_series.values[-1] if ma20_series is not None else 0
                    
                    if ma5 > ma10 > ma20 and current_price > ma5:
                        strength_score += 30
                
                # 4. 价格强度
                highest_20 = max(closes[-20:]) if len(closes) >= 20 else current_price
                if current_price >= highest_20 * 0.95:  # 接近20日最高
                    strength_score += 15
                
                # 基本面评分（新增，总分20分）
                if g.use_fundamental_filter:
                    fundamental_score = get_fundamental_score_jq(stock)
                    strength_score += fundamental_score
                    if g.verbose and fundamental_score > 0:
                        print(f"    📋 {stock} 基本面评分: +{fundamental_score}分")
                
                # 市场情绪评分（新增，总分10分）
                if g.use_sentiment_filter:
                    sentiment_score = get_sentiment_score_jq(stock, current_date)  # 传入current_date
                    strength_score += sentiment_score
                    if g.verbose and sentiment_score > 0:
                        print(f"    📈 {stock} 情绪评分: +{sentiment_score}分")
                
                # 技术面75分 + 基本面20分 + 情绪10分 = 总分105分
                # 恢复严格门槛以提升选股质量
                if strength_score >= 75:  # 恢复至75分门槛
                    sector = g.stock_sector_map.get(stock, '未知')
                    
                    strong_stocks.append({
                        'stock': stock,
                        'score': strength_score,
                        'price': current_price,
                        'momentum': momentum_5 if 'momentum_5' in locals() else 0,
                        'sector': sector,
                        'is_leader': True  # 标记为龙头股
                    })
                    
                    if g.verbose:
                        print(f"  ✅ 龙头股: {stock} ({sector}), 得分{strength_score}")
                        
            except Exception as e:
                if g.debug_mode:
                    print(f"分析{stock}失败: {str(e)}")
                continue
    
        strong_stocks.sort(key=lambda x: x['score'], reverse=True)
        leader_stocks = strong_stocks[:10]
        
        # 如果启用小市值跟随策略，添加同板块小市值股票
        if g.use_small_cap_follow and leader_stocks:
            small_cap_followers = find_small_cap_followers_jq(leader_stocks, current_date)
            # 按照比例混合：80%龙头 + 20%中段精选 (8:2)
            num_small_cap = int(10 * g.small_cap_ratio)  # 2只
            num_leaders = 10 - num_small_cap  # 8只
            
            final_stocks = leader_stocks[:num_leaders] + small_cap_followers[:num_small_cap]
            return final_stocks
        
        return leader_stocks
        
    except Exception as e:
        if g.debug_mode:
            print(f"寻找龙头股失败: {str(e)}")
        return []

def find_small_cap_followers_jq(leader_stocks, current_date):
    """
    在龙头股板块中寻找跟随者（JoinQuant版本）
    """
    small_cap_candidates = []
    
    # 提取龙头股板块
    leader_sectors = set([stock['sector'] for stock in leader_stocks if stock.get('sector')])
    
    if not leader_sectors:
        return []
    
    # 获取所有股票
    all_stocks = get_all_stocks_jq(current_date)
    if not all_stocks:
        return []
    
    # 限制扫描数量
    scan_size = 200 if g.select_middle_range else 100
    if len(all_stocks) > scan_size:
        import random
        all_stocks = random.sample(all_stocks, scan_size)
    
    end_date = current_date
    start_date = current_date - timedelta(days=60)
    
    # 第一步：收集并评分所有股票
    for stock in all_stocks:
        try:
            # 检查是否在龙头板块中
            sector = g.stock_sector_map.get(stock)
            if not sector or sector not in leader_sectors:
                continue
            
            # 获取股票数据
            df = get_stock_data_jq(stock, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
            if df is None or len(df) < 20:
                continue
            
            closes = df['close'].values
            volumes = df['volume'].values
            current_price = closes[-1]
            
            if current_price < 5:  # 过滤低价股
                continue
            
            # 简化评分：主要看动量和放量
            follower_score = 0
            
            # 1. 短期动量
            if len(closes) >= 10:
                momentum_5 = (closes[-1] / closes[-5] - 1) * 100
                if momentum_5 > 3:  # 5日涨3%以上
                    follower_score += 30
            
            # 2. 放量上涨
            if len(volumes) >= 20:
                vol_ma20 = np.mean(volumes[-20:])
                if volumes[-1] > vol_ma20 * 1.3:  # 放量1.3倍
                    follower_score += 20
            
            # 3. 均线多头
            if len(closes) >= 20:
                ma5 = calculate_ma_jq(closes, 5).values[-1] if len(closes) >= 5 else 0
                ma10 = calculate_ma_jq(closes, 10).values[-1] if len(closes) >= 10 else 0
                ma20 = calculate_ma_jq(closes, 20).values[-1] if len(closes) >= 20 else 0
                if ma5 > ma10 > ma20 and current_price > ma5:
                    follower_score += 25
            
            # 基本面评分（新增，总分20分）
            if g.use_fundamental_filter:
                fundamental_score = get_fundamental_score_jq(stock)
                follower_score += fundamental_score
            
            # 市场情绪评分（新增，总分10分）
            if g.use_sentiment_filter:
                sentiment_score = get_sentiment_score_jq(stock, current_date)  # 传入current_date
                follower_score += sentiment_score
            
            # 跟随者门槛恢复以提高质量
            if follower_score >= 48:  # 恢复至48分
                stock_info = {
                    'stock': stock,
                    'score': follower_score,
                    'price': current_price,
                    'momentum': momentum_5 if 'momentum_5' in locals() else 0,
                    'sector': sector,
                    'is_leader': False  # 标记为跟随者
                }
                
                small_cap_candidates.append(stock_info)
                
                if g.verbose or g.debug_mode:
                    print(f"  🐣 小市值跟随: {stock} ({sector}), 得分{follower_score}")
        
        except:
            continue
    
    # 按得分排序
    small_cap_candidates.sort(key=lambda x: x['score'], reverse=True)
    return small_cap_candidates[:5]  # 返回前5只


# ========== JoinQuant 策略函数 ==========
def initialize(context):
    """
    初始化函数
    """
    # 1. 初始化策略参数
    initialize_parameters()
    
    # 2. 设置基准
    set_benchmark('000300.XSHG')
    
    # 3. 设置手续费
    set_order_cost(OrderCost(close_tax=0.001, open_commission=0.0003, close_commission=0.0003, min_commission=5), type='stock')
    
    # 4. 设置滑点
    set_slippage(PriceRelatedSlippage(0.002))
    
    # 5. 设置交易频率
    set_option('use_real_price', True)
    
    # 6. 设置股票池
    g.stock_pool = []
    
    # 7. 加载基本面数据
    if g.use_fundamental_filter:
        load_market_data_jq(context.current_dt.date())
        
    # 8. 初始化板块映射
    g.sector_stocks, g.stock_sector_map = get_sector_stocks_jq(context)
    
    # 9. 记录信息
    log.info("龙头战法策略初始化完成")


def handle_data(context, data):
    """
    每日处理函数（增强止损逻辑）
    """
    # 每天只在开盘后执行一次调仓（避免重复交易）
    if context.current_dt.hour != 9 or context.current_dt.minute < 30:
        return
    
    # 1. 先执行止损检查
    for stock in list(context.portfolio.positions.keys()):
        position = context.portfolio.positions[stock]
        cost = position.avg_cost
        
        # 安全获取当前价格
        try:
            current_price = data[stock].close
            if current_price is None or pd.isna(current_price) or current_price <= 0:
                continue  # 跳过无效数据
        except:
            continue
        
        # 计算收益率
        pnl_ratio = (current_price - cost) / cost
        
        # 止损条件：亏损超过6.5%
        if pnl_ratio < -g.stop_loss_ratio:
            order_target(stock, 0)
            log.info(f"⚠️ 止损卖出 {stock}，亏损 {pnl_ratio:.2%}")
            continue
    
    # 2. 获取当前股票池
    if not hasattr(g, 'stock_pool') or not g.stock_pool:
        log.info("⚠️ 股票池为空，跳过交易")
        return
    
    log.info(f"💼 当前股票池: {g.stock_pool[:g.max_stock_num]}")
    
    # 3. 平掉不在股票池中的股票
    for stock in list(context.portfolio.positions.keys()):
        if stock not in g.stock_pool:
            order_target(stock, 0)
            log.info(f"🚪 卖出 {stock}（不在股票池）")
    
    # 4. 买入龙头股（均分仓位）
    target_stocks = g.stock_pool[:g.max_stock_num]
    weight_per_stock = 0.90 / len(target_stocks) if target_stocks else 0  # 降至90%仓位
    
    for stock in target_stocks:
        if stock not in context.portfolio.positions:
            try:
                order_target_value(stock, context.portfolio.total_value * weight_per_stock)
                log.info(f"💰 买入 {stock}, 目标仓位 {weight_per_stock:.2%}")
            except Exception as e:
                log.error(f"⚠️ 买入 {stock} 失败: {str(e)}")


def before_trading_start(context):
    """
    盘前处理函数
    """
    # 每日更新股票池
    current_date = context.current_dt.date()
    
    # 寻找龙头股
    leader_stocks = find_leader_stocks_jq(current_date)
    g.stock_pool = [s['stock'] for s in leader_stocks]
    
    # 增强日志输出
    log.info(f"📦 今日入选股票数: {len(g.stock_pool)}")
    if g.stock_pool:
        log.info(f"   前{min(5, len(g.stock_pool))}只: {g.stock_pool[:5]}")
        # 输出得分情况
        for i, stock_info in enumerate(leader_stocks[:5]):
            log.info(f"   {i+1}. {stock_info['stock']} - 得分: {stock_info['score']}")
    else:
        log.info("   ⚠️ 未找到符合条件的股票")


def after_trading_end(context):
    """
    盘后处理函数
    """
    # 记录每日收益 (JoinQuant中使用 returns 获取累计收益)
    # 如果需要记录每日收益率，可以通过累计收益的变化来计算
    current_returns = context.portfolio.returns
    g.daily_returns.append(current_returns)
    
    # 记录持仓
    positions_info = [f"{stock}:{pos.value/context.portfolio.total_value:.2%}" for stock, pos in context.portfolio.positions.items()]
    log.info(f"持仓: {positions_info}")
    log.info(f"净值: {context.portfolio.total_value:.2f}, 累计收益: {context.portfolio.returns:.2%}")