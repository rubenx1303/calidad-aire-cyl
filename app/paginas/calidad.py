import json

import pandas as pd
import streamlit as st

import datos
import ui

ESTADO = {"pass": "✅ Correcto", "warn": "⚠️ Aviso", "fail": "❌ Error", "error": "❌ Error"}


def capa(nombre: str) -> str:
    if "brz_" in nombre:
        return "🥉 Bronce"
    if "slv_" in nombre:
        return "🥈 Plata"
    if "gld_" in nombre:
        return "🥇 Oro"
    return "📋 Reglas de negocio"


def pagina():
    ui.hero("Calidad", "¿Me puedo fiar de los datos?",
            "En cada ejecución, dbt pasa 50 comprobaciones. <b>Error</b>: el pipeline se para y GitHub avisa "
            "por email. <b>Aviso</b>: sigue adelante, pero queda anotado para revisarlo.")
    fichero = datos.DBT_TARGET / "run_results.json"
    if not fichero.exists():
        st.info("Aún no hay resultados. Ve a **Ejecutar**.")
        return
    res = json.loads(fichero.read_text(encoding="utf-8"))
    filas = [{
        "Capa": capa(r["unique_id"]),
        "Resultado": ESTADO.get(r["status"], r["status"]),
        "Comprobación": r["unique_id"].split(".")[2],
        "Filas afectadas": r.get("failures") or 0,
    } for r in res["results"] if r["unique_id"].startswith("test.")]
    if not filas:
        st.info("La última ejecución no pasó tests.")
        return
    df = pd.DataFrame(filas)

    k = st.columns(4)
    ui.kpi(k[0], "Comprobaciones", str(len(df)))
    ui.kpi(k[1], "Correctas", str((df.Resultado == "✅ Correcto").sum()))
    ui.kpi(k[2], "Avisos", str((df.Resultado == "⚠️ Aviso").sum()))
    ui.kpi(k[3], "Errores", str((df.Resultado == "❌ Error").sum()),
           f"última ejecución {res['metadata']['generated_at'][:16].replace('T', ' ')} UTC")
    st.write("")

    avisos = df[df.Resultado != "✅ Correcto"]
    if len(avisos):
        st.subheader("Para revisar")
        for r in avisos.itertuples():
            st.markdown(f"**{r.Resultado}** · {r.Capa} · `{r.Comprobación}` · {ui.miles(r._4)} filas")
        st.caption("El aviso de ozono en bronce es el sensor de Burgos1 en 1997: plata ya lo limpia.")

    st.subheader("Todas las comprobaciones")
    st.dataframe(df.sort_values(["Capa", "Resultado", "Comprobación"]), width="stretch", hide_index=True, height=520)
    with st.expander("¿Qué comprueba cada tipo?"):
        st.markdown(
            "- **combinacion_unica:** que no haya filas repetidas (p. ej. dos veces la misma ciudad y día).\n"
            "- **not_null:** que no falten datos obligatorios (fecha, estación, ciudad).\n"
            "- **en_rango:** que los valores sean físicamente posibles.\n"
            "- **accepted_values / relationships:** que los códigos y las ciudades existan.\n"
            "- **aviso_datos_recientes:** que los datos sigan llegando (si una API se cae, lo detecta).\n"
            "- **aviso_picos_anomalos:** subidas de más de 4 veces lo normal (polvo sahariano o sensor roto)."
        )


pagina()
