# Xianxia Life Simulator

Text-based life simulator bertema kultivasi xianxia untuk Android (Termux). Python
standard library, autosave JSON setelah setiap aksi, UI berwarna di terminal.

## Instal di Termux (dari nol)

```bash
pkg update && pkg upgrade -y
pkg install python -y
python --version      # butuh Python 3.8+
```

## Ambil proyeknya

```bash
cd ~/projects/xianxia_life     # kalau folder sudah ada di HP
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
python main.py --new     # mulai kehidupan baru
python main.py           # lanjutkan dari save.json
```

Simpan di lokasi lain (uji coba tanpa menyentuh save asli):

```bash
XIANXIA_SAVE=/tmp/coba.json python main.py --new
```

Matikan warna atau pembersihan layar bila terminal tidak mendukung:

```bash
XIANXIA_NO_COLOR=1 python main.py
XIANXIA_NO_CLEAR=1 python main.py
```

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
| Event | 16 event berbobot, 2 pilihan masing-masing; sebagian hanya untuk Murid Sekte, Gelandang, atau ranah tertentu |
| Inventaris | daftar id item di save; dikonsumsi satu per satu lewat menu [5] |
| Game over | Health 0 (mati) atau Sanity 0 (gila) |

## Test

```bash
python -m unittest discover -s tests -t .
```

133 test: state, ranah, lifespan, event berbobot, gate breakthrough, item/pasar/inventaris,
autosave, dan CLI end-to-end lewat subprocess. Tidak butuh `rich`.

## Struktur

```
main.py            CLI: menu, tas, pasar, warna, event, autosave
xianxia/state.py   statistik, root spiritual, ranah, lifespan, check_lifespan()
xianxia/items.py   katalog item, konsumsi, pembelian, loot acak
xianxia/events.py  16 event berbobot + pilihan, gating background/ranah
xianxia/game.py    loop aksi, gate breakthrough, jatah sekte, resolve event, autosave
xianxia/save.py    save.json atomik (temp + fsync + os.replace)
xianxia/ui.py      warna, separator unicode, bar statistik, clear screen
xianxia/rng.py     RNG deterministik (seed + counter), weighted pick
tests/             133 test
docs/PRD.md        PRD & lore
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
- Dao/karma sebagai statistik tersembunyi.
- UI web lokal atau APK.
