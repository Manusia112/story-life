# Godot Spike — hasil dan bukti

Percobaan terbatas: memindahkan **mesin aturan + satu layar** game teks ke Godot 4.2,
untuk memutuskan apakah port penuh layak. Bukan port penuh.

Game Python di `stories/cultivation/` **tidak diubah sama sekali**.

## Ringkasan keputusan

| Kriteria | Hasil |
|---|---|
| APK terbangun | ✅ 24 MB, debug-signed, arm64 |
| APK berisi data & font | ✅ 20 event + 3 font ikut (diverifikasi dari dalam APK) |
| Test headless | ✅ 92 checks PASS |
| Kesesuaian dengan Python | ✅ 27/27 kasus cocok |
| Satu kehidupan sampai mati | ✅ lulus, disimulasikan 40 kehidupan |
| Simpan/muat + anti-rusak | ✅ lulus |
| APK dari GitHub Actions | ✅ run 46112516534 hijau, artifact 24.4 MB |
| Terpasang di perangkat | ⏳ menunggu kamu (APK sudah di /sdcard/Download) |

## Angka nyata

- **Godot**: 4.2.stable.official.46dc27791
- **Ukuran APK**: 24 MB (libgodot_android.so 62.7 MB tak terkompresi, arm64 saja)
- **Waktu export lokal**: sekitar 40 detik di HP (llvmpipe, bukan angka HP-mu)
- **Waktu startup**: belum diukur di perangkat. Yang bisa diukur di sini hanya waktu
  boot scene di headless (~0.4 s), angka itu **tidak mewakili HP**.
- **Ukuran konten**: `events.json` 14.6 KB untuk 20 event
- **Baris GDScript**: `rules.gd` 300, `main.gd` 400, `rng.gd` 60, `strings.gd` 60

## Yang berhasil

1. **Konten pindah tanpa ditulis ulang.** `data/events.json` diekspor langsung dari
   `EVENT_POOL` Python — teks, bobot, syarat, dan efek identik. Tidak ada retype.
2. **Mesin aturan GDScript cocok dengan Python.** 27 kasus ("keadaan awal + pilihan →
   keadaan akhir") diekspor dari Python lewat `tools/export_parity_cases.py`, lalu
   dijalankan ulang di GDScript. **27/27 cocok**, termasuk tabel lifespan per ranah,
   gain meditasi per grade root, penuaan melewati batas, 10 pasang efek pilihan, dan
   4 kombinasi gating event.
3. **Save tahan rusak.** Save korup → `load_game()` mengembalikan Dictionary kosong →
   scene memulai kehidupan baru. Diuji dua kali: langsung di engine, dan dengan
   mem-boot scene baru di atas file rusak.
4. **UI satu layar jalan.** Terverifikasi dari frame PNG sungguhan (llvmpipe + Xvfb),
   bukan dari klaim: bar Health/Qi/Sanity berwarna dengan angka, panel prosa, dua tombol
   pilihan, tombol primer emas "Umur +1".
5. **Workflow CI menulis APK** dan memverifikasi isinya sebelum upload.

## Bug nyata yang ditemukan (dan diperbaiki)

1. **Font tidak ikut ke APK.** Ekspor pertama hanya membawa `fonts/*.ttf.import`
   (metadata 162 byte), bukan font 3.6 MB. Di HP teks akan kosong. Penyebabnya importer
   Godot mengubah `.ttf` jadi resource ter-import dan `include_filter` tidak menangkap
   byte aslinya. Diperbaiki: font diganti ekstensi `.dat` + `include_filter="fonts/*.dat"`.
   Diverifikasi dengan membaca isi APK: sekarang ada `prose.dat`, `ui.dat`, `ui_bold.dat`.
2. **Prosa event tidak pernah tampil.** Hanya pertanyaan "Apa yang kau lakukan?" yang
   muncul; `text` event tidak pernah di-append. Ketahuan dari screenshot, bukan dari test.
3. **`_append_story` tidak dipanggil di jalur event** — sama seperti di atas, diperbaiki
   dengan `_append_story(str(current_event.get("text", "")))`.
4. **Tombol lanjut tidak dibedakan**; sekarang jadi tombol primer emas.

## Yang gagal / belum dibuktikan (jujur)

- **APK belum terpasang di Poco X6 Pro.** Mesin ini tidak punya akses ke HP-mu. Semua
  klaim "tanpa crash" di atas hanya untuk headless dan Xvfb, bukan perangkat.
  APK siap pasang: `/sdcard/Download/StoryLife-godot-spike-v0.1.apk` (24 MB).
- **Waktu startup di HP belum diukur.** Angka headless tidak boleh dipakai.
- **FPS tidak relevan** untuk game ini (UI statis), tapi scroll RichTextLabel di HP
  belum diuji.
- **Keseimbangan permainan**: playthrough otomatis yang selalu memilih opsi pertama mati
  di umur 17. Simulasi 40 kehidupan dengan pilihan bergilir memberi median umur 67
  (min 43, maks 83, 0 dari 40 mati sebelum 30). Jadi bukan mesinnya yang salah, tapi
  pemain yang selalu memilih opsi paling nekat memang mati cepat — ini perilaku desain
  yang perlu diputuskan, bukan bug.

## Estimasi port penuh

| Bagian | Perkiraan | Catatan |
|---|---|---|
| Mesin aturan | **sudah 60% selesai** di spike | karma, item, pasar, breakthrough, jatah sekte belum |
| Konten | ~1 jam | eksportir JSON sudah ada, tinggal jalankan |
| UI (5 layar: utama, tas, pasar, status, mati) | 2–3 hari | spike membuktikan pola container + theme jalan |
| Test | 1 hari | pola headless sudah terbukti; 240 test Python jadi spesifikasi |
| **Total** | **±1 minggu** untuk setara M1–M5 | asumsi saya mengerjakan, bukan tim |

## Risiko

1. **Iklan / IAP.** Godot punya plugin AdMob komunitas dan Play Billing, tapi kualitasnya
   di bawah SDK native Android. Ini risiko monetisasi paling nyata dan **belum saya uji**.
2. **Ukuran.** 24 MB untuk satu layar; dengan semua layar + gambar + audio mungkin
   50–70 MB. Kamu bilang ukuran bukan masalah, jadi ini catatan, bukan penghalang.
3. **Font.** Sekarang pakai FreeSerif/FreeSans (GPL + font exception). Untuk rilis
   komersial sebaiknya ganti ke font berlisensi OFL (mis. Merriweather, Inter) yang juga
   ringan dan lebih sesuai desain web.
4. **iOS.** Godot bisa ekspor iOS tapi butuh Mac. Kalau rencanamu hanya Android, aman.
5. **Ukuran tim.** Semua ini satu orang. Godot menambah satu bahasa (GDScript) ke yang
   sudah kamu punya (Python). Kalau port penuh ditinggalkan di tengah, kamu punya dua
   basis kode yang tidak sinkron.

## Rekomendasi

**Lanjut, dengan satu syarat:** pasang APK ini di Poco X6 Pro dulu, mainkan satu
kehidupan sampai mati, dan ukur waktu startup. Kalau startup terasa lambat atau ada
crash, **berhenti** dan kembali ke rencana native Kotlin — karena masalah yang sama akan
muncul di port penuh, hanya lebih mahal untuk diperbaiki.

Kalau APK ini terasa mulus, port penuh layak: mesin aturannya sudah terbukti cocok
dengan Python (27/27), dan itu bagian yang paling mahal untuk ditulis ulang.

Yang **tidak** saya sarankan: memakai spike ini sebagai produk. Karma, item, pasar, dan
breakthrough belum ada; memasukkannya butuh kerja nyata, bukan sekadar menyalin file.

## Cara menjalankan ulang

```bash
# test aturan (tanpa layar)
godot --headless --path godot_spike --script res://test/test_rules.gd

# kesesuaian dengan Python
python3 tools/export_parity_cases.py
godot --headless --path godot_spike --script res://test/test_parity.gd

# satu kehidupan penuh + simpan/muat
godot --path godot_spike --script res://test/test_playthrough.gd

# tangkap frame UI ke PNG (butuh Xvfb)
Xvfb :99 -screen 0 720x1280x24 &
DISPLAY=:99 godot --path godot_spike --script res://test/capture.gd

# APK
godot --path godot_spike --export-debug "Android" build/godot-spike.apk
```

CI: push ke `main` menyentuh `godot_spike/**` → artifact `godot-spike-apk`.
