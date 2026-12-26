"""How high something is that threw a shadow on an aerial photograph: a lamp, a mast, a wall. The way the shadow points tells the hour, and the hour how high the sun stood.

    python3 -m tools.measuring.shadow LATITUDE MONTH-DAY FOOT TIP      e.g. 34.036 01-28 0,0 -5.6,11.5

FOOT and TIP are points on level ground in metres east and north: where it stands, and where the shadow of its top ends. The day is that of the flight, so ask a photograph whose
every picture has its date and not a mosaic. Measure several shadows of one picture: their directions must agree within a few degrees, else a foot or a tip is misread. Half a metre
wrong in 10 m of shadow is 5 % of the height. Ground that falls away along the shadow makes things too high: add its fall by hand.
"""
import math
import sys

DAYS = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)


def sun(latitude, month, day, hour):
    """Degrees from north by east, and above the horizon, at that hour by the sun: at 12 it stands highest."""
    # The Astronomical Almanac's short formula for where the sun is in the year, to 0.2 degrees whichever year it was.
    since = 9131 + DAYS[month - 1] + day
    along = math.radians(357.529 + 0.98560028 * since)
    along = math.radians(280.459 + 0.98564736 * since + 1.915 * math.sin(along) + 0.020 * math.sin(2 * along))
    tilt = math.asin(math.sin(math.radians(23.439)) * math.sin(along))
    turn, lat = math.radians(15 * (hour - 12)), math.radians(latitude)
    high = math.asin(math.sin(lat) * math.sin(tilt) + math.cos(lat) * math.cos(tilt) * math.cos(turn))
    way = math.atan2(-math.sin(turn) * math.cos(tilt), math.sin(tilt) * math.cos(lat) - math.cos(tilt) * math.sin(lat) * math.cos(turn))
    return math.degrees(way) % 360, math.degrees(high)


def height(latitude, month, day, foot, tip):
    """{"height" in metres, "hour" by the sun, "high" degrees of the sun, "off" degrees by which no hour of that day fits better}."""
    east, north = foot[0] - tip[0], foot[1] - tip[1]
    way = math.degrees(math.atan2(east, north)) % 360
    best = None
    for minute in range(24 * 60):
        there, high = sun(latitude, month, day, minute / 60)
        off = abs((there - way + 180) % 360 - 180)
        if high > 3 and (best is None or off < best[0]):
            best = (off, minute / 60, high)
    if best is None:
        raise ValueError("the sun does not rise there on that day")
    return {"height": math.hypot(east, north) * math.tan(math.radians(best[2])), "hour": best[1], "high": best[2], "off": best[0]}


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    found = height(float(sys.argv[1]), *map(int, sys.argv[2].split("-")), *(tuple(map(float, p.split(","))) for p in sys.argv[3:5]))
    if found["off"] > 3:
        sys.exit(f"the sun never stands there on that day, by {found['off']:.0f} degrees: foot and tip swapped, or another day?")
    print("{height:.2f} m high, sun {high:.1f} degrees up at {hour:.2f} by the sun".format(**found))
