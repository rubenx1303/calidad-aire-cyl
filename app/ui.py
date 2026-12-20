"""Estilo visual del panel: CSS, tarjetas, colores del Índice de Calidad del Aire y gráficos."""

import html
import math

import altair as alt
import pandas as pd
import streamlit as st

TINTA = "#0f172a"
GRIS = "#64748b"
LINEA = "#e5e0d5"
AZUL = "#1d4ed8"
CAPA = {"bronce": "#b0662a", "plata": "#7b8798", "oro": "#c9962a"}

# Índice de Calidad del Aire (ICA) de España: categorías y colores oficiales.
# Umbrales para medias de 24 h (PM) y horarias (NO2, O3); en medias diarias es orientativo.
ICA_COLOR = {
    "Buena": "#50f0e6",
    "Razonablemente buena": "#50ccaa",
    "Regular": "#f0e641",
    "Desfavorable": "#ff5050",
    "Muy desfavorable": "#960032",
    "Extremadamente desfavorable": "#7d2181",
}
ICA_TEXTO = {k: (TINTA if k in ("Buena", "Razonablemente buena", "Regular") else "#ffffff") for k in ICA_COLOR}
_ICA_UMBRALES = {
    "pm25_ug_m3": [10, 20, 25, 50, 75],
    "pm10_ug_m3": [20, 40, 50, 100, 150],
    "no2_ug_m3": [40, 90, 120, 230, 340],
    "o3_ug_m3": [50, 100, 130, 240, 380],
}
_CATS = list(ICA_COLOR)


def categoria_ica(valores: dict) -> str | None:
    """Peor categoría entre los contaminantes con dato (como hace el ICA oficial)."""
    peor = -1
    for col, v in valores.items():
        if col in _ICA_UMBRALES and v is not None and not (isinstance(v, float) and math.isnan(v)):
            idx = sum(v > u for u in _ICA_UMBRALES[col])
            peor = max(peor, idx)
    return _CATS[peor] if peor >= 0 else None


CSS = """
<style>
.block-container {padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1200px;}
h1, h2, h3 {letter-spacing: -0.02em;}
.hero {
  background: radial-gradient(1200px 400px at 90% -10%, rgba(80,204,170,.35), transparent 60%),
              linear-gradient(135deg, #0f172a 0%, #13294b 55%, #1d4ed8 100%);
  color: #fff; border-radius: 22px; padding: 34px 40px 30px; margin: 0 0 26px; position: relative; overflow: hidden;
}
.hero .eyebrow {text-transform: uppercase; letter-spacing: .14em; font-size: .74rem; opacity: .75; font-weight: 600;}
.hero h1 {color: #fff; font-size: 2.35rem; line-height: 1.12; margin: .35rem 0 .6rem; padding: 0;}
.hero p {color: rgba(255,255,255,.85); font-size: 1.04rem; max-width: 760px; margin: 0;}
.pills {margin-top: 18px; display: flex; flex-wrap: wrap; gap: 8px;}
.pill {background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22); color: #fff;
       padding: 5px 12px; border-radius: 999px; font-size: .82rem; font-weight: 500;}
.kpi {background: #fff; border: 1px solid #e5e0d5; border-radius: 16px; padding: 16px 18px; height: 100%;}
.kpi .lbl {font-size: .72rem; color: #64748b; text-transform: uppercase; letter-spacing: .08em; font-weight: 600;}
.kpi .val {font-size: 1.85rem; font-weight: 750; color: #0f172a; line-height: 1.2; margin-top: 4px;}
.kpi .sub {font-size: .82rem; color: #64748b; margin-top: 2px;}
.city {background: #fff; border: 1px solid #e5e0d5; border-radius: 16px; padding: 14px 16px; height: 100%;}
.city .top {display: flex; justify-content: space-between; align-items: baseline; gap: 8px;}
.city .name {font-weight: 700; font-size: 1.02rem; color: #0f172a;}
.city .date {font-size: .74rem; color: #94a3b8;}
.city .vals {display: flex; gap: 14px; margin-top: 10px; font-size: .8rem; color: #64748b;}
.city .vals b {display: block; font-size: 1.05rem; color: #0f172a;}
.badge {display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: .74rem; font-weight: 650; margin-top: 8px;}
.layer {border-radius: 18px; padding: 20px 20px 18px; color: #fff; height: 100%;}
.layer h3 {color: #fff; margin: 0 0 6px; font-size: 1.25rem;}
.layer p {margin: 0; color: rgba(255,255,255,.92); font-size: .93rem;}
.layer .fab {margin-top: 12px; font-size: .78rem; background: rgba(0,0,0,.18); display: inline-block;
             padding: 3px 10px; border-radius: 999px;}
.funnel {display: flex; align-items: stretch; gap: 0; margin: 8px 0 18px; flex-wrap: wrap;}
.funnel .box {flex: 1; min-width: 150px; background: #fff; border: 1px solid #e5e0d5; border-radius: 16px;
              padding: 14px 16px; border-top: 5px solid var(--c);}
.funnel .box .n {font-size: 1.7rem; font-weight: 750; color: #0f172a;}
.funnel .box .t {font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; color: var(--c); font-weight: 700;}
.funnel .box .d {font-size: .82rem; color: #64748b;}
.funnel .arrow {display: flex; align-items: center; padding: 0 8px; color: #94a3b8; font-size: 1.4rem;}
.step {display: flex; gap: 14px; align-items: flex-start; margin-bottom: 6px;}
.step .num {flex: 0 0 38px; height: 38px; border-radius: 50%; background: var(--c); color: #fff;
            display: flex; align-items: center; justify-content: center; font-weight: 750;}
.step .tit {font-weight: 700; font-size: 1.15rem; color: #0f172a; margin-top: 6px;}
.nota {background: #fff; border: 1px dashed #cbd5e1; border-radius: 12px; padding: 10px 14px; font-size: .88rem; color: #334155;}
.fabric {font-size: .82rem; color: #64748b;}
.fabric b {color: #0f172a;}
.leyenda {display: flex; flex-wrap: wrap; gap: 6px; font-size: .74rem;}
.leyenda span {padding: 2px 8px; border-radius: 999px;}
</style>
"""


def estilos():
    st.markdown(CSS, unsafe_allow_html=True)


def e(texto) -> str:
    return html.escape(str(texto))


def hero(eyebrow: str, titulo: str, texto: str):
    """Cabecera común: el cielo animado (ver animado.py)."""
    import animado  # import local para evitar un import circular

    animado.css()
    animado.cielo(eyebrow, titulo, texto)


def kpi(col, etiqueta: str, valor: str, sub: str = ""):
    col.markdown(
        f'<div class="kpi"><div class="lbl">{e(etiqueta)}</div><div class="val">{e(valor)}</div>'
        f'<div class="sub">{e(sub)}</div></div>',
        unsafe_allow_html=True,
    )


def badge(cat: str | None) -> str:
    if not cat:
        return '<span class="badge" style="background:#e2e8f0;color:#475569">Sin dato</span>'
    return f'<span class="badge" style="background:{ICA_COLOR[cat]};color:{ICA_TEXTO[cat]}">{e(cat)}</span>'


def leyenda_ica():
    spans = "".join(f'<span style="background:{c};color:{ICA_TEXTO[k]}">{e(k)}</span>' for k, c in ICA_COLOR.items())
    st.markdown(f'<div class="leyenda">{spans}</div>', unsafe_allow_html=True)


def paso(numero: int, titulo: str, color: str = AZUL):
    st.markdown(
        f'<div class="step" style="--c:{color}"><div class="num">{numero}</div>'
        f'<div class="tit">{e(titulo)}</div></div>',
        unsafe_allow_html=True,
    )


def fabric(texto: str):
    st.markdown(f'<div class="fabric">🏭 <b>En Fabric:</b> {texto}</div>', unsafe_allow_html=True)


def miles(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def fecha(d) -> str:
    return "—" if d is None or pd.isna(d) else pd.Timestamp(d).strftime("%d/%m/%Y")


def grafico(chart, altura: int = 300):
    """Estilo común de los gráficos (tipografía, rejilla suave, sin bordes)."""
    chart = chart.properties(height=altura).configure_view(strokeWidth=0).configure_axis(
        labelColor=GRIS, titleColor=GRIS, gridColor="#ece8df", domainColor=LINEA, tickColor=LINEA,
        labelFontSize=11, titleFontSize=11, titleFontWeight="normal",
    ).configure_legend(labelColor=GRIS, titleColor=GRIS, orient="bottom")
    st.altair_chart(chart, width="stretch", theme=None)
