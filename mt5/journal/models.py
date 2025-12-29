from django.db import models
from django.utils import timezone

class Trade(models.Model):
    # MT5 Fields
    ticket = models.BigIntegerField(unique=True, primary_key=True)
    position_id = models.BigIntegerField()
    time = models.DateTimeField()  # Open time
    type = models.CharField(max_length=10, choices=[('BUY', 'Buy'), ('SELL', 'Sell')])
    symbol = models.CharField(max_length=20)
    volume = models.FloatField()
    price = models.FloatField()  # Open price
    sl = models.FloatField(null=True, blank=True)  # Stop loss
    tp = models.FloatField(null=True, blank=True)  # Take profit
    time_close = models.DateTimeField(null=True, blank=True)  # Close time
    price_close = models.FloatField(null=True, blank=True)  # Close price
    commission = models.FloatField(default=0)
    swap = models.FloatField(default=0)
    profit = models.FloatField()  # Net profit/loss
    comment = models.TextField(blank=True)
    
    # Calculated fields for easier analysis
    duration_minutes = models.IntegerField(null=True, blank=True)
    pips = models.FloatField(null=True, blank=True)
    win = models.BooleanField(null=True, blank=True)
    
    # Meta data
    synced_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-time']
        indexes = [
            models.Index(fields=['time']),
            models.Index(fields=['symbol']),
            models.Index(fields=['win']),
        ]
    
    def __str__(self):
        return f"{self.symbol} {self.type} #{self.ticket} (${self.profit:.2f})"
    
    def save(self, *args, **kwargs):
        # Calculate duration if we have close time
        if self.time_close:
            duration = self.time_close - self.time
            self.duration_minutes = int(duration.total_seconds() / 60)
        
        # Calculate pips if we have close price
        if self.price_close:
            if self.type == 'BUY':
                self.pips = (self.price_close - self.price) * 10000
            else:  # SELL
                self.pips = (self.price - self.price_close) * 10000
        
        # Determine if it's a win
        if self.profit is not None:
            self.win = self.profit > 0
        
        super().save(*args, **kwargs)
    
    @property
    def hour_of_day(self):
        """Extract hour for analysis"""
        return self.time.hour
    
    @property
    def day_of_week(self):
        """Extract day of week (0=Monday, 6=Sunday)"""
        return self.time.weekday()
    
    @property
    def day_of_week_name(self):
        """Day of week as name"""
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        return days[self.day_of_week]
    
    @property
    def month(self):
        """Extract month for analysis"""
        return self.time.month
    
    @property
    def month_name(self):
        """Month as name"""
        months = ['January', 'February', 'March', 'April', 'May', 'June', 
                  'July', 'August', 'September', 'October', 'November', 'December']
        return months[self.month - 1]
    
    @property
    def profit_loss_percentage(self):
        """Calculate profit/loss as percentage of volume"""
        if self.volume > 0 and self.price > 0:
            return (self.profit / (self.volume * self.price)) * 100
        return 0
    
    @property
    def is_open(self):
        """Check if trade is still open"""
        return self.time_close is None
    
    @property
    def profit_color(self):
        """Color for profit display"""
        if self.profit > 0:
            return 'green'
        elif self.profit < 0:
            return 'red'
        return 'gray'
