"""VF 7 parts fitted to the running gear, sheet boundaries and measured openings."""

import numpy as np
import shapely.geometry as sg
from shapely import affinity

from kit import GEAR, plate, tube
from vehicles import panels, wheels
from vehicles.shapes import face, grid, oval


def platform(heap):
    """A shallow undertray between the sills, returned into the wheel housings.

    Underside and liner sections estimated. The photos constrain the visible
    lower edges, not the hidden structure, suspension travel or battery.
    """
    g = GEAR
    front, rear = g.stations.values()
    half = g.track / 2
    # At 0.54 rad steering input the inside front reaches about 0.625 rad.
    pocket = g.inner_wall(.63, .015)
    rear_wall = g.inner_wall(0, .110)
    sill = g.body_width / 2 - .100
    inner = g.arch_radius
    for end, station in g.stations.items():
        # Roll from the arch lip into the wheel well. Close the inside
        # behind the hub. The front liner is deeper to allow for steering.
        theta = np.linspace(-.225, np.pi + .225, 74)
        throat = pocket if end == "f" else rear_wall
        section = [(inner + .002, half + .089), (inner + .010, half + .071),
                   (inner + .019, half - .014), (inner + .024, throat + .060),
                   (inner + .018, throat + .022), (inner - .012, throat),
                   (.13, throat), (.01, throat)]
        rows = [np.c_[np.full_like(theta, x), g.axle_height + r * np.sin(theta),
                      station + r * np.cos(theta)] for r, x in section]
        heap.put("body", "liner", face(grid(np.stack(rows)), (half, g.axle_height, station)))
    lo, hi = front + inner + .01, rear - inner - .01
    xyz = [(sill, lo), (sill, hi), (rear_wall, hi), (rear_wall, 1.81),
           (0, 1.81), (0, -2.19), (.50, -2.10), (.66, -1.98),
           (pocket, front - inner), (pocket, lo)]
    flat = sg.Polygon(xyz)
    # Wrap the centerline in a single piece, so no seam under the car.
    floor = flat.union(affinity.scale(flat, -1, 1, origin=(0, 0)))
    heap.put("body", "liner", plate(floor, lambda p, h: np.c_[p[:, 0], .215 - np.ravel(h), p[:, 1]],
                                    .024, .003, 2), mirror=False)
    tail = sg.Polygon([(0, 1.78), (.60, 1.78), (.79, 1.88), (.70, 1.965), (.45, 2.065), (0, 2.125)])
    heap.put("body", "liner", plate(tail, lambda p, h: np.c_[p[:, 0], .225 + .055 * np.clip(
        (p[:, 1] - 1.78) / .35, 0, 1) - np.ravel(h), p[:, 1]], .025, .003, 2))


def canopy(heap, roof, hatch, channel, seam, boundary, probes, glass_limits, cut, back, cap):
    """Split the channel, hatch and center before making the panoramic opening."""
    seam = np.asarray(seam)
    rail = panels.crossing(channel, seam, reach=.05)
    zones = panels.regions([boundary.exterior.coords, rail, seam], probes)
    side, center = zones["side"], zones["center"]
    lid = panels.big(zones["lid"].intersection(hatch))
    # Round the corners on the whole car. Insetting a half leaves a strip
    # of paint in the middle. Glass extent from the Vietnamese brochure.
    left = affinity.scale(center, -1, 1, origin=(0, 0))
    z0, z1 = glass_limits
    aperture = center.union(left).intersection(sg.box(-2, z0, 2, z1))
    full = aperture.buffer(-.020).buffer(-.030).buffer(.030)
    pane = full.intersection(boundary)
    if pane.geom_type != "Polygon" or pane.is_empty or pane.bounds[0] > .0001:
        raise ValueError("The sunroof must span the center plane")
    frame = center.difference(pane)
    for section in (side, frame, lid):
        if section.intersection(pane).area > 1e-9:
            raise ValueError("Opaque roof covers glass")
    cut(roof, "body", "paint", lid, **cap)
    cut(roof, "body", "paint", side, gap=.0035)
    cut(roof, "body", "paint", frame, gap=.0035)
    cut(roof, "body", "roof", pane, gap=.0035, inset=.001, radius=.0015, depth=.005)
    # Interior black ceramic border masks the seal and the edge of the liner.
    back(roof, "body", center.difference(full.buffer(-.021)), inset=.010)
    back(roof, "body", lid.buffer(-.01), inset=.012)
    back(roof, "body", side, inset=.016)
    # A flush dark seal follows the cut. No tube across the center plane.
    # Remove only the edge on the mirror plane. Keep both endpoints
    # and sample even the straight portions before mapping to curved metal.
    edge = np.asarray(pane.exterior.coords)[:-1]
    mid = np.abs(edge[:, 0]) < 1e-6
    breaks = np.flatnonzero(mid & np.roll(mid, -1))
    if len(breaks) != 1:
        raise ValueError("Expected one center-plane edge on the half pane")
    run = np.roll(edge, -int(breaks[0]) - 1, axis=0)
    path = sg.LineString(run).segmentize(.015)
    heap.put("body", "trim", tube(roof.at(np.asarray(path.coords), -.002),
                                  oval(.0018, .0018, 8), up=(0, 1, 0), caps=False))


def projector(heap, place):
    """Black surround, metallized bezel, reflector and convex optic.

    Face and location from g4, g5 and far. All internal depths estimated.
    Positive local depth points toward the observer.
    """
    def rounded(x, y, radius):
        return sg.box(-x + radius, -y + radius, x - radius, y - radius).buffer(radius, quad_segs=10)

    def layer(material, shape, offset, thick=.004, roll=.0008):
        heap.put("body", material, plate(shape, lambda p, h: place(p, h + offset), thick, roll, 2))

    outer = rounded(.054, .0385, .025)
    lip = rounded(.049, .034, .022)
    inner = rounded(.043, .029, .019)
    layer("piano", outer.buffer(.003), -.003, .013)
    layer("chrome", outer.difference(lip), .0125, .016, .0013)
    layer("alloy", lip.difference(inner), .0095, .012)
    layer("black", inner, .0025)
    lens = sg.Point(0, 0).buffer(.024, quad_segs=16)
    layer("chrome", lens.buffer(.0023).difference(lens), .009, .006, .0005)
    heap.put("body", "beam", plate(lens, lambda p, h: place(
        p, h + .012 - 10 * np.square(p).sum(1)), .004, .001, 2, h=.003))


def fasteners(put, pockets):
    """Five recessed fasteners inside the g7 wheel casting. Sizes estimated."""
    for pocket in pockets:
        x, y = pocket.centroid.coords[0]
        nut = sg.Polygon([(x + .0095*np.cos(a), y + .0095*np.sin(a))
                          for a in np.arange(6) * np.pi / 3])
        put("metal", wheels.relief(nut, lambda p: np.full(len(p), -.014), wall=.014, step=.005))
        washer = sg.Point(x, y).buffer(.012, quad_segs=5)
        put("aero", wheels.relief(washer, lambda p: np.full(len(p), -.025), wall=.006, step=.005))
