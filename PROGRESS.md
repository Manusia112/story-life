# PROGRESS — Story Life (mesin)

## Status: restrukturisasi selesai (240 test hijau)

Lokasi: `/root/projects/story-life`
CLI: `python3 main.py --new`
Web: `python3 run_web.py` → `http://localhost:8000`

## Riwayat besar

| Tahap | Isi | Bukti |
|---|---|---|
| M1 | Fondasi Kultivasi: state, ranah, event, autosave JSON, CLI | 60 test |
| M2 | Sistem waktu & ranah, meditasi per root, aksi bebas, gate breakthrough, 14 event berbobot, UI berwarna | 86 test |
| M3 | Inventaris, konsumsi pil, pasar, loot event, jatah sekte | 133 test |
| M4 | `image_prompt` 20 event, folder aset, karma tersembunyi ala Er Gen | 172 test |
| M5 | UI web lokal mobile-first (`http.server` + API JSON), fallback gambar | 206 test |
| **Restrukturisasi** | `story-life` dengan `core/` + `stories/cultivation/`, world selector | **240 test** |

## Yang berubah di restrukturisasi

1. **`core/` baru** — `stories.py` (registry 3 dunia + resolver) dan `engine.py`
   (metadata `meta.active_story`). Mesin tidak mengimpor isi cerita; semua fungsi engine
   menerima modul `save` cerita sebagai parameter.
2. **`stories/cultivation/`** — seluruh kode, event, item, karma, aset, test, PRD, dan
   PROGRESS Kultivasi dipindah ke sini. Import diubah dari `xianxia.*` menjadi
   `stories.cultivation.*`.
3. **World selector** di `main.py` dan `--story` di `run_web.py`. Pilihan disimpan di
   `meta.active_story`; dunia "Segera" jatuh ke Kultivasi tanpa crash.
4. **Path aset dipisah** — `web/` milik mesin (shell UI), `assets/` milik cerita.
   `stories/cultivation/web.py` sekarang menunjuk `stories/cultivation/assets/images/`.
5. **`archive/`** — README & PROGRESS draft awal (sebelum ada sistem ranah) disimpan
   sebagai jejak, tidak mencampuri dokumen aktif.

## Uji nyata setelah restrukturisasi

1. `python3 -m unittest discover -s . -p "test_*.py" -t .` → **240 test OK**.
2. `python3 main.py --new` dengan input `1 / Wu Jing / 1 / 1 / 0`:
   layar pilih dunia tampil, Kultivasi jalan, `meta.active_story = "cultivation"`.
3. Memilih `2` (Fantasi): muncul `[Sistem] Fantasi belum dibuka. Untuk sekarang kau
   memasuki Kultivasi.` dan save tetap `cultivation`.
4. Resume tanpa `--new`: layar pilih dunia **tidak** muncul (0 kemunculan), langsung
   ke karakter Wu Jing.
5. `/api/state` dari web tetap 200 setelah path aset diubah.

## Test per bagian

| Bagian | File | Jumlah |
|---|---|---|
| Mesin | `core/tests/test_engine.py` | 12 |
| Kultivasi — state | `stories/cultivation/tests/test_state.py` | ranah, lifespan, root, penuaan |
| Kultivasi — event | `test_events.py` | pool berbobot, gating, resolve |
| Kultivasi — item | `test_items.py` | katalog, konsumsi, pasar, loot |
| Kultivasi — karma | `test_karma.py` | hidden_stats, tag moral, ambang |
| Kultivasi — prompt | `test_image_prompts.py` | prompt per event, folder aset |
| Kultivasi — game | `test_game.py` | aksi, breakthrough, jatah, autosave |
| Kultivasi — save | `test_save.py` | skema save, tulis atomik |
| Kultivasi — CLI | `test_cli.py` | 23 test termasuk world selector |
| Kultivasi — web | `test_web.py` | 34 test API + static + karma tidak bocor |

## Berikutnya

1. **M6 — Render gambar** untuk `stories/cultivation/assets/images/` dari prompt yang
   sudah ada.
2. Bungkus jadi APK.
3. Dunia Fantasi / Cosmic Horror (isi `module` di `core/stories.py`).
4. Fase Roh & Fase Abadi untuk Kultivasi.
