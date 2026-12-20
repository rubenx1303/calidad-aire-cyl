import altair as alt
import pandas as pd
import streamlit as st

import datos
import ui

CONTAMINANTES = {
    "PM10 · partículas gruesas": ("pm10", 45, "Polvo, obras, tráfico y polvo sahariano."),
    "PM2,5 · partículas finas": ("pm25", 15, "Combustión: tráfico y calefacciones. Las más dañinas."),
    "NO₂ · dióxido de nitrógeno": ("no2", 25, "Sobre todo tráfico rodado."),
    "O₃ · ozono": ("o3", None, "Se forma con sol y calor: sube en verano y en zonas rurales."),
}
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def pagina():
    ui.hero("Panel por ciudad", "¿Cómo ha evolucionado el aire?",
            "Medias de las estaciones urbanas de cada ciudad, con la guía diaria de la OMS como referencia "
            "y el clima del mismo periodo.")
    if not datos.hay_base():
        st.info("Todavía no hay datos. Ve a **Ejecutar**.")
        return

    ciudades = datos.sql("select distinct ciudad from gold.gld_ciudad_dia where n_estaciones > 0 order by 1")[
        "ciudad"].tolist()
    c1, c2, c3 = st.columns([2, 3, 2])
    ciudad = c1.selectbox("Ciudad", ciudades, index=ciudades.index("Salamanca"))
    nombre = c2.selectbox("Contaminante", list(CONTAMINANTES))
    desde, hasta = c3.select_slider("Años", options=list(range(1997, 2027)), value=(2010, 2026))
    cod, oms, desc = CONTAMINANTES[nombre]
    st.caption(f"ℹ️ {desc}")

    mes = datos.sql(f"""
        select mes_inicio, anio, mes, {cod}_media as valor, temp_media_c, temp_max_c, temp_min_c, precipitacion_mm,
               {f'dias_supera_oms_{cod}' if oms else 'null'} as dias_oms, dias_con_datos_aire
        from gold.gld_ciudad_mes where ciudad = ? and anio between ? and ? order by mes_inicio
    """, (ciudad, desde, hasta))
    serie = mes.dropna(subset=["valor"])
    if serie.empty:
        st.warning("No hay datos de ese contaminante para esta ciudad en ese periodo.")
        return

    # --- KPIs ---
    primero = serie[serie.anio == serie.anio.min()].valor.mean()
    ultimo_anio = int(serie.anio.max())
    ultimo = serie[serie.anio == ultimo_anio].valor.mean()
    cambio = (ultimo - primero) / primero * 100 if primero else 0
    k = st.columns(4)
    ui.kpi(k[0], "Media del periodo", f"{serie.valor.mean():.1f} µg/m³", f"{desde}–{hasta}")
    ui.kpi(k[1], f"{int(serie.anio.min())} → {ultimo_anio}", f"{cambio:+.0f} %",
           "baja la contaminación" if cambio < 0 else "sube la contaminación")
    if oms:
        dias = int(mes.dias_oms.fillna(0).sum())
        tot = int(mes.dias_con_datos_aire.fillna(0).sum())
        ui.kpi(k[2], "Días sobre la guía OMS", ui.miles(dias), f"{dias / tot * 100:.0f} % de los días con dato" if tot else "")
    else:
        ui.kpi(k[2], "Mes más alto", f"{serie.valor.max():.0f} µg/m³",
               pd.Timestamp(serie.loc[serie.valor.idxmax(), "mes_inicio"]).strftime("%m/%Y"))
    ui.kpi(k[3], "Temperatura media", f"{mes.temp_media_c.mean():.1f} °C",
           f"lluvia media {mes.groupby('anio').precipitacion_mm.sum().mean():.0f} mm/año")

    # --- Evolución mensual ---
    st.write("")
    st.subheader(f"{nombre.split(' · ')[0]} en {ciudad}, media mensual")
    color = ui.AZUL
    area = alt.Chart(serie).mark_area(
        line={"color": color, "strokeWidth": 1.6},
        color=alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                           stops=[alt.GradientStop(color="rgba(29,78,216,0.02)", offset=0),
                                  alt.GradientStop(color="rgba(29,78,216,0.35)", offset=1)]),
        interpolate="monotone",
    ).encode(
        x=alt.X("mes_inicio:T", title=None, axis=alt.Axis(format="%Y", tickCount="year")),
        y=alt.Y("valor:Q", title="µg/m³"),
        tooltip=[alt.Tooltip("mes_inicio:T", title="Mes", format="%m/%Y"),
                 alt.Tooltip("valor:Q", title="µg/m³", format=".1f")],
    )
    capas = [area]
    if oms:
        capas += [
            alt.Chart(pd.DataFrame({"y": [oms]})).mark_rule(color="#dc2626", strokeDash=[6, 4]).encode(y="y:Q"),
            alt.Chart(pd.DataFrame({"y": [oms], "t": [f"Guía OMS diaria · {oms} µg/m³"]})).mark_text(
                align="left", dx=4, dy=-7, color="#dc2626", fontSize=11).encode(
                y="y:Q", text="t:N", x=alt.value(0)),
        ]
    ui.grafico(alt.layer(*capas), 300)

    # --- Mapa de calor año × mes ---
    a, b = st.columns([3, 2])
    with a:
        st.subheader("Año a año, mes a mes")
        st.caption("Cada casilla es la media de un mes: se ven las estaciones del año y la tendencia.")
        calor = serie.assign(mes_txt=serie.mes.map(lambda m: MESES[m - 1]))
        ui.grafico(alt.Chart(calor).mark_rect(cornerRadius=3).encode(
            x=alt.X("mes_txt:O", title=None, sort=MESES),
            y=alt.Y("anio:O", title=None, sort="descending"),
            color=alt.Color("valor:Q", title="µg/m³", scale=alt.Scale(scheme="yelloworangered")),
            tooltip=[alt.Tooltip("anio:O", title="Año"), alt.Tooltip("mes_txt:O", title="Mes"),
                     alt.Tooltip("valor:Q", title="µg/m³", format=".1f")],
        ), max(220, 18 * calor.anio.nunique()))
    with b:
        st.subheader(f"Ranking {hasta if hasta < 2026 else 2025}")
        anio_rank = hasta if hasta < 2026 else 2025
        rank = datos.sql(f"""
            select ciudad, round(avg({cod}_ug_m3), 1) as valor from gold.gld_ciudad_dia
            where anio = ? and {cod}_ug_m3 is not null group by ciudad order by valor desc
        """, (anio_rank,))
        st.caption("Media anual de cada ciudad. La seleccionada, en azul.")
        ui.grafico(alt.Chart(rank).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("valor:Q", title="µg/m³"),
            y=alt.Y("ciudad:N", title=None, sort="-x"),
            color=alt.condition(alt.datum.ciudad == ciudad, alt.value(ui.AZUL), alt.value("#cbd5e1")),
            tooltip=["ciudad", alt.Tooltip("valor:Q", title="µg/m³")],
        ), max(220, 24 * len(rank)))

    # --- Clima ---
    a, b = st.columns(2)
    clima = mes.dropna(subset=["temp_media_c"])
    with a:
        st.subheader("Temperatura")
        st.caption("Línea: media mensual. Banda: mínima y máxima del mes.")
        base = alt.Chart(clima).encode(x=alt.X("mes_inicio:T", title=None, axis=alt.Axis(format="%Y")))
        ui.grafico(alt.layer(
            base.mark_area(color="#fdba74", opacity=0.35).encode(y=alt.Y("temp_min_c:Q", title="°C"), y2="temp_max_c:Q"),
            base.mark_line(color="#ea580c", strokeWidth=1.4).encode(
                y="temp_media_c:Q",
                tooltip=[alt.Tooltip("mes_inicio:T", title="Mes", format="%m/%Y"),
                         alt.Tooltip("temp_media_c:Q", title="Media °C", format=".1f")]),
        ), 240)
    with b:
        st.subheader("Lluvia anual")
        st.caption("Suma de la precipitación de cada año.")
        lluvia = clima.groupby("anio", as_index=False).precipitacion_mm.sum()
        ui.grafico(alt.Chart(lluvia).mark_bar(color="#3b82f6", cornerRadiusEnd=3).encode(
            x=alt.X("anio:O", title=None), y=alt.Y("precipitacion_mm:Q", title="mm"),
            tooltip=[alt.Tooltip("anio:O", title="Año"), alt.Tooltip("precipitacion_mm:Q", title="mm", format=".0f")],
        ), 240)


pagina()
