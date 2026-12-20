"""Panel local del proyecto: menú para entender, ejecutar y explorar el pipeline.

Arranque:  .\\run.ps1 panel   (o doble clic en «Abrir panel.cmd»)  ->  http://localhost:8501
"""

import streamlit as st

import ui

st.set_page_config(page_title="Calidad del aire CyL", page_icon=":material/air:", layout="wide")
ui.estilos()

paginas = {
    "Proyecto": [
        st.Page("paginas/inicio.py", title="Inicio", icon=":material/home:", default=True),
        st.Page("paginas/recorrido.py", title="Cómo funciona", icon=":material/route:"),
    ],
    "Datos": [
        st.Page("paginas/ciudad.py", title="Panel por ciudad", icon=":material/monitoring:"),
        st.Page("paginas/capas.py", title="Explorar capas", icon=":material/layers:"),
    ],
    "Operación": [
        st.Page("paginas/ejecutar.py", title="Ejecutar", icon=":material/play_circle:"),
        st.Page("paginas/calidad.py", title="Calidad", icon=":material/verified:"),
    ],
}

nav = st.navigation(paginas)
with st.sidebar:
    st.markdown("### Aire CyL")
    st.caption("Pipeline medallion · DuckDB · dbt · GitHub Actions")
    st.divider()
    st.caption("Fuentes: Junta de Castilla y León (datos abiertos) y Open-Meteo (ERA5, CC BY 4.0).")
nav.run()
