from services.auth_functions import login_usuario
import streamlit as st


def render_login():
  st.title("🏛️ Entrega de Cargo Municipal")
  st.caption("Sistema modular de control documentario por área")

  _, col_centro, _ = st.columns([1, 1.4, 1])
  with col_centro:
    with st.container(border=True):
      st.subheader("Acceso al Sistema")
      with st.form("form_login"):
        usuario = st.text_input("Usuario")
        clave = st.text_input("Contraseña", type="password")
        entrar = st.form_submit_button("Ingresar", use_container_width=True)

      if entrar:
        datos_user = login_usuario(usuario, clave)
        if datos_user:
          st.session_state["usuario"] = datos_user
          st.rerun()
        else:
          st.error("Usuario o contraseña incorrectos.")

    with st.expander("Usuarios iniciales"):
      st.markdown("""
            - **Admin TI:** `admin_ti` / `Admin123*`
            - **Gerencia Municipal:** `gerencia_muni` / `Gerencia123*`
            """)