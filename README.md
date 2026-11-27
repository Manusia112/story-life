# Xianxia Life Simulator

Text-based life simulator / RPG bertema kultivasi xianxia. Python standard library saja,
autosave JSON setelah setiap aksi. Dirancang untuk dijalankan di Termux (Android).

## Jalankan

```bash
cd ~/projects/xianxia_life
python3 main.py --new     # mulai kehidupan baru
python3 main.py           # lanjutkan dari save.json
```

Simpan di lokasi lain (untuk uji coba):

```bash
XIANXIA_SAVE=/tmp/coba.json python3 main.py --new
```

## Test

```bash
python3 -m unittest discover -s tests -t .
```

60 test, tanpa dependensi eksternal.

## Struktur

```
main.py            CLI: tampilan, menu, input, autosave
xianxia/rng.py     RNG deterministik (seed + counter, bisa disimpan/dipulihkan)
xianxia/state.py   Statistik, root spiritual, ranah, lifespan, penuaan
xianxia/events.py  16 event acak bergaya prosa + penerapan efeknya
xianxia/game.py    Loop aksi, breakthrough, autosave, game over
xianxia/save.py    save.json atomik (temp file + fsync + os.replace)
tests/             60 unit + CLI test
docs/PRD.md        PRD & lore (source of truth desain)
```

## Format save.json

```json
{
  "player": {
    "name": "...", "gender": "...", "age": 16,
    "stats": {"health":100,"max_health":100,"qi":0,"max_qi":100,
              "sanity":100,"strength":10,"intelligence":10,"charisma":10,"wealth":20},
    "realm": {"name": "mortal", "stage": 1},
    "spiritual_root": {"element": "Air", "grade": "Kuning"},
    "inventory": [],
    "flags": {"background": "Sect Disciple"}
  },
  "world": {"year": 1, "location": "Sekte Azure Cloud"},
  "history": ["[Sistem] ..."],
  "meta": {"seed": "...", "rng_counter": 0}
}
```

`meta` menyimpan seed RNG supaya urutan kejadian tetap konsisten saat save dilanjutkan.
`flags.background` dibawa di dalam `flags` karena kontrak `player` dibatasi delapan kunci.

## Sistem yang sudah jalan

- Statistik tanpa cap (Health, Qi, Sanity, Strength, Intelligence, Charisma, Wealth).
- Root spiritual: 8 elemen x 6 kualitas (Pseudo 40% … Chaos 0.6%), pengali kultivasi 0.6x–5x.
- Ranah Mortal's Journey: Fana → Qi Refining (13 lapisan) → Foundation → Core Formation →
  Nascent Soul (Awal/Tengah/Akhir), dengan bonus lifespan bertingkat.
- Penuaan: melewati lifespan ranah membuat Health turun makin cepat tiap tahun.
- Breakthrough berisiko: Qi hangus, peluang gagal bergantung root, Intelligence, dan usia;
  gagal = Sanity & Health terkuras, lapisan tetap.
- 16 event acak dengan teks prosa puitis + ringkasan `[Sistem]` berisi angka nyata.
- Game over: Health 0 (mati) atau Sanity 0 (gila), masing-masing dengan penutup berbeda.
- Autosave atomik setelah setiap aksi — proses mati di tengah tulis tidak merusak save lama.

## Belum ada (menunggu milestone berikutnya)

- Fase Roh (Void Refinement, Body Integration, Mahayana) dan Fase Abadi.
- Event dengan pilihan bercabang (sekarang efeknya otomatis).
- Inventory/jatah pil sekte, aturan sekte, NPC, teknik/jurus, pertarungan.
- UI web lokal atau APK.
