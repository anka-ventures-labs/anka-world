"""The cabin round the seats: places of this car, and tools/vehicles/linings.py for the parts, which hang on the glass lines of the body. Heights and widths are common ones, fitted between the measured glass and the published ground clearance."""
from kit import *
from vehicles.cabin import at_z, buckle, rounded as rr
from vehicles.linings import Linings

FLOOR = 0.345
SEATS = [[-0.375, 0, 0.305], [0.375, 0, 0.305]]
BENCH = 1.075

floor = lambda H: Linings(H, None, FLOOR).ground()
pedals = lambda H: Linings(H, None, FLOOR).pedals()
pillars = lambda H, L: Linings(H, L, FLOOR).pillars()
headliner = lambda H, L: Linings(H, L, FLOOR).headliner()
mirror_inside = lambda H, L: Linings(H, L, FLOOR).mirror()
back = lambda H, L: Linings(H, L, FLOOR).back()
