# PROGRESS — Xianxia Life Simulator

## Status: M3 selesai (133 test hijau)

Lokasi: `/root/projects/xianxia_life`
Jalankan: `python3 main.py --new` (baru) / `python3 main.py` (lanjut)

## Yang dikerjakan di M3 — Inventaris & Konsumsi Item

| Permintaan | Bukti nyata |
|---|---|
| Sub-menu utama [5] Buka Tas | `open_bag()` di `main.py`; `5` muncul di `MAIN_MENU`, diuji CLI |
| Daftar item dengan efek | `test_bag_screen_lists_owned_items_and_pill_effects` membaca `+30 Health` dari stdout |
| Pil Pemulih +30 Health / Pil Qi +50 Qi / Pil Penenang +20 Sanity | `ITEMS` di `xianxia/items.py`; `test_pill_effects_match_the_spec` |
| Konsumsi mengurangi 1 item lalu kembali ke menu | terukur: Health 45 -> 75, tas `['pil_pemulih']` -> `[]`, save ikut berubah |
| Aksi Bebas -> Beli di Pasar (1 pil = 20 Wealth) | terukur: Wealth 20 -> 0, tas `['pil_pemulih']`; CLI test `test_market_purchase_through_the_free_action_menu` |
| Event memberi item acak ke inventaris | `sealed_chest` + `merchant_pill` di `EVENT_POOL`; 5 roll peti menghasilkan Pil Penenang/Pil Pemulih |
| Jatah sekte tiap kelipatan 10 tahun | terukur di umur 30: `[Sekte] Kamu menerima jatah bulanan: Pil Qi.`; gelandang nol jatah |
| README diperbarui + test baru | README bagian Menu/Item dan Pasar; 47 test baru (86 -> 133) |

## Uji nyata yang dijalankan (bukan klaim)

1. Beli Pil Pemulih di pasar: Wealth 20 -> 0, tas berisi `pil_pemulih`.
2. Konsumsi: Health 45 -> 75 (+30 tepat), item hilang, save.json ikut diperbarui.
3. Pasar menolak pembelian saat Wealth 5: pesan "tidak cukup", tas tetap kosong.
4. Umur 29 -> 30 sebagai Murid Sekte: notifikasi `[Sekte]` muncul, 1 pil masuk tas.
5. Gelandang umur 29 -> 30: tas tetap kosong, tidak ada notifikasi sekte.
6. Peti tersegel dibuka 5x dengan seed berbeda: tiap kali dapat item dari katalog.

## Perbaikan yang ditemukan saat mengerjakan

1. **Bug log ganda**: `Game.resolve_event()` tidak me-reset `self.log`, sehingga baris aksi
   sebelumnya tercetak ulang setelah memilih pilihan event. Ditemukan dari run nyata
   (`Umur +1` muncul dua kali), diperbaiki, dan dikunci dengan
   `test_event_resolution_does_not_replay_the_previous_action_log`.
2. Inventory pindah dari nama tampilan (`"Pil Qi"`) ke id katalog (`pil_qi`) supaya nama
   bisa diganti tanpa merusak save. Save lama dimigrasi lewat `LEGACY_ITEM_NAMES`.
3. `resolve_choice()` sekarang menerima `rng` supaya loot peti bisa diacak saat dibuka,
   bukan ditentukan saat event ditulis.

## Test per modul

| File | Isi |
|---|---|
| `tests/test_state.py` | ranah, lifespan, root, penuaan |
| `tests/test_events.py` | pool berbobot, gating, resolve pilihan, item katalog |
| `tests/test_items.py` | katalog, konsumsi, beli, loot (47 test baru) |
| `tests/test_game.py` | aksi, gate breakthrough, jatah sekte, autosave |
| `tests/test_save.py` | kontrak save, tulis atomik |
| `tests/test_cli.py` | 18 test end-to-end lewat subprocess |

## Belum ada (kandidat M4 — tunggu konfirmasi)

- Fase Roh (Void Refinement, Body Integration, Mahayana) dan Fase Abadi.
- Menjual item di pasar (sekarang hanya membeli).
- NPC, jurus, pertarungan.
- Dao/karma tersembunyi ala Er Gen yang mengubah pool event.
- UI web lokal atau pembungkusan APK.
