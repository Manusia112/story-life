# PROGRESS — Xianxia Life Simulator

## Status: M2 selesai (86 test hijau)

Lokasi: `/root/projects/xianxia_life`
Jalankan: `python3 main.py --new` (baru) / `python3 main.py` (lanjut)

## Yang dikerjakan di M2

| Permintaan | Bukti nyata |
|---|---|
| Kamus ranah: Qi Refining 13 lapis @100 Qi (+20 th), Foundation 3 tahap @1000 (+200), Core Formation 3 tahap @5000 (+500) | `CULTIVATION_REALMS` di `state.py`, `RealmDictionaryTests` (5 test) |
| Menu utama [1] Meditasi [2] Aksi Bebas [3] Umur+ [4] Status [0] Keluar | `MAIN_MENU` di `main.py`, `test_main_menu_lists_the_five_specified_options` |
| Umur+ -> umur+1 -> `check_lifespan()` -> event acak | `Game._age_up` + `_trigger_event`; drain 15 + 5x kelebihan tahun |
| Meditasi berbasis root (Langit +50, Palsu +5), -2 Sanity | `MEDITATION_GAIN`; terukur: Palsu +5, Mistik +25, Langit +50 |
| Aksi Bebas: Bekerja/Belajar/Mencari Ramuan (+Latih Tubuh) | `FREE_MENU`; Mencari Ramuan selalu memicu event |
| Tawaran breakthrough saat Qi cukup | `pending_breakthrough()` + prompt `[y/N]` |
| Gagal = Qi setengah, Health & Sanity turun | terukur: Qi 300 -> 150, Health -8, Sanity -12, lapis tetap |
| Berhasil = ranah naik, Max Qi & Max Health naik | terukur: Qi Refining Lapis 1, Max Qi 100 -> 200, Max Health 100 -> 120 |
| Event berbobot >=10, hibrida prosa+pilihan+efek | 14 event di `EVENT_POOL`, `Rng.weighted()`; 3000 roll membuktikan bobot berpengaruh |
| Event mempertimbangkan background dan ranah | `requires.background` / `requires.min_realm`; 600 roll gelandang = 0 event sekte |
| UI berwarna (Health merah, Qi biru, Sanity ungu), separator unicode, clear screen | `xianxia/ui.py`; ANSI bawaan, memakai `rich` bila terpasang |
| README instalasi Termux + dependensi | `README.md`, `requirements.txt` |

## Uji nyata yang dijalankan (bukan klaim)

1. Root Palsu: 20 meditasi -> 100 Qi -> tawaran breakthrough muncul.
2. Breakthrough gagal (dipaksa) -> Qi 300 turun ke 150, Health dan Sanity turun, ranah tetap Fana.
3. Root Langit + peluang 100% -> 4 meditasi -> Qi Refining Lapisan 1, Max Qi 200, Max Health 120.
4. `[4] Status` menampilkan ranah, kebutuhan Qi, lifespan, rantai ranah, inventaris.
5. Event sekte tidak pernah muncul untuk karakter gelandang (600 roll).
6. `rich` terpasang -> 86 test tetap hijau tanpa perubahan kode.

## Perbaikan yang ditemukan saat mengerjakan

1. M1: karakter mulai di Fana tetapi breakthrough dari Fana ditolak, sehingga kultivasi
   mustahil. Sekarang biaya Qi dibaca dari kamus ranah dan Fana bisa naik ke Qi Refining.
2. Kontrak `player` dibatasi 8 kunci, jadi `background` disimpan di `flags.background`
   dan lokasi hanya hidup di `world.location`.
3. `save.json` ditulis atomik; kegagalan tulis tidak menghapus save lama.
4. Save lama berslug (`qi_refining`, `foundation`) dan grade `Pseudo` dimigrasi otomatis
   lewat `LEGACY_REALM_NAMES` / `LEGACY_ROOT_NAMES`.

## Belum ada (kandidat M3 — tunggu konfirmasi)

- Fase Roh (Void Refinement, Body Integration, Mahayana) dan Fase Abadi.
- Pemakaian item dari inventaris (ramuan, pil) sebagai aksi aktif.
- Jatah pil sekte bulanan + konsekuensi melanggar aturan sekte.
- Dao/karma tersembunyi ala Er Gen yang mengubah pool event.
- NPC, jurus, pertarungan, dan pasar.
- UI web lokal atau pembungkusan APK.
