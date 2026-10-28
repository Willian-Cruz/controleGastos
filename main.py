import logging

import streamlit as st

from app.auth_ui import render_login, render_password_change
from app.database.connection import initialize_database
from app.ui import render_dashboard, render_reports, render_transactions
from app.user_admin_ui import render_user_management


logging.basicConfig(level=logging.INFO)

st.set_page_config(
    page_title="FinTrack",
    page_icon="💰",
    layout="wide",
)

try:
    initialize_database()
except Exception:
    logging.exception("Falha ao inicializar o banco PostgreSQL.")
    st.error(
        "Não foi possível conectar ao PostgreSQL. "
        "Confira DATABASE_URL e as permissões configuradas."
    )
    st.stop()

user = st.session_state.get("auth_user")
if user is None:
    render_login()
    st.stop()

if user.get("must_change_password"):
    st.title("FinTrack")
    render_password_change(user, forced=True)
    st.stop()

pages = ["Visão geral", "Lançamentos", "Relatórios", "Minha conta"]
if user["role"] == "admin":
    pages.append("Usuários")

st.title("FinTrack")

with st.sidebar:
    st.title("FinTrack")
    role_label = "Administrador" if user["role"] == "admin" else "Usuário comum"
    st.caption(f"{user['display_name']} · {role_label}")
    page = st.radio("Navegação", options=pages)
    if st.button("Sair", use_container_width=True):
        st.session_state.pop("auth_user", None)
        st.rerun()

if page == "Visão geral":
    render_dashboard(user)
elif page == "Lançamentos":
    render_transactions(user)
elif page == "Relatórios":
    render_reports(user)
elif page == "Minha conta":
    render_password_change(user)
else:
    render_user_management(user)
