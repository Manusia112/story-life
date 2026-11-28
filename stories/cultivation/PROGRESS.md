# PROGRESS — Xianxia Life Simulator

## Status: M5 selesai (206 test hijau)

Lokasi: `/root/projects/xianxia_life`
CLI: `python3 main.py --new`
Web: `python3 run_web.py` lalu buka `http://localhost:8000`

## Yang dikerjakan di M5 — UI Web Lokal (mobile-friendly)

| Permintaan | Bukti nyata |
|---|---|
| Server lokal pakai http.server bawaan | `xianxia/web.py`, tanpa Flask; `run_web.py` |
| HTML/CSS/JS mobile-first | `web/index.html`, `web/style.css`, `web/app.js` |
| Gaya BitLife/Manhua: gelap elegan, tombol besar | screenshot: 87–97% piksel gelap; tombol dock 94x58 px |
| Flexbox/Grid | grid stat 2 kolom, dock grid 4 kolom, stage flex column |
| Google Fonts Merriweather + Inter | terverifikasi: hero = Merriweather, body = Inter |
| Endpoint /api/state, /api/action, /api/age-up | + /api/new, /api/event, /api/breakthrough, /api/bag/use, /api/market/buy |
| Status di atas: Health merah, Qi biru, Sanity ungu | warna terukur `#e2493f`, `#3f8ce2`, `#9b5de5`; bar terisi sesuai nilai |
| Log cerita scroll di tengah | `.log` overflow-y auto, tinggi 335 px di viewport 412x915 |
| Tombol bawah: Meditasi, Aksi Bebas, Umur+, Buka Tas | 4 tombol dock, diuji lewat klik browser sungguhan |
| Area gambar + fallback placeholder | `<img id="art-img">` + `.art-fallback` gradient; `onerror` jatuh ke gradient |
| README cara jalan di browser HP | README bagian "Versi Web (browser HP)" |

## Uji nyata di browser (bukan klaim)

Viewport 412x915 (ukuran HP), Chrome via CDP:

1. Halaman termuat, 4 tombol dock terdeteksi: `☯Meditasi, ✦Aksi Bebas, ⏶Umur+, ◈Buka Tas`.
2. Klik Meditasi → Qi 0 → 10, Sanity 100 → 96, log bertambah.
3. Umur+ berulang → event "pedang berkarat" muncul dengan 2 pilihan.
4. Pilih "Ambil pedang itu" → `+2 Strength. -3 Sanity.` dan `Kau mendapatkan: Pedang Berkarat.`
5. Buka Tas → menampilkan Akar Jiwa Beku & Pedang Berkarat sebagai "tidak bisa dikonsumsi".
6. Aksi Bebas → Pasar → beli Pil Qi: Batu 20 → 0, tas berisi Pil Qi.
7. Konsumsi Pil Qi: Qi 0 → 50, tas kosong, panel tertutup.

## Bug yang ditemukan dan diperbaiki saat M5

1. **Prosa event tidak terlihat** — log hanya 128 px sementara prosa 164 px, jadi cerita
   terdorong keluar layar. Diperbaiki: area gambar mengecil saat ada pilihan
   (`body.has-choices`), log dapat tinggi minimum, dan prosa event terakhir di-scroll ke atas.
   Sekarang 218 px prosa terlihat penuh dari 218 px.
2. **Prosa dan pilihan tidak cocok** — log men-scroll ke prosa *pertama*, bukan yang terbaru,
   sehingga cerita lama tampil dengan tombol event baru. Diperbaiki dengan memilih `.entry-prose`
   terakhir dan membatasi transkrip (7 baris saat ada pilihan).
3. **Tab event reset ke about:blank** — bukan bug aplikasi, efek samping emulasi viewport;
   dicatat supaya tidak salah diagnosis.
4. **Format Sanity tidak konsisten** — tampil `98` sementara Health/Qi `x/y`. Sekarang `98/100`.
5. **Caption area gambar terpotong** oleh log. Sekarang caption hanya tampil saat tidak ada
   event, dan dibatasi tinggi + overflow hidden.
6. **Pembelian menutup panel pasar** dan berpindah ke Tas. Sekarang tetap di Pasar agar bisa
   beli beberapa item sekaligus.
7. **Server menyajikan state basi** — `Session.load()` meng-cache Game di memori sehingga
   perubahan `save.json` dari CLI tidak terbaca. Sekarang memakai hash isi file dan memuat
   ulang saat berubah; tulisan server sendiri tidak memicu reload.
8. **`/api/state` tidak pernah memanggil `load()`** — akibatnya cache hash tidak berlaku di
   jalur GET. Ditambahkan, dan dikunci dengan test.

## Test per modul

| File | Isi |
|---|---|
| `tests/test_state.py` | ranah, lifespan, root, penuaan |
| `tests/test_events.py` | pool berbobot, gating, resolve pilihan |
| `tests/test_items.py` | katalog, konsumsi, beli, loot |
| `tests/test_karma.py` | hidden_stats, tag moral, ambang, efek karma |
| `tests/test_image_prompts.py` | prompt per event, folder aset, prompts.json |
| `tests/test_game.py` | aksi, gate breakthrough, jatah sekte, karma, autosave |
| `tests/test_save.py` | kontrak save schema, tulis atomik |
| `tests/test_cli.py` | 18 test end-to-end subprocess |
| `tests/test_web.py` | 34 test: static, API, media 404, karma tidak bocor, reload eksternal |

## Belum ada (kandidat M6)

- Render PNG dari prompt event (butuh generator gambar).
- Bungkus jadi APK.
- Fase Roh (Void Refinement, Body Integration, Mahayana) dan Fase Abadi.
- Menjual item di pasar.
- NPC, jurus, pertarungan.
