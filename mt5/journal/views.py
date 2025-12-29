from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Trade
from django.db.models import Count, Sum, Avg, Q
import calendar as cal

@login_required
def calendar_view(request):
    """Main calendar view showing trades by day"""
    today = timezone.now().date()
    year = request.GET.get('year', today.year)
    month = request.GET.get('month', today.month)
    
    try:
        year = int(year)
        month = int(month)
    except (ValueError, TypeError):
        year = today.year
        month = today.month
    
    # Get calendar for the month
    cal_data = cal.monthcalendar(year, month)
    
    # Get trades for this month
    first_day = datetime(year, month, 1)
    if month == 12:
        last_day = datetime(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = datetime(year, month + 1, 1) - timedelta(days=1)
    
    trades = Trade.objects.filter(time__date__gte=first_day, time__date__lte=last_day)
    
    # Prepare calendar data
    month_calendar = []
    for week in cal_data:
        week_data = []
        for day in week:
            if day == 0:
                week_data.append(None)
            else:
                date = datetime(year, month, day).date()
                day_trades = trades.filter(time__date=date)
                
                if day_trades.exists():
                    profit = sum(t.profit for t in day_trades)
                    win_count = sum(1 for t in day_trades if t.win)
                    total_count = day_trades.count()
                    win_rate = (win_count / total_count * 100) if total_count > 0 else 0
                    
                    week_data.append({
                        'day': day,
                        'date': date,
                        'trades': day_trades,
                        'count': total_count,
                        'profit': profit,
                        'win_rate': win_rate,
                        'is_today': date == today,
                    })
                else:
                    week_data.append({
                        'day': day,
                        'date': date,
                        'trades': None,
                        'count': 0,
                        'profit': 0,
                        'win_rate': 0,
                        'is_today': date == today,
                    })
        month_calendar.append(week_data)
    
    # Month statistics
    month_stats = trades.aggregate(
        total_trades=Count('id'),
        total_profit=Sum('profit'),
        avg_profit=Avg('profit'),
        win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0
    )
    
    context = {
        'year': year,
        'month': month,
        'month_name': cal.month_name[month],
        'calendar': month_calendar,
        'month_stats': month_stats,
        'prev_month': month - 1 if month > 1 else 12,
        'prev_year': year if month > 1 else year - 1,
        'next_month': month + 1 if month < 12 else 1,
        'next_year': year if month < 12 else year + 1,
        'today': today,
    }
    
    return render(request, 'journal/calendar.html', context)

@login_required
def stats_view(request):
    """Detailed statistics view"""
    # Time periods
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    year_ago = today - timedelta(days=365)
    
    # Overall stats
    all_trades = Trade.objects.all()
    overall_stats = all_trades.aggregate(
        total_trades=Count('id'),
        total_profit=Sum('profit'),
        avg_profit=Avg('profit'),
        win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0,
        avg_win=Avg('profit', filter=Q(win=True)),
        avg_loss=Avg('profit', filter=Q(win=False)),
    )
    
    # Time-based stats
    daily_stats = Trade.objects.filter(time__date=today).aggregate(
        total_trades=Count('id'),
        total_profit=Sum('profit'),
    )
    
    weekly_stats = Trade.objects.filter(time__date__gte=week_ago).aggregate(
        total_trades=Count('id'),
        total_profit=Sum('profit'),
        win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0,
    )
    
    monthly_stats = Trade.objects.filter(time__date__gte=month_ago).aggregate(
        total_trades=Count('id'),
        total_profit=Sum('profit'),
        win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0,
    )
    
    # Symbol analysis
    symbol_stats = Trade.objects.values('symbol').annotate(
        count=Count('id'),
        profit=Sum('profit'),
        win_count=Count('id', filter=Q(win=True)),
        loss_count=Count('id', filter=Q(win=False)),
    ).order_by('-profit')
    
    # Day of week analysis
    dow_stats = []
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    for i, day in enumerate(days):
        day_trades = Trade.objects.filter(time__week_day=i+1)  # Django uses 1=Sunday, 7=Saturday
        if day_trades.exists():
            stats = day_trades.aggregate(
                count=Count('id'),
                profit=Sum('profit'),
                win_count=Count('id', filter=Q(win=True)),
            )
            win_rate = (stats['win_count'] / stats['count'] * 100) if stats['count'] > 0 else 0
            dow_stats.append({
                'day': day,
                'count': stats['count'],
                'profit': stats['profit'] or 0,
                'win_rate': win_rate,
            })
    
    context = {
        'overall_stats': overall_stats,
        'daily_stats': daily_stats,
        'weekly_stats': weekly_stats,
        'monthly_stats': monthly_stats,
        'symbol_stats': symbol_stats,
        'dow_stats': dow_stats,
        'today': today,
    }
    
    return render(request, 'journal/stats.html', context)

@login_required
def hourly_analysis(request):
    """Hour-by-hour trading analysis"""
    hourly_stats = []
    
    for hour in range(24):
        hour_trades = Trade.objects.filter(time__hour=hour)
        if hour_trades.exists():
            stats = hour_trades.aggregate(
                count=Count('id'),
                profit=Sum('profit'),
                win_count=Count('id', filter=Q(win=True)),
                loss_count=Count('id', filter=Q(win=False)),
            )
            win_rate = (stats['win_count'] / stats['count'] * 100) if stats['count'] > 0 else 0
            hourly_stats.append({
                'hour': hour,
                'hour_display': f"{hour:02d}:00",
                'count': stats['count'],
                'profit': stats['profit'] or 0,
                'win_rate': win_rate,
                'win_count': stats['win_count'],
                'loss_count': stats['loss_count'],
            })
    
    # Best and worst hours
    if hourly_stats:
        best_hour = max(hourly_stats, key=lambda x: x['win_rate'])
        worst_hour = min(hourly_stats, key=lambda x: x['win_rate'])
        most_profitable = max(hourly_stats, key=lambda x: x['profit'])
        most_active = max(hourly_stats, key=lambda x: x['count'])
    else:
        best_hour = worst_hour = most_profitable = most_active = None
    
    context = {
        'hourly_stats': hourly_stats,
        'best_hour': best_hour,
        'worst_hour': worst_hour,
        'most_profitable': most_profitable,
        'most_active': most_active,
    }
    
    return render(request, 'journal/hourly.html', context)
