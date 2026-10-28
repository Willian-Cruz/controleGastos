from datetime import date
from decimal import Decimal
import logging

import pandas as pd
import plotly.express as px
import streamlit as st

from app.services.auth_services import list_users
from app.services.transaction_services import (
    add_transaction,
    delete_transaction,
    get_expenses_by_category,
    get_monthly_totals,
    get_summary,
    list_transactions,
    update_transaction,
)
from app.utils.helpers import (
    CATEGORIAS,
    TIPOS,
    formatar_brl,
    rotulo_categoria,
    rotulo_tipo,
)


logger = logging.getLogger(__name__)


def _periodo(label: str, key: str):
    today = date.today()
    first_day = today.replace(day=1)
    selected = st.date_input(
        label,
        value=(first_day, today),
        max_value=today,
        key=key,
    )
    if isinstance(selected, (tuple, list)) and len(selected) == 2:
        start, end = selected
        if start is not None and end is not None:
            return start, end
    if isinstance(selected, date):
        return selected, selected
    return first_day, today


def _mostrar_resumo(user: dict, date_from: date, date_to: date):
    summary = get_summary(user, date_from, date_to)
    col1, col2, col3 = st.columns(3)
    col1.metric("Receitas", formatar_brl(summary["receitas"]))
    col2.metric("Despesas", formatar_brl(summary["despesas"]))
    col3.metric("Saldo do período", formatar_brl(summary["saldo"]))


def _mostrar_graficos(user: dict, date_from: date, date_to: date):
    category_rows = get_expenses_by_category(user, date_from, date_to)
    month_rows = get_monthly_totals(user, date_from, date_to)

    left, right = st.columns(2)
    with left:
        st.subheader("Despesas por categoria")
        if category_rows:
            data = pd.DataFrame(
                [
                    {
                        "Categoria": rotulo_categoria(category),
                        "Valor": float(value),
                    }
                    for category, value in category_rows
                ]
            )
            figure = px.pie(
                data,
                names="Categoria",
                values="Valor",
                hole=0.55,
            )
            st.plotly_chart(figure, use_container_width=True)
        else:
            st.info("Sem despesas neste período.")

    with right:
        st.subheader("Movimentação mensal")
        if month_rows:
            data = pd.DataFrame(
                [
                    {
                        "Mês": row["mes"].strftime("%m/%Y"),
                        "Receitas": float(row["receitas"]),
                        "Despesas": float(row["despesas"]),
                    }
                    for row in month_rows
                ]
            )
            figure = px.bar(
                data,
                x="Mês",
                y=["Receitas", "Despesas"],
                barmode="group",
                color_discrete_map={
                    "Receitas": "#138a66",
                    "Despesas": "#d94a4a",
                },
            )
            st.plotly_chart(figure, use_container_width=True)
        else:
            st.info("Sem movimentações neste período.")


def render_dashboard(user: dict):
    st.header("Visão geral")
    date_from, date_to = _periodo("Período", "dashboard_period")
    if date_from > date_to:
        st.error("A data inicial precisa ser anterior à data final.")
        return
    _mostrar_resumo(user, date_from, date_to)
    _mostrar_graficos(user, date_from, date_to)


def _flash():
    message = st.session_state.pop("flash_message", None)
    if message:
        st.success(message)


def _form_nova_transacao(user: dict):
    st.subheader("Adicionar lançamento")
    owners = list_users(user)
    owner_by_name = {account["username"]: account for account in owners}
    with st.form("new_transaction", clear_on_submit=True):
        owner_username = user["username"]
        if user["role"] == "admin":
            usernames = list(owner_by_name)
            owner_username = st.selectbox(
                "Associar lançamento a",
                options=usernames,
                format_func=lambda name: (
                    f"{owner_by_name[name]['display_name']} ({name})"
                ),
            )
        left, right = st.columns(2)
        descricao = left.text_input("Descrição", max_chars=160)
        valor = right.number_input(
            "Valor (R$)",
            min_value=0.01,
            value=0.01,
            step=0.01,
            format="%.2f",
        )
        tipo = left.selectbox(
            "Tipo",
            options=list(TIPOS),
            format_func=rotulo_tipo,
        )
        categoria = right.selectbox(
            "Categoria",
            options=list(CATEGORIAS),
            format_func=rotulo_categoria,
        )
        data_transacao = st.date_input(
            "Data do gasto ou recebimento", value=date.today()
        )
        submitted = st.form_submit_button("Salvar lançamento", type="primary")

    if submitted:
        try:
            add_transaction(
                user,
                descricao,
                valor,
                tipo,
                categoria,
                data_transacao,
                owner_username=owner_username,
            )
            st.session_state["flash_message"] = "Lançamento salvo."
            st.rerun()
        except ValueError as error:
            st.error(str(error))
        except Exception:
            logger.exception("Falha ao salvar lançamento.")
            st.error("Não foi possível salvar. Verifique a conexão com o banco.")


def _form_editar_excluir(user: dict, records, owner_by_name: dict[str, dict]):
    if not records:
        return

    st.subheader("Editar ou excluir lançamento")
    by_id = {record.id: record for record in records}
    selected_id = st.selectbox(
        "Selecione um lançamento",
        options=list(by_id),
        format_func=lambda record_id: (
            f"{by_id[record_id].data_transacao:%d/%m/%Y} · "
            f"{by_id[record_id].descricao} · "
            f"{formatar_brl(by_id[record_id].valor)}"
        ),
    )
    record = by_id[selected_id]

    with st.form(f"edit_transaction_{selected_id}"):
        usernames = list(owner_by_name)
        owner_username = record.user_id
        if owner_username not in owner_by_name and usernames:
            owner_username = usernames[0]
        owner_username = st.selectbox(
            "Associar lançamento a",
            options=usernames,
            index=(
                usernames.index(owner_username)
                if owner_username in usernames
                else 0
            ),
            format_func=lambda name: (
                f"{owner_by_name[name]['display_name']} ({name})"
            ),
        )
        left, right = st.columns(2)
        descricao = left.text_input(
            "Descrição",
            value=record.descricao,
            max_chars=160,
        )
        valor = right.number_input(
            "Valor (R$)",
            min_value=0.01,
            value=float(record.valor),
            step=0.01,
            format="%.2f",
        )
        tipo = left.selectbox(
            "Tipo",
            options=list(TIPOS),
            index=list(TIPOS).index(record.tipo),
            format_func=rotulo_tipo,
        )
        categoria = right.selectbox(
            "Categoria",
            options=list(CATEGORIAS),
            index=list(CATEGORIAS).index(record.categoria),
            format_func=rotulo_categoria,
        )
        data_transacao = st.date_input(
            "Data do gasto ou recebimento",
            value=record.data_transacao,
        )
        update = st.form_submit_button("Salvar alterações")

    if update:
        try:
            changed = update_transaction(
                user,
                selected_id,
                descricao,
                valor,
                tipo,
                categoria,
                data_transacao,
                owner_username=owner_username,
            )
            if changed:
                st.session_state["flash_message"] = "Lançamento atualizado."
                st.rerun()
            st.error("O lançamento não foi encontrado.")
        except ValueError as error:
            st.error(str(error))
        except Exception:
            logger.exception("Falha ao atualizar lançamento.")
            st.error("Não foi possível atualizar. Verifique a conexão com o banco.")

    with st.form(f"delete_transaction_{selected_id}"):
        confirmed = st.checkbox("Confirmo a exclusão deste lançamento.")
        delete = st.form_submit_button("Excluir lançamento")
    if delete:
        if not confirmed:
            st.warning("Marque a confirmação antes de excluir.")
        else:
            try:
                deleted = delete_transaction(user, selected_id)
                if deleted:
                    st.session_state["flash_message"] = "Lançamento excluído."
                    st.rerun()
                st.error("O lançamento não foi encontrado.")
            except Exception:
                logger.exception("Falha ao excluir lançamento.")
                st.error("Não foi possível excluir. Verifique a conexão com o banco.")


def render_transactions(user: dict):
    st.header("Lançamentos")
    _flash()
    is_admin = user["role"] == "admin"
    owner_by_name = {}
    if is_admin:
        owner_by_name = {
            account["username"]: account for account in list_users(user)
        }
        _form_nova_transacao(user)
    else:
        st.info("Acesso de consulta: somente o administrador pode alterar lançamentos.")

    records = list_transactions(user, limit=None)
    if records:
        rows = [
            {
                "Data": record.data_transacao.strftime("%d/%m/%Y"),
                "Descrição": record.descricao,
                **({"Usuário": record.user_id} if is_admin else {}),
                "Tipo": rotulo_tipo(record.tipo),
                "Categoria": rotulo_categoria(record.categoria),
                "Valor": formatar_brl(record.valor),
            }
            for record in records
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        if is_admin:
            _form_editar_excluir(user, records, owner_by_name)
    else:
        st.info("Você ainda não tem lançamentos.")


def render_reports(user: dict):
    st.header("Relatórios")
    date_from, date_to = _periodo("Período do relatório", "reports_period")
    if date_from > date_to:
        st.error("A data inicial precisa ser anterior à data final.")
        return

    _mostrar_resumo(user, date_from, date_to)
    _mostrar_graficos(user, date_from, date_to)

    records = list_transactions(
        user,
        date_from=date_from,
        date_to=date_to,
        limit=None,
    )
    rows = [
        {
            "Data": record.data_transacao.isoformat(),
            "Descrição": record.descricao,
            **({"Usuário": record.user_id} if user["role"] == "admin" else {}),
            "Tipo": rotulo_tipo(record.tipo),
            "Categoria": rotulo_categoria(record.categoria),
            "Valor (R$)": str(Decimal(record.valor).quantize(Decimal("0.01"))),
        }
        for record in records
    ]
    st.subheader("Lançamentos do período")
    if not rows:
        st.info("Não há lançamentos para exportar neste período.")
        return

    dataframe = pd.DataFrame(rows)
    st.dataframe(dataframe, use_container_width=True, hide_index=True)
    csv = dataframe.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Baixar relatório CSV",
        data=csv,
        file_name=f"relatorio_gastos_{date_from:%Y%m%d}_{date_to:%Y%m%d}.csv",
        mime="text/csv",
    )
