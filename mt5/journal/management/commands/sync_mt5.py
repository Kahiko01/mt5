import MetaTrader5 as mt5
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta
import pytz
from journal.models import Trade

class Command(BaseCommand):
    help = 'Sync trades from MT5 to database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of past days to sync (default: 7)'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Sync all available history'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🚀 Starting MT5 sync...'))

        # Initialize MT5 connection
        if not mt5.initialize():
            self.stdout.write(self.style.ERROR('❌ MT5 initialize() failed'))
            self.stdout.write(self.style.WARNING('Make sure MT5 is running and accessible'))
            return

        # Login to MT5 with investor password
        authorized = mt5.login(
            login=int(settings.MT5_LOGIN),
            password=settings.MT5_PASSWORD,
            server=settings.MT5_SERVER
        )

        if not authorized:
            self.stdout.write(self.style.ERROR('❌ MT5 login failed'))
            self.stdout.write(self.style.WARNING(f'Check your credentials in .env file'))
            mt5.shutdown()
            return

        self.stdout.write(self.style.SUCCESS('✅ Connected to MT5'))

        # Calculate date range
        utc_now = timezone.now()
        
        if options['all']:
            from_date = datetime(2020, 1, 1)  # Start from 2020
            self.stdout.write(self.style.WARNING('Syncing ALL available history (this may take a while)...'))
        else:
            from_date = utc_now - timedelta(days=options['days'])
            self.stdout.write(self.style.SUCCESS(f'Syncing last {options["days"]} days...'))

        # Convert to UTC timestamp for MT5
        from_timestamp = int(from_date.timestamp())
        
        # Get history deals
        deals = mt5.history_deals_get(from_timestamp, int(utc_now.timestamp()))
        
        if deals is None:
            self.stdout.write(self.style.ERROR('❌ No deals found or error fetching deals'))
            mt5.shutdown()
            return

        self.stdout.write(self.style.SUCCESS(f'📊 Found {len(deals)} deals'))

        # Process each deal
        created_count = 0
        updated_count = 0
        
        for deal in deals:
            try:
                # Check if this is a trade (not deposit/withdrawal)
                if deal.entry not in [0, 1]:  # 0=in, 1=out, 2=in/out
                    continue
                
                # Convert MT5 time (POSIX timestamp) to datetime
                time_open = datetime.fromtimestamp(deal.time, tz=pytz.UTC)
                time_close = datetime.fromtimestamp(deal.time_msc/1000, tz=pytz.UTC) if deal.time_msc else None
                
                # Create or update trade
                trade, created = Trade.objects.update_or_create(
                    ticket=deal.ticket,
                    defaults={
                        'position_id': deal.position_id,
                        'time': time_open,
                        'type': 'BUY' if deal.type == 0 else 'SELL',
                        'symbol': deal.symbol,
                        'volume': deal.volume,
                        'price': deal.price,
                        'sl': deal.sl,
                        'tp': deal.tp,
                        'time_close': time_close,
                        'price_close': deal.price,
                        'commission': deal.commission,
                        'swap': deal.swap,
                        'profit': deal.profit,
                        'comment': deal.comment or '',
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    updated_count += 1
                    
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Error processing deal {deal.ticket}: {e}'))

        # Shutdown MT5 connection
        mt5.shutdown()

        self.stdout.write(self.style.SUCCESS(f'✅ Sync complete!'))
        self.stdout.write(self.style.SUCCESS(f'   Created: {created_count} new trades'))
        self.stdout.write(self.style.SUCCESS(f'   Updated: {updated_count} existing trades'))
        self.stdout.write(self.style.SUCCESS(f'   Total in DB: {Trade.objects.count()} trades'))
