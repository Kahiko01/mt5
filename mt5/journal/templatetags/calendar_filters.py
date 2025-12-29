from django import template
from django.utils.safestring import mark_safe
from datetime import datetime, timedelta
import calendar as cal

register = template.Library()

@register.filter
def split(value, delimiter):
    """Split a string by delimiter"""
    return value.split(delimiter)

@register.filter
def range(value):
    """Create a range from 0 to value-1"""
    return list(range(value))

@register.filter
def get_month_calendar(year, month):
    """Get calendar for a specific month"""
    return cal.monthcalendar(year, month)

@register.filter
def profit_color(value):
    """Return color based on profit"""
    if value > 0:
        return 'green'
    elif value < 0:
        return 'red'
    return 'gray'

@register.filter
def win_rate_color(value):
    """Return color based on win rate"""
    if value >= 70:
        return '#10B981'  # Green
    elif value >= 50:
        return '#3B82F6'  # Blue
    elif value >= 30:
        return '#F59E0B'  # Yellow
    else:
        return '#EF4444'  # Red

@register.simple_tag
def get_date_stats(date, trades):
    """Get statistics for a specific date"""
    day_trades = trades.filter(time__date=date)
    if day_trades.exists():
        profit = sum(t.profit for t in day_trades)
        win_count = sum(1 for t in day_trades if t.win)
        total_count = day_trades.count()
        win_rate = (win_count / total_count * 100) if total_count > 0 else 0
        
        return {
            'count': total_count,
            'profit': profit,
            'win_rate': win_rate,
            'color': win_rate_color(win_rate)
        }
    return None
