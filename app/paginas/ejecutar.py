import os
import subprocess
import sys

import streamlit as st

import datos
import ui

OPCIONES = {
    "Actualizar datos": ("daily", "Descarga lo nuevo y vuelve a construir plata y oro. Es lo que hace GitHub Actions."),
    "Solo transformar": ("transform", "Reconstruye plata y oro y pasa los tests, sin descargar nada."),
    "Solo descargar": ("ingest", "Solo guarda en bronce lo que haya de nuevo."),
}


def pagina():
    ui.hero("Ejecutar", "Lanza el pipeline a mano",
            "GitHub Actions lo hace solo 4 veces al día en sus servidores. Aquí puedes lanzarlo en tu ordenador "
            "y ver en directo qué hace cada paso.")

    c = st.columns(3)
    pasos = [("1 · Descargar", "Python llama a las APIs y guarda en bronce.", ui.CAPA["bronce"]),
             ("2 · Transformar", "dbt construye plata y oro con SQL.", ui.CAPA["plata"]),
             ("3 · Comprobar", "dbt pasa los 50 tests de calidad.", "#15803d")]
    for col, (t, d, color) in zip(c, pasos):
        col.markdown(f'<div class="kpi" style="border-top:5px solid {color}"><div class="lbl">{t}</div>'
                     f'<div class="sub" style="font-size:.92rem;color:#334155">{d}</div></div>',
                     unsafe_allow_html=True)
    st.write("")

    eleccion = st.segmented_control("¿Qué quieres hacer?", list(OPCIONES), default="Actualizar datos")
    comando, desc = OPCIONES[eleccion or "Actualizar datos"]
    st.caption(desc + " Tarda 2-3 minutos: dbt arranca despacio desde el disco externo.")

    if st.button("▶  Ejecutar", type="primary"):
        cmd = [sys.executable, "-m", "cyl_pipeline.cli", comando]
        caja = st.empty()
        lineas: list[str] = []
        with st.status("Ejecutando…", expanded=True) as estado:
            proc = subprocess.Popen(cmd, cwd=datos.ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace",
                                    env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "NO_COLOR": "1"})
            for linea in proc.stdout:
                lineas.append(linea.rstrip())
                caja.code("\n".join(lineas[-30:]), language="text")
            proc.wait()
            ok = proc.returncode == 0
            estado.update(label="Terminado sin errores" if ok else "Ha fallado algún paso",
                          state="complete" if ok else "error")
        st.cache_data.clear()
        if ok:
            st.success("Listo. El resto de páginas ya muestran los datos nuevos.")
        else:
            st.error("Revisa el registro de arriba o la página **Calidad**.")


pagina()
