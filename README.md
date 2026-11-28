# Story Life

Satu mesin life-sim, banyak dunia. Versi sekarang: **Dunia Kultivasi** (selesai M1–M5),
dengan slot untuk Fantasi dan Cosmic Horror.

Python standard library saja, jadi bisa langsung jalan di Termux tanpa `pip install`
apa pun.

## Jalankan

```bash
python3 main.py --new      # mulai: pilih dunia, buat karakter
python3 main.py            # lanjutkan save yang ada
```

Versi web (lebih nyaman di layar HP):

```bash
python3 run_web.py                          # http://localhost:8000
python3 run_web.py --host 0.0.0.0 --port 8080   # buka dari HP lain di WiFi yang sama
```

Di Chrome HP: `http://localhost:8000` kalau server jalan di HP itu sendiri, atau
`http://<ip-hp>:8000` (cek IP dengan `hostname -I`).

## Layar pilih dunia

Saat pertama kali dijalankan:

```
  STORY LIFE
  Pilih Dunia
────────────────────────────────
  [1] Kultivasi        Tersedia
       Qi, ranah, dan langit yang tidak peduli.
  [2] Fantasi          Segera
       Kerajaan, sihir, dan perang yang belum usai.
  [3] Cosmic Horror    Segera
       Sesuatu di luar sana sedang menghitung.
```

Pilihan disimpan sebagai `meta.active_story` di `save.json`, jadi pembukaan berikutnya
langsung masuk ke dunia yang sama. Memilih dunia yang belum tersedia akan jatuh ke
Kultivasi dengan pemberitahuan — bukan crash.

## Struktur

```
core/                  mesin: daftar dunia, metadata save
stories/cultivation/   Dunia Kultivasi (kode, event, aset, test, PRD)
docs/ARSITEKTUR.md     kontrak cerita + cara menambah dunia baru
web/                   shell UI (HTML/CSS/JS)
main.py                CLI
run_web.py             server lokal
```

Penjelasan lengkap ada di [`docs/ARSITEKTUR.md`](docs/ARSITEKTUR.md).

## Dunia Kultivasi

| Bagian | Isi |
|---|---|
| Ranah | Fana → Qi Refining (13 lapis, 100 Qi) → Foundation Establishment (3 tahap, 1000 Qi) → Core Formation (3 tahap, 5000 Qi) |
| Root | Palsu +5 Qi, Kuning +15, Mistik +25, Bumi +35, Langit +50, Chaos +70 |
| Menu | Meditasi · Aksi Bebas · Umur+ · Status · Buka Tas |
| Event | 20 event berbobot, bercabang, dengan gating latar/ranah/karma |
| Karma | `karma_baik` / `karma_jahat` tersembunyi; memicu Berkah Langit atau Pembalasan Dendam |
| Item | Pil Pemulih / Pil Qi / Pil Penenang, pasar, jatah sekte tiap 10 tahun |
| Gambar | prompt siap di `stories/cultivation/assets/images/*/prompts.json` |

Detail cerita: [`stories/cultivation/README.md`](stories/cultivation/README.md)
Riwayat milestone: [`stories/cultivation/PROGRESS.md`](stories/cultivation/PROGRESS.md)
PRD & lore: [`stories/cultivation/docs/PRD.md`](stories/cultivation/docs/PRD.md)

## Test

```bash
python3 -m unittest discover -s . -p "test_*.py" -t .
```

240 test: 12 untuk mesin (registry + metadata save), 228 untuk Dunia Kultivasi
(state, ranah, event, item, karma, prompt, autosave, CLI, API web).

## Dependensi

Tidak ada yang wajib. Opsional:

```bash
pip install rich        # warna & pembungkusan teks CLI yang lebih halus
```

`colorama` tidak diperlukan — terminal Termux sudah mendukung ANSI.

## Belum ada

- Dunia Fantasi dan Cosmic Horror (slot sudah ada di `core/stories.py`).
- Render PNG untuk gambar event; UI web sudah menyiapkan fallback gradient.
- Pembungkusan APK.
- Fase Roh & Fase Abadi untuk Kultivasi.
