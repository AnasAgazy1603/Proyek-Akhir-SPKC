# SPK Pemilihan Merk Smartphone Gaming — AHP + TOPSIS

Final Project SPKC · Anas Putra Agazy · 25/572881/PPA/07199

Aplikasi Streamlit interaktif untuk memilih merk smartphone gaming terbaik:

- **AHP** menentukan bobot kriteria dari pertimbangan pembeli (perbandingan berpasangan skala Saaty) dan menguji konsistensinya (CR ≤ 0,1).
- **TOPSIS** merangking merk berdasarkan kedekatan dengan solusi ideal, memakai bobot dari AHP.

Menu di sidebar:

1. **🏠 Beranda** — konsep AHP, TOPSIS, dan alur pengerjaan.
2. **✅ Pilih Kriteria & HP** — ceklis kriteria (9 pilihan, termasuk Harga sebagai *cost*) dan HP (10 merk). Matriks keputusan dibuat **sintetis** (bisa diacak ulang dengan seed).
3. **⚖️ Pertimbangan Pembeli** — slider perbandingan berpasangan skala Saaty, dengan CR dan bobot langsung terlihat.
4. **🔍 Transparansi Alur** — seluruh langkah AHP (A1–A8) dan TOPSIS (T1–T7) lengkap dengan rumus, penjelasan, dan tabel.
5. **🏆 Hasil** — ranking, grafik, kesimpulan, dan unduh CSV.

## Cara menjalankan (localhost)

```bash
git clone https://github.com/AnasAgazy1603/Proyek-Akhir-SPKC.git
cd Proyek-Akhir-SPKC
pip install -r requirements.txt
streamlit run app.py
```

Lalu buka http://localhost:8501 di browser.

## Struktur

| File | Isi |
|---|---|
| `app.py` | Tampilan Streamlit (menu sidebar) |
| `spk.py` | Logika AHP & TOPSIS, katalog kriteria/HP, pembuat data sintetis |
| `requirements.txt` | Dependensi Python |

## Data

- Pilihan bawaan (Realme, Infinix, Xiaomi, Samsung, Vivo × Chipset, RAM & ROM, Baterai, Ukuran Layar, Fitur Tambahan) memakai nilai survei asli dari Prakoso & Sulaiman (2025), *MATHunesa* 13(03). Hasilnya Xiaomi peringkat 1 (V = 0,8172) dengan CR = 0,00519.
- Kombinasi HP × kriteria lainnya adalah **data sintetis** (ilustrasi), dibuat dari seed acak.
