# PRD — Project Xianxia (nama sementara)

> Dokumen ini adalah sumber kebenaran (source of truth) untuk desain game.
> Versi: 1.0 — disimpan 2026-11-27

## 1. Ringkasan Proyek (Project Overview)

- **Nama Proyek:** Project Xianxia (nama sementara)
- **Genre:** Text-based Life Simulator / RPG (seperti BitLife, Manhua Life)
- **Platform:** Android (via Termux/Proot), UI text-based/CLI atau web-based lokal
- **Filosofi Inti:** "Setiap tindakan sekecil apapun (Butterfly Effect) akan memicu event acak dan bercabang yang memengaruhi masa depan karakter."
- **Penyimpanan:** Autosave real-time (setiap aksi/event selesai, `save.json` langsung diperbarui)

## 2. Sistem Statistik & Mekanik Inti

### Umur
- Bertambah dengan tombol "Umur+".
- Tidak ada batas umur absolut, namun **Health menurun drastis** jika umur melewati batas Lifespan ranah kultivasi.

### Statistik (No Cap / tanpa batas maksimal)
| Stat | Fungsi |
|---|---|
| **Health (HP)** | Jika 0 → karakter mati (Game Over) |
| **Qi (Mana)** | Digunakan untuk jurus dan breakthrough |
| **Sanity (Kewarasan)** | Turun saat melihat makhluk aneh, gagal breakthrough, stres berat. Jika 0 → gila (Game Over / Bad Ending) |
| **Strength** | Mempengaruhi hasil event |
| **Intelligence** | Mempengaruhi hasil event |
| **Charisma** | Mempengaruhi hasil event |
| **Wealth** | Mata uang: Batu Spiritual / Spirit Stones |

### Sistem Root Spiritual (Bakat)
- **Elemen:** Api, Air, Kayu, Logam, Tanah, Petir, Angin, Es
- **Kualitas:** Palsu (Pseudo) → Kuning → Mistik → Bumi → Langit (Heavenly) → Chaos (terkuat)
- **Efek:** Menentukan kecepatan kultivasi, elemen jurus, dan peluang breakthrough

## 3. Sistem Ranah (Realm) & Kekuatan (berdasarkan Mortal's Journey)

### Fase Manusia
1. **Qi Refining (1–13 Lapisan)**
   - Indra tajam, bisa memakai talisman dasar
   - Umur +20 tahun
2. **Foundation Establishment (Awal–Tengah–Akhir)**
   - Bisa terbang dengan pedang, sihir elemental dasar
   - Umur +200 tahun
3. **Core Formation (Awal–Tengah–Akhir)**
   - Energi tak habis, serangan jarak jauh
   - Umur +500 tahun
4. **Nascent Soul (Awal–Tengah–Akhir)**
   - Jiwa bisa keluar tubuh (teleportasi jarak dekat)
   - Umur +1000 tahun

### Fase Roh
- Void Refinement, Body Integration, Mahayana — **unlock nanti**

### Fase Abadi
- True Immortal, dll — **unlock nanti**

## 4. Latar Belakang (Background) & Cerita Awal

### Sect Disciple (Murid Sekte)
- Mulai di **Sekte Azure Cloud**
- Dapat akses teknik dasar, jatah pil
- Harus ikut aturan sekte

### Rogue Cultivator (Gelandang)
- Mulai di **Desa Fajar**
- Bebas, tapi harus bertahan hidup mandiri

## 5. Gaya Penulisan (Hybrid Style)

**Mekanik/Notifikasi** — singkat, jelas, gamey:
```
[Sistem] Kamu bermeditasi. +15 Qi. -2 Health.
```

**Cerita/Event Utama** — puitis, deskriptif, mendalam:
```
[Event] Angin malam membelai wajahmu. Di kejauhan, cahaya keemasan menyala
di puncak gunung. Kamu merasakan desakan aneh untuk mendekatinya...
```

---

## Catatan Teknis (belum final — untuk milestone berikutnya)
- Runtime: Node.js/Python di proot Ubuntu Termux (menentukan stack di M1)
- State: `save.json` tunggal, ditulis atomik (write temp + rename) agar autosave tidak korup
- Semua angka statistik tanpa cap; validasi hanya di batas bawah (Health/Sanity 0 = game over)
