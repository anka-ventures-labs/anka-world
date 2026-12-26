"""Paint read from photographs, a help for the eye and no more: half of the references turned out to be no white at all (see README.md). The middle of a patch of paint over the middle of a patch of something white or grey beside it in the same light, in linear light.
PAINTS: name: (picture, patch of paint, patch of reference, what the reference reflects)."""
import sys, os, numpy as np, cv2
W = os.environ["WORK"]
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
def patch(f, b): im = cv2.imread(f)[b[1]:b[3], b[0]:b[2]].reshape(-1, 3)[:, ::-1] / 255.; return np.median(lin(im), 0)
PAINTS = {
 "Summer Yellow": (W + "/im/studf.png", (680, 420, 760, 460), (760, 172, 860, 180), .84),
 "Summer Yellow, street": (W + "/im/autumn.png", (720, 960, 800, 1040), (770, 722, 850, 732), .84),
 "Rose Pink": (W + "/im/pink.png", (700, 380, 780, 440), (165, 555, 300, 560), .84),
 "Urban Mint": (W + "/im/mint.png", (620, 400, 900, 440), (1712, 690, 1770, 720), .78),
 "Urban Mint, shaded": (W + "/im/rear.png", (1230, 720, 1330, 800), (1262, 250, 1266, 254), .5),
 "Zenith Grey": (W + "/im/anta.png", (560, 700, 760, 780), (1520, 940, 1530, 950), .78),
 "Solar Ruby": (W + "/im/side.png", (700, 610, 900, 640), (1360, 480, 1390, 486), .8),
 "Solar Ruby, hall": (W + "/im/red.png", (330, 330, 440, 400), (715, 45, 735, 60), .84),
 "Sky Blue": (W + "/web/c67ad_02.jpeg", (430, 355, 600, 385), (545, 510, 560, 520), .84),
}
if __name__ == "__main__":
    for n, (f, a, b, k) in PAINTS.items():
        p, r = patch(f, a), patch(f, b); c = p / r * k; g = p / r.mean() * k; h = lambda q: "#%02x%02x%02x" % tuple(int(round(float(v) * 255)) for v in enc(np.clip(q, 0, 1)))
        print(f"{n:24} as seen {h(p)} reference {h(r)} -> pigment {h(c)} without colour balance {h(g)}")
