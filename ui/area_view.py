from pathlib import Path
import streamlit as st
from services.entregable_functions import (
    calcular_porcentaje_area,
    guardar_pdf_punto,
    obtener_entregables_area,
)
from services.reporte_functions import generar_carpeta_e_informe


def render_area(usuario: dict):
    area_id = usuario.get("area_id")
    if not area_id:
        st.error("Este usuario no tiene un área asignada.")
        return

    st.header(f"📂 {usuario.get('area_nombre') or usuario['nombre_completo']}")
    st.caption(f"Responsable: {usuario['nombre_completo']} · Estructura definida por TI")

    avance = calcular_porcentaje_area(area_id)
    c1, c2, c3 = st.columns(3)
    c1.metric("Puntos Subidos", f"{avance['completados']} / {avance['total']}")
    c2.metric("Porcentaje de Avance", f"{avance['porcentaje']}%")
    with c3:
        st.write("Progreso")
        st.progress(min(avance["porcentaje"] / 100.0, 1.0))

    st.divider()
    st.subheader("Puntos Asignados para Entrega de Cargo (1 PDF por punto)")
    items = obtener_entregables_area(area_id)

    if not items:
        st.info("TI aún no ha registrado los ítems de entrega para esta área.")
        return

    for idx, item in enumerate(items, start=1):
        subido = item["completado"] == 1
        estado_lbl = "✅ Subido" if subido else "⏳ Pendiente"

        with st.container(border=True):
            st.markdown(f"**{idx}. {item['titulo']}** — `{estado_lbl}`")
            col_izq, col_der = st.columns([2, 3])

            with col_izq:
                if subido and item.get("archivo_nombre"):
                    st.caption(f"📄 Archivo: {item['archivo_nombre']}")
                    st.caption(f"🕒 Fecha: {item['fecha_actualizacion']}")
                    ruta = Path(item["archivo_ruta"]) if item.get("archivo_ruta") else None
                    if ruta and ruta.exists():
                        st.download_button(
                            "Descargar PDF",
                            data=ruta.read_bytes(),
                            file_name=item["archivo_nombre"],
                            mime="application/pdf",
                            key=f"desc_{item['id']}",
                        )
                else:
                    st.caption("Sin PDF subido aún.")

            with col_der:
                pdf_file = st.file_uploader(
                    f"PDF para '{item['titulo']}'",
                    type=["pdf"],
                    key=f"up_{item['id']}",
                    label_visibility="collapsed",
                )
                if pdf_file is not None and st.button(
                    "Guardar PDF", key=f"btn_save_{item['id']}", type="primary"
                ):
                    guardar_pdf_punto(item["id"], area_id, pdf_file)
                    st.success("PDF guardado.")
                    st.rerun()

    st.divider()
    st.subheader("📦 Carpeta Final e Informe de Gerencia / Subgerencia")
    if st.button("Generar Carpeta e Informe PDF", type="primary"):
        resultado = generar_carpeta_e_informe(area_id, usuario["nombre_completo"])
        st.session_state[f"export_{area_id}"] = resultado
        st.success(f"Carpeta generada en: `{resultado['carpeta_ruta']}`")

    export_info = st.session_state.get(f"export_{area_id}")
    if export_info:
        inf_path = Path(export_info["informe_ruta"])
        zip_path = Path(export_info["zip_ruta"])
        c_a, c_b = st.columns(2)
        if inf_path.exists():
            c_a.download_button(
                "📄 Descargar Informe PDF",
                data=inf_path.read_bytes(),
                file_name=inf_path.name,
                mime="application/pdf",
            )
        if zip_path.exists():
            c_b.download_button(
                "🗜️ Descargar Carpeta (.ZIP)",
                data=zip_path.read_bytes(),
                file_name=zip_path.name,
                mime="application/zip",
            )