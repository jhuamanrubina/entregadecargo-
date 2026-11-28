from pathlib import Path
import altair as alt
import pandas as pd
from services.entregable_functions import (
    calcular_porcentaje_area,
    obtener_entregables_area,
    obtener_resumen_areas,
)
import streamlit as st


def _construir_grafico_avance(df_chart: pd.DataFrame):
    if df_chart.empty:
        return None

    # Altura dinámica: ~32px por área para que 20+ áreas nunca se apiñen
    alto_px = max(260, len(df_chart) * 32)

    # Ancho dinámico del eje Y según la longitud del nombre más largo
    max_chars = int(df_chart["area_nombre"].astype(str).str.len().max())
    label_limit = max(280, min(520, max_chars * 8))

    base = alt.Chart(df_chart).encode(
        y=alt.Y(
            "area_nombre:N",
            sort=alt.EncodingSortField(field="porcentaje", order="descending"),
            title=None,
            axis=alt.Axis(
                labelLimit=label_limit,
                labelFontSize=12,
                ticks=False,
            ),
        ),
        x=alt.X(
            "porcentaje:Q",
            title="% de Avance",
            scale=alt.Scale(domain=[0, 100]),
        ),
        tooltip=[
            alt.Tooltip("area_nombre:N", title="Área"),
            alt.Tooltip("area_tipo:N", title="Tipo"),
            alt.Tooltip("area_padre:N", title="Depende de"),
            alt.Tooltip("puntos_subidos:Q", title="Puntos Subidos"),
            alt.Tooltip("total_puntos:Q", title="Total Puntos"),
            alt.Tooltip("porcentaje:Q", title="% Avance", format=".1f"),
        ],
    )

    barras = base.mark_bar(cornerRadiusEnd=4, height=20)
    etiquetas = base.mark_text(
        align="left",
        dx=6,
        fontSize=11,
    ).encode(
        text=alt.Text("porcentaje:Q", format=".1f"),
    )

    return (barras + etiquetas).properties(height=alto_px)


def render_gerencia(usuario: dict):
    st.header("📊 Avance por Área — Gerencia Municipal")
    st.caption(f"Vista de solo lectura · {usuario['nombre_completo']}")

    resumen = obtener_resumen_areas()
    if not resumen:
        st.info("No hay áreas registradas todavía.")
        return

    df = pd.DataFrame(resumen)
    total_puntos = int(df["total_puntos"].sum())
    total_subidos = int(df["puntos_subidos"].sum())
    avance_global = round((total_subidos / total_puntos) * 100, 1) if total_puntos > 0 else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Avance Global", f"{avance_global}%")
    m2.metric("Puntos Subidos", f"{total_subidos} / {total_puntos}")
    m3.metric("Áreas Registradas", len(df))

    st.divider()
    st.subheader("Porcentaje de Avance por Área")

    col_f1, col_f2 = st.columns([2, 2])
    with col_f1:
        tipos_disponibles = ["Todos"] + sorted(df["area_tipo"].dropna().unique().tolist())
        filtro_tipo_grafico = st.selectbox("Filtrar gráfico por tipo", tipos_disponibles, key="graf_tipo")
    with col_f2:
        orden_grafico = st.selectbox(
            "Ordenar por",
            ["Mayor % de avance", "Menor % de avance", "Nombre (A-Z)"],
            key="graf_orden",
        )

    df_graf = df.copy()
    if filtro_tipo_grafico != "Todos":
        df_graf = df_graf[df_graf["area_tipo"] == filtro_tipo_grafico]

    if orden_grafico == "Mayor % de avance":
        df_graf = df_graf.sort_values(by=["porcentaje", "area_nombre"], ascending=[False, True])
    elif orden_grafico == "Menor % de avance":
        df_graf = df_graf.sort_values(by=["porcentaje", "area_nombre"], ascending=[True, True])
    else:
        df_graf = df_graf.sort_values(by="area_nombre", ascending=True)

    chart = _construir_grafico_avance(df_graf)
    if chart is not None:
        st.altair_chart(chart, use_container_width=True)
    else:
        st.info("No hay áreas para el filtro seleccionado.")

    st.subheader("Detalle Consolidado (Solo Lectura)")
    df_vista = df_graf.rename(
        columns={
            "area_nombre": "Área",
            "area_tipo": "Tipo",
            "area_padre": "Depende de",
            "puntos_subidos": "Subidos",
            "total_puntos": "Total Puntos",
            "porcentaje": "% Avance",
            "ultima_actualizacion": "Última Carga",
        }
    )[
        [
            "Área",
            "Tipo",
            "Depende de",
            "Subidos",
            "Total Puntos",
            "% Avance",
            "Última Carga",
        ]
    ]
    st.dataframe(df_vista, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🔍 Documentos Subidos por Área")

    opciones_area = {row["area_nombre"]: row["area_id"] for row in resumen}
    area_sel_nombre = st.selectbox(
        "Selecciona un área para ver sus entregables y PDFs",
        list(opciones_area.keys()),
    )
    area_sel_id = opciones_area[area_sel_nombre]

    avance_area = calcular_porcentaje_area(area_sel_id)
    st.caption(
        f"Área: **{area_sel_nombre}** · Avance: **{avance_area['porcentaje']}%** "
        f"({avance_area['completados']} de {avance_area['total']} puntos subidos)"
    )

    items = obtener_entregables_area(area_sel_id)
    if not items:
        st.info("Esta área aún no tiene puntos registrados por TI.")
        return

    for idx, item in enumerate(items, start=1):
        subido = item["completado"] == 1
        estado_txt = "✅ Subido" if subido else "⏳ Pendiente"

        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 3, 2])
            with c1:
                st.markdown(f"**{idx}. {item['titulo']}**")
                st.caption(f"Estado: {estado_txt}")
            with c2:
                if subido and item.get("archivo_nombre"):
                    st.write(f"📄 `{item['archivo_nombre']}`")
                    st.caption(f"Fecha de carga: {item['fecha_actualizacion']}")
                else:
                    st.caption("No se ha subido archivo PDF.")
            with c3:
                ruta = Path(item["archivo_ruta"]) if item.get("archivo_ruta") else None
                if subido and ruta and ruta.exists():
                    st.download_button(
                        "⬇️ Descargar PDF",
                        data=ruta.read_bytes(),
                        file_name=item["archivo_nombre"],
                        mime="application/pdf",
                        key=f"ger_dl_{item['id']}",
                    )
                else:
                    st.caption("—")