"""Two invented places for tests/outlook.py: a flat fifteen floors up in open country, and rooms on a second floor in a dense town that lies askew to them."""


def rect(x0, z0, x1, z1):
    return [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]


BRICK = dict(storey_m=3.0, width_m=18, bays=[dict(kind="window", x=[2, 4]), dict(kind="window", x=[6, 8]), dict(kind="recess", x=[10.5, 14.5])],
             fins=[[0, 0.5]], paint=dict(wall=[164, 104, 82], slab=[206, 196, 180], frame=[232, 230, 224]))  # fmt: skip
PLASTER = dict(storey_m=3.4, width_m=9, bays=[dict(kind="window", x=[1, 2.2]), dict(kind="window", x=[3.9, 5.1]), dict(kind="window", x=[6.8, 8])],
               paint=dict(wall=[214, 200, 170], slab=[190, 178, 152], frame=[92, 84, 72], glass=[52, 60, 66]))  # fmt: skip

HIGH = dict(
    about="Invented",
    anchor=[4.0, 1.5, 0.5],
    height=48,
    home=rect(-6, -0.5, 8, 11),
    windows=[dict(at=[0, -0.5], way=[0, -1]), dict(at=[-6, 4], way=[-1, 0])],
    faces=[BRICK, PLASTER],
    boxes=[
        dict(x=[-64, -46], z=[-52, -16], y=[-48, 18], face=0),
        dict(x=[34, 78], z=[-120, -104], y=[-48, 6.5], face=0),
        dict(x=[-60, -16], z=[-150, -118], y=[-48, -37], face=1, roof=dict(tone="tiles", rise=4)),
        dict(x=[96, 150], z=[-64, -24], y=[-48, -39], face=1, roof=dict(tone="sheet", rise=3, ridges=4)),
        dict(x=[-330, -290], z=[-420, -400], y=[-48, 30], face=0),
        dict(x=[180, 240], z=[-640, -610], y=[-48, 45], face=1),
    ],
    ground=[
        dict(kind="pitch", corners=[[-8, -62], [36, -62], [36, -86], [-8, -86]]),
        dict(kind="road", corners=[[-420, -196], [420, -176], [420, -162], [-420, -182]]),
        dict(kind="paving", corners=rect(-40, -44, 40, -20)),
        dict(kind="trees", corners=rect(48, -100, 90, -72)),
        dict(kind="houses", corners=rect(-150, -300, 60, -210), roofs="tiles", storeys=[1, 3]),
        dict(kind="water", corners=[[90, -330], [260, -360], [280, -250], [120, -230]]),
        dict(kind="yard", corners=rect(-130, -110, -80, -60)),
    ],
)

DENSE = dict(
    about="Invented",
    anchor=[1.0, 1.5, -2.0],
    height=5.2,
    turn=24,
    land="city",
    home=rect(-5, -4, 9, 7),
    windows=[dict(at=[0, -4], way=[0, -1]), dict(at=[5, -4], way=[0, -1]), dict(at=[9, 2], way=[1, 0]), dict(at=[2, 7], way=[0, 1])],
    faces=[PLASTER, BRICK],
    boxes=[
        dict(x=[-46, -14], z=[-34, -19], y=[-5.2, 9.0], face=0, roof=dict(tone="tiles", rise=3)),
        dict(x=[-13.5, 6], z=[-33, -19], y=[-5.2, 5.6], face=1),
        dict(x=[6.5, 24], z=[-35, -19], y=[-5.2, 12.5], face=0),
        dict(x=[34, 60], z=[-36, -18], y=[-5.2, 2.0], face=1),
        dict(x=[36, 52], z=[-6, 30], y=[-5.2, 15.5], face=0),
        dict(x=[-20, 26], z=[21, 33], y=[-5.2, 4.8], face=1, roof=dict(tone="flat", rise=2.5, ridges=3)),
    ],
    ground=[
        dict(kind="road", corners=rect(-120, -16, 120, -9)),
        dict(kind="paving", corners=rect(-120, -19, 120, -16)),
        dict(kind="paving", corners=rect(-120, -9, 120, -6.5)),
        dict(kind="road", corners=rect(25.5, -120, 32.5, -19)),
        dict(kind="garden", corners=rect(-12, 10, 22, 20)),
        dict(kind="basketball", corners=rect(-52, 12, -20, 31)),
    ],
    local=dict(drives="left", house=dict(storeys=[3, 6]), shops=False, mixed=dict(flat=2, tiles=8), walls=[[0.70, 0.62, 0.46], [0.62, 0.50, 0.40], [0.66, 0.66, 0.60]]),
)

# Not a third place: the same town from far higher up, to look at where houses end and the painted ones begin.
TALL = dict(DENSE, height=62, land="city", boxes=[dict(x=[20, 44], z=[-90, -66], y=[-62, 14], face=0), dict(x=[-70, -40], z=[-60, -40], y=[-62, -30], face=1)],
            ground=[dict(kind="road", corners=rect(-300, -60, 300, -44)), dict(kind="lawn", corners=rect(-30, -140, 10, -100))])  # fmt: skip
