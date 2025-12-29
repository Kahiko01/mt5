from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserCreationForm, UserChangeForm
from django.utils.html import format_html
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta
import calendar
from .models import Trade

@admin.register(Trade)
class TradeAdmin(ModelAdmin):
    list_display = ('ticket', 'symbol', 'type_badge', 'volume', 'profit_colored', 'win_badge', 'time', 'hour_of_day_display')
    list_filter = ('symbol', 'type', 'win', 'time')
    search_fields = ('ticket', 'symbol', 'comment')
    readonly_fields = ('ticket', 'position_id', 'synced_at', 'hour_of_day', 'day_of_week_name', 'month_name', 'profit_loss_percentage', 'profit_color', 'is_open', 'duration_minutes', 'pips')
    ordering = ('-time',)
    date_hierarchy = 'time'
    
    fieldsets = (
        ('Trade Details', {
            'fields': ('ticket', 'position_id', 'time', 'type', 'symbol', 'volume', 'is_open')
        }),
        ('Prices', {
            'fields': ('price', 'sl', 'tp', 'price_close', 'time_close')
        }),
        ('Profit & Analysis', {
            'fields': ('profit', 'commission', 'swap', 'profit_loss_percentage', 'win', 'duration_minutes', 'pips')
        }),
        ('Time Analysis', {
            'fields': ('hour_of_day', 'day_of_week_name', 'month_name')
        }),
        ('Meta', {
            'fields': ('comment', 'synced_at')
        }),
    )
    
    def type_badge(self, obj):
        color = 'blue' if obj.type == 'BUY' else 'purple'
        return format_html(
            '<span style="padding: 5px 10px; border-radius: 10px; background-color: {}; color: white;">{}</span>',
            color, obj.type
        )
    type_badge.short_description = 'Type'
    
    def profit_colored(self, obj):
        color = 'green' if obj.profit > 0 else 'red' if obj.profit < 0 else 'gray'
        return format_html(
            '<span style="color: {}; font-weight: bold;">${:.2f}</span>',
            color, obj.profit
        )
    profit_colored.short_description = 'Profit'
    
    def win_badge(self, obj):
        if obj.win is None:
            return format_html('<span style="color: gray;">-</span>')
        elif obj.win:
            return format_html(
                '<span style="padding: 3px 8px; border-radius: 10px; background-color: #10B981; color: white;">WIN</span>'
            )
        else:
            return format_html(
                '<span style="padding: 3px 8px; border-radius: 10px; background-color: #EF4444; color: white;">LOSS</span>'
            )
    win_badge.short_description = 'Result'
    
    def hour_of_day_display(self, obj):
        return format_html(
            '<span style="font-weight: bold;">{:02d}:00</span>',
            obj.hour_of_day
        )
    hour_of_day_display.short_description = 'Hour'
    
    # Calendar views
    change_list_template = "admin/journal/trade/change_list.html"
    
    def changelist_view(self, request, extra_context=None):
        # Add calendar statistics to context
        extra_context = extra_context or {}
        
        # Calculate statistics for calendar view
        today = timezone.now().date()
        
        # Daily statistics
        daily_stats = Trade.objects.filter(
            time__date=today
        ).aggregate(
            total_trades=Count('id'),
            total_profit=Sum('profit'),
            avg_profit=Avg('profit'),
            win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0
        )
        
        # Weekly statistics (last 7 days)
        week_ago = today - timedelta(days=7)
        weekly_stats = Trade.objects.filter(
            time__date__gte=week_ago
        ).aggregate(
            total_trades=Count('id'),
            total_profit=Sum('profit'),
            avg_profit=Avg('profit'),
            win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0
        )
        
        # Monthly statistics
        month_ago = today - timedelta(days=30)
        monthly_stats = Trade.objects.filter(
            time__date__gte=month_ago
        ).aggregate(
            total_trades=Count('id'),
            total_profit=Sum('profit'),
            avg_profit=Avg('profit'),
            win_rate=Count('id', filter=Q(win=True)) * 100.0 / Count('id') if Count('id') > 0 else 0
        )
        
        # Hourly analysis for heatmap
        hourly_stats = []
        for hour in range(24):
            hour_trades = Trade.objects.filter(time__hour=hour)
            if hour_trades.exists():
                hour_stats = hour_trades.aggregate(
                    count=Count('id'),
                    profit=Sum('profit'),
                    win_count=Count('id', filter=Q(win=True)),
                    loss_count=Count('id', filter=Q(win=False))
                )
                win_rate = (hour_stats['win_count'] / hour_stats['count'] * 100) if hour_stats['count'] > 0 else 0
                hourly_stats.append({
                    'hour': hour,
                    'count': hour_stats['count'],
                    'profit': hour_stats['profit'] or 0,
                    'win_rate': win_rate,
                    'win_count': hour_stats['win_count'],
                    'loss_count': hour_stats['loss_count']
                })
        
        extra_context.update({
            'daily_stats': daily_stats,
            'weekly_stats': weekly_stats,
            'monthly_stats': monthly_stats,
            'hourly_stats': hourly_stats,
            'today': today,
        })
        
        return super().changelist_view(request, extra_context=extra_context)
