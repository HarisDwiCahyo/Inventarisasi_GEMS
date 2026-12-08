# -*- coding: utf-8 -*-
"""Potong 7 raster bahaya ke AOI BIB, warnai ramp indeks 0-1, ekspor PNG + manifest.
Dijalankan dgn python conda Windows (rasterio 1.4.3). Baca window kecil saja (cepat)."""
import os, sys, json, glob

# --- perbaiki PROJ_LIB kalau pyproj gagal set otomatis ---
for cand in [r"D:\script_conda\env\Library\share\proj",
             r"D:\script_conda\env\share\proj"]:
    if os.path.isdir(cand):
        os.environ.setdefault("PROJ_LIB", cand)
        os.environ.setdefault("PROJ_DATA", cand)
        break

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.warp import transform_bounds, reproject, Resampling, calculate_default_transform
from rasterio.windows import from_bounds as win_from_bounds
from rasterio.transform import from_bounds as tr_from_bounds
import matplotlib
matplotlib.use("Agg")
import matplotlib.cm as cm
from PIL import Image

SRC_DIR = r"F:\KERJA HARIS - CESGS\PROJECT PLN 2026\DATA PLN\DATA IKLIM\Normalisasi Data Fix"
OUT_DIR = r"F:\KERJA HARIS - CESGS\PROJECT GEMS\app_gems\Inventarisasi_GEMS\data\bahaya"
os.makedirs(OUT_DIR, exist_ok=True)

# AOI BIB (gabungan pit+konservasi+pelabuhan) + buffer ~0.03 deg
W, S, E, N = 115.40, -3.87, 115.69, -3.40
DEG_PER_PX = 0.0004  # ~44 m

CRS4326 = CRS.from_epsg(4326)
CRS3395 = CRS.from_epsg(3395)

# key -> (nama file, label, colormap matplotlib)
LAYERS = [
    ("banjir",          "hasil_mosaic_banjir.tif",                 "Banjir",            "Blues"),
    ("banjir_bandang",  "hasil_mosaic_banjir_bandang.tif",         "Banjir bandang",    "GnBu"),
    ("cuaca_ekstrim",   "hasil_mosaic_cuaca_ekstrim.tif",          "Cuaca ekstrem",     "BuPu"),
    ("kebakaran",       "hasil_mosaic_kebakaran_hutan_lahan.tif",  "Kebakaran hutan/lahan", "YlOrRd"),
    ("kekeringan",      "hasil_mosaic_kekeringan.tif",             "Kekeringan",        "YlOrBr"),
    ("longsor",         "hasil_mosaic_longsor.tif",                "Longsor",           "copper_r"),
]

def src_crs_for(key, src):
    # kekeringan sudah geografis WGS84; sisanya World Mercator (EPSG:3395) tp LOCAL_CS
    if key == "kekeringan":
        return CRS4326
    return CRS3395

def proses(key, fname, label, cmap_name):
    path = os.path.join(SRC_DIR, fname)
    with rasterio.open(path) as src:
        scrs = src_crs_for(key, src)
        # bbox AOI (4326) -> CRS sumber
        if scrs == CRS4326:
            sb = (W, S, E, N)
        else:
            sb = transform_bounds(CRS4326, scrs, W, S, E, N, densify_pts=21)
        win = win_from_bounds(sb[0], sb[1], sb[2], sb[3], transform=src.transform)
        win = win.round_offsets().round_lengths()
        # klip window ke dalam raster
        col0 = max(0, int(win.col_off)); row0 = max(0, int(win.row_off))
        col1 = min(src.width,  int(win.col_off + win.width))
        row1 = min(src.height, int(win.row_off + win.height))
        if col1 <= col0 or row1 <= row0:
            print("  [LEWAT] window di luar raster:", key); return None
        from rasterio.windows import Window
        w2 = Window(col0, row0, col1 - col0, row1 - row0)
        arr = src.read(1, window=w2, masked=True).astype("float32")
        wt = src.window_transform(w2)
        nod = src.nodata

    # grid tujuan 4326
    dst_w = max(1, int(round((E - W) / DEG_PER_PX)))
    dst_h = max(1, int(round((N - S) / DEG_PER_PX)))
    dtr = tr_from_bounds(W, S, E, N, dst_w, dst_h)
    dst = np.full((dst_h, dst_w), np.nan, dtype="float32")
    src_arr = np.where(arr.mask, np.nan, arr.data).astype("float32") if np.ma.isMaskedArray(arr) else arr
    reproject(
        source=src_arr, destination=dst,
        src_transform=wt, src_crs=scrs,
        dst_transform=dtr, dst_crs=CRS4326,
        src_nodata=np.nan, dst_nodata=np.nan,
        resampling=Resampling.bilinear,
    )

    # valid = ada data & > 0 (nodata sumber = 0)
    valid = np.isfinite(dst) & (dst > 0.0)
    v = np.clip(np.nan_to_num(dst, nan=0.0), 0.0, 1.0)

    # --- GeoTIFF tergeoreferensi (nilai indeks 0-1 asli, EPSG:4326, LZW) ---
    out_tif = os.path.join(OUT_DIR, "bahaya_" + key + ".tif")
    tif_arr = np.where(valid, dst, 0.0).astype("float32")
    prof = {
        "driver": "GTiff", "height": dst_h, "width": dst_w, "count": 1,
        "dtype": "float32", "crs": CRS4326, "transform": dtr,
        "nodata": 0.0, "compress": "lzw", "predictor": 2,
        "tiled": True, "blockxsize": 256, "blockysize": 256,
    }
    with rasterio.open(out_tif, "w", **prof) as dstds:
        dstds.write(tif_arr, 1)
        dstds.update_tags(1, STANDAR="indeks bahaya ter-normalisasi 0-1", BENCANA=label)
    tif_kb = os.path.getsize(out_tif) / 1024.0

    cmap = matplotlib.colormaps[cmap_name]
    rgba = cmap(v, bytes=True)  # (h,w,4) uint8
    # alpha dari nilai: makin tinggi makin pekat; nodata transparan
    alpha = (120 + 110 * v).astype("uint8")
    rgba[..., 3] = np.where(valid, alpha, 0)

    out_png = os.path.join(OUT_DIR, "bahaya_" + key + ".png")
    Image.fromarray(rgba, "RGBA").save(out_png, optimize=True)
    size_kb = os.path.getsize(out_png) / 1024.0
    frac = float(valid.mean()) * 100.0
    print("  OK %-16s png %5.0f KB  tif %5.0f KB  %4d x %4d  valid %.1f%%"
          % (key, size_kb, tif_kb, dst_w, dst_h, frac))
    return {
        "key": key, "label": label, "cmap": cmap_name,
        "file": "data/bahaya/bahaya_" + key + ".png",
        "geotiff": "data/bahaya/bahaya_" + key + ".tif",
        "bounds": [[S, W], [N, E]],
    }

def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    manifest = []
    for key, fname, label, cmap_name in LAYERS:
        if only and key not in only:
            continue
        print("[*]", key)
        try:
            m = proses(key, fname, label, cmap_name)
            if m: manifest.append(m)
        except Exception as e:
            import traceback; traceback.print_exc()
            print("  [GAGAL]", key, e)
    if not only or len(manifest) == len([1 for k,_,_,_ in LAYERS if (not only or k in only)]):
        # tulis/gabung manifest
        mpath = os.path.join(OUT_DIR, "bahaya.json")
        existing = {}
        if os.path.exists(mpath) and only:
            try:
                for it in json.load(open(mpath, encoding="utf-8")).get("lapisan", []):
                    existing[it["key"]] = it
            except Exception: pass
        for m in manifest:
            existing[m["key"]] = m
        order = [k for k,_,_,_ in LAYERS]
        out = {"deskripsi": "Indeks bahaya ter-normalisasi (0-1), dipotong ke AOI BIB.",
               "aoi_bbox": [W, S, E, N],
               "lapisan": [existing[k] for k in order if k in existing]}
        json.dump(out, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("[manifest]", mpath, "->", len(out["lapisan"]), "lapisan")

if __name__ == "__main__":
    main()
