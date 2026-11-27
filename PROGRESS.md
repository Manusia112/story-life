# PROGRESS — Xianxia Life Simulator

## Status: M1 selesai (60 test hijau)

Lokasi: `/root/projects/xianxia_life`
Jalankan: `python3 main.py --new` (baru) / `python3 main.py` (lanjut)

## Yang sudah jalan (diverifikasi lewat test + run nyata)

| Sistem | Bukti |
|---|---|
| Kontrak save.json `player`/`world`/`history` | `tests/test_save.py` (8 kunci player, 9 kunci stats) |
| Autosave atomik tiap aksi | `test_failed_write_leaves_previous_save_intact`, temp+fsync+os.replace |
| Statistik tanpa cap | `test_strength_has_no_cap` (STR > 100 setelah 60 aksi) |
| Root spiritual berbobot | 4000 roll: Chaos < Pseudo; pengali 0.6x–5x |
| Ranah + lifespan bertingkat | Qi Refining 13 lapisan (+20/th), Foundation (+200/stage) |
| Penuaan melewati lifespan | drain 5 + 2×kelebihan, makin cepat tiap tahun |
| Breakthrough berisiko | Fana→Qi Refining terbukti di run nyata; gagal = -Sanity/-Health |
| 16 event acak prosa + ringkasan angka | `test_random_events_fire_during_play`, `[Sistem] +12 Wealth...` |
| Game over ganda | Health 0 = mati, Sanity 0 = gila, pesan berbeda |
| CLI end-to-end | `tests/test_cli.py` (5 test, subprocess + stdin nyata) |

## Perbaikan yang ditemukan saat mengerjakan

1. Karakter mulai di ranah Fana tetapi breakthrough dari Fana ditolak → pemain tidak akan
   pernah masuk Qi Refining. Ditambah `mortal` ke tabel biaya Qi (30), sekarang Fana →
   Qi Refining Lapisan 1 bisa dicapai lewat 8–12 meditasi.
2. Kontrak `player` dibatasi 8 kunci, jadi `background` dipindah ke `flags.background` dan
   `location` hanya hidup di `world.location`.
3. `save.json` ditulis atomik; kegagalan tulis tidak menghapus save lama.

## Belum ada (kandidat M2 — tunggu konfirmasi)

- Event dengan pilihan bercabang (sekarang efek otomatis tanpa pilihan).
- Fase Roh (Void Refinement, Body Integration, Mahayana) + Fase Abadi.
- Inventory, jatah pil sekte, aturan sekte, NPC, jurus, pertarungan.
- Dao/karma Er Gen sebagai statistik tersembunyi yang memengaruhi event.
- UI web lokal atau pembungkusan jadi APK.
