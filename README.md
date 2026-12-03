# SPK Pemilihan Merk Smartphone Gaming — AHP + TOPSIS

Final Project SPKC · Anas Putra Agazy · 25/572881/PPA/07199

Aplikasi Streamlit interaktif untuk memilih merk smartphone gaming terbaik:

- **AHP** menentukan bobot kriteria dari pertimbangan pembeli (perbandingan berpasangan skala Saaty) dan menguji konsistensinya (CR ≤ 0,1).
- **TOPSIS** merangking merk berdasarkan kedekatan dengan solusi ideal, memakai bobot dari AHP.

Semua nilai bisa diubah: kriteria (benefit/cost), merk, matriks keputusan, dan pertimbangan pembeli. Setiap langkah (A1–A8, T1–T7) ditampilkan lengkap dengan rumus dan penjelasannya.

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
| `app.py` | Tampilan Streamlit (tab Konsep, Data, AHP, TOPSIS, Hasil) |
| `spk.py` | Logika perhitungan AHP & TOPSIS + data preset |
| `requirements.txt` | Dependensi Python |

## Data

- **Data paper (5 merk × 5 kriteria):** matriks keputusan dari Prakoso, L. D., & Sulaiman, R. (2025), *MATHunesa* 13(03), 106–119. Hasil: Xiaomi peringkat 1 (V = 0,8172), CR = 0,00519.
- **Contoh diperluas (8 merk × 6 kriteria):** menambah POCO, OPPO, Tecno, dan kriteria Harga (cost). Nilai tambahan ini **ilustrasi**, silakan ganti dengan data Anda.
