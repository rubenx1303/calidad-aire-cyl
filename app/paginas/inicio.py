import streamlit as st

import animado
import datos
import ui


def pagina():
    animado.css()
    if not datos.hay_base():
        animado.cielo("Castilla y León", "El aire que respiras, dato a dato",
                      "Todavía no hay datos. Ve a <b>Ejecutar</b> y pulsa <i>Actualizar datos</i>.")
        return

    r = datos.sql("""
        select (select count(*) from bronze.brz_aire_historico_diario) + (select count(*) from bronze.brz_aire_diario)
             + (select count(*) from bronze.brz_aire_horario) + (select count(*) from bronze.brz_clima_diario) as bronce,
               (select count(*) from silver.slv_aire_diario) + (select count(*) from silver.slv_aire_horario)
             + (select count(*) from silver.slv_clima_diario) as plata,
               (select count(*) from gold.gld_ciudad_dia) as oro,
               (select count(distinct estacion_id) from silver.slv_aire_diario) as estaciones,
               (select max(fecha) from silver.slv_aire_horario) as ultimo
    """).iloc[0]

    animado.cielo(
        "Calidad del aire y clima · Castilla y León",
        "El aire que respiras, dato a dato",
        "Cada día se descargan los datos públicos de contaminación y clima, se limpian en tres capas "
        "(<b>bronce, plata y oro</b>) y se comprueban antes de llegar aquí. Como un lakehouse de "
        "Microsoft Fabric, pero en local y gratis.",
        [(ui.miles(r.bronce), "datos descargados"), ("13", "ciudades"), (ui.miles(r.estaciones), "estaciones"),
         ("1997", "desde"), ("4 × día", "actualización"), ("0 €", "coste")],
    )

    st.subheader("El tiempo y el aire en cada ciudad")
    st.caption("Último día con datos. El anillo muestra las PM10 frente a la guía diaria de la OMS (45 µg/m³) "
               "y el color, el Índice de Calidad del Aire (orientativo con medias diarias).")
    filas = datos.sql("""
        with clima as (
            select ciudad, fecha as fecha_clima, temp_media_c, temp_max_c, temp_min_c, precipitacion_mm
            from gold.gld_ciudad_dia where temp_media_c is not null
            qualify row_number() over (partition by ciudad order by fecha desc) = 1
        ), aire as (
            select ciudad, fecha as fecha_aire, pm10_ug_m3, pm25_ug_m3, no2_ug_m3
            from gold.gld_ciudad_dia where coalesce(pm10_ug_m3, pm25_ug_m3, no2_ug_m3) is not null
            qualify row_number() over (partition by ciudad order by fecha desc) = 1
        )
        select * from clima left join aire using (ciudad)
        order by case when ciudad = 'Salamanca' then 0 else 1 end, ciudad
    """)
    registros = filas.to_dict("records")
    for f in registros:
        f["fecha_clima_txt"] = ui.fecha(f["fecha_clima"])
        f["fecha_aire_txt"] = ui.fecha(f["fecha_aire"])
    animado.tiempo(registros)
    ui.leyenda_ica()

    st.write("")
    st.subheader("Así viaja el dato")
    tests = "50"
    animado.flujo(animado.etapas_generales(int(r.bronce), int(r.plata), int(r.oro), tests))
    c1, c2 = st.columns(2)
    c1.page_link("paginas/recorrido.py", label="Seguir un dato real paso a paso", icon=":material/route:")
    c2.page_link("paginas/ciudad.py", label="Ver la evolución de Salamanca", icon=":material/monitoring:")


pagina()
