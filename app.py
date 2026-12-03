"""SPK Pemilihan Merk Smartphone Gaming — AHP + TOPSIS (Streamlit).

Jalankan:  streamlit run app.py
"""
from __future__ import annotations

from fractions import Fraction

import altair as alt
import pandas as pd
import streamlit as st

from spk import PRESETS, SAATY_SCALE, ahp, build_pairwise, topsis

st.set_page_config(page_title="SPK Smartphone Gaming · AHP–TOPSIS", page_icon="📱", layout="wide")

# --------------------------------------------------------------------- helpers
SAATY_VALUES = [9, 8, 7, 6, 5, 4, 3, 2, 1, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 6, 1 / 7, 1 / 8, 1 / 9]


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


def load_preset(name: str) -> None:
    crit, dec, pairs = PRESETS[name]
    st.session_state.version = st.session_state.get("version", 0) + 1
    st.session_state.crit_base = crit.copy()
    st.session_state.dec_latest = dec.copy()
    st.session_state.dec_base = dec.copy()
    st.session_state.dec_base_key = None
    st.session_state.pairs = dict(pairs)
    st.session_state.preset = name


if "version" not in st.session_state:
    load_preset(list(PRESETS)[0])

# --------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("⚙️ Pengaturan")
    choice = st.selectbox("Pilih data awal", list(PRESETS), index=list(PRESETS).index(st.session_state.preset))
    if st.button("Muat / reset data", use_container_width=True, type="primary") or choice != st.session_state.preset:
        load_preset(choice)
        st.rerun()
    st.caption(
        "**Data paper**: Prakoso & Sulaiman (2025), MATHunesa 13(03). "
        "**Contoh diperluas** menambah POCO, OPPO, Tecno, dan kriteria Harga (cost). "
        "Nilai tambahan itu hanya ilustrasi, silakan ubah sesuai data Anda."
    )
    st.divider()
    st.markdown("**Alur:** Data → AHP (bobot) → TOPSIS (ranking) → Hasil")
    st.caption("Final Project SPKC · Anas Putra Agazy · 25/572881/PPA/07199")

st.title("📱 SPK Pemilihan Merk Smartphone Gaming")
st.markdown("Gabungan metode **AHP** (menentukan bobot kriteria) dan **TOPSIS** (merangking merk). "
            "Semua nilai bisa diubah, dan hasilnya langsung dihitung ulang.")

tab_konsep, tab_data, tab_ahp, tab_topsis, tab_hasil = st.tabs(
    ["📘 Konsep & Alur", "🗂️ Data", "⚖️ AHP", "📊 TOPSIS", "🏆 Hasil"])

# ======================================================================= KONSEP
with tab_konsep:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("AHP — Analytical Hierarchy Process")
        st.markdown(
            "Dikembangkan oleh Thomas L. Saaty. Masalah disusun menjadi **hierarki** "
            "(Tujuan → Kriteria → Alternatif), lalu pembeli membandingkan kriteria **dua per dua**: "
            "*\"kriteria A berapa kali lebih penting dari kriteria B?\"*. "
            "Output-nya adalah **bobot kriteria** (total = 1), dan konsistensi penilaian dicek "
            "dengan **CR ≤ 0,1**.")
        st.dataframe(SAATY_SCALE, hide_index=True, use_container_width=True)
    with c2:
        st.subheader("TOPSIS")
        st.markdown(
            "*Technique for Order Preference by Similarity to Ideal Solution* (Hwang & Yoon, 1981). "
            "Merk terbaik adalah yang **paling dekat dengan solusi ideal positif (A⁺)** — gabungan nilai "
            "terbaik — dan **paling jauh dari solusi ideal negatif (A⁻)** — gabungan nilai terburuk. "
            "Hasilnya berupa nilai preferensi **V** antara 0 dan 1.")
        st.info("**Peran gabungan:** AHP menjawab *kriteria mana yang paling penting?*, "
                "TOPSIS menjawab *merk mana yang paling mendekati ideal?*. "
                "Keduanya bertemu di langkah T3: **Y = w × R**.")
    st.subheader("Alur pengerjaan")
    st.graphviz_chart("""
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
    }""", use_container_width=True)

# ========================================================================= DATA
with tab_data:
    st.subheader("1 · Kriteria")
    st.markdown("Tambah, hapus, atau ubah kriteria. **Kode** dipakai sebagai nama kolom. "
                "**Benefit** = makin besar makin baik (mis. RAM), **cost** = makin kecil makin baik (mis. harga).")
    crit_df = st.data_editor(
        st.session_state.crit_base, key=f"crit_{st.session_state.version}", num_rows="dynamic",
        hide_index=True, use_container_width=True,
        column_config={
            "Kode": st.column_config.TextColumn(required=True, max_chars=10),
            "Kriteria": st.column_config.TextColumn(required=True),
            "Jenis": st.column_config.SelectboxColumn(options=["benefit", "cost"], required=True, default="benefit"),
        })
    crit_df = crit_df.dropna(subset=["Kode"])
    crit_df["Kode"] = crit_df["Kode"].astype(str).str.strip()
    crit_df = crit_df[crit_df["Kode"] != ""].drop_duplicates("Kode")
    crit_df["Kriteria"] = crit_df["Kriteria"].fillna(crit_df["Kode"])
    crit_df["Jenis"] = crit_df["Jenis"].fillna("benefit")
    codes = list(crit_df["Kode"])
    names = dict(zip(crit_df["Kode"], crit_df["Kriteria"]))
    types = dict(zip(crit_df["Kode"], crit_df["Jenis"]))

    st.subheader("2 · Matriks keputusan X (nilai setiap merk pada setiap kriteria)")
    st.markdown("Tambah merk baru di baris paling bawah. Pada data paper, nilainya adalah rata-rata "
                "skor **Likert 1–5** dari responden (makin tinggi makin baik).")
    dec_key = f"dec_{st.session_state.version}_{'|'.join(codes)}"
    if st.session_state.dec_base_key != dec_key:
        base = st.session_state.dec_latest.reindex(columns=codes)
        base = base.fillna(3.0)
        base.index.name = "Merk"
        st.session_state.dec_base = base
        st.session_state.dec_base_key = dec_key
    dec_in = st.session_state.dec_base.reset_index()
    dec_out = st.data_editor(
        dec_in, key=dec_key, num_rows="dynamic", hide_index=True, use_container_width=True,
        column_config={"Merk": st.column_config.TextColumn(required=True),
                       **{c: st.column_config.NumberColumn(f"{c} · {names[c]}", format="%.4f", required=True)
                          for c in codes}})
    dec_out = dec_out.dropna(subset=["Merk"])
    dec_out["Merk"] = dec_out["Merk"].astype(str).str.strip()
    dec_out = dec_out[dec_out["Merk"] != ""].drop_duplicates("Merk").set_index("Merk")
    dec_out = dec_out.reindex(columns=codes).apply(pd.to_numeric, errors="coerce")
    st.session_state.dec_latest = dec_out
    st.caption(f"{len(dec_out)} merk × {len(codes)} kriteria")

valid = True
problems = []
if len(codes) < 2:
    problems.append("Minimal 2 kriteria.")
if len(dec_out) < 2:
    problems.append("Minimal 2 merk.")
if dec_out.isna().any().any():
    problems.append("Masih ada nilai kosong di matriks keputusan.")
if (dec_out < 0).any().any():
    problems.append("Nilai matriks keputusan tidak boleh negatif.")
if problems:
    valid = False

# ========================================================================== AHP
with tab_ahp:
    st.subheader("A1 · Struktur hierarki")
    st.markdown("Hierarki memecah masalah menjadi **tujuan** (memilih smartphone gaming terbaik), "
                f"**{len(codes)} kriteria**, dan **{len(dec_out)} merk** sebagai alternatif.")
    if valid:
        g = ['digraph { node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11];',
             'G [label="Memilih Smartphone Gaming Terbaik" fillcolor="#16213E" fontcolor="white"];']
        g += [f'"c_{c}" [label="{names[c]}" fillcolor="#0FA3B1" fontcolor="white"]; G -> "c_{c}";' for c in codes]
        g += [f'"m_{m}" [label="{m}" fillcolor="#E5EEF7"];' for m in dec_out.index]
        g += [f'"c_{c}" -> "m_{m}" [color="#B8C4D0" arrowsize=0.5];' for c in codes for m in dec_out.index]
        g.append("}")
        st.graphviz_chart("\n".join(g), use_container_width=True)

    st.subheader("A2 · Pertimbangan pembeli (perbandingan berpasangan)")
    st.markdown("Anggap Anda adalah **calon pembeli**. Untuk setiap pasangan, geser ke arah kriteria yang "
                "menurut Anda **lebih penting**, dan pilih seberapa kali lebih penting (skala Saaty 1–9). "
                f"Untuk {len(codes)} kriteria ada **{len(codes) * (len(codes) - 1) // 2} pasang** perbandingan.")
    pairs: dict[tuple[str, str], float] = {}
    pair_list = [(codes[i], codes[j]) for i in range(len(codes)) for j in range(i + 1, len(codes))]
    cols = st.columns(2)
    for k, (a, b) in enumerate(pair_list):
        default = st.session_state.pairs.get((a, b))
        if default is None and (b, a) in st.session_state.pairs:
            default = 1 / st.session_state.pairs[(b, a)]
        default = nearest_saaty(default if default else 1.0)

        def label(v, a=a, b=b):
            if abs(v - 1) < 1e-9:
                return "Sama penting (1)"
            return f"{names[a]} {frac(v)}×" if v > 1 else f"{names[b]} {frac(1 / v)}×"

        with cols[k % 2]:
            v = st.select_slider(f"**{names[a]}** vs **{names[b]}**", options=SAATY_VALUES, value=default,
                                 format_func=label, key=f"pair_{st.session_state.version}_{a}_{b}")
        pairs[(a, b)] = v
    st.session_state.pairs.update(pairs)

    matrix = build_pairwise(codes, pairs)
    res = ahp(matrix)
    st.markdown("Pertimbangan di atas dimasukkan ke matriks. Baris *i* kolom *j* = kriteria *i* sekian kali "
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
    wdf = pd.DataFrame({"Kriteria": [names[c] for c in codes], "Bobot": res.weights.values}, index=codes)
    c1, c2 = st.columns([1, 1.4])
    c1.dataframe(wdf.round(4), use_container_width=True)
    c2.altair_chart(hbar(wdf.set_index("Kriteria")["Bobot"], "#0FA3B1"), use_container_width=True)

    st.subheader("A6–A8 · Uji konsistensi")
    st.latex(r"\lambda_{maks} = \sum_{j=1}^{n} (S_j \times w_j) \qquad CI = \frac{\lambda_{maks}-n}{n-1} \qquad CR = \frac{CI}{RI}")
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
                 "Revisi pertimbangan di A2 (cari perbandingan yang tidak logis).")

# ======================================================================= TOPSIS
with tab_topsis:
    if not valid:
        st.warning("Perbaiki data dulu: " + " ".join(problems))
    else:
        if not res.consistent:
            st.warning("CR AHP > 0,1. Perhitungan tetap ditampilkan, tetapi bobotnya belum layak dipakai.")
        t = topsis(dec_out, res.weights, types)
        st.markdown("Bobot dari AHP: " + ", ".join(f"**{c}** = {res.weights[c]:.4f}" for c in codes))

        st.subheader("T1 · Matriks keputusan X")
        st.markdown("Nilai kinerja setiap merk (baris) pada setiap kriteria (kolom). "
                    "Jenis kriteria: " + ", ".join(f"{c} = {types[c]}" for c in codes) + ".")
        st.dataframe(fmt(t.decision), use_container_width=True)

        st.subheader("T2 · Normalisasi (R)")
        st.latex(r"r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{i=1}^{m} x_{ij}^2}}")
        st.markdown("**Artinya:** setiap nilai dibagi akar dari jumlah kuadrat satu kolom, agar skala "
                    "semua kriteria setara (satuan bisa berbeda: GB, mAh, inci, rupiah).")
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
                    "A⁻ = \"HP terburuk\" (nilai terburuk tiap kriteria).")
        st.dataframe(fmt(pd.DataFrame({"A⁺": t.ideal_pos, "A⁻": t.ideal_neg}).T), use_container_width=True)

        st.subheader("T5 · Jarak ke solusi ideal (S⁺, S⁻)")
        st.latex(r"S_i^+ = \sqrt{\sum_j (y_{ij} - A_j^+)^2} \qquad S_i^- = \sqrt{\sum_j (y_{ij} - A_j^-)^2}")
        st.markdown("**Artinya:** selisih nilai merk dengan A⁺ (atau A⁻) dikuadratkan, dijumlahkan, lalu diakar "
                    "(jarak Euclidean). **S⁺ kecil** = dekat HP sempurna, **S⁻ besar** = jauh dari HP terburuk.")
        st.dataframe(fmt(pd.DataFrame({"S⁺": t.s_pos, "S⁻": t.s_neg})), use_container_width=True)

        st.subheader("T6 · Nilai preferensi (V)")
        st.latex(r"V_i = \frac{S_i^-}{S_i^+ + S_i^-}")
        st.markdown("**Artinya:** jarak ke HP terburuk dibagi total jarak. Nilainya 0–1, makin mendekati 1 makin baik.")
        st.dataframe(fmt(t.preference.to_frame("V")), use_container_width=True)

        st.subheader("T7 · Ranking")
        st.dataframe(t.ranking.round(4), use_container_width=True)
        st.altair_chart(hbar(t.ranking["V"], "#3E7CB1"), use_container_width=True)

# ======================================================================== HASIL
with tab_hasil:
    if not valid:
        st.warning("Perbaiki data dulu: " + " ".join(problems))
    else:
        rk = t.ranking
        best, second = rk.index[0], (rk.index[1] if len(rk) > 1 else None)
        top_c = res.weights.idxmax()
        low_c = res.weights.idxmin()
        c1, c2, c3 = st.columns(3)
        c1.metric("🏆 Merk terbaik", best, f"V = {rk['V'].iloc[0]:.4f}")
        c2.metric("Kriteria terpenting", names[top_c], f"bobot {res.weights[top_c]:.4f}")
        c3.metric("Konsistensi (CR)", f"{res.cr:.5f}", "konsisten" if res.consistent else "tidak konsisten",
                  delta_color="normal" if res.consistent else "inverse")
        st.subheader("Ranking akhir")
        st.dataframe(rk.round(4), use_container_width=True)
        st.subheader("Kesimpulan")
        gap = rk["V"].iloc[0] - rk["V"].iloc[1] if second else None
        lines = [
            f"- **AHP:** berdasarkan pertimbangan pembeli, kriteria terpenting adalah **{names[top_c]}** "
            f"({res.weights[top_c]:.2%}) dan yang terendah **{names[low_c]}** ({res.weights[low_c]:.2%}). "
            f"CR = {res.cr:.5f}, sehingga pertimbangan {'konsisten' if res.consistent else '**belum konsisten**'}.",
            f"- **TOPSIS:** merk terbaik adalah **{best}** dengan V = {rk['V'].iloc[0]:.4f}"
            + (f", disusul **{second}** (V = {rk['V'].iloc[1]:.4f}, selisih {gap:.4f})." if second else "."),
            f"- Urutan lengkap: {' > '.join(rk.index)}.",
        ]
        if gap is not None and gap < 0.02:
            lines.append(f"- Selisih peringkat 1 dan 2 sangat tipis, sehingga **{best}** dan **{second}** "
                         "sama-sama layak direkomendasikan.")
        st.markdown("\n".join(lines))
        st.download_button("⬇️ Unduh ranking (CSV)", rk.to_csv().encode("utf-8"), "ranking_topsis.csv", "text/csv")
