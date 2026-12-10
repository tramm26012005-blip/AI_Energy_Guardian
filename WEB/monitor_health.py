"""Run an independent local probe: python monitor_health.py --interval 60."""
import argparse
import time
from src import database as db
from src import admin_services as services

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--interval',type=int,default=60)
    parser.add_argument('--once',action='store_true')
    options=parser.parse_args()
    if options.interval<10:
        parser.error('interval must be >=10 seconds')
    db.init_database()
    services.init_admin_schema()
    try:
        while True:
            services.collect_health(force=True)
            print('Probe saved:',services.now_text(),flush=True)
            if options.once:
                break
            time.sleep(options.interval)
    except KeyboardInterrupt:
        print('Stopped.')
