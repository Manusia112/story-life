# PROGRESS — Xianxia Life Simulator

## Status: M4 selesai (172 test hijau, 0 skip)

Lokasi: `/root/projects/xianxia_life`
Jalankan: `python3 main.py --new` (baru) / `python3 main.py` (lanjut)

## Yang dikerjakan di M4 — Image Prompts & Karma Tersembunyi

| Permintaan | Bukti nyata |
|---|---|
| `image_prompt` di SEMUA event | 20/20 event punya `image_id` + `image_prompt`; `tests/test_image_prompts.py` (8 test) |
| Prompt Inggris bergaya Chinese ink painting / xianxia | semua prompt memuat token `chinese ink painting` dan `xianxia`, dicek test |
| Folder `assets/images/events/` dan `assets/images/backgrounds/` | keduanya ada, dengan `.gitkeep` dan `prompts.json` hasil `tools/export_prompts.py` |
| `hidden_stats` di save JSON | `player.hidden_stats = {"karma_baik": 0, "karma_jahat": 0}`; `test_hidden_stats_are_saved_under_their_own_key` |
| Karma TIDAK muncul di [4] Status | grep `karma` di `main.py` dan `ui.py` = 0 hasil; run nyata [4] Status dengan karma 9/9 = 0 kemunculan |
| Aksi mulia +karma_baik, kejam +karma_jahat | `resolve_choice()` memanggil `apply_choice_karma()`; terukur 0/0 -> 1/0 -> 1/1 |
| 2 event moral baru | `beggar_child` (menolong pengemis) dan `merchant_robbery` (merampok pedagang) |
| Karma jahat >= 5 -> 20% Pembalasan Dendam | `karma.karma_event()`; terukur muncul di run nyata umur 40 dengan karma_jahat=5 |
| Karma baik >= 5 -> 20% Berkah Langit | terukur: Max Qi 100 -> 180, Qi +60, plus item langka |
| Event khusus + image_prompt | `vengeful_enemy` dan `heavenly_blessing`, keduanya punya prompt dan gating `requires` |
| README + test baru | README bagian Karma Tersembunyi & Aset Gambar; 39 test baru (133 -> 172) |

## Uji nyata yang dijalankan (bukan klaim)

1. `hidden_stats` baru lahir sebagai `{'karma_baik': 0, 'karma_jahat': 0}` dan ikut tersimpan.
2. Pilih "Beri dia seluruh isi sakumu" -> `karma_baik` 0 -> 1; pilih "Ambil semua Batu
   Spiritualnya" -> `karma_jahat` 0 -> 1. Tidak ada angka karma di layar, hanya baris sugestif.
3. `[4] Status` dijalankan dengan karma 9/9: nol kemunculan kata "karma".
4. karma_jahat=5, umur 40, tekan Umur+ berulang: event Pembalasan Dendam muncul dengan dua
   pilihan (Hadapi / Kabur).
5. karma_baik=5, umur 40: Berkah Langit muncul; Max Qi 100 -> 180, Qi 108, dua material masuk tas.
6. `tools/export_prompts.py` menulis 20 entri event + 4 entri background.

## Perbaikan yang ditemukan saat mengerjakan

1. `_apply_effects()` tidak mengenal `max_qi`/`max_health`, jadi efek Berkah Langit akan
   crash dengan `AttributeError`. Ditambahkan penanganan khusus sebelum test dijalankan.
2. `event_available()` hanya membaca `background` dan `min_realm`; gating karma
   (`min_karma_baik`/`min_karma_jahat`) ditambahkan supaya event karma tidak bisa ter-roll acak.
3. Test lama yang mengunci kontrak `player` (8 kunci) dan daftar statistik event perlu
   diperbarui untuk `hidden_stats` dan `max_qi` — perubahan skema yang disengaja, bukan regresi.
4. Satu test milik saya sendiri bergantung pada hasil acak (skip kalau event tanpa pilihan
   moral). Diganti dengan menyuntikkan event `beggar_child` langsung, sehingga tidak ada skip.

## Test per modul

| File | Isi |
|---|---|
| `tests/test_state.py` | ranah, lifespan, root, penuaan |
| `tests/test_events.py` | pool berbobot, gating, resolve pilihan, item katalog |
| `tests/test_items.py` | katalog, konsumsi, beli, loot |
| `tests/test_karma.py` | hidden_stats, counter, tag moral, gating ambang, efek karma |
| `tests/test_image_prompts.py` | prompt per event, folder aset, prompts.json |
| `tests/test_game.py` | aksi, gate breakthrough, jatah sekte, karma saat Umur+, autosave |
| `tests/test_save.py` | kontrak save, tulis atomik |
| `tests/test_cli.py` | 18 test end-to-end lewat subprocess |

## Belum ada (kandidat M5 — tunggu konfirmasi)

- Fase Roh (Void Refinement, Body Integration, Mahayana) dan Fase Abadi.
- Render gambar dari prompt (butuh API gambar atau aset dari paket CC0).
- Menjual item di pasar (sekarang hanya membeli).
- NPC, jurus, pertarungan.
- UI web lokal atau pembungkusan APK.
