import sqlite3
from config import ROLES, TIPOS_AREA
from services.area_functions import (
    cargar_estructura_area,
    obtener_areas,
    obtener_usuarios,
    registrar_area,
    registrar_usuario,
)
import streamlit as st


def render_admin(usuario: dict):
  st.header("🛠️ Administración TI")
  st.caption(f"Sesión: {usuario['nombre_completo']}")

  tab1, tab2, tab3 = st.tabs([
      "1. Áreas (Gerencias / Subgerencias)",
      "2. Usuarios",
      "3. Estructura de Entrega por Área",
  ])

  areas = obtener_areas()
  mapa_areas = {f"{a['nombre']} ({a['tipo']})": a["id"] for a in areas}

  with tab1:
    st.subheader("Registrar Área")
    with st.form("form_area", clear_on_submit=True):
      c1, c2, c3 = st.columns(3)
      with c1:
        nombre = st.text_input("Nombre del área")
      with c2:
        tipo = st.selectbox("Tipo", TIPOS_AREA)
      with c3:
        padre = st.selectbox("Área superior", ["Ninguna"] + list(mapa_areas.keys()))

      if st.form_submit_button("Registrar área"):
        try:
          padre_id = None if padre == "Ninguna" else mapa_areas[padre]
          registrar_area(nombre, tipo, padre_id)
          st.success("Área registrada.")
          st.rerun()
        except (ValueError, sqlite3.IntegrityError) as e:
          st.error(str(e))

    st.subheader("Áreas Registradas")
    if areas:
      st.dataframe(areas, use_container_width=True, hide_index=True)
    else:
      st.info("Aún no hay áreas registradas. Registra la primera arriba.")

  with tab2:
    st.subheader("Registrar Usuario")
    with st.form("form_usuario", clear_on_submit=True):
      c1, c2 = st.columns(2)
      with c1:
        user_login = st.text_input("Usuario de acceso")
        nombre_comp = st.text_input("Nombre / Cargo")
        password = st.text_input("Contraseña", type="password")
      with c2:
        rol = st.selectbox("Rol", ROLES)
        area_sel = st.selectbox(
            "Área asignada (para rol 'area')",
            ["Sin área"] + list(mapa_areas.keys()),
        )

      if st.form_submit_button("Crear usuario"):
        try:
          area_id = None if area_sel == "Sin área" else mapa_areas[area_sel]
          registrar_usuario(user_login, password, nombre_comp, rol, area_id)
          st.success("Usuario creado.")
          st.rerun()
        except (ValueError, sqlite3.IntegrityError) as e:
          st.error(str(e))

    st.subheader("Usuarios Registrados")
    usuarios = obtener_usuarios()
    if usuarios:
      st.dataframe(usuarios, use_container_width=True, hide_index=True)

  with tab3:
    st.subheader("Definir Puntos de Entrega para un Área")
    if not mapa_areas:
      st.info("Primero registra un área en la pestaña 1.")
      return

    area_elegida = st.selectbox("Área", list(mapa_areas.keys()), key="sel_area_est")
    puntos_txt = st.text_area(
        "Un punto por línea (cada punto tendrá su propio PDF)",
        value=(
            "Inventario de equipos\nInventario de informes recibidos\nInventario de"
            " informes emitidos\nCosas pendientes"
        ),
        height=140,
    )

    if st.button("Cargar puntos al área"):
      lineas = [l.strip() for l in puntos_txt.splitlines() if l.strip()]
      cant = cargar_estructura_area(mapa_areas[area_elegida], lineas)
      st.success(f"Se cargaron {cant} puntos.")
      st.rerun()