#!/usr/bin/env python3
"""Save listing photos into incoming/<VIN>/ already shrunk (max 1600 px long side, JPEG quality 82, rotated upright).
Usage:
  python3 save_photos.py <VIN> <photo> [<photo> ...]   # adds each as the next N.jpg, prints the saved repo paths
  python3 save_photos.py --shrink-existing <VIN>      # shrink that car's existing incoming/<VIN>/N.jpg files in place
Duplicates (same original bytes as a photo already saved for this VIN) are skipped and reported.
Add the printed paths to vehicles.json 'photos' in the order you want; publish with build.py --deploy as usual."""
import hashlib, json, os, re, sys
from PIL import Image, ImageOps
ROOT = os.path.dirname(os.path.abspath(__file__))
def shrink(src, dst):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); im.thumbnail((1600, 1600))
    tmp = dst + ".tmp"; im.save(tmp, "JPEG", quality=82, optimize=True); os.replace(tmp, dst)
def sha(p): return hashlib.sha1(open(p, "rb").read()).hexdigest()
def manifest(d):
    m = os.path.join(d, "originals.sha1.json")
    return m, (json.load(open(m)) if os.path.exists(m) else {})
def save(vin, d, m, mf, srcs):
    os.makedirs(d, exist_ok=True)
    nums = [int(x.group(1)) for f in os.listdir(d) if (x := re.fullmatch(r"(\d+)\.jpg", f))]
    n = max(nums, default=0)
    for s in srcs:
        h = sha(s)
        if h in mf: print(f"DUP   {s} == {mf[h]}"); continue
        n += 1; name = f"{n}.jpg"; shrink(s, os.path.join(d, name)); mf[h] = f"incoming/{vin}/{name}"
        print(f"incoming/{vin}/{name}")
    json.dump(mf, open(m, "w"), indent=0)
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == "--shrink-existing":
        vin = a[1]; d = os.path.join(ROOT, "incoming", vin); m, mf = manifest(d)
        for f in sorted(os.listdir(d), key=lambda x: (len(x), x)):
            if not re.fullmatch(r"\d+\.jpg", f): continue
            p = os.path.join(d, f); h = sha(p)
            if h not in mf and not mf.get("_shrunk_" + f): mf[h] = f"incoming/{vin}/{f}"
            shrink(p, p); mf["_shrunk_" + f] = True
        json.dump(mf, open(m, "w"), indent=0); print("shrunk", vin)
    else:
        vin = a[0]
        if not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", vin): sys.exit("first arg must be the 17-char VIN")
        d = os.path.join(ROOT, "incoming", vin); m, mf = manifest(d); save(vin, d, m, mf, a[1:])
