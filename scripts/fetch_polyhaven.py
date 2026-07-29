#!/usr/bin/env python3
"""
Fetch the CC0 image assets the Cycles scene needs from Poly Haven.

  python3 scripts/fetch_polyhaven.py

HDRIs land in assets/hdri/, PBR texture sets in assets/textures/<name>/.
Everything here is CC0 — usable commercially with no attribution required.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.polyhaven.com"

HDRIS = {
    # golden hour with real cloud structure — the light the film is graded for
    "kloppenheim_06_puresky": "4k",
    # cool misty morning
    "kloofendal_misty_morning_puresky": "4k",
    # dusk, for the blue-hour shot
    "evening_road_01_puresky": "4k",
}

# name -> the maps we actually wire up
# Poly Haven's map keys are capitalised for the colour/scalar maps.
TEXTURES = {
    "forest_ground_04": ("Diffuse", "nor_gl", "Rough", "Displacement", "AO"),
    "wood_floor_deck": ("Diffuse", "nor_gl", "Rough"),
    "concrete_wall_006": ("Diffuse", "nor_gl", "Rough"),
    "rust_coarse_01": ("Diffuse", "nor_gl", "Rough"),
    "gravel": ("Diffuse", "nor_gl", "Rough", "Displacement"),
    "brown_planks_05": ("Diffuse", "nor_gl", "Rough"),
}
TEX_RES = "4k"


def curl_json(url):
    out = subprocess.run(["curl", "-sSL", url], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1024:
        print(f"  = {os.path.basename(dest)}")
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    subprocess.run(["curl", "-sSL", "-o", dest, url], check=True)
    print(f"  + {os.path.basename(dest)} ({os.path.getsize(dest) // 1024} KB)")


def pick(node, res, prefer="jpg"):
    """Poly Haven nests as {map: {res: {fmt: {url}}}} — take the res we asked
    for, preferring exr/jpg over png for size."""
    if res not in node:
        res = sorted(node)[0]
    fmts = node[res]
    for fmt in (prefer, "jpg", "png", "exr"):
        if fmt in fmts:
            return fmts[fmt]["url"], fmt
    fmt = sorted(fmts)[0]
    return fmts[fmt]["url"], fmt


def main():
    for name, res in HDRIS.items():
        print(f"HDRI {name}")
        files = curl_json(f"{API}/files/{name}")
        url, fmt = pick(files["hdri"], res, prefer="exr")
        download(url, os.path.join(ROOT, "assets", "hdri", f"{name}.{fmt}"))

    for name, maps in TEXTURES.items():
        print(f"TEX  {name}")
        files = curl_json(f"{API}/files/{name}")
        for m in maps:
            if m not in files:
                print(f"  ! no {m} map")
                continue
            url, fmt = pick(files[m], TEX_RES)
            m = m.lower()
            download(url, os.path.join(ROOT, "assets", "textures", name, f"{m}.{fmt}"))


if __name__ == "__main__":
    sys.exit(main())
