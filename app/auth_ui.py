import streamlit as st

from app.services.auth_services import authenticate, change_password


def render_login() -> None:
    st.title("FinTrack")
    st.subheader("Entre na sua conta")
    with st.form("login_form", clear_on_submit=True):
        username = st.text_input("Usuário", max_chars=40, autocomplete="username")
        password = st.text_input(
            "Senha",
            type="password",
            autocomplete="current-password",
        )
        submitted = st.form_submit_button("Entrar", type="primary")

    if not submitted:
        return

    try:
        result = authenticate(username, password)
    except Exception:
        st.error("Não foi possível validar o login. Verifique a conexão com o banco.")
        return

    if result["success"]:
        st.session_state["auth_user"] = result["user"]
        st.rerun()
    elif result["locked"]:
        st.error(
            "Conta bloqueada após três tentativas. "
            "Peça ao administrador para redefinir a senha e desbloqueá-la."
        )
    elif result["attempts_left"] is not None:
        st.error(
            "Usuário ou senha inválidos. "
            f"Restam {result['attempts_left']} tentativa(s)."
        )
    else:
        st.error("Usuário ou senha inválidos.")


def render_password_change(user: dict, forced: bool = False) -> bool:
    if forced:
        st.warning("Por segurança, defina uma nova senha antes de continuar.")
    else:
        st.header("Alterar senha")

    with st.form("change_password_form", clear_on_submit=True):
        current_password = None
        if not forced:
            current_password = st.text_input(
                "Senha atual", type="password", max_chars=1024
            )
        password = st.text_input("Nova senha", type="password", max_chars=1024)
        confirmation = st.text_input(
            "Confirme a nova senha", type="password", max_chars=1024
        )
        submitted = st.form_submit_button("Salvar nova senha", type="primary")

    if not submitted:
        return False
    if password != confirmation:
        st.error("As senhas não conferem.")
        return False

    try:
        change_password(
            user,
            password,
            current_password=current_password,
            forced=forced,
        )
    except (ValueError, PermissionError) as error:
        st.error(str(error))
        return False
    except Exception:
        st.error("Não foi possível alterar a senha. Verifique a conexão com o banco.")
        return False

    st.session_state["auth_user"] = {**user, "must_change_password": False}
    st.success("Senha alterada.")
    st.rerun()
    return True
