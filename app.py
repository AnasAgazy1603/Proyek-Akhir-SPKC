"""Sistem Pendukung Keputusan Pemilihan HP Gaming — AHP + TOPSIS (Streamlit).

Jalankan:  streamlit run app.py
"""
from __future__ import annotations

from fractions import Fraction

import altair as alt
import pandas as pd
import streamlit as st

from spk import (BRAND_CATALOG, CRITERIA_CATALOG, PAPER_BRANDS, PAPER_CODES, SAATY_SCALE,
                 ahp, build_pairwise, default_pair, synthetic_matrix, topsis)

st.set_page_config(page_title="Pemilihan HP Gaming · AHP–TOPSIS", page_icon="📱", layout="wide")

# --------------------------------------------------------------------- helpers
SAATY_VALUES = [9, 8, 7, 6, 5, 4, 3, 2, 1, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 6, 1 / 7, 1 / 8, 1 / 9]
NAMES = dict(zip(CRITERIA_CATALOG["Kode"], CRITERIA_CATALOG["Kriteria"]))
TYPES = dict(zip(CRITERIA_CATALOG["Kode"], CRITERIA_CATALOG["Jenis"]))
UNITS = dict(zip(CRITERIA_CATALOG["Kode"], CRITERIA_CATALOG["Satuan"]))
ALL_CODES = list(CRITERIA_CATALOG["Kode"])


def frac(v: float) -> str:
    f = Fraction(v).limit_denominator(9)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def nearest_saaty(v: float) -> float:
    return min(SAATY_VALUES, key=lambda s: abs(s - v))


def fmt(df: pd.DataFrame | pd.Series, digits: int = 4):
    if isinstance(df, pd.Series):
        df = df.to_frame()
    return df.round(digits)


def hbar(series: pd.Series, color: str):
    df = series.rename("nilai").rename_axis("label").reset_index()
    base = alt.Chart(df).encode(
        y=alt.Y("label:N", sort="-x", title=None),
        x=alt.X("nilai:Q", title=None, axis=alt.Axis(labels=False, ticks=False, grid=False)))
    bars = base.mark_bar(color=color, cornerRadiusEnd=3)
    text = base.mark_text(align="left", dx=4).encode(text=alt.Text("nilai:Q", format=".4f"))
    return (bars + text).properties(height=max(160, 38 * len(df)))


def seed_widget(key: str, value) -> None:
    """Streamlit menghapus state widget yang tidak tampil; isi ulang dari penyimpanan permanen."""
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------------------------------------------------------- state awal
ss = st.session_state
if "sel_crit" not in ss:
    ss.sel_crit = set(PAPER_CODES)
    ss.sel_brand = set(PAPER_BRANDS)
    ss.seed = 1
    ss.use_paper = True
    ss.pairs = {}


def reroll():
    ss.seed += 1
    ss.w_seed = ss.seed


def reset_pairs():
    ss.pairs = {}
    for k in [k for k in ss if str(k).startswith("pair_")]:
        del ss[k]


def pick_paper():
    ss.sel_crit, ss.sel_brand, ss.use_paper = set(PAPER_CODES), set(PAPER_BRANDS), True
    for c in ALL_CODES:
        ss[f"ck_c_{c}"] = c in ss.sel_crit
    for b in BRAND_CATALOG:
        ss[f"ck_b_{b}"] = b in ss.sel_brand
    ss.w_use_paper = True


def pick_all():
    ss.sel_crit, ss.sel_brand = set(ALL_CODES), set(BRAND_CATALOG)
    for c in ALL_CODES:
        ss[f"ck_c_{c}"] = True
    for b in BRAND_CATALOG:
        ss[f"ck_b_{b}"] = True


# --------------------------------------------------------------------- sidebar
PAGES = ["🏠 Beranda", "✅ Pilih Kriteria & HP", "⚖️ Pertimbangan Pembeli", "🔍 Transparansi Alur", "🏆 Hasil"]
with st.sidebar:
    st.markdown("## 📱 Menu")
    page = st.radio("Menu", PAGES, key="page", label_visibility="collapsed")

st.title("📱 Pemilihan HP Gaming")
st.caption("Sistem pendukung keputusan dengan metode AHP (bobot kriteria) + TOPSIS (ranking HP)")

# ============================================================ PILIH (ceklis)
if page == PAGES[1]:
    st.subheader("1 · Pilih kriteria")
    st.markdown("Ceklis kriteria yang ingin dipertimbangkan. **Benefit** = makin besar makin baik, "
                "**cost** = makin kecil makin baik (mis. harga).")
    cols = st.columns(3)
    for k, c in enumerate(ALL_CODES):
        seed_widget(f"ck_c_{c}", c in ss.sel_crit)
        with cols[k % 3]:
            on = st.checkbox(f"{NAMES[c]}  ·  _{TYPES[c]}_", key=f"ck_c_{c}")
        (ss.sel_crit.add if on else ss.sel_crit.discard)(c)

    st.subheader("2 · Pilih HP (alternatif)")
    cols = st.columns(5)
    for k, b in enumerate(BRAND_CATALOG):
        seed_widget(f"ck_b_{b}", b in ss.sel_brand)
        with cols[k % 5]:
            on = st.checkbox(b, key=f"ck_b_{b}")
        (ss.sel_brand.add if on else ss.sel_brand.discard)(b)

    b1, b2, _ = st.columns([1, 1, 3])
    b1.button("Pilihan bawaan (5 × 5)", on_click=pick_paper, use_container_width=True)
    b2.button("Pilih semua", on_click=pick_all, use_container_width=True)

# --------------------------------------------------------- perhitungan inti
codes = [c for c in ALL_CODES if c in ss.sel_crit]
brands = [b for b in BRAND_CATALOG if b in ss.sel_brand]
types = {c: TYPES[c] for c in codes}
problems = []
if len(codes) < 2:
    problems.append("Pilih minimal 2 kriteria.")
if len(brands) < 2:
    problems.append("Pilih minimal 2 HP.")
valid = not problems

if page == PAGES[1]:
    st.subheader("3 · Matriks keputusan X (sintetis)")
    st.markdown("Nilai setiap HP pada setiap kriteria **dibuat otomatis (sintetis)**: skor kepuasan "
                "1–5 untuk kriteria benefit dan harga (juta Rp) untuk kriteria cost. "
                "Tekan **Acak ulang** untuk membuat set data baru.")
    c1, c2, c3 = st.columns([1, 1, 2])
    seed_widget("w_seed", ss.seed)
    ss.seed = int(c1.number_input("Seed acak", min_value=0, step=1, key="w_seed"))
    c2.write("")
    c2.button("🎲 Acak ulang", on_click=reroll, use_container_width=True)
    seed_widget("w_use_paper", ss.use_paper)
    ss.use_paper = c3.toggle("Pakai nilai survei asli untuk 5 merk × 5 kriteria awal", key="w_use_paper")

X = synthetic_matrix(brands, codes, ss.seed, ss.use_paper) if valid else None

if page == PAGES[1]:
    if valid:
        st.dataframe(X.round(4), use_container_width=True)
        st.caption(f"{len(brands)} HP × {len(codes)} kriteria. Lanjut ke menu **⚖️ Pertimbangan Pembeli**.")
    else:
        st.warning(" ".join(problems))

pair_list = [(codes[i], codes[j]) for i in range(len(codes)) for j in range(i + 1, len(codes))]
for a, b in pair_list:
    ss.pairs.setdefault((a, b), nearest_saaty(default_pair(a, b)))

# ======================================================= PERTIMBANGAN PEMBELI
if page == PAGES[2]:
    st.subheader("Pertimbangan pembeli (perbandingan berpasangan)")
    st.markdown("Anggap Anda adalah **calon pembeli**. Untuk setiap pasangan, geser ke arah kriteria yang "
                "menurut Anda **lebih penting**, lalu pilih seberapa kali lebih penting (skala Saaty 1–9). "
                f"Untuk {len(codes)} kriteria ada **{len(pair_list)} pasang** perbandingan.")
    with st.expander("Lihat skala Saaty"):
        st.dataframe(SAATY_SCALE, hide_index=True, use_container_width=True)
    cols = st.columns(2)
    for k, (a, b) in enumerate(pair_list):
        def label(v, a=a, b=b):
            if abs(v - 1) < 1e-9:
                return "Sama penting (1)"
            return f"{NAMES[a]} {frac(v)}×" if v > 1 else f"{NAMES[b]} {frac(1 / v)}×"
        key = f"pair_{a}_{b}"
        seed_widget(key, ss.pairs[(a, b)])
        with cols[k % 2]:
            ss.pairs[(a, b)] = st.select_slider(f"**{NAMES[a]}** vs **{NAMES[b]}**", options=SAATY_VALUES,
                                                format_func=label, key=key)
    st.button("↺ Kembalikan ke nilai bawaan", on_click=reset_pairs)

pairs = {p: ss.pairs[p] for p in pair_list}
matrix = build_pairwise(codes, pairs) if codes else None
res = ahp(matrix) if len(codes) >= 2 else None
t = topsis(X, res.weights, types) if valid else None

if page == PAGES[2] and res is not None:
    st.divider()
    st.markdown("**Hasil sementara**")
    c1, c2 = st.columns([1, 1.4])
    c1.metric("Consistency Ratio (CR)", f"{res.cr:.5f}", "konsisten" if res.consistent else "tidak konsisten",
              delta_color="normal" if res.consistent else "inverse")
    c2.altair_chart(hbar(pd.Series(res.weights.values, index=[NAMES[c] for c in codes]), "#0FA3B1"),
                    use_container_width=True)
    st.caption("Detail perhitungan langkah demi langkah ada di menu **🔍 Transparansi Alur**.")

# ===================================================================== BERANDA
FLOW = """
digraph {
  rankdir=LR; node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 color="#0FA3B1" fillcolor="#E6F6F7"];
  A1 [label="A1\\nHierarki"]; A2 [label="A2\\nPertimbangan\\n& matriks"]; A3 [label="A3\\nJumlah kolom"];
  A4 [label="A4\\nNormalisasi"]; A5 [label="A5\\nBobot w"]; A6 [label="A6\\nλ maks"]; A7 [label="A7\\nCI"];
  A8 [label="A8\\nCR ≤ 0,1 ?" shape=diamond fillcolor="#FDE9B8" color="#F7B32B"];
  node [color="#3E7CB1" fillcolor="#E5EEF7"];
  T1 [label="T1\\nMatriks X"]; T2 [label="T2\\nNormalisasi R"]; T3 [label="T3\\nY = w × R"];
  T4 [label="T4\\nA⁺, A⁻"]; T5 [label="T5\\nS⁺, S⁻"]; T6 [label="T6\\nV"]; T7 [label="T7\\nRanking" fillcolor="#16213E" fontcolor="white"];
  A1->A2->A3->A4->A5->A6->A7->A8;
  A8->A2 [label="Tidak: revisi" color="#E4572E" fontcolor="#E4572E" constraint=false];
  A8->T3 [label="Ya: bobot w" color="#2E9E6B" fontcolor="#2E9E6B"];
  T1->T2->T3->T4->T5->T6->T7;
}"""

if page == PAGES[0]:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("AHP — Analytical Hierarchy Process")
        st.markdown(
            "Masalah disusun menjadi **hierarki** (Tujuan → Kriteria → Alternatif), lalu pembeli "
            "membandingkan kriteria **dua per dua**: *\"kriteria A berapa kali lebih penting dari "
            "kriteria B?\"*. Output-nya adalah **bobot kriteria** (total = 1), dan konsistensi "
            "penilaian dicek dengan **CR ≤ 0,1**.")
        st.dataframe(SAATY_SCALE, hide_index=True, use_container_width=True)
    with c2:
        st.subheader("TOPSIS")
        st.markdown(
            "*Technique for Order Preference by Similarity to Ideal Solution*. HP terbaik adalah yang "
            "**paling dekat dengan solusi ideal positif (A⁺)** — gabungan nilai terbaik — dan **paling jauh "
            "dari solusi ideal negatif (A⁻)** — gabungan nilai terburuk. Hasilnya berupa nilai preferensi "
            "**V** antara 0 dan 1.")
        st.info("**Peran gabungan:** AHP menjawab *kriteria mana yang paling penting?*, "
                "TOPSIS menjawab *HP mana yang paling mendekati ideal?*. "
                "Keduanya bertemu di langkah T3: **Y = w × R**.")
        st.markdown("**Cara memakai aplikasi:**\n"
                    "1. **✅ Pilih Kriteria & HP** — ceklis kriteria dan HP yang ingin dibandingkan.\n"
                    "2. **⚖️ Pertimbangan Pembeli** — tentukan kriteria mana yang lebih penting.\n"
                    "3. **🔍 Transparansi Alur** — lihat rumus dan tabel setiap langkah.\n"
                    "4. **🏆 Hasil** — lihat ranking dan kesimpulan.")
    st.subheader("Alur pengerjaan")
    st.graphviz_chart(FLOW, use_container_width=True)

# ========================================================== TRANSPARANSI ALUR
if page == PAGES[3]:
    if not valid:
        st.warning(" ".join(problems) + " (menu ✅ Pilih Kriteria & HP)")
        st.stop()
    st.markdown("Seluruh langkah perhitungan **AHP** (A1–A8) lalu **TOPSIS** (T1–T7), lengkap dengan rumus, "
                "artinya, dan tabel hasilnya, berdasarkan pilihan dan pertimbangan Anda saat ini.")
    st.graphviz_chart(FLOW, use_container_width=True)

    st.header("Bagian 1 · AHP — menentukan bobot kriteria")
    st.subheader("A1 · Struktur hierarki")
    st.markdown("Hierarki memecah masalah menjadi **tujuan** (memilih HP gaming terbaik), "
                f"**{len(codes)} kriteria**, dan **{len(brands)} HP** sebagai alternatif.")
    g = ['digraph { node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11];',
         'G [label="Memilih HP Gaming Terbaik" fillcolor="#16213E" fontcolor="white"];']
    g += [f'"c_{c}" [label="{NAMES[c]}" fillcolor="#0FA3B1" fontcolor="white"]; G -> "c_{c}";' for c in codes]
    g += [f'"m_{m}" [label="{m}" fillcolor="#E5EEF7"];' for m in brands]
    g += [f'"c_{c}" -> "m_{m}" [color="#B8C4D0" arrowsize=0.5];' for c in codes for m in brands]
    g.append("}")
    st.graphviz_chart("\n".join(g), use_container_width=True)

    st.subheader("A2 · Matriks perbandingan berpasangan")
    st.markdown("Pertimbangan pembeli dimasukkan ke matriks. Baris *i* kolom *j* = kriteria *i* sekian kali "
                "lebih penting dari kriteria *j*. Diagonal = 1 dan berlaku sifat resiprokal:")
    st.latex(r"a_{ii} = 1 \qquad a_{ji} = \frac{1}{a_{ij}}")
    st.dataframe(matrix.map(frac) if hasattr(matrix, "map") else matrix.applymap(frac), use_container_width=True)

    st.subheader("A3 · Jumlah setiap kolom")
    st.latex(r"S_j = \sum_{i=1}^{n} a_{ij}")
    st.markdown("**Artinya:** semua angka dalam satu kolom dijumlahkan dari atas ke bawah. "
                "Hasilnya dipakai sebagai pembagi di A4 dan untuk menghitung λ maks di A6.")
    st.dataframe(fmt(pd.concat([matrix, res.col_sum.to_frame("Jumlah (Sⱼ)").T])), use_container_width=True)

    st.subheader("A4 · Normalisasi matriks")
    st.latex(r"n_{ij} = \frac{a_{ij}}{S_j}")
    st.markdown("**Artinya:** setiap angka dibagi jumlah kolomnya, sehingga setiap kolom berjumlah 1 "
                "dan menjadi proporsi kepentingan yang adil untuk dibandingkan.")
    st.dataframe(fmt(res.normalized.assign(**{"Σ baris": res.row_sum})), use_container_width=True)

    st.subheader("A5 · Bobot setiap kriteria")
    st.latex(r"w_i = \frac{\sum_{j=1}^{n} n_{ij}}{n}")
    st.markdown(f"**Artinya:** jumlah baris hasil normalisasi dibagi banyaknya kriteria (n = {len(codes)}). "
                "Inilah output utama AHP yang dikirim ke TOPSIS.")
    wdf = pd.DataFrame({"Kriteria": [NAMES[c] for c in codes], "Bobot": res.weights.values}, index=codes)
    c1, c2 = st.columns([1, 1.4])
    c1.dataframe(wdf.round(4), use_container_width=True)
    c2.altair_chart(hbar(wdf.set_index("Kriteria")["Bobot"], "#0FA3B1"), use_container_width=True)

    st.subheader("A6–A8 · Uji konsistensi")
    st.latex(r"\lambda_{maks} = \sum_{j=1}^{n} (S_j \times w_j) \qquad CI = \frac{\lambda_{maks}-n}{n-1}"
             r" \qquad CR = \frac{CI}{RI}")
    st.markdown("**Artinya:** jumlah kolom dikali bobot lalu dijumlahkan (λ maks). Jika konsisten sempurna, "
                f"λ maks = n = {len(codes)}. CI mengukur penyimpangannya, lalu dibagi Random Index (RI) "
                "agar terstandar menjadi CR. Syarat: **CR ≤ 0,1**.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("λ maks", f"{res.lambda_max:.5f}")
    m2.metric("CI", f"{res.ci:.5f}")
    m3.metric(f"RI (n = {len(codes)})", f"{res.ri:.2f}")
    m4.metric("CR", f"{res.cr:.5f}")
    if res.consistent:
        st.success(f"CR = {res.cr:.5f} ≤ 0,1 → pertimbangan **KONSISTEN**, bobot sah dipakai di TOPSIS.")
    else:
        st.error(f"CR = {res.cr:.5f} > 0,1 → pertimbangan **TIDAK KONSISTEN**. "
                 "Revisi di menu ⚖️ Pertimbangan Pembeli (cari perbandingan yang tidak logis).")

    st.header("Bagian 2 · TOPSIS — merangking HP")
    st.markdown("Bobot dari AHP: " + ", ".join(f"**{c}** = {res.weights[c]:.4f}" for c in codes))

    st.subheader("T1 · Matriks keputusan X")
    st.markdown("Nilai kinerja setiap HP (baris) pada setiap kriteria (kolom), dari data sintetis. "
                "Jenis kriteria: " + ", ".join(f"{c} = {types[c]}" for c in codes) + ".")
    st.dataframe(fmt(t.decision), use_container_width=True)

    st.subheader("T2 · Normalisasi (R)")
    st.latex(r"r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{i=1}^{m} x_{ij}^2}}")
    st.markdown("**Artinya:** setiap nilai dibagi akar dari jumlah kuadrat satu kolom, agar skala "
                "semua kriteria setara (satuan bisa berbeda: skor, rupiah).")
    st.dataframe(fmt(pd.concat([t.normalized, t.divisor.to_frame("Pembagi √Σx²").T])), use_container_width=True)

    st.subheader("T3 · Normalisasi terbobot (Y) — titik temu AHP & TOPSIS")
    st.latex(r"y_{ij} = w_j \times r_{ij}")
    st.markdown("**Artinya:** setiap nilai R dikali bobot kriterianya dari AHP, sehingga kriteria "
                "yang lebih penting memberi pengaruh lebih besar.")
    st.dataframe(fmt(t.weighted), use_container_width=True)

    st.subheader("T4 · Solusi ideal positif (A⁺) dan negatif (A⁻)")
    st.latex(r"A^+_j = \begin{cases}\max_i y_{ij} & \text{benefit}\\ \min_i y_{ij} & \text{cost}\end{cases}"
             r"\qquad A^-_j = \begin{cases}\min_i y_{ij} & \text{benefit}\\ \max_i y_{ij} & \text{cost}\end{cases}")
    st.markdown("**Artinya:** A⁺ = \"HP sempurna\" (nilai terbaik tiap kriteria), "
                "A⁻ = \"HP terburuk\" (nilai terburuk tiap kriteria). Untuk kriteria cost (harga), "
                "nilai terbaik adalah yang paling kecil.")
    st.dataframe(fmt(pd.DataFrame({"A⁺": t.ideal_pos, "A⁻": t.ideal_neg}).T), use_container_width=True)

    st.subheader("T5 · Jarak ke solusi ideal (S⁺, S⁻)")
    st.latex(r"S_i^+ = \sqrt{\sum_j (y_{ij} - A_j^+)^2} \qquad S_i^- = \sqrt{\sum_j (y_{ij} - A_j^-)^2}")
    st.markdown("**Artinya:** selisih nilai HP dengan A⁺ (atau A⁻) dikuadratkan, dijumlahkan, lalu diakar "
                "(jarak Euclidean). **S⁺ kecil** = dekat HP sempurna, **S⁻ besar** = jauh dari HP terburuk.")
    st.dataframe(fmt(pd.DataFrame({"S⁺": t.s_pos, "S⁻": t.s_neg})), use_container_width=True)

    st.subheader("T6 · Nilai preferensi (V)")
    st.latex(r"V_i = \frac{S_i^-}{S_i^+ + S_i^-}")
    st.markdown("**Artinya:** jarak ke HP terburuk dibagi total jarak. Nilainya 0–1, makin mendekati 1 makin baik.")
    st.dataframe(fmt(t.preference.to_frame("V")), use_container_width=True)

    st.subheader("T7 · Ranking")
    st.dataframe(t.ranking.round(4), use_container_width=True)
    st.altair_chart(hbar(t.ranking["V"], "#3E7CB1"), use_container_width=True)

# ======================================================================= HASIL
if page == PAGES[4]:
    if not valid:
        st.warning(" ".join(problems) + " (menu ✅ Pilih Kriteria & HP)")
        st.stop()
    rk = t.ranking
    best, second = rk.index[0], rk.index[1]
    top_c, low_c = res.weights.idxmax(), res.weights.idxmin()
    if not res.consistent:
        st.warning("CR > 0,1: pertimbangan pembeli belum konsisten, hasil ini belum layak dipakai.")
    c1, c2, c3 = st.columns(3)
    c1.metric("🏆 HP terbaik", best, f"V = {rk['V'].iloc[0]:.4f}")
    c2.metric("Kriteria terpenting", NAMES[top_c], f"bobot {res.weights[top_c]:.4f}")
    c3.metric("Konsistensi (CR)", f"{res.cr:.5f}", "konsisten" if res.consistent else "tidak konsisten",
              delta_color="normal" if res.consistent else "inverse")
    c1, c2 = st.columns([1, 1.2])
    with c1:
        st.subheader("Ranking akhir")
        st.dataframe(rk.round(4), use_container_width=True)
    with c2:
        st.subheader("Nilai preferensi V")
        st.altair_chart(hbar(rk["V"], "#3E7CB1"), use_container_width=True)
    st.subheader("Kesimpulan")
    gap = rk["V"].iloc[0] - rk["V"].iloc[1]
    lines = [
        f"- **AHP:** berdasarkan pertimbangan pembeli, kriteria terpenting adalah **{NAMES[top_c]}** "
        f"({res.weights[top_c]:.2%}) dan yang terendah **{NAMES[low_c]}** ({res.weights[low_c]:.2%}). "
        f"CR = {res.cr:.5f}, sehingga pertimbangan {'konsisten' if res.consistent else '**belum konsisten**'}.",
        f"- **TOPSIS:** HP terbaik adalah **{best}** dengan V = {rk['V'].iloc[0]:.4f}, disusul "
        f"**{second}** (V = {rk['V'].iloc[1]:.4f}, selisih {gap:.4f}).",
        f"- Urutan lengkap: {' > '.join(rk.index)}.",
    ]
    if gap < 0.02:
        lines.append(f"- Selisih peringkat 1 dan 2 sangat tipis, sehingga **{best}** dan **{second}** "
                     "sama-sama layak direkomendasikan.")
    st.markdown("\n".join(lines))
    st.download_button("⬇️ Unduh ranking (CSV)", rk.to_csv().encode("utf-8"), "ranking_topsis.csv", "text/csv")
