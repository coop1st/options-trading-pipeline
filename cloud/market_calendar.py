"""NYSE trading-day calendar shared by the snapshot fetch and the nightly
email routine. Standard library only, so it runs anywhere with no install.

Run as a script it prints the last trading day whose New York close
(16:00, or 13:00 on an early-close day) has already passed:

    python3 cloud/market_calendar.py
    LAST_TRADING_DAY=2026-12-01

With --dispatch it prints which snapshot is due right now, for the cloud
routines that start the snapshot workflows:

    python3 cloud/market_calendar.py --dispatch
    JOB=preclose   (or mid, close, none)
    REASON=...

With --gate SESSION it exits 0 when SESSION may be captured now and 1 when
not (used by the preclose workflow before it checks anything out).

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
MARKET_OPEN_HOUR = 9.5

# NYSE early closes (1:00 p.m. New York). Source: NYSE Group press release
# "NYSE Group Announces 2026, 2027 and 2028 Holiday and Early Closings
# Calendar", 23 Dec 2025. Before this list existed the snapshots on Fri
# 27 Nov 2026 were all taken at 14:12-16:12, after the market had shut.
# Extend it with the holiday list each year.
NYSE_EARLY_CLOSES = {
    date(2026, 11, 27), date(2026, 12, 24),
    date(2027, 11, 26),
    date(2028, 7, 3), date(2028, 11, 24),
}
EARLY_CLOSE_HOUR = 13

# Each snapshot may START from this many hours before the close, for 50
# minutes (a fetch takes about 15). Normal day: mid 14:00-14:50,
# preclose 15:00-15:50, close 16:00-16:50. Early close: 11:00, 12:00, 13:00.
SESSION_OFFSETS = {"mid": -2.0, "preclose": -1.0, "close": 0.0}
WINDOW_HOURS = 50 / 60

# NYSE full-day closures. Without this, a holiday's crons save a stale chain
# that later gets scored as a trading day. Half-days (e.g. the day after
# Thanksgiving, Christmas Eve) are trading days and are deliberately NOT
# listed. THIS LIST NEEDS EXTENDING EACH YEAR (add 2029 before 1 Jan 2029, with
# NYSE_EARLY_CLOSES below).
NYSE_FULL_DAY_HOLIDAYS = {
    # 2026
    date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16), date(2026, 4, 3),
    date(2026, 5, 25), date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7),
    date(2026, 11, 26), date(2026, 12, 25),
    # 2027
    date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26),
    date(2027, 5, 31), date(2027, 6, 18), date(2027, 7, 5), date(2027, 9, 6),
    date(2027, 11, 25), date(2027, 12, 24),
    # 2028 (no New Year's Day holiday: 1 Jan 2028 is a Saturday)
    date(2028, 1, 17), date(2028, 2, 21), date(2028, 4, 14), date(2028, 5, 29),
    date(2028, 6, 19), date(2028, 7, 4), date(2028, 9, 4), date(2028, 11, 23),
    date(2028, 12, 25),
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


def close_hour(day):
    """New York clock hour the market closes on `day` (16, or 13 early)."""
    return EARLY_CLOSE_HOUR if day in NYSE_EARLY_CLOSES else MARKET_CLOSE_HOUR


def _hour(now_ny):
    return now_ny.hour + now_ny.minute / 60


def session_window(session, day):
    """(from, to) New York clock hours in which `session` may start on `day`."""
    start = close_hour(day) + SESSION_OFFSETS[session]
    return start, start + WINDOW_HOURS


def wrong_time_reason(session, now_ny):
    """Why `session` must not be captured at `now_ny`, or None if it may.

    preclose must start in its window (the last hour of trading). close
    must not start before the close, because a close file tells the
    scoring job the day is over. open/mid must start while the market is
    open (after hours the quotes are stale and wide)."""
    day, hour = now_ny.date(), _hour(now_ny)
    closes = close_hour(day)
    early = " (early close)" if day in NYSE_EARLY_CLOSES else ""
    if session == "preclose":
        lo, hi = session_window("preclose", day)
        if not lo <= hour <= hi:
            return f"outside the preclose window ({_fmt(lo)}-{_fmt(hi)}{early})"
    if session == "close" and hour < closes:
        return f"before the {closes}:00 close{early}"
    if session in ("open", "mid") and not (MARKET_OPEN_HOUR <= hour < closes):
        return f"outside market hours (09:30-{closes}:00{early})"
    return None


def _fmt(hour):
    return f"{int(hour):02d}:{round((hour % 1) * 60):02d}"


def dispatch_job(now_ny=None):
    """Which snapshot the dispatch routines should start now: (job, reason)."""
    now_ny = now_ny or datetime.now(MARKET_TZ)
    day, hour = now_ny.date(), _hour(now_ny)
    reason = non_trading_reason(day)
    if reason:
        return "none", f"{day} is a {reason}"
    early = " (early close)" if day in NYSE_EARLY_CLOSES else ""
    for session in ("mid", "preclose", "close"):
        lo, hi = session_window(session, day)
        if lo <= hour <= hi:
            return session, f"{now_ny:%H:%M} New York is in the {session} window {_fmt(lo)}-{_fmt(hi)}{early}"
    return "none", f"{now_ny:%H:%M} New York is outside all windows{early}"


def last_completed_trading_day(now_ny=None):
    """The newest trading day whose New York close is behind `now_ny`."""
    now_ny = now_ny or datetime.now(MARKET_TZ)
    day = now_ny.date()
    if _hour(now_ny) < close_hour(day):
        day -= timedelta(days=1)
    while non_trading_reason(day):
        day -= timedelta(days=1)
    return day


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    if args[:1] == ["--dispatch"]:
        job, why = dispatch_job()
        print(f"JOB={job}")
        print(f"REASON={why}")
    elif args[:1] == ["--gate"] and len(args) == 2:
        now = datetime.now(MARKET_TZ)
        why = non_trading_reason(now.date()) or wrong_time_reason(args[1], now)
        print(f"New York {now:%a %F %H:%M}: " + (f"no -- {why}" if why else f"{args[1]} may start"))
        sys.exit(1 if why else 0)
    else:
        print(f"LAST_TRADING_DAY={last_completed_trading_day().isoformat()}")
