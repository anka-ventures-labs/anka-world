"""tools/measuring/shadow.py: the sun where an almanac has it, and heights out of shadows at two places."""
import math
import sys
from pathlib import Path

# By itself, for the others beside it need numpy.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "measuring"))
from shadow import height, sun  # noqa: E402

for latitude, month, day, want in ((34.0, 12, 21, 32.6), (34.0, 6, 21, 79.4), (21.0, 3, 20, 69.0), (-33.9, 12, 21, 79.5)):
    way, high = sun(latitude, month, day, 12)
    assert abs(high - want) < 0.4, (latitude, month, high)
    assert min(way, 360 - way) < 1 if latitude < 0 else abs(way - 180) < 1, way
# At the equinox it rises in the east and stands there for all the world.
assert abs(sun(51.5, 3, 21, 6)[0] - 90) < 1 and abs(sun(51.5, 3, 21, 6)[1]) < 1

for latitude, month, day, hour, tall in ((34.036, 1, 28, 10.4, 9.0), (21.03, 7, 3, 15.2, 6.5), (-33.9, 1, 28, 9.0, 12.0)):
    way, high = sun(latitude, month, day, hour)
    long = tall / math.tan(math.radians(high))
    tip = (3 - long * math.sin(math.radians(way)), 4 - long * math.cos(math.radians(way)))
    found = height(latitude, month, day, (3, 4), tip)
    assert abs(found["height"] - tall) < 0.03 * tall and abs(found["hour"] - hour) < 0.05 and found["off"] < 0.5, found
# A shadow towards the noon sun is none.
assert height(34.0, 1, 28, (0, 0), (0, -10))["off"] > 60
print("PASS heights from shadows")
