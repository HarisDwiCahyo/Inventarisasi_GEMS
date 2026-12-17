# Inventarisasi Kejadian Bencana Tambang BIB (GEMS)

Situs statis untuk mencatat kejadian bencana yang merugikan operasi tambang
batu bara **Borneo Indobara (BIB)**, Tanah Bumbu, Kalimantan Selatan. Petugas
memilih zona, menggambar geometri kejadian (titik, garis, atau area), lalu
mengisi dampak operasionalnya. Geometri disimpan GeoJSON, datanya masuk ke
Google Spreadsheet lewat Apps Script. Mode luring + antre + sinkron tetap jalan.

Diturunkan dari aplikasi `Inventarisasi_ITDC`; mesin peta/formulir/sinkron sama,
substansinya diganti untuk tambang.

## Tiga zona

| Zona | Geometri | Bahaya utama |
|---|---|---|
| **Pit Tambang BIB** | batas pit asli (shapefile, 14 poligon digabung) | genangan/banjir pit, longsor lereng/highwall |
| **Wilayah Konservasi (Hutan)** | *perkiraan* — peta terpusat ke batas konsesi | kebakaran lahan/hutan |
| **Pelabuhan Bunati** | *perkiraan* — pesisir Desa Bunati, Kec. Angsana | gelombang tinggi/badai, rob/pasang |

> Lokasi konservasi & pelabuhan **belum diverifikasi** (ditandai "lokasi
> perkiraan"). Gambar kejadian langsung di peta; perbarui `data/kawasan.json`
> kalau sudah dapat shapefile/koordinat resmi.

## Jenis bencana & dampak

Jenis mengikuti pembagian SPK 2 / IFRS S2 (akut vs kronis), disesuaikan tambang:
genangan pit, banjir jalan angkut, longsor lereng/highwall, hujan ekstrem,
gelombang & rob pelabuhan, kebakaran, kekeringan, amblesan. Parameter fisik:
kedalaman genangan (cm), volume longsor (m³), tinggi gelombang (m), panjang &
luas terdampak. Dampak operasional: downtime (jam), tonase tertunda (ton),
alat terjebak, jalan angkut putus, dewatering, pengapalan tertunda, dll.

## Isi folder

```
index.html              halaman utama
assets/app.js           seluruh logika peta, formulir, sinkron
assets/config.js        URL Apps Script (isi setelah deploy)  <- yang perlu diisi
assets/style.css        tampilan
data/kawasan.json       3 zona: pit (batas asli), konservasi, pelabuhan
data/sarana.geojson     sarana tambang: sump, settling pond, disposal, dll
data/hauling.geojson    jalan hauling BIB per phase (dari 04_Data/jalan_hauling.shp)
data/hotspot.geojson    titik hotspot kebakaran Agu–Sep 2026
data/reklamasi.geojson  poligon reklamasi kumulatif (Jamrek Q4 Okt 2026 R2, 162 poligon)
data/bahaya/            6 lapisan bahaya iklim (indeks 0-1) dipotong ke AOI BIB
                          bahaya_<jenis>.png  overlay berwarna (dipakai app)
                          bahaya_<jenis>.tif  GeoTIFF EPSG:4326 nilai asli (QGIS)
                          bahaya.json          manifest: label, warna, bounds
tools/proses_bahaya.py  skrip clip+warnai dari mosaik nasional -> data/bahaya/
apps-script/Code.gs      backend spreadsheet, siap tempel
vendor/                 Leaflet 1.9.4 + SheetJS (lokal, tanpa CDN)
```

App ini **murni statis** (cukup GitHub Pages) — tidak punya robot sendiri.
Citra Sentinel-2 di-"get" dari app `Api_GEMS` yang sudah live, jadi
robot GEE + Secret cukup satu di sana.

## Menjalankan (lokal)

Harus lewat HTTP, bukan klik berkas (`file://` memblokir `fetch`).

```bash
cd Inventarisasi_Bencana_GEMS
python -m http.server 8777
# buka http://localhost:8777
```

## Lapisan peta

Urutan tumpukan: **basemap → citra Sentinel-2 → data vektor**.

- **Basemap** (pilih salah satu): Citra satelit (Esri), Peta jalan (OSM), Topografi.
- **Citra Sentinel-2 (konsesi)** — *lapisan data* yang bisa di-hide/tampil
  (bukan basemap). Komposit terbaru (awan <30%), hanya menutup area konsesi,
  di-"get" dari app `Api_GEMS` (lihat `URL_SENTINEL` di `config.js`).
- **Batas pit / konsesi**, **Sarana tambang** (sump, settling pond, disposal,
  stockpile, embung, pompa — berwarna per jenis), **Jalan hauling**, **Titik Hotspot**, **Area reklamasi** — masing-masing
  centang sendiri. Sarana & jalan dimuat saat dinyalakan agar app ringan.
- **Bahaya iklim (indeks 0–1)** — 6 lapisan raster bahaya (banjir, banjir
  bandang, cuaca ekstrem, kebakaran hutan/lahan, kekeringan, longsor),
  masing-masing bisa di-on/off-kan + satu slider ketebalan. Warna makin pekat =
  indeks makin tinggi (lihat skala di panel). Ditumpuk di pane `bahaya`
  (z-index 390): di atas citra, di bawah data vektor & gambar kejadian.

### Lapisan bahaya iklim — asal data & cara perbarui

Sumbernya mosaik indeks bahaya **nasional** (ter-normalisasi 0–1, resolusi
100 m, World Mercator; sebagian ~5 km). File aslinya ±3,8 GB/berkas (total
~19 GB) — **tidak mungkin masuk GitHub**. `tools/proses_bahaya.py` memotongnya
ke AOI BIB (gabungan 3 zona + buffer), reproyeksi ke EPSG:4326, mewarnai ramp
0–1, lalu mengekspor pasangan kecil per bahaya ke `data/bahaya/`:

- `bahaya_<jenis>.png` — overlay berwarna RGBA (ratusan KB) yang dipakai app.
- `bahaya_<jenis>.tif` — GeoTIFF EPSG:4326 berisi **nilai indeks asli**
  (bukan warna), untuk dibuka di QGIS/ArcGIS. Georeferensi penuh.
- `bahaya.json` — manifest (label, colormap, `bounds [[S,W],[N,E]]`).

> Catatan spasial: PNG overlay tetap akurat di peta karena Leaflet menaruhnya
> pada `bounds` dari manifest (`L.imageOverlay`). Untuk analisis GIS, pakai
> `.tif` yang menyimpan koordinat & nilai indeks asli.

Memperbarui (butuh python + rasterio; set `SRC_DIR`/`OUT_DIR` di skrip):

```bash
python tools/proses_bahaya.py            # semua 7 bahaya
python tools/proses_bahaya.py banjir     # satu bahaya saja
```

## Menyambungkan ke Google Spreadsheet

1. Buat spreadsheet baru, misal "Inventarisasi Bencana BIB".
2. **Extensions > Apps Script**, tempel `apps-script/Code.gs`, simpan.
3. **Deploy > New deployment > Web app** — Execute as: **Me**, Who has access: **Anyone**.
4. Salin URL berakhiran `/exec`, isi di `assets/config.js` (`URL_APPS_SCRIPT`)
   atau lewat tombol **Pengaturan** di situs. Sheet `Kejadian` dibuat otomatis.

Kolom sheet mengikuti `HEADERS` di `Code.gs`; menambah kolom cukup menambahnya di
situ (kolom lama tidak bergeser). Prefix kode per zona: `PIT-`, `KON-`, `PEL-`.

## Citra Sentinel-2 (tanpa robot sendiri)

App ini tidak menjalankan GEE. Ia hanya `fetch` berkas `map_id.json` dari app
`Api_GEMS` yang sudah live di GitHub Pages — robot di sana menyegarkan
tile tiap 2 jam. GitHub Pages mengirim `Access-Control-Allow-Origin: *`, jadi
fetch lintas-situs diizinkan. Ganti sumbernya di `assets/config.js`:

```js
URL_SENTINEL: "https://harisdwicahyo.github.io/Api_GEMS/map_id.json",
```

## Memperbarui data spasial

- `data/kawasan.json` — koreksi lokasi konservasi/pelabuhan di sini kalau sudah
  dapat shapefile/koordinat resmi.
- `data/sarana.geojson` — dibuat dari shapefile BIB (UTM Zona 50S → WGS84).
- `data/hauling.geojson` — dari `04_Data/jalan_hauling.shp` (9 ruas: Phase 1, 2A,
  2B, 4, 5, 7 + 3 penghubung; kolom `nama`, `panjang_km`).
- `data/hotspot.geojson` — salinan `04_Data/Hotspot_Kebakaran_BIB_Agu-Sep2026.geojson`
  (dibuat `Code/hotspot_ke_geojson.py`).
- `data/reklamasi.geojson` — dari `04_Data/Reklamasi/Kumulatif_Jamrek_Q4_Oktober_2026_R2.shp`
  (geometri diperbaiki + disederhanakan 1 m; `keberhasilan_pct` 0 dianggap tidak dicatat;
  `jumlah_tanaman` dibersihkan dari titik ribuan; 2 poligon bertahun 0 diisi 2026 dari nama lokasi).
