import streamlit as st

import datos
import ui

CAPAS = {
    "🥉 Bronce": ("bronze", "bronce", "Datos crudos, tal cual llegan. Vistas sobre los ficheros Parquet."),
    "🥈 Plata": ("silver", "plata", "Datos limpios, unificados y sin duplicados."),
    "🥇 Oro": ("gold", "oro", "Tablas finales para analizar: ciudad × día y ciudad × mes."),
}


def pagina():
    ui.hero("Explorar capas", "Mira dentro de cada capa",
            "Todas las tablas del lakehouse local, con su contenido y el SQL que las crea.")
    if not datos.hay_base():
        st.info("Todavía no hay datos. Ve a **Ejecutar**.")
        return

    capa = st.segmented_control("Capa", list(CAPAS), default="🥇 Oro", label_visibility="collapsed")
    esquema, clave, desc = CAPAS[capa or "🥇 Oro"]
    st.markdown(f'<div class="nota" style="border-left:5px solid {ui.CAPA[clave]}">{ui.e(desc)}</div>',
                unsafe_allow_html=True)
    st.write("")

    tablas = datos.sql("select table_name from information_schema.tables where table_schema = ? order by 1",
                       (esquema,))["table_name"].tolist()
    tabla = st.selectbox("Tabla", tablas)
    if not tabla:
        return
    n = datos.sql(f'select count(*) n from {esquema}."{tabla}"')["n"][0]
    cols = datos.sql("select count(*) n from information_schema.columns where table_schema = ? and table_name = ?",
                     (esquema, tabla))["n"][0]
    k = st.columns(3)
    ui.kpi(k[0], "Filas", ui.miles(n))
    ui.kpi(k[1], "Columnas", str(cols))
    ui.kpi(k[2], "Esquema", esquema)
    st.write("")
    st.dataframe(datos.sql(f'select * from {esquema}."{tabla}" limit 300'), width="stretch", height=400)

    f = datos.DBT_DIR / "models" / {"bronze": "bronze", "silver": "silver", "gold": "gold"}[esquema] / f"{tabla}.sql"
    if f.exists():
        with st.expander("Ver el SQL que crea esta tabla (modelo dbt)"):
            st.code(f.read_text(encoding="utf-8"), language="sql")


pagina()
