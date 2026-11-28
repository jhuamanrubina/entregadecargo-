from config import APP_TITLE
from database.connection import crear_tablas
from database.seed import cargar_datos_iniciales
from services.auth_functions import login_usuario
import streamlit as st
from ui.admin_view import render_admin
from ui.area_view import render_area
from ui.gerencia_view import render_gerencia
from ui.login_view import render_login


def main():
  st.set_page_config(page_title=APP_TITLE, page_icon="🏛️", layout="wide")
  crear_tablas()
  cargar_datos_iniciales()

  if "usuario" not in st.session_state:
    st.session_state["usuario"] = None

  usuario = st.session_state["usuario"]
  if usuario is None:
    render_login()
    return

  with st.sidebar:
    st.markdown(f"**{usuario['nombre_completo']}**")
    st.caption(f"Rol: `{usuario['rol']}`")
    if usuario.get("area_nombre"):
      st.caption(f"Área: {usuario['area_nombre']}")
    st.divider()
    if st.button("Cerrar sesión", use_container_width=True):
      st.session_state["usuario"] = None
      st.rerun()

  rol = usuario["rol"]
  if rol == "admin":
    render_admin(usuario)
  elif rol == "area":
    render_area(usuario)
  elif rol == "gerencia":
    render_gerencia(usuario)
  else:
    st.error("Rol no reconocido.")


if __name__ == "__main__":
  main()