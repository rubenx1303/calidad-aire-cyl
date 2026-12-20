"""Panel local del proyecto: menú para entender, ejecutar y explorar el pipeline.

Arranque:  .\\run.ps1 panel   (se abre en http://localhost:8501)
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cyl_pipeline import config  # noqa: E402

DB = config.DUCKDB_PATH
DBT_TARGET = Path(os.getenv("DBT_TARGET_PATH", config.DBT_DIR / "target"))

CONTAMINANTES = {
    "PM10 (partículas gruesas)": ("pm10_ug_m3", 45),
    "PM2,5 (partículas finas)": ("pm25_ug_m3", 15),
    "NO₂ (tráfico)": ("no2_ug_m3", 25),
    "O₃ (ozono)": ("o3_ug_m3", None),
}

st.set_page_config(page_title="Calidad del aire CyL", page_icon="🌍", layout="wide")


# --- Acceso a datos -------------------------------------------------------------
# Cada consulta abre y cierra la base en solo lectura: así el botón de "Ejecutar"
# puede escribir en ella sin bloqueos.

@st.cache_data(show_spinner=False)
def sql(query: str) -> pd.DataFrame:
    with duckdb.connect(str(DB), read_only=True) as con:
        return con.sql(query).df()


def hay_base() -> bool:
    return DB.exists()


# --- Páginas ----------------------------------------------------------------------

def pagina_inicio():
    st.title("🌍 Calidad del aire y clima en Castilla y León")
    st.markdown(
        "Este proyecto **descarga datos públicos cada día**, los ordena en **tres capas** "
        "y los deja listos para analizar. Es lo mismo que haría un *lakehouse* de Microsoft Fabric, "
        "pero en tu ordenador y **sin coste**."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("🥉 Bronce")
        st.write("Los datos **tal cual llegan** de la Junta y de Open-Meteo. No se toca nada: "
                 "si algo sale mal después, siempre se puede reconstruir desde aquí.")
    with c2:
        st.subheader("🥈 Plata")
        st.write("Datos **limpios**: sin duplicados, con los tipos correctos, nombres de estación "
                 "unificados y valores imposibles eliminados.")
    with c3:
        st.subheader("🥇 Oro")
        st.write("Datos **listos para el negocio**: una fila por ciudad y día con contaminación, "
                 "temperatura y lluvia. Es lo que lee el panel o Power BI.")

    st.divider()
    st.subheader("¿Cómo se mueve el dato?")
    st.graphviz_chart("""
        digraph {
            rankdir=LR; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11];
            api1 [label="Junta CyL\\n(calidad del aire)", fillcolor="#e5e7eb"];
            api2 [label="Open-Meteo\\n(clima)", fillcolor="#e5e7eb"];
            b [label="🥉 Bronce\\nParquet crudo", fillcolor="#f3d9b1"];
            s [label="🥈 Plata\\nlimpio (dbt)", fillcolor="#e2e8f0"];
            g [label="🥇 Oro\\nciudad × día (dbt)", fillcolor="#fde68a"];
            t [label="✅ Tests\\nde calidad", fillcolor="#bbf7d0"];
            p [label="📈 Panel /\\nPower BI", fillcolor="#bfdbfe"];
            api1 -> b; api2 -> b; b -> s -> g -> p; s -> t; g -> t;
        }
    """)

    st.subheader("Equivalencia con Microsoft Fabric")
    st.table(pd.DataFrame({
        "En Fabric": ["Lakehouse", "Notebook de ingesta", "Transformaciones SQL",
                      "Pipeline programado", "Data quality", "Informe Power BI"],
        "Aquí": ["Parquet + DuckDB", "Python (src/cyl_pipeline)", "dbt (carpeta transform)",
                 "GitHub Actions, 4 veces al día", "Tests de dbt", "Este panel o Power BI Desktop"],
        "Coste": ["0 €"] * 6,
    }))

    if hay_base():
        st.subheader("Estado ahora mismo")
        r = sql("""
            select (select count(*) from bronze.brz_aire_historico_diario)
                 + (select count(*) from bronze.brz_aire_diario)
                 + (select count(*) from bronze.brz_aire_horario)
                 + (select count(*) from bronze.brz_clima_diario) as bronce,
                   (select count(*) from silver.slv_aire_diario)
                 + (select count(*) from silver.slv_clima_diario) as plata,
                   (select count(*) from gold.gld_ciudad_dia) as oro,
                   (select max(fecha) from silver.slv_aire_horario) as ultimo_aire,
                   (select max(fecha) from silver.slv_clima_diario) as ultimo_clima
        """).iloc[0]
        def miles(n):
            return f"{int(n) / 1000:,.0f} mil".replace(",", ".")

        def fecha(d):
            return pd.Timestamp(d).strftime("%d/%m/%Y")

        m = st.columns(3)
        m[0].metric("Filas en bronce", miles(r.bronce))
        m[1].metric("Filas en plata", miles(r.plata))
        m[2].metric("Filas en oro", miles(r.oro))
        m = st.columns(3)
        m[0].metric("Último dato de aire", fecha(r.ultimo_aire))
        m[1].metric("Último dato de clima", fecha(r.ultimo_clima))
    else:
        st.info("Todavía no hay base de datos. Ve a **▶️ Ejecutar** y pulsa *Actualizar datos*.")


def pagina_ejecutar():
    st.title("▶️ Ejecutar el pipeline")
    st.write("Esto es lo que hace GitHub Actions automáticamente 4 veces al día. "
             "Aquí lo puedes lanzar a mano y ver qué pasa en cada paso.")

    opciones = {
        "Actualizar datos (descargar lo nuevo + transformar)": "daily",
        "Solo transformar (plata, oro y tests, sin descargar)": "transform",
        "Solo descargar a bronce": "ingest",
    }
    eleccion = st.radio("¿Qué quieres hacer?", list(opciones))
    if st.button("Ejecutar", type="primary"):
        cmd = [sys.executable, "-m", "cyl_pipeline.cli", opciones[eleccion]]
        caja = st.empty()
        lineas: list[str] = []
        with st.spinner("Ejecutando… (2-3 minutos: dbt tarda en arrancar desde el disco externo)"):
            proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace",
                                    env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
                                         "NO_COLOR": "1"})
            for linea in proc.stdout:
                lineas.append(linea.rstrip())
                caja.code("\n".join(lineas[-40:]), language="text")
            proc.wait()
        st.cache_data.clear()
        if proc.returncode == 0:
            st.success("Terminado sin errores. Los demás apartados ya muestran los datos nuevos.")
        else:
            st.error("Ha fallado algún paso. Mira el registro de arriba o el apartado ✅ Calidad.")


def pagina_capas():
    st.title("🔎 Explorar las capas")
    if not hay_base():
        st.info("Primero ejecuta el pipeline.")
        return
    capas = {"🥉 Bronce": "bronze", "🥈 Plata": "silver", "🥇 Oro": "gold"}
    capa = st.radio("Capa", list(capas), horizontal=True)
    esquema = capas[capa]
    tablas = sql(f"select table_name from information_schema.tables "
                 f"where table_schema = '{esquema}' order by 1")["table_name"].tolist()
    tabla = st.selectbox("Tabla", tablas)
    if not tabla:
        return

    n = sql(f"select count(*) n from {esquema}.{tabla}")["n"][0]
    st.caption(f"{n:,} filas".replace(",", "."))
    st.dataframe(sql(f"select * from {esquema}.{tabla} limit 200"), width="stretch", height=380)

    carpeta = {"bronze": "bronze", "silver": "silver", "gold": "gold"}[esquema]
    fichero = config.DBT_DIR / "models" / carpeta / f"{tabla}.sql"
    if fichero.exists():
        with st.expander("Ver el SQL que crea esta tabla (modelo dbt)"):
            st.code(fichero.read_text(encoding="utf-8"), language="sql")


def pagina_panel():
    st.title("📈 Panel por ciudad")
    if not hay_base():
        st.info("Primero ejecuta el pipeline.")
        return

    ciudades = sql("select distinct ciudad from gold.gld_ciudad_dia order by 1")["ciudad"].tolist()
    c1, c2, c3 = st.columns([2, 2, 1])
    ciudad = c1.selectbox("Ciudad", ciudades, index=ciudades.index("Salamanca") if "Salamanca" in ciudades else 0)
    nombre = c2.selectbox("Contaminante", list(CONTAMINANTES))
    desde = c3.selectbox("Desde", list(range(2026, 1996, -1)), index=11)
    col, umbral = CONTAMINANTES[nombre]

    mes = sql(f"""
        select mes_inicio, ciudad,
               {col.replace('_ug_m3', '_media')} as valor,
               temp_media_c, precipitacion_mm,
               dias_supera_oms_{col.split('_')[0]} as dias_oms
        from gold.gld_ciudad_mes
        where ciudad = '{ciudad.replace("'", "''")}' and anio >= {desde}
        order by mes_inicio
    """) if col != "o3_ug_m3" else sql(f"""
        select mes_inicio, ciudad, o3_media as valor, temp_media_c, precipitacion_mm, null as dias_oms
        from gold.gld_ciudad_mes where ciudad = '{ciudad.replace("'", "''")}' and anio >= {desde}
        order by mes_inicio
    """)

    ult = sql(f"""
        select fecha, {col} as valor, temp_media_c
        from gold.gld_ciudad_dia
        where ciudad = '{ciudad.replace("'", "''")}' and {col} is not null
        order by fecha desc limit 1
    """)
    k = st.columns(2)
    if len(ult):
        k[0].metric(f"Último dato ({pd.Timestamp(ult.fecha[0]):%d/%m/%Y})", f"{ult.valor[0]:.0f} µg/m³")
    k[1].metric("Media del periodo", f"{mes.valor.mean():.1f} µg/m³" if mes.valor.notna().any() else "—")
    k = st.columns(2)
    if umbral:
        k[0].metric("Días sobre la guía OMS", f"{int(mes.dias_oms.fillna(0).sum()):,}".replace(",", "."))
    k[1].metric("Temperatura media", f"{mes.temp_media_c.mean():.1f} °C")

    st.subheader(f"{nombre} en {ciudad}: media mensual")
    base = alt.Chart(mes).mark_line(point=False).encode(
        x=alt.X("mes_inicio:T", title=None),
        y=alt.Y("valor:Q", title="µg/m³"),
        tooltip=[alt.Tooltip("mes_inicio:T", title="Mes", format="%m/%Y"),
                 alt.Tooltip("valor:Q", title="µg/m³")],
    )
    capas = [base]
    if umbral:
        capas.append(alt.Chart(pd.DataFrame({"y": [umbral]})).mark_rule(strokeDash=[6, 4], color="#dc2626")
                     .encode(y="y:Q"))
        st.caption(f"Línea roja: guía diaria de la OMS ({umbral} µg/m³).")
    st.altair_chart(alt.layer(*capas), width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Temperatura media mensual")
        st.altair_chart(alt.Chart(mes).mark_line(color="#ea580c").encode(
            x=alt.X("mes_inicio:T", title=None), y=alt.Y("temp_media_c:Q", title="°C")),
            width="stretch")
    with c2:
        st.subheader("Lluvia mensual")
        st.altair_chart(alt.Chart(mes).mark_bar(color="#2563eb").encode(
            x=alt.X("mes_inicio:T", title=None), y=alt.Y("precipitacion_mm:Q", title="mm")),
            width="stretch")

    st.subheader(f"Comparar ciudades: {nombre}, media anual")
    comp = sql(f"""
        select anio, ciudad, round(avg({col}), 1) as valor
        from gold.gld_ciudad_dia where anio >= {desde} and {col} is not null
        group by all order by anio
    """)
    sel = st.multiselect("Ciudades", ciudades, default=[c for c in ["Salamanca", "Valladolid", "León", "Burgos"]
                                                          if c in ciudades])
    comp = comp[comp.ciudad.isin(sel)]
    st.altair_chart(alt.Chart(comp).mark_line(point=True).encode(
        x=alt.X("anio:O", title=None), y=alt.Y("valor:Q", title="µg/m³"), color="ciudad:N",
        tooltip=["ciudad", "anio", "valor"]), width="stretch")


def pagina_calidad():
    st.title("✅ Calidad de los datos")
    st.write("Cada vez que se ejecuta, dbt comprueba los datos. "
             "**Error** = el pipeline se para. **Aviso** = sigue, pero queda anotado para revisarlo.")
    fichero = DBT_TARGET / "run_results.json"
    if not fichero.exists():
        st.info("Aún no hay resultados. Ejecuta el pipeline.")
        return
    res = json.loads(fichero.read_text(encoding="utf-8"))
    filas = []
    for r in res["results"]:
        uid = r["unique_id"]
        if not uid.startswith("test."):
            continue
        filas.append({
            "Resultado": {"pass": "✅ OK", "warn": "⚠️ Aviso", "fail": "❌ Error", "error": "❌ Error"}
                         .get(r["status"], r["status"]),
            "Test": uid.split(".")[2],
            "Filas afectadas": r.get("failures") or 0,
        })
    df = pd.DataFrame(filas).sort_values(["Resultado", "Test"])
    c = st.columns(3)
    c[0].metric("Tests OK", int((df.Resultado == "✅ OK").sum()))
    c[1].metric("Avisos", int((df.Resultado == "⚠️ Aviso").sum()))
    c[2].metric("Errores", int((df.Resultado == "❌ Error").sum()))
    st.caption(f"Última ejecución: {res['metadata']['generated_at'][:19].replace('T', ' ')} UTC")
    st.dataframe(df, width="stretch", hide_index=True, height=500)


# --- Menú ---------------------------------------------------------------------------

PAGINAS = {
    "🏠 Inicio: cómo funciona": pagina_inicio,
    "▶️ Ejecutar": pagina_ejecutar,
    "🔎 Explorar capas": pagina_capas,
    "📈 Panel por ciudad": pagina_panel,
    "✅ Calidad": pagina_calidad,
}

with st.sidebar:
    st.header("Menú")
    pagina = st.radio("Ir a", list(PAGINAS), label_visibility="collapsed")
    st.divider()
    st.caption("Datos: Junta de Castilla y León y Open-Meteo (ERA5). Todo en local, coste 0 €.")

PAGINAS[pagina]()
