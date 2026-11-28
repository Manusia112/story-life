# Dunia Kultivasi

Modul cerita Kultivasi untuk engine Story Life. Dijalankan dari root `story-life/`. Python
standard library, autosave JSON setelah setiap aksi, UI berwarna di terminal.

## Instal di Termux (dari nol)

```bash
pkg update && pkg upgrade -y
pkg install python -y
python --version      # butuh Python 3.8+
```

## Ambil proyeknya

```bash
cd ~/projects/story-life     # kalau folder sudah ada di HP
```

Kalau belum ada, salin foldernya ke Termux dulu, lalu masuk ke folder tersebut.

## Dependensi (opsional)

Game berjalan TANPA dependensi tambahan. Untuk warna yang lebih halus dan pembungkusan
teks yang lebih rapi, pasang `rich`:

```bash
pip install rich
```

`colorama` tidak diperlukan — terminal Termux sudah mendukung ANSI langsung. Kalau
`pip install rich` gagal karena koneksi, lewati saja; game tetap jalan dengan warna bawaan.

## Menjalankan

```bash
python3 main.py --new     # pilih dunia, lalu mulai
python3 main.py           # lanjutkan dari save.json
```

Simpan di lokasi lain (uji coba tanpa menyentuh save asli):

```bash
XIANXIA_SAVE=/tmp/coba.json python3 main.py --new
```

Matikan warna atau pembersihan layar bila terminal tidak mendukung:

```bash
XIANXIA_NO_COLOR=1 python3 main.py
XIANXIA_NO_CLEAR=1 python3 main.py
```

## Versi Web (browser HP)

Selain versi CLI, ada UI web lokal yang jauh lebih nyaman di layar HP.

```bash
python3 run_web.py
```

Buka di browser HP: `http://localhost:8000`

Kalau HP dan server (Termux di HP yang sama, atau laptop) berbeda perangkat, jalankan server
dengan host terbuka lalu buka `http://<ip-server>:8000`:

```bash
python3 run_web.py --host 0.0.0.0 --port 8000
```

Opsi lain:

```bash
python3 run_web.py --port 9000                      # ganti port
XIANXIA_SAVE=/tmp/coba.json python3 run_web.py      # save terpisah untuk percobaan
```

Versi web dan CLI memakai `save.json` yang sama, jadi progres bisa dilanjutkan di keduanya.
Server memantau file itu dan memuat ulang kalau diubah dari luar.

### Yang ada di UI web

- **Header** — nama, ranah, umur, root, lokasi.
- **Bar statistik berwarna** — Health merah, Qi biru, Sanity ungu, Batu Spiritual emas.
- **Area gambar** — menampilkan `assets/images/events/<id>.png`. Selama gambar belum
  dirender, area itu memakai gradient CSS bertema tinta, jadi game tetap enak dilihat.
  Cukup taruh PNG dengan nama sesuai `assets/images/events/prompts.json` dan UI langsung
  memakainya tanpa perubahan kode.
- **Log cerita** — prosa event dengan font Merriweather, notifikasi sistem, jatah sekte,
  dan transaksi pasar dengan gaya berbeda.
- **Dock bawah** — Meditasi · Aksi Bebas · Umur+ · Buka Tas, tinggi tombol 58 px supaya
  nyaman disentuh.
- **Panel geser** — Aksi Bebas (termasuk Beli di Pasar) dan Tas.

Font diambil dari Google Fonts (Merriweather untuk cerita, Inter untuk UI). Tanpa internet,
font jatuh ke Georgia/system-ui dan game tetap jalan.

### API

| Endpoint | Fungsi |
|---|---|
| `GET /api/state` | statistik, inventaris, log, event aktif, isi pasar |
| `POST /api/new` | mulai karakter baru (`name`, `background`) |
| `POST /api/action` | aksi dasar (`meditate`, `work`, `study`, `forage`, `train_body`) |
| `POST /api/age-up` | Umur+ (cek lifespan, jatah sekte, event, karma) |
| `POST /api/event` | selesaikan event (`choice`) |
| `POST /api/breakthrough` | coba breakthrough |
| `POST /api/bag/use` | konsumsi item (`item`) |
| `POST /api/market/buy` | beli item (`item`) |
| `GET /media/events/<file>` | gambar event |

Karma tersembunyi tidak pernah dikirim ke browser — dicek oleh test, karena bocor lewat
`/api/state` akan menghilangkan seluruh makna sistem itu.

## Menu

```
[1] Meditasi      kumpulkan Qi sesuai Root Spiritual, -2 Sanity
[2] Aksi Bebas    Bekerja / Belajar / Mencari Ramuan / Latih Tubuh / Beli di Pasar
[3] Umur+         umur +1, cek lifespan, jatah sekte, lalu picu event acak
[4] Status        semua statistik, ranah, lifespan, isi tas
[5] Buka Tas      daftar item; pilih pil untuk langsung menelannya
[0] Keluar        simpan dan keluar
```

Setiap kali Qi mencapai kebutuhan ranah, game bertanya apakah kau ingin mencoba
breakthrough. Gagal = Qi terpotong setengah, Health dan Sanity turun; berhasil = ranah naik,
Max Qi dan Max Health bertambah.

## Item dan Pasar

| Item | Efek | Harga |
|---|---|---|
| Pil Pemulih | +30 Health (sampai max Health) | 20 Batu Spiritual |
| Pil Qi | +50 Qi (sampai max Qi) | 20 Batu Spiritual |
| Pil Penenang | +20 Sanity (maks 100) | 20 Batu Spiritual |
| Akar Jiwa Beku / Pedang Berkarat / Cincin Berpendar | material, tidak bisa ditelan | dari event |

Beli di **Aksi Bebas → [5] Beli di Pasar**. Konsumsi lewat **[5] Buka Tas** — satu pil
dipakai per pilihan, inventaris langsung dikurangi satu dan save diperbarui.

**Jatah sekte:** karakter berlatar *Murid Sekte* menerima 1 pil acak setiap umur kelipatan
10 (30, 40, 50, ...), dengan notifikasi `[Sekte] Kamu menerima jatah bulanan: Pil Qi.`
Gelandang tidak mendapat jatah apa pun.

**Loot dari event:** peti tersegel dan beberapa event lain memberi item acak ke tas.

## Sistem

| Bagian | Isi |
|---|---|
| Ranah | Fana → Qi Refining (13 lapis, 100 Qi/lapis, +20 tahun) → Foundation Establishment (3 tahap, 1000 Qi, +200) → Core Formation (3 tahap, 5000 Qi, +500) |
| Root | Palsu (+5 Qi), Kuning (+15), Mistik (+25), Bumi (+35), Langit (+50), Chaos (+70) |
| Umur+ | umur +1; melewati lifespan ranah = Health turun drastis, makin parah tiap tahun |
| Event | 20 event berbobot, 2 pilihan masing-masing; gating latar belakang, ranah, dan karma |
| Inventaris | daftar id item di save; dikonsumsi satu per satu lewat menu [5] / panel Tas |
| Versi web | `run_web.py`, UI mobile di `web/`, API JSON di `xianxia/web.py` |
| Karma | tersembunyi, lihat bagian di bawah |
| Game over | Health 0 (mati) atau Sanity 0 (gila) |

## Karma Tersembunyi (ala Er Gen)

Dua pencatat yang **tidak pernah ditampilkan** ke pemain, disimpan di
`player.hidden_stats` dalam `save.json`:

```json
"hidden_stats": { "karma_baik": 0, "karma_jahat": 0 }
```

Aturannya:

- Pilihan mulia (mis. menolong pengemis di event *Anak Pengemis*) menambah `karma_baik`.
- Pilihan kejam (mis. merampok pedagang di event *Perampokan di Jalan Gunung*) menambah
  `karma_jahat`.
- Pemain tidak pernah melihat angkanya. Yang ia rasakan hanya satu baris sugestif:
  `[Sistem] Sesuatu di dadamu terasa lebih berat. Malam ini tidurmu tidak akan tenang.`
- Menu **[4] Status tidak menampilkan karma sama sekali** — ini disengaja dan diuji.

Efeknya muncul lewat dunia, bukan lewat angka:

| Ambang | Peluang saat Umur+ | Akibat |
|---|---|---|
| `karma_jahat >= 5` | 20% | Event **Pembalasan Dendam** — Health -25 dan Qi -30, atau kabur dengan luka lebih ringan tapi Qi -40 |
| `karma_baik >= 5` | 20% | Event **Berkah Langit** — Max Qi +80 dan Qi +60, atau rezeki dibagikan untuk +Sanity, +Charisma, dan item langka |

Kedua event itu tidak pernah muncul kalau karma belum mencapai ambang, jadi pemain yang
bermain bersih tidak akan pernah melihat "Pembalasan Dendam" secara acak.

## Aset Gambar

Karena UI (Android/Web) menyusul, setiap event sudah membawa metadata gambar yang siap
dipakai generator gambar mana pun:

```
assets/
  images/
    events/        satu PNG per event + prompts.json
    backgrounds/   latar per lokasi + prompts.json
```

Setiap event di `xianxia/events.py` punya `image_id` dan `image_prompt` berbahasa Inggris
bergaya *traditional Chinese ink painting, xianxia, wuxia, mystical, epic fantasy*.
Prompt-nya tinggal diekspor ulang kalau diedit:

```bash
python3 tools/export_prompts.py
```

`assets/images/events/prompts.json` berisi, per event: `prompt`, `negative_prompt`,
`file` (nama PNG yang diharapkan), dan `used_by`. Jadi nanti UI cukup mencari gambar
berdasarkan id event, tanpa menebak nama file.

## Test

```bash
python -m unittest discover -s tests -t .
```

206 test: state, ranah, lifespan, event berbobot, gate breakthrough, item/pasar/inventaris,
karma tersembunyi, prompt gambar, autosave, CLI end-to-end lewat subprocess, dan API web
(termasuk penjagaan agar karma tidak bocor ke browser). Tidak butuh `rich`.

## Struktur

```
main.py                    CLI: menu, tas, pasar, warna, event, autosave
xianxia/state.py           statistik, root spiritual, ranah, lifespan, hidden_stats
xianxia/items.py           katalog item, konsumsi, pembelian, loot acak
xianxia/events.py          20 event berbobot + pilihan, gating latar/ranah/karma
xianxia/karma.py           dua pencatat karma tersembunyi + pemicu event karma
xianxia/image_prompts.py   prompt gambar Inggris per event & background
xianxia/game.py            loop aksi, gate breakthrough, jatah sekte, resolve event
xianxia/save.py            save.json atomik (temp + fsync + os.replace)
xianxia/ui.py              warna, separator unicode, bar statistik, clear screen
xianxia/rng.py             RNG deterministik (seed + counter), weighted pick
run_web.py                 nyalakan server web lokal
xianxia/web.py             API JSON + server statis (http.server bawaan)
web/                       index.html, style.css, app.js
tools/export_prompts.py    tulis assets/images/**/prompts.json
assets/images/             tempat gambar event & background
tests/                     206 test
docs/PRD.md                PRD & lore
```

## Format save.json

```json
{
  "player": {
    "name": "...", "gender": "...", "age": 16,
    "stats": {"health":100,"max_health":100,"qi":0,"max_qi":100,
              "sanity":100,"strength":10,"intelligence":10,"charisma":10,"wealth":20},
    "realm": {"name": "Fana", "stage": 1},
    "spiritual_root": {"element": "Air", "grade": "Kuning"},
    "inventory": [],
    "hidden_stats": {"karma_baik": 0, "karma_jahat": 0},
    "flags": {"background": "Sect Disciple"}
  },
  "world": {"year": 1, "location": "Sekte Azure Cloud"},
  "history": ["[Sistem] ..."],
  "meta": {"seed": "...", "rng_counter": 0}
}
```

`meta` menyimpan seed RNG supaya urutan kejadian konsisten saat save dilanjutkan.
`flags.background` ada di dalam `flags` karena kontrak `player` dibatasi delapan kunci.

## Belum ada

- Fase Roh (Void Refinement, Body Integration, Mahayana) dan Fase Abadi.
- Menjual item di pasar (sekarang hanya membeli).
- NPC, jurus, pertarungan.
- Rendering gambar (prompt sudah siap, berkas PNG belum dibuat).
- UI web lokal atau APK.
