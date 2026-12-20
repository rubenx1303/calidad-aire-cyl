"""Recorrido de un dato real por el pipeline: de la API al gráfico."""

import datetime as dt

import streamlit as st

import animado
import datos
import ui

CONT = ["no2_ug_m3", "o3_ug_m3", "pm10_ug_m3", "pm25_ug_m3"]


def tabla(df, alto=260):
    st.dataframe(df, width="stretch", hide_index=True, height=min(alto, 38 + 35 * max(len(df), 1)))


def sql_modelo(capa: str, modelo: str):
    f = datos.DBT_DIR / "models" / capa / f"{modelo}.sql"
    if f.exists():
        with st.expander(f"Ver el SQL de dbt que hace este paso ({modelo}.sql)"):
            st.code(f.read_text(encoding="utf-8"), language="sql")


def pagina():
    animado.css()
    animado.cielo(
        "Cómo funciona",
        "El viaje de un dato, de la API al gráfico",
        "Elige una ciudad y un día. Verás los datos <b>reales</b> en cada paso del pipeline y qué "
        "le pasa al dato en cada capa. Así se entiende el proyecto entero en un par de minutos.",
    )
    if not datos.hay_base():
        st.info("Todavía no hay datos. Ve a **Ejecutar**.")
        return

    ult_h = datos.sql("select max(fecha) f from silver.slv_aire_horario")["f"][0]
    c1, c2, c3 = st.columns([2, 2, 3])
    ciudades = datos.ciudades()
    ciudad = c1.selectbox("Ciudad", ciudades, index=ciudades.index("Salamanca"))
    defecto = ult_h.date() if hasattr(ult_h, "date") else dt.date.today()
    dia = c2.date_input("Día", value=defecto, min_value=dt.date(1997, 1, 1), max_value=dt.date.today(),
                        format="DD/MM/YYYY")
    c3.markdown('<div class="nota">Los días de hoy en adelante pasan por los datos <b>horarios</b> '
                '(se ve la transformación completa). Los días antiguos vienen del histórico <b>diario</b>.</div>',
                unsafe_allow_html=True)

    p = (ciudad, dia)
    horario = datos.sql("select * exclude (ciudad) from silver.slv_aire_horario where ciudad = ? and fecha = ? "
                        "order by estacion, hora", p)
    if len(horario):
        bronce = datos.sql("""
            select * from bronze.brz_aire_horario
            where cast(dia as date) = ? and nombreestacion in
                  (select distinct estacion from silver.slv_aire_horario where ciudad = ? and fecha = ?)
            order by nombreestacion, hora, contaminantes""", (dia, ciudad, dia))
    else:
        bronce = datos.sql("""
            select * from (
                select fecha, provincia, estacion, no2_ug_m3, o3_ug_m3, pm10_ug_m3, pm25_ug_m3, _source, _ingested_at
                from bronze.brz_aire_historico_diario
                union all by name
                select fecha, provincia, estacion, no2_ug_m3, o3_ug_m3, pm10_ug_m3, pm25_ug_m3, _source, _ingested_at
                from bronze.brz_aire_diario)
            where fecha = ? and estacion in
                  (select estacion from silver.slv_aire_diario where ciudad = ? and fecha = ?)
            order by estacion""", (dia, ciudad, dia))
    clima_b = datos.sql("select * from bronze.brz_clima_diario where ciudad = ? and cast(fecha as date) = ?", p)
    diario = datos.sql("select fecha, estacion, ciudad, no2_ug_m3, o3_ug_m3, pm10_ug_m3, pm25_ug_m3, origen "
                       "from silver.slv_aire_diario where ciudad = ? and fecha = ? order by estacion", p)
    oro = datos.sql("select * from gold.gld_ciudad_dia where ciudad = ? and fecha = ?", p)

    # --- Flujo animado: cuántas filas quedan en cada capa -------------------------
    etapas = [
        {"tipo": "fuente", "icono": "api", "titulo": "APIs", "numero": "2", "sub": "Junta + Open-Meteo",
         "tip": "Python pide los datos de ese día a las dos APIs."},
        {"tipo": "bronce", "icono": "archivo", "titulo": "Bronce", "numero": ui.miles(len(bronce) + len(clima_b)),
         "sub": "filas crudas", "tip": "Tal cual llegan: una fila por estación, hora y contaminante, más el clima."},
    ]
    if len(horario):
        etapas.append({"tipo": "plata", "icono": "filtro", "titulo": "Plata horaria", "numero": ui.miles(len(horario)),
                       "sub": "estación × hora", "tip": "Una columna por contaminante, nombres unificados, sin duplicados."})
    etapas += [
        {"tipo": "plata", "icono": "calendario", "titulo": "Plata diaria", "numero": ui.miles(len(diario)),
         "sub": "una por estación", "tip": "Media del día de cada estación (con al menos 18 horas válidas)."},
        {"tipo": "oro", "icono": "tabla", "titulo": "Oro", "numero": ui.miles(len(oro)), "sub": "ciudad y día",
         "tip": "Media de las estaciones de la ciudad + clima + comparación con la OMS."},
    ]
    animado.flujo(etapas, f"{ciudad}, {ui.fecha(dia)}: así se reduce el volumen a medida que el dato se limpia y se "
                          "resume. Pasa el ratón por cada paso.")

    if not len(bronce) and not len(clima_b):
        st.warning("Ese día no hay datos de esta ciudad (puede ser un hueco de la fuente). Prueba con otro día.")
        return

    # --- 1. Origen --------------------------------------------------------------
    st.divider()
    ui.paso(1, "Origen: dos APIs públicas y gratuitas", "#475569")
    a, b = st.columns(2)
    a.markdown("**Junta de Castilla y León** · calidad del aire  \n"
               "Portal de datos abiertos. Publica el histórico diario (1997-2025), el diario del año y "
               "las mediciones **hora a hora** del día en curso.")
    b.markdown("**Open-Meteo** · clima  \n"
               "Reanálisis meteorológico ERA5. Temperatura y lluvia diarias de cada ciudad. "
               "Gratis y sin registro.")
    st.markdown('<div class="nota">Un programa en <b>Python</b> (<code>src/cyl_pipeline/ingest.py</code>) '
                'llama a estas APIs. Si la API dice «espera», espera y reintenta. <b>GitHub Actions</b> lo lanza '
                'solo, 4 veces al día.</div>', unsafe_allow_html=True)
    ui.fabric("un <b>Data Pipeline</b> programado con una actividad <i>Copy data</i> o un notebook.")

    # --- 2. Bronce --------------------------------------------------------------
    st.divider()
    ui.paso(2, "Bronce: se guarda tal cual llega", ui.CAPA["bronce"])
    if len(horario):
        st.write(f"La Junta manda **{ui.miles(len(bronce))} filas** para {ciudad} ese día: **una por estación, "
                 "hora y contaminante** (formato «largo»). Se guardan sin tocar, solo se añade **de dónde vienen** "
                 "(`_source`) y **cuándo se descargaron** (`_ingested_at`).")
    else:
        st.write(f"Del histórico llegan **{ui.miles(len(bronce))} filas**: una por estación y día. Se guardan sin "
                 "tocar, añadiendo `_source` y `_ingested_at`.")
    tabla(bronce)
    st.write("Y del clima, una fila por ciudad y día:")
    tabla(clima_b, 110)
    st.markdown('<div class="nota">Se guarda en ficheros <b>Parquet</b> (formato de columnas, comprimido) en '
                '<code>data/bronze/</code>. Solo se reescriben si llega algo nuevo, para que el repositorio no '
                'crezca sin motivo.</div>', unsafe_allow_html=True)
    ui.fabric("la zona <b>Files</b> del lakehouse.")

    # --- 3. Plata ---------------------------------------------------------------
    st.divider()
    ui.paso(3, "Plata: se limpia y se ordena", ui.CAPA["plata"])
    st.markdown(
        "- **Una columna por contaminante** en vez de una fila por contaminante (se «pivota» la tabla).\n"
        "- **Nombres unificados:** «Salamanca5», «Salamanca 5» y «SALAMANCA 5» pasan a ser `salamanca5`.\n"
        "- **Cada estación se asigna a su ciudad** (las rurales e industriales no).\n"
        "- **Valores imposibles fuera:** negativos o por encima del máximo físico pasan a vacío.\n"
        "- **Sin duplicados:** si una hora se descargó dos veces, se queda la versión más reciente."
    )
    if len(horario):
        st.write(f"**{ui.miles(len(bronce))} filas → {ui.miles(len(horario))}**: una por estación y hora.")
        tabla(horario[["fecha", "hora", "estacion", "estacion_id"] + CONT])
        sql_modelo("silver", "slv_aire_horario")
        st.write("Después se calcula la **media diaria** de cada estación (solo si hay al menos 18 horas "
                 "válidas, el 75 % del día):")
    tabla(diario, 160)
    sql_modelo("silver", "slv_aire_diario")
    ui.fabric("tablas <b>Delta</b> del lakehouse creadas con SQL o notebooks; aquí con <b>dbt</b> sobre DuckDB.")

    # --- 4. Oro -----------------------------------------------------------------
    st.divider()
    ui.paso(4, "Oro: una fila lista para el análisis", ui.CAPA["oro"])
    if len(oro):
        f = oro.iloc[0]
        cat = ui.categoria_ica({k: f[k] for k in ["pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3"]})
        n = int(f.n_estaciones)
        st.write(f"Se hace la **media de {n} estación{'es' if n != 1 else ''}** de {ciudad} y se une con el "
                 "**clima** de ese día. También se compara con la **guía de la OMS**.")
        k = st.columns(5)

        def val(x, u):
            return "—" if x is None or x != x else f"{x:.0f} {u}"

        ui.kpi(k[0], "PM10", val(f.pm10_ug_m3, "µg/m³"), "OMS: 45")
        ui.kpi(k[1], "PM2,5", val(f.pm25_ug_m3, "µg/m³"), "OMS: 15")
        ui.kpi(k[2], "NO₂", val(f.no2_ug_m3, "µg/m³"), "OMS: 25")
        ui.kpi(k[3], "Temperatura", val(f.temp_media_c, "°C"),
               "" if f.temp_max_c != f.temp_max_c else f"máx {f.temp_max_c:.0f} · mín {f.temp_min_c:.0f}")
        ui.kpi(k[4], "Lluvia", "—" if f.precipitacion_mm != f.precipitacion_mm else f"{f.precipitacion_mm:.1f} mm")
        st.markdown(f"Calidad del aire (orientativa): {ui.badge(cat)}", unsafe_allow_html=True)
        if f.temp_media_c != f.temp_media_c:
            st.caption("El clima llega con un día de retraso: el de hoy aparecerá mañana.")
        with st.expander("Ver la fila completa de oro"):
            tabla(oro, 80)
        sql_modelo("gold", "gld_ciudad_dia")
    else:
        st.write("Ese día todavía no hay fila en oro.")
    ui.fabric("el <b>modelo semántico</b> que lee Power BI.")

    # --- 5. Tests ---------------------------------------------------------------
    st.divider()
    ui.paso(5, "Control de calidad: 37 tests en cada ejecución", "#15803d")
    st.markdown(
        "- **En bronce avisan** si llega algo raro desde la fuente (no paran el proceso).\n"
        "- **En plata y oro paran el pipeline** si algo se cuela: claves repetidas, vacíos donde no puede "
        "haberlos, valores fuera de rango o **datos que dejan de llegar**.\n"
        "- **Ejemplo real:** el sensor de ozono de Burgos1 dio en 1997 valores imposibles (700-990 µg/m³). "
        "Bronce lo avisó, plata lo limpió y en oro no aparece."
    )
    st.page_link("paginas/calidad.py", label="Ver el resultado de los tests →", icon=":material/verified:")
    ui.fabric("reglas de <b>data quality</b> y alertas del pipeline.")

    # --- 6. Uso -----------------------------------------------------------------
    st.divider()
    ui.paso(6, "Uso: paneles y análisis", AZUL)
    st.write("La capa oro es la que se analiza: este panel la lee de DuckDB y Power BI Desktop puede abrir "
             "los ficheros de `data/gold/`.")
    st.page_link("paginas/ciudad.py", label=f"Ver la evolución de {ciudad} →", icon=":material/monitoring:")


pagina()
