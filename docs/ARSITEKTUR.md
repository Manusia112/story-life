# Story Life — arsitektur

Satu mesin, banyak dunia. Engine memegang hal-hal yang sama di semua cerita; tiap
cerita memegang aturannya sendiri.

```
story-life/
├── core/                     mesin (tidak tahu apa-apa soal kultivasi)
│   ├── stories.py            daftar dunia, status tersedia/segera, resolver
│   ├── engine.py             metadata save milik mesin (meta.active_story)
│   └── tests/test_engine.py  12 test
│
├── stories/                  satu folder per dunia
│   └── cultivation/          Dunia Kultivasi (M1–M5 selesai)
│       ├── state.py          statistik, root spiritual, ranah, lifespan
│       ├── events.py         20 event berbobot + gating karma/latar/ranah
│       ├── items.py          katalog item, pasar, konsumsi
│       ├── karma.py          karma_baik / karma_jahat tersembunyi
│       ├── game.py           loop aksi, breakthrough, jatah sekte
│       ├── save.py           save.json atomik
│       ├── rng.py            RNG deterministik
│       ├── ui.py             warna, separator, bar terminal
│       ├── web.py            API JSON untuk UI web
│       ├── image_prompts.py  prompt gambar Inggris per event
│       ├── assets/images/    events/ dan backgrounds/ + prompts.json
│       ├── docs/PRD.md       PRD & lore asli
│       ├── tests/            206 test
│       └── PROGRESS.md       riwayat milestone cerita ini
│
├── docs/PRD-kultivasi.md     PRD asli (salinan di level mesin)
├── archive/                  draft awal sebelum restrukturisasi
├── web/                      shell UI (index.html, style.css, app.js)
├── main.py                   CLI: pilih dunia → karakter → loop
├── run_web.py                server lokal
├── tools/export_prompts.py   tulis prompts.json untuk pipeline gambar
└── save.json                 save aktif (dipakai CLI dan web)
```

## Kontrak sebuah cerita

Supaya bisa dimuat engine, sebuah folder `stories/<key>/` wajib menyediakan:

| Modul | Isi minimal |
|---|---|
| `state.py` | `new_character(name, background, rng)` → objek karakter |
| `game.py` | kelas `Game(character, rng, save_path, history, world_year)` dengan `do_action`, `pending_event`, `resolve_event` |
| `save.py` | `build_payload`, `character_from_payload`, `load_game`, `save_game` |
| `rng.py` | RNG dengan seed + counter yang bisa disimpan |
| `ui.py` | `paint`, `separator`, `clear_screen`, `stats_lines` (opsional untuk web) |

Engine hanya mengimpor `core.stories`; ia tidak pernah mengimpor isi cerita secara langsung.
Itu yang membuat cerita kedua bisa ditambahkan tanpa menyentuh mesin.

## Skema save

```json
{
  "player": { "...": "milik cerita" },
  "world":  { "year": 1, "location": "Sekte Azure Cloud" },
  "history": ["[Sistem] ..."],
  "meta": {
    "seed": "...",
    "rng_counter": 12,
    "active_story": "cultivation"
  }
}
```

`meta` dipegang mesin: `active_story` menentukan dunia mana yang dilanjutkan, `seed` +
`rng_counter` memulihkan urutan acak. `player` dan `world` sepenuhnya milik cerita.

## Menambah dunia baru

1. Salin `stories/cultivation/` → `stories/fantasy/`, ganti aturan di `state.py`,
   event di `events.py`, dan prompt di `image_prompts.py`.
2. Daftarkan di `core/stories.py`: isi `module` dan ubah `status` jadi `"available"`.
3. Tambah `stories/fantasy/tests/`.
4. `python3 main.py` — dunia baru langsung muncul di layar pilih dunia.

Tidak ada perubahan di `core/` selain satu entri registry.

## Menjalankan

```bash
python3 main.py                    # CLI: pilih dunia, lalu main
python3 run_web.py                 # web: http://localhost:8000
python3 run_web.py --story cultivation --host 0.0.0.0 --port 8000
python3 -m unittest discover -s . -p "test_*.py" -t .   # 240 test
```
