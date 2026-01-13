"""
A股交易时间工具函数
"""
import datetime
from datetime import datetime, time, timedelta
import pytz


def is_a_share_trading_time(current_time: datetime = None) -> bool:
    """
    判断当前是否为A股交易时间
    A股交易时间：周一至周五 09:30-11:30, 13:00-15:00
    """
    if current_time is None:
        # 使用北京时间
        beijing_tz = pytz.timezone('Asia/Shanghai')
        current_time = datetime.now(beijing_tz)
    
    # 检查是否为周末（非交易日）
    if current_time.weekday() >= 5:  # 0=Monday, 6=Sunday
        return False
    
    # 获取当前时间的时和分
    current_time_only = current_time.time()
    
    # 定义交易时间段
    morning_start = time(9, 30)   # 上午开盘 09:30
    morning_end = time(11, 30)    # 上午收盘 11:30
    afternoon_start = time(13, 0) # 下午开盘 13:00
    afternoon_end = time(15, 0)   # 下午收盘 15:00
    
    # 检查是否在上午交易时间
    if morning_start <= current_time_only <= morning_end:
        return True
    
    # 检查是否在下午交易时间
    if afternoon_start <= current_time_only <= afternoon_end:
        return True
    
    # 不在交易时间内
    return False


def get_next_trading_time() -> datetime:
    """
    获取下一个交易时间点（用于调度）
    """
    beijing_tz = pytz.timezone('Asia/Shanghai')
    now = datetime.now(beijing_tz)
    
    # 检查今天是否还有交易时间
    if is_a_share_trading_time(now):
        # 如果当前在交易时间内，返回10分钟后
        next_update = now + timedelta(minutes=10)
        
        # 如果10分钟后不在交易时间内，找到下一个交易日的开盘时间
        if not is_a_share_trading_time(next_update):
            # 需要找到下一个交易日的开盘时间
            next_day = now.date()
            next_day += timedelta(days=1)
            
            # 跳过周末
            while next_day.weekday() >= 5:  # 5=Saturday, 6=Sunday
                next_day += timedelta(days=1)
            
            # 设置为下一个交易日的上午开盘时间
            next_update = beijing_tz.localize(datetime.combine(next_day, time(9, 30)))
    else:
        # 当前不在交易时间，找到下一个交易时间
        next_day = now.date()
        next_time = now.time()
        
        # 如果当前时间在下午收盘后或晚上，明天开盘
        if next_time > time(15, 0):
            next_day += timedelta(days=1)
            # 跳过周末
            while next_day.weekday() >= 5:
                next_day += timedelta(days=1)
            next_update = beijing_tz.localize(datetime.datetime.combine(next_day, time(9, 30)))
        # 如果当前时间在上午收盘后到下午开盘前，下午开盘
        elif time(11, 30) < next_time < time(13, 0):
            next_update = beijing_tz.localize(datetime.combine(now.date(), time(13, 0)))
        # 如果当前时间在上午开盘前，上午开盘
        elif next_time < time(9, 30):
            next_update = beijing_tz.localize(datetime.combine(now.date(), time(9, 30)))
        else:
            # 其他情况，跳到下一个交易日
            next_day += timedelta(days=1)
            while next_day.weekday() >= 5:
                next_day += timedelta(days=1)
            next_update = beijing_tz.localize(datetime.combine(next_day, time(9, 30)))
    
    return next_update


def get_trading_day_end() -> datetime:
    """
    获取今天交易结束时间
    """
    beijing_tz = pytz.timezone('Asia/Shanghai')
    today = datetime.now(beijing_tz).date()
    end_time = beijing_tz.localize(datetime.datetime.combine(today, time(15, 0)))
    return end_time


def is_a_share_closing_time(current_time: datetime = None, minutes_before_close: int = 5) -> bool:
    """
    判断当前是否接近A股收盘时间
    默认在收盘前5分钟触发收盘后更新准备
    """
    if current_time is None:
        # 使用北京时间
        beijing_tz = pytz.timezone('Asia/Shanghai')
        current_time = datetime.now(beijing_tz)
    
    # 检查是否为周末（非交易日）
    if current_time.weekday() >= 5:  # 0=Monday, 6=Sunday
        return False
    
    # 获取当前时间的时和分
    current_time_only = current_time.time()
    
    # 定义收盘时间
    afternoon_end = time(15, 0)   # 下午收盘 15:00
    
    # 计算收盘前几分钟的时间
    if afternoon_end.minute >= minutes_before_close:
        closing_prep_time = time(afternoon_end.hour, afternoon_end.minute - minutes_before_close)
    else:
        # 如果分钟数不够减去提前分钟，则跨小时计算
        closing_prep_time = time(afternoon_end.hour - 1, 60 + afternoon_end.minute - minutes_before_close)
    
    # 检查是否在收盘前的准备时间段
    is_near_closing = closing_prep_time <= current_time_only < afternoon_end
    
    return is_near_closing


def get_next_trading_day_start(current_time: datetime = None) -> datetime:
    """
    获取下一个交易日的开始时间
    """
    if current_time is None:
        # 使用北京时间
        beijing_tz = pytz.timezone('Asia/Shanghai')
        current_time = datetime.now(beijing_tz)
    else:
        beijing_tz = pytz.timezone('Asia/Shanghai')
        current_time = current_time.astimezone(beijing_tz)
    
    next_day = current_time + timedelta(days=1)
    # 跳过周末，找到下一个交易日
    while next_day.weekday() >= 5:  # 5=Saturday, 6=Sunday
        next_day = next_day + timedelta(days=1)
    
    # 返回下一个交易日的开盘时间
    next_trading_day_start = datetime.combine(next_day.date(), time(9, 30)).astimezone(beijing_tz)
    return next_trading_day_start