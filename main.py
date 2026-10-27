import logging

import streamlit as st

from app.database.connection import initialize_database
from app.ui import render_dashboard, render_reports, render_transactions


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

profiles = {
    "Usuário 1": "profile_1",
    "Usuário 2": "profile_2",
}

st.title("FinTrack")

with st.sidebar:
    st.title("FinTrack")
    profile_name = st.selectbox("Perfil", options=list(profiles))
    st.caption(
        "Sem autenticação: o seletor separa os lançamentos, "
        "mas não protege o acesso."
    )
    page = st.radio(
        "Navegação",
        options=["Visão geral", "Lançamentos", "Relatórios"],
    )

profile_id = profiles[profile_name]

if page == "Visão geral":
    render_dashboard(profile_id)
elif page == "Lançamentos":
    render_transactions(profile_id)
else:
    render_reports(profile_id)