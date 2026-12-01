"""NYSE trading-day calendar shared by the snapshot fetch and the nightly
email routine. Standard library only, so it runs anywhere with no install.

Run as a script it prints the last trading day whose 16:00 New York close
has already passed:

    python3 cloud/market_calendar.py
    LAST_TRADING_DAY=2026-12-01

The nightly email compares that date with the newest signals file. It used
to compare against "the most recent weekday before today's New York date",
but it runs at about 22:30 New York, when "today" is still the trading day
itself -- so on Tue 1 Dec 2026 it accepted Friday's signals as current and
never flagged that Monday 30 Nov had no snapshots at all.
"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MARKET_TZ = ZoneInfo("America/New_York")
MARKET_CLOSE_HOUR = 16

# NYSE full-day closures. Without this, a holiday's crons save a stale chain
# that later gets scored as a trading day. Half-days (e.g. the day after
# Thanksgiving, Christmas Eve) are trading days and are deliberately NOT
# listed. THIS LIST NEEDS EXTENDING EACH YEAR (add 2028 before 1 Jan 2028).
NYSE_FULL_DAY_HOLIDAYS = {
    # 2026
    date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16), date(2026, 4, 3),
    date(2026, 5, 25), date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7),
    date(2026, 11, 26), date(2026, 12, 25),
    # 2027
    date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26),
    date(2027, 5, 31), date(2027, 6, 18), date(2027, 7, 5), date(2027, 9, 6),
    date(2027, 11, 25), date(2027, 12, 24),
}


def non_trading_reason(day):
    """Return why `day` is not an NYSE trading day, or None if it is."""
    if day.weekday() >= 5:
        return "weekend"
    if day in NYSE_FULL_DAY_HOLIDAYS:
        return "NYSE full-day holiday"
    if day.year > max(d.year for d in NYSE_FULL_DAY_HOLIDAYS):
        print(f"WARNING: NYSE_FULL_DAY_HOLIDAYS has no entries for {day.year}; extend it")
    return None


def last_completed_trading_day(now_ny=None):
    """The newest trading day whose 16:00 New York close is behind `now_ny`."""
    now_ny = now_ny or datetime.now(MARKET_TZ)
    day = now_ny.date()
    if now_ny.hour < MARKET_CLOSE_HOUR:
        day -= timedelta(days=1)
    while non_trading_reason(day):
        day -= timedelta(days=1)
    return day


if __name__ == "__main__":
    print(f"LAST_TRADING_DAY={last_completed_trading_day().isoformat()}")
