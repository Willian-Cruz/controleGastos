import pandas as pd
import streamlit as st

from app.services.auth_services import (
    create_user,
    list_users,
    reset_user_password,
)


def render_user_management(admin: dict) -> None:
    st.header("Gerenciamento de usuários")
    st.caption(
        "O administrador pode cadastrar contas de consulta, redefinir senhas "
        "e desbloquear usuários."
    )

    users = list_users(admin)
    common_users = [account for account in users if account["role"] == "user"]

    if not common_users:
        with st.form("create_user_form", clear_on_submit=True):
            st.subheader("Cadastrar usuário comum")
            username = st.text_input("Usuário", max_chars=40, key="new_username")
            display_name = st.text_input(
                "Nome para exibição", max_chars=100, key="new_display_name"
            )
            password = st.text_input(
                "Senha inicial",
                type="password",
                max_chars=1024,
                key="new_user_password",
            )
            confirmation = st.text_input(
                "Confirme a senha inicial",
                type="password",
                max_chars=1024,
                key="new_user_password_confirmation",
            )
            submitted = st.form_submit_button("Cadastrar usuário", type="primary")

        if submitted:
            if password != confirmation:
                st.error("As senhas não conferem.")
            else:
                try:
                    create_user(admin, username, display_name, password)
                    st.success(
                        "Usuário cadastrado. A pessoa deverá trocar a senha no primeiro acesso."
                    )
                    st.rerun()
                except (ValueError, PermissionError) as error:
                    st.error(str(error))
                except Exception:
                    st.error("Não foi possível cadastrar o usuário.")
    else:
        st.info(
            "O sistema está limitado a duas contas: admin e um usuário comum. "
            "Use o formulário abaixo para redefinir a senha ou desbloquear essa conta."
        )

    users = list_users(admin)
    rows = [
        {
            "Usuário": account["username"],
            "Nome": account["display_name"],
            "Perfil": "Administrador" if account["role"] == "admin" else "Usuário comum",
            "Acesso": "Bloqueado" if account["is_locked"] else "Ativo",
            "Troca de senha pendente": "Sim" if account["must_change_password"] else "Não",
        }
        for account in users
    ]
    st.subheader("Contas cadastradas")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    common_users = [account for account in users if account["role"] == "user"]
    if not common_users:
        return

    st.subheader("Redefinir senha ou desbloquear conta")
    with st.form("reset_user_password_form", clear_on_submit=True):
        username_to_reset = st.selectbox(
            "Conta",
            options=[account["username"] for account in common_users],
            key="reset_username",
            format_func=lambda name: next(
                f"{account['display_name']} ({name})"
                for account in common_users
                if account["username"] == name
            ),
        )
        new_password = st.text_input(
            "Nova senha", type="password", max_chars=1024, key="reset_password"
        )
        new_password_confirmation = st.text_input(
            "Confirme a nova senha",
            type="password",
            max_chars=1024,
            key="reset_password_confirmation",
        )
        reset = st.form_submit_button("Redefinir e desbloquear")

    if reset:
        if new_password != new_password_confirmation:
            st.error("As senhas não conferem.")
        else:
            try:
                reset_ok = reset_user_password(
                    admin, username_to_reset, new_password
                )
                if reset_ok:
                    st.success(
                        "Senha redefinida e conta desbloqueada. "
                        "A pessoa deverá trocar a senha ao entrar."
                    )
                    st.rerun()
                st.error("A conta selecionada não foi encontrada.")
            except (ValueError, PermissionError) as error:
                st.error(str(error))
            except Exception:
                st.error("Não foi possível redefinir a senha.")
