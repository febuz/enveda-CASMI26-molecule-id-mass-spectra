"""Daylight gate for node2 GPUs (owner rule 2-12-2026): A5000/A6000 only run while the sun in the Netherlands has been up for > 1 h.
Window = [sunrise + 60 min, sunset] at Amsterdam (52.37N, 4.90E), NOAA solar-position formulas, stdlib only.

  sun_gate.py check [--at ISO]   exit 0 inside window, 1 outside
  sun_gate.py stop_ts [--at ISO] unix time of the end of the current/next window (sunset)
  sun_gate.py wait [--at ISO]    block until inside the window (background chains only)
  sun_gate.py show [--at ISO]    print the window of that day
"""
import math, os, sys, time, datetime as dt
from zoneinfo import ZoneInfo

LAT, LON = 52.37, 4.90
TZ = ZoneInfo('Europe/Amsterdam')
DELAY_MIN = 60   # sun must have been up for one hour
# Owner 2-12-2026: gate OFF until end of the year (competition ends 14-12): GPUs may run through the night. Set to None to re-enable.
DISABLED_UNTIL = dt.datetime(2026, 12, 31, 23, 59, tzinfo=TZ)


def _sun_event(day, rising):
    """UTC datetime of sunrise/sunset (zenith 90.833 deg) for a local date, NOAA algorithm."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lat = math.radians(LAT)
    cosha = (math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(decl))) - math.tan(lat) * math.tan(decl)
    cosha = max(-1.0, min(1.0, cosha))
    ha = math.degrees(math.acos(cosha))
    # minutes after 00:00 UTC; the rising sun is east of the meridian
    if rising:
        minutes = 720 - 4 * (LON + ha) - eqt
    else:
        minutes = 720 - 4 * (LON - ha) - eqt
    return dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=minutes)


def window(day):
    """(start, stop) as aware datetimes in Europe/Amsterdam for a local date."""
    rise = _sun_event(day, True).astimezone(TZ)
    sset = _sun_event(day, False).astimezone(TZ)
    return rise + dt.timedelta(minutes=DELAY_MIN), sset


def next_window(now):
    """The window containing `now`, else the next one that starts after it."""
    for add in (0, 1, 2):
        s, e = window(now.date() + dt.timedelta(days=add))
        if now < e:
            return s, e
    raise RuntimeError('no window found')


def _now(args):
    if '--at' in args:
        return dt.datetime.fromisoformat(args[args.index('--at') + 1]).replace(tzinfo=TZ)
    if os.environ.get('SUN_GATE_AT'):   # test hook: freeze the clock (ISO local time)
        return dt.datetime.fromisoformat(os.environ['SUN_GATE_AT']).replace(tzinfo=TZ)
    return dt.datetime.now(TZ)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'show'
    now = _now(sys.argv[2:])
    if DISABLED_UNTIL and now < DISABLED_UNTIL:   # gate disabled: always inside, 'stop' = end of the disabled period
        if cmd == 'check':
            sys.exit(0)
        if cmd == 'stop_ts':
            print(int(DISABLED_UNTIL.timestamp()))
        elif cmd == 'wait':
            print(f'[sun_gate] disabled until {DISABLED_UNTIL:%Y-%m-%d}; running day and night', flush=True)
        else:
            print(f'gate DISABLED until {DISABLED_UNTIL:%Y-%m-%d} (owner 2-12)')
        return
    s, e = next_window(now)
    inside = s <= now < e
    if cmd == 'check':
        sys.exit(0 if inside else 1)
    if cmd == 'stop_ts':
        print(int(e.timestamp()))
    elif cmd == 'wait':
        if not inside:
            print(f'[sun_gate] waiting for window {s:%Y-%m-%d %H:%M} (now {now:%H:%M})', flush=True)
            while _now([]) < s and not os.environ.get('SUN_GATE_AT'):
                time.sleep(min(60, max(1, (s - _now([])).total_seconds())))
        s, e = next_window(_now([]))
        print(f'[sun_gate] inside window until {e:%Y-%m-%d %H:%M}', flush=True)
    else:
        print(f'window {s:%Y-%m-%d %H:%M} .. {e:%H:%M} Europe/Amsterdam | inside={inside}')


if __name__ == '__main__':
    main()
