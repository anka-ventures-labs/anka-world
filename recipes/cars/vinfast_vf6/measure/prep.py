"""prep.py FOLDER: working copies of the photographs, 3000 px wide at most, as small/VIEW.jpg and small.json in the current folder. FOLDER holds the
originals under any names that contain the ones below; photographs.json says where each comes from."""
import json, sys
from pathlib import Path
from PIL import Image, ImageOps
NAMES = dict(front="P0501754", fl="P0501758", right="P0501762", fr="P0501770", rear="P0501775", fl4="20250910033815_Vinfast_VF6_Front_Quarter", g68="DSC_8468", g77="DSC_8477", g572="DSC_8572", g575="DSC_8575", g577="DSC_8577", han="VF_6_in_Hanoi_01", red="red_electric_Suv")
files = [f for f in Path(sys.argv[1]).rglob("*.jpg")]; out = {}; Path("small").mkdir(exist_ok=True)
for view, name in NAMES.items():
    im = ImageOps.exif_transpose(Image.open(next(f for f in files if name in f.name))).convert("RGB")
    if im.width > 3000: im = im.resize((3000, round(3000 * im.height / im.width)), Image.LANCZOS)
    im.save(f"small/{view}.jpg", quality=93); out[view] = dict(size=im.size)
Path("small.json").write_text(json.dumps(out))
