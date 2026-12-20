"""Componentes visuales animados (solo HTML + CSS, sin JavaScript ni recursos externos).

- cielo():     cabecera con cielo animado, nubes y partículas en suspensión.
- tiempo():    tarjetas de ciudad estilo app del tiempo (icono animado + anillo de calidad del aire).
- flujo():     el pipeline bronce → plata → oro como un flujo con el dato viajando entre capas.
Respeta «reducir movimiento» del sistema operativo.
"""

import base64
import html
import math

import streamlit as st

from ui import ICA_COLOR, ICA_TEXTO, categoria_ica


def _e(x) -> str:
    return html.escape(str(x))


def _num(x) -> bool:
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def _miles(n) -> str:
    return f"{int(n):,}".replace(",", ".")


BASE_CSS = """
<style>
@keyframes cyl-sky {0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%}}
@keyframes cyl-drift {from{transform:translateX(-30%)} to{transform:translateX(130vw)}}
@keyframes cyl-rise {0%{transform:translateY(0);opacity:0} 15%{opacity:.8} 100%{transform:translateY(-260px);opacity:0}}
@keyframes cyl-up {from{opacity:0;transform:translateY(18px)} to{opacity:1;transform:none}}
@keyframes cyl-spin {to{transform:rotate(360deg)}}
@keyframes cyl-bob {0%,100%{transform:translateY(0)} 50%{transform:translateY(-3px)}}
@keyframes cyl-drop {0%{transform:translateY(-4px);opacity:0} 30%{opacity:1} 100%{transform:translateY(14px);opacity:0}}
@keyframes cyl-ring {from{stroke-dashoffset:113}}
@keyframes cyl-flow {0%{left:-4%;opacity:0} 10%{opacity:1} 90%{opacity:1} 100%{left:100%;opacity:0}}
@keyframes cyl-pulse {0%{box-shadow:0 0 0 0 var(--g)} 70%{box-shadow:0 0 0 16px transparent} 100%{box-shadow:0 0 0 0 transparent}}
@keyframes cyl-sheen {0%{transform:translateX(-120%) rotate(25deg)} 60%,100%{transform:translateX(220%) rotate(25deg)}}

.cyl-sky {position:relative; overflow:hidden; border-radius:26px; padding:38px 42px 30px; color:#fff; margin:0 0 22px;
  background:linear-gradient(120deg,#0b1d3a,#123a6b,#1d6fd8,#3aa0e8,#123a6b); background-size:320% 320%;
  animation:cyl-sky 22s ease infinite; box-shadow:0 20px 50px -24px rgba(15,23,42,.55);}
.cyl-sky .cloud {position:absolute; height:38px; border-radius:999px; background:rgba(255,255,255,.13);
  filter:blur(.5px); animation:cyl-drift linear infinite;}
.cyl-sky .cloud::before, .cyl-sky .cloud::after {content:""; position:absolute; background:inherit; border-radius:50%;}
.cyl-sky .cloud::before {width:46%; height:150%; left:16%; top:-62%;}
.cyl-sky .cloud::after {width:34%; height:120%; left:48%; top:-42%;}
.cyl-sky .pm {position:absolute; bottom:-10px; width:5px; height:5px; border-radius:50%; background:rgba(255,255,255,.55);
  animation:cyl-rise linear infinite;}
.cyl-sky .in {position:relative; z-index:2;}
.cyl-sky .eyebrow {text-transform:uppercase; letter-spacing:.16em; font-size:.74rem; font-weight:650; opacity:.8;}
.cyl-sky h1 {color:#fff; font-size:2.5rem; line-height:1.08; margin:.35rem 0 .7rem; padding:0; letter-spacing:-.02em;}
.cyl-sky p {color:rgba(255,255,255,.88); font-size:1.05rem; max-width:760px; margin:0;}
.cyl-sky .stats {display:flex; flex-wrap:wrap; gap:12px; margin-top:24px;}
.cyl-sky .stat {background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.2); backdrop-filter:blur(6px);
  border-radius:16px; padding:10px 16px; min-width:130px; animation:cyl-up .8s ease both;}
.cyl-sky .stat b {display:block; font-size:1.45rem; letter-spacing:-.01em;}
.cyl-sky .stat span {font-size:.74rem; opacity:.8; text-transform:uppercase; letter-spacing:.08em;}

.cyl-grid {display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:14px; margin:6px 0 10px;}
.cyl-card {position:relative; background:#fff; border:1px solid #e5e0d5; border-radius:20px; padding:16px 16px 14px;
  overflow:hidden; animation:cyl-up .7s ease both; transition:transform .25s ease, box-shadow .25s ease;}
.cyl-card:hover {transform:translateY(-4px); box-shadow:0 16px 30px -18px rgba(15,23,42,.45);}
.cyl-card::before {content:""; position:absolute; inset:0 0 auto 0; height:70px; opacity:.28;
  background:linear-gradient(180deg,var(--c),transparent);}
.cyl-card .cyl-row {position:relative; display:flex; align-items:center; gap:10px;}
.cyl-card .cyl-icon {width:60px; height:58px; flex:0 0 60px;}
.cyl-card .cyl-name {font-weight:750; font-size:1.06rem; color:#0f172a; line-height:1.15;}
.cyl-card .cyl-cond {font-size:.8rem; color:#475569;}
.cyl-card .cyl-temp {margin-left:auto; font-size:2.2rem; font-weight:300; color:#0f172a; letter-spacing:-.04em;}
.cyl-card .cyl-meta {position:relative; font-size:.76rem; color:#64748b; margin:6px 0 10px;}
.cyl-card .cyl-air {position:relative; display:flex; align-items:center; gap:12px; border-top:1px dashed #e2e8f0; padding-top:10px;}
.cyl-card .cyl-ring {width:50px; height:50px; flex:0 0 50px;}
.cyl-card .cyl-badge {display:inline-block; padding:2px 9px; border-radius:999px; font-size:.72rem; font-weight:700;}
.cyl-card .cyl-vals {font-size:.75rem; color:#64748b; margin-top:3px;}
.cyl-card .cyl-vals b {color:#0f172a;}
.cyl-card .cyl-when {font-size:.68rem; color:#94a3b8; margin-top:2px;}

.cyl-wrap {container-type:inline-size;}
.cyl-flow {display:flex; align-items:flex-start; justify-content:space-between; gap:0; margin:8px 0 6px; padding:24px 10px 8px;
  background:linear-gradient(180deg,#ffffff,#fbfaf7); border:1px solid #e5e0d5; border-radius:24px;}
.cyl-node {position:relative; flex:0 1 140px; min-width:96px; text-align:center; animation:cyl-up .7s ease both;}
.cyl-node .medal {position:relative; width:78px; height:78px; margin:0 auto 10px; border-radius:50%; overflow:hidden;
  display:flex; align-items:center; justify-content:center; font-size:2rem; color:#fff;
  background:var(--m); box-shadow:inset 0 -6px 14px rgba(0,0,0,.22), inset 0 6px 12px rgba(255,255,255,.45);
  animation:cyl-pulse 2.6s infinite; animation-delay:var(--d);}
.cyl-node .medal::after {content:""; position:absolute; top:-30%; left:0; width:30%; height:160%;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.65),transparent); animation:cyl-sheen 4s ease-in-out infinite;
  animation-delay:var(--d);}
.cyl-node .t {font-weight:800; color:#0f172a; font-size:1rem;}
.cyl-node .n {font-size:1.25rem; font-weight:750; color:var(--k); margin-top:2px;}
.cyl-node .s {font-size:.76rem; color:#64748b; line-height:1.3; margin-top:2px; padding:0 4px;}
.cyl-node .tip {position:absolute; z-index:5; left:50%; top:90px; transform:translateX(-50%) translateY(6px); width:230px;
  background:#0f172a; color:#f1f5f9; font-size:.8rem; text-align:left; isolation:isolate; line-height:1.4; padding:10px 12px; border-radius:12px;
  opacity:0; pointer-events:none; transition:all .2s ease; box-shadow:0 12px 30px -12px rgba(0,0,0,.5);}
.cyl-node:hover {z-index:20;}
.cyl-node:hover .tip {opacity:1; transform:translateX(-50%) translateY(0);}
.cyl-pipe {position:relative; flex:1 1 60px; height:10px; margin-top:34px; border-radius:999px; min-width:28px;
  background:linear-gradient(90deg,var(--a),var(--b)); opacity:.9;}
.cyl-pipe::before {content:""; position:absolute; inset:3px 0; border-radius:999px; background:rgba(255,255,255,.55);}
.cyl-pipe i {position:absolute; top:-3px; width:16px; height:16px; border-radius:50%; background:var(--b);
  box-shadow:0 0 0 3px #fff, 0 0 14px var(--b); animation:cyl-flow 2.4s linear infinite;}
.cyl-pipe i:nth-child(2) {animation-delay:.8s;} .cyl-pipe i:nth-child(3) {animation-delay:1.6s;}
.cyl-hint {text-align:center; font-size:.78rem; color:#94a3b8; margin-bottom:14px;}

@container (max-width: 820px) {
  .cyl-node {min-width:88px;}
  .cyl-node .medal {width:62px; height:62px; font-size:1.55rem;}
  .cyl-node .n {font-size:1.02rem;}
  .cyl-node .s {font-size:.7rem;}
  .cyl-node .tip {top:74px; width:200px;}
  .cyl-pipe {margin-top:26px; min-width:18px;}
  .cyl-pipe i {width:12px; height:12px; top:-1px;}
}
@container (max-width: 460px) {
  .cyl-flow {flex-direction:column; align-items:center;}
  .cyl-node {flex:0 0 auto;}
  .cyl-pipe {width:10px; height:40px; flex:0 0 40px; margin:4px 0;}
  .cyl-pipe i {display:none;}
}
@media (prefers-reduced-motion: reduce) {
  .cyl-sky, .cyl-sky *, .cyl-card, .cyl-card *, .cyl-node, .cyl-node *, .cyl-pipe i {animation:none !important;}
}
</style>
"""


def css():
    st.html(BASE_CSS)


# --- Cabecera con cielo -----------------------------------------------------------

def cielo(eyebrow: str, titulo: str, texto: str, stats: list[tuple[str, str]] | None = None):
    nubes = "".join(
        f'<div class="cloud" style="top:{t}%;width:{w}px;animation-duration:{d}s;animation-delay:-{dl}s"></div>'
        for t, w, d, dl in [(12, 160, 70, 10), (48, 110, 55, 30), (72, 200, 90, 50), (28, 90, 48, 5)]
    )
    particulas = "".join(
        f'<span class="pm" style="left:{x}%;animation-duration:{d}s;animation-delay:-{dl}s;'
        f'width:{s}px;height:{s}px"></span>'
        for x, d, dl, s in [(6, 9, 1, 4), (14, 12, 6, 3), (23, 10, 3, 5), (35, 14, 8, 3), (47, 11, 2, 4),
                            (58, 13, 9, 3), (66, 9, 4, 5), (74, 15, 11, 3), (83, 10, 7, 4), (92, 12, 5, 3)]
    )
    st_html = "".join(
        f'<div class="stat" style="animation-delay:{.15 + i * .12:.2f}s"><b>{_e(v)}</b><span>{_e(l)}</span></div>'
        for i, (v, l) in enumerate(stats or []))
    st.html(
        f'<div class="cyl-sky">{nubes}{particulas}<div class="in">'
        f'<div class="eyebrow">{_e(eyebrow)}</div><h1>{_e(titulo)}</h1><p>{texto}</p>'
        f'{f"<div class=stats>{st_html}</div>" if st_html else ""}</div></div>'
    )


# --- Tarjetas estilo app del tiempo -----------------------------------------------

def _condicion(tmax, lluvia) -> tuple[str, str]:
    if _num(lluvia) and lluvia >= 5:
        return "lluvia", "Lluvia"
    if _num(lluvia) and lluvia >= 0.5:
        return "lluvia_ligera", "Lluvia ligera"
    if _num(tmax) and tmax >= 24:
        return "sol", "Soleado"
    if _num(lluvia) and lluvia > 0:
        return "nubes", "Nublado"
    return "sol_nubes", "Intervalos de sol"


_SVG_CSS = (
    "<style>"
    "@keyframes s{to{transform:rotate(360deg)}}"
    "@keyframes b{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
    "@keyframes d{0%{transform:translateY(-4px);opacity:0}30%{opacity:1}100%{transform:translateY(14px);opacity:0}}"
    "@keyframes r{from{stroke-dashoffset:113}}"
    ".rays{transform-origin:20px 18px;animation:s 14s linear infinite}"
    ".bob{animation:b 4s ease-in-out infinite}"
    ".drop{animation:d 1.3s linear infinite}"
    ".v{animation:r 1.8s cubic-bezier(.2,.8,.2,1) both}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    "</style>"
)


def _img(svg: str, clase: str) -> str:
    """Streamlit quita las etiquetas <svg> del HTML: las metemos como imagen (con su animación dentro)."""
    datos = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{clase}" alt="" src="data:image/svg+xml;base64,{datos}">'


def _icono(tipo: str) -> str:
    sol = ('<g class="rays">' + "".join(
        f'<line x1="20" y1="4" x2="20" y2="8" stroke="#f59e0b" stroke-width="2.4" stroke-linecap="round" '
        f'transform="rotate({a} 20 18)"/>' for a in range(0, 360, 45)) +
        '</g><circle cx="20" cy="18" r="7.5" fill="#fbbf24"/>')
    nube = ('<g class="bob"><path d="M24 40h22a9 9 0 0 0 0-18 12 12 0 0 0-23-2.5A9.5 9.5 0 0 0 24 40z" '
            'fill="#e2e8f0" stroke="#94a3b8" stroke-width="1.2"/></g>')

    def gotas(n):
        return "".join(
            f'<line class="drop" x1="{x}" y1="42" x2="{x - 2}" y2="47" stroke="#3b82f6" stroke-width="2.2" '
            f'stroke-linecap="round" style="animation-delay:{i * .35:.2f}s"/>' for i, x in enumerate([30, 38, 46][:n]))

    cuerpo = {
        "sol": f'<g transform="translate(12 4)">{sol}</g>',
        "sol_nubes": sol + nube,
        "nubes": nube,
        "lluvia_ligera": nube + gotas(2),
        "lluvia": nube + gotas(3),
    }[tipo]
    return _img(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 62">{_SVG_CSS}{cuerpo}</svg>', "cyl-icon")


def _anillo(valor, limite, color) -> str:
    frac = 0 if not _num(valor) else min(valor / limite, 1.0)
    off = 113 * (1 - frac)
    txt = "-" if not _num(valor) else f"{valor:.0f}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44">{_SVG_CSS}'
           f'<circle cx="22" cy="22" r="18" fill="none" stroke="#eef2f7" stroke-width="5"/>'
           f'<circle class="v" cx="22" cy="22" r="18" fill="none" stroke="{color}" stroke-width="5" '
           f'stroke-linecap="round" stroke-dasharray="113" stroke-dashoffset="{off:.1f}" transform="rotate(-90 22 22)"/>'
           f'<text x="22" y="25.5" text-anchor="middle" font-family="system-ui,Segoe UI,sans-serif" font-size="11" '
           f'font-weight="700" fill="#0f172a">{txt}</text></svg>')
    return _img(svg, "cyl-ring")


def tiempo(filas: list[dict]):
    """filas: ciudad, fecha_clima, temp_media_c, temp_max_c, temp_min_c, precipitacion_mm,
    fecha_aire, pm10_ug_m3, pm25_ug_m3, no2_ug_m3."""
    tarjetas = []
    for i, f in enumerate(filas):
        cat = categoria_ica({k: f.get(k) for k in ("pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3")})
        color = ICA_COLOR.get(cat, "#cbd5e1")
        tipo, cond = _condicion(f.get("temp_max_c"), f.get("precipitacion_mm"))
        t = f.get("temp_media_c")
        temp = f"{t:.0f}°" if _num(t) else "—"
        meta = []
        if _num(f.get("temp_max_c")):
            meta.append(f"máx {f['temp_max_c']:.0f}° · mín {f['temp_min_c']:.0f}°")
        if _num(f.get("precipitacion_mm")):
            meta.append(f"{f['precipitacion_mm']:.1f} mm")

        def v(k):
            return f"{f[k]:.0f}" if _num(f.get(k)) else "—"

        badge = (f'<span class="cyl-badge" style="background:{color};color:{ICA_TEXTO.get(cat, "#475569")}">'
                 f'{_e(cat or "Sin dato")}</span>')
        tarjetas.append(
            f'<div class="cyl-card" style="--c:{color};animation-delay:{i * .06:.2f}s">'
            f'<div class="cyl-row">{_icono(tipo)}<div><div class="cyl-name">{_e(f["ciudad"])}</div>'
            f'<div class="cyl-cond">{cond} · {_e(f.get("fecha_clima_txt", ""))}</div></div>'
            f'<div class="cyl-temp">{temp}</div></div>'
            f'<div class="cyl-meta">{" · ".join(meta)}</div>'
            f'<div class="cyl-air">{_anillo(f.get("pm10_ug_m3"), 45, color)}<div>{badge}'
            f'<div class="cyl-vals">PM10 <b>{v("pm10_ug_m3")}</b> · PM2,5 <b>{v("pm25_ug_m3")}</b> · NO₂ <b>{v("no2_ug_m3")}</b> µg/m³</div>'
            f'<div class="cyl-when">Aire: {_e(f.get("fecha_aire_txt", ""))}</div></div></div></div>'
        )
    st.html(f'<div class="cyl-grid">{"".join(tarjetas)}</div>')


# --- Flujo bronce → plata → oro ---------------------------------------------------

MEDALLAS = {
    "fuente": ("radial-gradient(circle at 35% 30%,#cbd5e1,#475569)", "#475569", "rgba(71,85,105,.35)"),
    "bronce": ("radial-gradient(circle at 35% 30%,#f2c193,#b0662a 55%,#6e3812)", "#b0662a", "rgba(176,102,42,.45)"),
    "plata": ("radial-gradient(circle at 35% 30%,#ffffff,#a7b2c2 55%,#5b6676)", "#64748b", "rgba(123,135,152,.45)"),
    "oro": ("radial-gradient(circle at 35% 30%,#fff1b8,#d9a62e 55%,#8a6110)", "#b7871b", "rgba(201,150,42,.5)"),
    "uso": ("radial-gradient(circle at 35% 30%,#bfdbfe,#1d4ed8 60%,#1e3a8a)", "#1d4ed8", "rgba(29,78,216,.4)"),
}


def flujo(etapas: list[dict], pista: str = "Pasa el ratón por cada medalla para ver qué ocurre en ella."):
    """etapas: dicts con tipo (fuente|bronce|plata|oro|uso), icono, titulo, numero, sub, tip."""
    partes = []
    for i, et in enumerate(etapas):
        m, k, g = MEDALLAS[et["tipo"]]
        if i:
            a = MEDALLAS[etapas[i - 1]["tipo"]][1]
            partes.append(f'<div class="cyl-pipe" style="--a:{a};--b:{k}"><i></i><i></i><i></i></div>')
        partes.append(
            f'<div class="cyl-node" style="--m:{m};--k:{k};--g:{g};--d:{i * .5:.1f}s;animation-delay:{i * .12:.2f}s">'
            f'<div class="medal">{et["icono"]}</div><div class="t">{_e(et["titulo"])}</div>'
            f'<div class="n">{_e(et.get("numero", ""))}</div><div class="s">{_e(et.get("sub", ""))}</div>'
            f'<div class="tip">{et.get("tip", "")}</div></div>'
        )
    st.html(f'<div class="cyl-wrap"><div class="cyl-flow">{"".join(partes)}</div></div>'
            f'<div class="cyl-hint">{_e(pista)}</div>')


def etapas_generales(bronce: int, plata: int, oro: int, tests: str) -> list[dict]:
    return [
        {"tipo": "fuente", "icono": "🛰️", "titulo": "Fuentes", "numero": "2 APIs", "sub": "Junta CyL + Open-Meteo",
         "tip": "<b>Origen.</b> Python descarga los datos públicos 4 veces al día (GitHub Actions). "
                "Si la API pide calma, espera y reintenta.<br><i>En Fabric: Data Pipeline / Copy data.</i>"},
        {"tipo": "bronce", "icono": "📥", "titulo": "Bronce", "numero": _miles(bronce), "sub": "filas crudas, sin tocar",
         "tip": "<b>Tal cual llegan.</b> Ficheros Parquet con la fecha de descarga. Si algo falla después, "
                "se reconstruye todo desde aquí.<br><i>En Fabric: Files del lakehouse.</i>"},
        {"tipo": "plata", "icono": "🧹", "titulo": "Plata", "numero": _miles(plata), "sub": "filas limpias",
         "tip": "<b>Limpieza con dbt.</b> Sin duplicados, nombres unificados, una columna por contaminante, "
                "valores imposibles fuera.<br><i>En Fabric: tablas Delta.</i>"},
        {"tipo": "oro", "icono": "✨", "titulo": "Oro", "numero": _miles(oro), "sub": "días-ciudad listos",
         "tip": "<b>Listo para analizar.</b> Una fila por ciudad y día: contaminación media, clima y guía OMS. "
                f"Antes pasan {tests} comprobaciones de calidad.<br><i>En Fabric: modelo semántico.</i>"},
        {"tipo": "uso", "icono": "📈", "titulo": "Panel", "numero": "Power BI", "sub": "este panel o Power BI Desktop",
         "tip": "<b>Uso.</b> Gráficos y análisis sobre la capa oro.<br><i>En Fabric: informe de Power BI.</i>"},
    ]
