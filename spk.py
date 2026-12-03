"""Logika perhitungan AHP dan TOPSIS (tanpa Streamlit, supaya mudah diuji)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Random Index (Saaty) untuk n = 1..15
RI_TABLE = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41,
            9: 1.45, 10: 1.49, 11: 1.51, 12: 1.48, 13: 1.56, 14: 1.57, 15: 1.59}

SAATY_SCALE = pd.DataFrame({
    "Nilai": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "1/x"],
    "Arti": ["Sama penting", "Antara 1 dan 3", "Sedikit lebih penting", "Antara 3 dan 5",
             "Lebih penting", "Antara 5 dan 7", "Sangat lebih penting", "Antara 7 dan 9",
             "Mutlak lebih penting", "Kebalikan (resiprokal)"],
})


# --------------------------------------------------------------------------- AHP
@dataclass
class AHPResult:
    matrix: pd.DataFrame          # A2: matriks perbandingan berpasangan
    col_sum: pd.Series            # A3: jumlah kolom S_j
    normalized: pd.DataFrame      # A4: n_ij = a_ij / S_j
    row_sum: pd.Series            # jumlah baris matriks normalisasi
    weights: pd.Series            # A5: w_i
    lambda_max: float             # A6
    ci: float                     # A7
    ri: float
    cr: float                     # A8

    @property
    def consistent(self) -> bool:
        return self.cr <= 0.1


def build_pairwise(criteria: list[str], pairs: dict[tuple[str, str], float]) -> pd.DataFrame:
    """Bangun matriks resiprokal dari nilai a_ij untuk i < j (urutan `criteria`)."""
    n = len(criteria)
    a = np.ones((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            v = float(pairs.get((criteria[i], criteria[j]), 1.0))
            a[i, j] = v
            a[j, i] = 1.0 / v
    return pd.DataFrame(a, index=criteria, columns=criteria)


def ahp(matrix: pd.DataFrame) -> AHPResult:
    a = matrix.to_numpy(dtype=float)
    n = a.shape[0]
    col_sum = a.sum(axis=0)
    norm = a / col_sum
    row_sum = norm.sum(axis=1)
    w = row_sum / n
    lambda_max = float((col_sum * w).sum())       # sama dengan metode paper: Σ(S_j × w_j)
    ci = (lambda_max - n) / (n - 1) if n > 1 else 0.0
    ri = RI_TABLE.get(n, 1.59)
    cr = ci / ri if ri > 0 else 0.0
    idx = matrix.index
    return AHPResult(
        matrix=matrix,
        col_sum=pd.Series(col_sum, index=idx),
        normalized=pd.DataFrame(norm, index=idx, columns=idx),
        row_sum=pd.Series(row_sum, index=idx),
        weights=pd.Series(w, index=idx),
        lambda_max=lambda_max, ci=ci, ri=ri, cr=cr,
    )


# ------------------------------------------------------------------------ TOPSIS
@dataclass
class TOPSISResult:
    decision: pd.DataFrame        # T1: X
    divisor: pd.Series            # √Σx²
    normalized: pd.DataFrame      # T2: R
    weighted: pd.DataFrame        # T3: Y
    ideal_pos: pd.Series          # T4: A+
    ideal_neg: pd.Series          # T4: A-
    s_pos: pd.Series              # T5: S+
    s_neg: pd.Series              # T5: S-
    preference: pd.Series         # T6: V
    ranking: pd.DataFrame         # T7


def topsis(decision: pd.DataFrame, weights: pd.Series, types: dict[str, str]) -> TOPSISResult:
    x = decision.astype(float)
    w = weights.reindex(x.columns).astype(float)
    divisor = np.sqrt((x ** 2).sum(axis=0))
    r = x / divisor.replace(0, np.nan)
    r = r.fillna(0.0)
    y = r * w
    is_cost = pd.Series({c: types.get(c, "benefit") == "cost" for c in x.columns})
    a_pos = pd.Series({c: (y[c].min() if is_cost[c] else y[c].max()) for c in x.columns})
    a_neg = pd.Series({c: (y[c].max() if is_cost[c] else y[c].min()) for c in x.columns})
    s_pos = np.sqrt(((y - a_pos) ** 2).sum(axis=1))
    s_neg = np.sqrt(((y - a_neg) ** 2).sum(axis=1))
    total = (s_pos + s_neg).replace(0, np.nan)
    v = (s_neg / total).fillna(0.0)
    ranking = (pd.DataFrame({"S+": s_pos, "S-": s_neg, "V": v})
               .sort_values("V", ascending=False))
    ranking.insert(0, "Ranking", range(1, len(ranking) + 1))
    return TOPSISResult(x, divisor, r, y, a_pos, a_neg, s_pos, s_neg, v, ranking)


# ------------------------------------------------------------------------ PRESET
PAPER_CRITERIA = pd.DataFrame({
    "Kode": ["CS", "RR", "BT", "UL", "FT"],
    "Kriteria": ["Chipset", "RAM & ROM", "Baterai", "Ukuran Layar", "Fitur Tambahan"],
    "Jenis": ["benefit"] * 5,
})
PAPER_DECISION = pd.DataFrame(
    [[3.8702, 3.8279, 3.74484, 4.0129, 3.8099],
     [4.0335, 4.2379, 4.0335, 3.8294, 4.1600],
     [4.1145, 3.9894, 4.1988, 4.0657, 4.1988],
     [4.1773, 4.1333, 4.2904, 4.1442, 3.9645],
     [3.8425, 3.9841, 3.9309, 3.7320, 3.6171]],
    index=["Realme", "Infinix", "Xiaomi", "Samsung", "Vivo"],
    columns=["CS", "RR", "BT", "UL", "FT"],
)
# a_ij untuk i < j (urutan CS, RR, BT, UL, FT) — pertimbangan pembeli skala Saaty
PAPER_PAIRS = {
    ("CS", "RR"): 1 / 2, ("CS", "BT"): 1 / 3, ("CS", "UL"): 1 / 5, ("CS", "FT"): 1 / 3,
    ("RR", "BT"): 1 / 2, ("RR", "UL"): 1 / 4, ("RR", "FT"): 1 / 2,
    ("BT", "UL"): 1 / 2, ("BT", "FT"): 1.0,
    ("UL", "FT"): 2.0,
}

# Preset diperluas: +3 merk, +1 kriteria cost (Harga). Nilai tambahan adalah ILUSTRASI.
EXT_CRITERIA = pd.concat([PAPER_CRITERIA, pd.DataFrame({
    "Kode": ["HG"], "Kriteria": ["Harga (juta Rp)"], "Jenis": ["cost"]})], ignore_index=True)
EXT_DECISION = pd.concat([PAPER_DECISION, pd.DataFrame(
    [[4.05, 4.10, 4.00, 3.95, 3.85],
     [3.95, 3.90, 4.05, 3.90, 4.05],
     [3.80, 3.95, 4.10, 3.85, 3.70]],
    index=["POCO", "OPPO", "Tecno"], columns=PAPER_DECISION.columns)])
EXT_DECISION["HG"] = [2.6, 2.3, 2.5, 2.9, 2.7, 2.6, 2.8, 2.2]
EXT_PAIRS = dict(PAPER_PAIRS)
EXT_PAIRS.update({("CS", "HG"): 1 / 3, ("RR", "HG"): 1 / 2, ("BT", "HG"): 1.0,
                  ("UL", "HG"): 2.0, ("FT", "HG"): 1.0})

PRESETS = {
    "Data paper (5 merk × 5 kriteria)": (PAPER_CRITERIA, PAPER_DECISION, PAPER_PAIRS),
    "Contoh diperluas (8 merk × 6 kriteria, ada Harga)": (EXT_CRITERIA, EXT_DECISION, EXT_PAIRS),
}


# ----------------------------------------------------------------- KATALOG
# Daftar kriteria yang bisa dipilih (ceklis). Kode, nama, jenis, satuan.
CRITERIA_CATALOG = pd.DataFrame([
    ("CS", "Chipset", "benefit", "skor 1–5"),
    ("RR", "RAM & ROM", "benefit", "skor 1–5"),
    ("BT", "Baterai", "benefit", "skor 1–5"),
    ("UL", "Ukuran Layar", "benefit", "skor 1–5"),
    ("FT", "Fitur Tambahan", "benefit", "skor 1–5"),
    ("RF", "Refresh Rate Layar", "benefit", "skor 1–5"),
    ("PD", "Sistem Pendingin", "benefit", "skor 1–5"),
    ("KM", "Kamera", "benefit", "skor 1–5"),
    ("HG", "Harga", "cost", "juta Rp"),
], columns=["Kode", "Kriteria", "Jenis", "Satuan"])

BRAND_CATALOG = ["Realme", "Infinix", "Xiaomi", "Samsung", "Vivo",
                 "POCO", "OPPO", "Tecno", "iQOO", "Motorola"]

PAPER_CODES = list(PAPER_DECISION.columns)
PAPER_BRANDS = list(PAPER_DECISION.index)

# Tingkat kepentingan bawaan untuk membuat nilai awal slider kriteria non-paper.
_IMPORTANCE = {"CS": 1.0, "RR": 1.5, "BT": 3.0, "UL": 5.0, "FT": 3.0,
               "RF": 2.5, "PD": 2.0, "KM": 1.0, "HG": 3.0}
_SAATY = [9, 8, 7, 6, 5, 4, 3, 2, 1, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 6, 1 / 7, 1 / 8, 1 / 9]


def default_pair(a: str, b: str) -> float:
    """Nilai awal a_ab: dari pertimbangan paper jika ada, selain itu dari rasio kepentingan."""
    if (a, b) in PAPER_PAIRS:
        return PAPER_PAIRS[(a, b)]
    if (b, a) in PAPER_PAIRS:
        return 1 / PAPER_PAIRS[(b, a)]
    ratio = _IMPORTANCE.get(a, 1.0) / _IMPORTANCE.get(b, 1.0)
    return min(_SAATY, key=lambda s: abs(np.log(s) - np.log(ratio)))


_BRAND_LEVEL = {"Realme": 0.00, "Infinix": 0.05, "Xiaomi": 0.15, "Samsung": 0.15, "Vivo": -0.10,
                "POCO": 0.15, "OPPO": 0.00, "Tecno": -0.05, "iQOO": 0.20, "Motorola": -0.05}
_BRAND_PRICE = {"Realme": 2.6, "Infinix": 2.3, "Xiaomi": 2.5, "Samsung": 2.9, "Vivo": 2.7,
                "POCO": 2.6, "OPPO": 2.8, "Tecno": 2.2, "iQOO": 2.9, "Motorola": 2.5}


def _noise(seed: int, brand: str, crit: str) -> float:
    """Angka acak -1..1 yang stabil untuk kombinasi (seed, merk, kriteria)."""
    import zlib
    h = zlib.crc32(f"{seed}|{brand}|{crit}".encode())
    return np.random.default_rng(h).uniform(-1, 1)


def synthetic_matrix(brands: list[str], codes: list[str], seed: int = 1, use_paper: bool = True) -> pd.DataFrame:
    """Matriks keputusan sintetis. Skor kepuasan 1–5 untuk kriteria benefit, harga (juta Rp) untuk HG.

    Jika use_paper=True, kombinasi merk × kriteria yang ada di paper memakai nilai asli paper.
    """
    rows = {}
    for b in brands:
        row = {}
        for c in codes:
            if use_paper and b in PAPER_BRANDS and c in PAPER_CODES:
                row[c] = float(PAPER_DECISION.loc[b, c])
            elif c == "HG":
                row[c] = round(_BRAND_PRICE.get(b, 2.6) + 0.15 * _noise(seed, b, c), 2)
            else:
                v = 3.9 + _BRAND_LEVEL.get(b, 0.0) + 0.35 * _noise(seed, b, c)
                row[c] = round(float(np.clip(v, 1, 5)), 4)
        rows[b] = row
    df = pd.DataFrame.from_dict(rows, orient="index")[codes]
    df.index.name = "Merk"
    return df
