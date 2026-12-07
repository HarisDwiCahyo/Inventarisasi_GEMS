/* ------------------------------------------------------------------
   Konfigurasi situs. Ubah berkas ini setelah Apps Script di-deploy,
   supaya semua pengguna langsung tersambung tanpa mengisi manual.
   ------------------------------------------------------------------ */
window.KONFIG = {
  // URL Web App Apps Script, berakhiran /exec. Isi SETELAH kamu deploy
  // Code.gs (apps-script/Code.gs) ke spreadsheet BIB sendiri. Kosong = data
  // hanya tersimpan di browser sampai URL diisi (lewat sini atau menu Pengaturan).
  URL_APPS_SCRIPT: "https://script.google.com/macros/s/AKfycbyfh8av09-hzrvIZP0pcNe0v_bUKg1mL_e9XiwxzEHQpTqlB1cyog9MZwgYdlEvIKbX/exec",

  // Sumber citra Sentinel-2: di-"get" dari app Sentinel yang sudah live
  // (satu robot GitHub Actions untuk semua app). GitHub Pages mengirim
  // Access-Control-Allow-Origin: * sehingga fetch lintas-situs diizinkan.
  URL_SENTINEL: "https://harisdwicahyo.github.io/Api_GEMS/map_id.json",

  // Nama yang otomatis mengisi kolom "Pencatat" pada formulir.
  PENCATAT_BAWAAN: "",

  // Muat data dari spreadsheet setiap kali kawasan dibuka.
  MUAT_OTOMATIS: true
};
