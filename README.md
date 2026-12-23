# Sistem Penjadwalan Cerdas Berbasis Algoritma Graph Greedy

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://graph-greedy.streamlit.app/)

🔗 **Demo Live:** [https://graph-greedy.streamlit.app/](https://graph-greedy.streamlit.app/)

Aplikasi web interaktif berbasis **Streamlit** untuk Mini Project EAS **Matematika Diskrit** (S1 Sains Data — ITS) dengan studi kasus **Penjadwalan Bebas Konflik menggunakan Graph Coloring (Algoritma Greedy)**.

### Tim Penyusun

| Nama | NRP |
| :--- | :--- |
| Bahrur Rizqi | `5052251029` |
| Ihsan Dhafinsyah | `5052251024` |
| Evan Rakadani | `5052251016` |

---

## Fitur Utama

1. **3 Algoritma Graph Coloring + Batas Kapasitas Ruangan**
   - **Basic Greedy** (`O(V + E)`): mewarnai vertex sesuai urutan input.
   - **Welsh-Powell** (`O(V log V + E)`): mengurutkan vertex berdasarkan *degree* (jumlah konflik) tertinggi ke terendah.
   - **DSatur (*Degree of Saturation*)** (`O(V² + E)`): memilih vertex belum terwarnai dengan jumlah warna tetangga berbeda tertinggi secara dinamis.
   - **Opsi Batas Kapasitas Ruangan:** membatasi jumlah kegiatan paralel maksimum per slot waktu.
   - **Validator Konflik Otomatis:** memverifikasi `0` konflik antar kegiatan bertetangga dan kepatuhan kapasitas slot.

2. **Simulasi Step-by-Step Interaktif (Plotly & PyVis)**
   - Layout graf deterministik (`nx.spring_layout(G, seed=42)`) pada mode Plotly agar node tidak melompat-lompat antar langkah.
   - Mode **PyVis Drag-and-Drop** untuk eksplorasi graf secara bebas.
   - Kontrol lengkap: **Slider Langkah (0 s/d N)**, **Prev**, **Next**, **Reset**, dan **Auto-Play** disertai kotak narasi keputusan greedy dalam Bahasa Indonesia.

3. **Visual Linking Konsisten & Export Siap Pakai**
   - Palet 14 warna kontras tinggi yang sinkron antara **node Graph**, **Grid Kalender**, **Tabel Jadwal**, dan **file Excel (`.xlsx`)**.
   - Export ke **CSV** (UTF-8 BOM) dan **Excel (`.xlsx`)** 2 sheet (*Jadwal Terstruktur* & *Grid Kalender*) dengan header rapi, warna sel sesuai slot, dan *auto-fit* kolom.

4. **4 Dataset Preset (Kurikulum 2023–2028 S1 Sains Data ITS) + Edit Manual + Upload CSV**
   - *Ujian EAS Sem. 3 Sains Data ITS — Kecil (6 MK)* (`SD234301`–`SD234306`: Matematika Diskrit, Teori Statistika II, Data Warehouse, Teknik Sampling dan Data Wrangling, Pengantar Struktur Data dan Algoritma, Pemodelan Statistika)
   - *Ujian EAS Sem. 3 & 5 Sains Data ITS — Sedang (12 MK)*
   - *Ujian EAS Gasal Sains Data ITS — Padat (16 MK)* — dirancang khusus menunjukkan keunggulan **Welsh-Powell & DSatur (4 slot)** dibanding **Basic Greedy (7 slot)**.
   - *Jadwal Ruang Rapat / Shift Lab Sains Data (10 Sesi)*
   - Dilengkapi editor manual interaktif (termasuk tombol **Acak Urutan Input**) dan fitur unggah CSV (mendukung koma maupun titik koma Excel Indonesia) beserta template siap unduh.

---

## Struktur Proyek

```text
mini projek graph greedy/
├── .streamlit/
│   └── config.toml          # Konfigurasi tema Clean Modern Light
├── src/
│   ├── __init__.py
│   ├── algorithms.py        # Basic Greedy, Welsh-Powell, DSatur, kapasitas & validator
│   ├── presets.py           # 4 dataset preset, palet warna, label slot, parser/template CSV
│   ├── visualizer.py        # Visualisasi Graph (Plotly & PyVis) dan grafik perbandingan
│   └── exporter.py          # Pembuat tabel jadwal & export CSV / Excel (.xlsx) berwarna
├── tests/
│   └── test_algorithms.py   # Unit test otomatis (pytest)
├── app.py                   # Entry point utama Streamlit
├── requirements.txt         # Dependensi bersih untuk lokal & Streamlit Cloud
└── README.md
```

---

## Cara Menjalankan Secara Lokal

1. **Siapkan Python 3.10+** dan (opsional) aktifkan virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. **Install dependensi:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Jalankan unit test untuk memverifikasi algoritma** (pasang `pytest` terlebih dahulu karena sengaja tidak dimasukkan ke `requirements.txt` untuk deploy Streamlit Cloud):
   ```bash
   pip install pytest
   pytest -v
   ```

4. **Jalankan dashboard Streamlit:**
   ```bash
   streamlit run app.py
   ```
   Buka URL lokal yang tampil di terminal (biasanya `http://localhost:8501`).

> **Catatan Identitas Tim:** Anda dapat mengubah `Mata Kuliah` dan `Prodi` pada variabel `PROJECT_IDENTITY`, serta daftar anggota pada `TEAM_MEMBERS` di bagian atas file `app.py`.

---

## Panduan Deploy ke Streamlit Community Cloud

1. Push seluruh folder proyek ini ke repository **GitHub** (pastikan `.streamlit/config.toml`, `app.py`, `requirements.txt`, dan folder `src/` ikut ter-commit).
2. Buka [share.streamlit.io](https://share.streamlit.io) dan login dengan akun GitHub Anda.
3. Klik **Create app** → **Yup, I have an app**.
4. Pilih repository, branch (misalnya `main`), dan atur **Main file path** ke `app.py`.
5. Klik **Deploy!** — Streamlit Community Cloud akan memasang dependensi dari `requirements.txt` secara otomatis dan menerbitkan URL publik dashboard Anda.
