from datetime import date
from decimal import Decimal

from sqlalchemy import case, extract, func, select

from app.database.connection import user_session
from app.database.models import Transacao
from app.utils.helpers import CATEGORIAS, TIPOS, converter_valor


def _validar_dados(descricao, valor, tipo, categoria, data_transacao):
    descricao = str(descricao).strip()
    if not descricao:
        raise ValueError("A descrição é obrigatória.")
    if len(descricao) > 160:
        raise ValueError("A descrição pode ter no máximo 160 caracteres.")
    if tipo not in TIPOS:
        raise ValueError("Escolha Receita ou Despesa.")
    if categoria not in CATEGORIAS:
        raise ValueError("Escolha uma categoria válida.")
    if not isinstance(data_transacao, date):
        raise ValueError("Informe uma data válida.")
    return descricao, converter_valor(valor)


def add_transaction(user_id, descricao, valor, tipo, categoria, data_transacao):
    descricao, valor = _validar_dados(
        descricao, valor, tipo, categoria, data_transacao
    )
    transacao = Transacao(
        user_id=user_id,
        descricao=descricao,
        valor=valor,
        tipo=tipo,
        categoria=categoria,
        data_transacao=data_transacao,
    )
    with user_session(user_id) as session:
        session.add(transacao)
        session.flush()
        transaction_id = transacao.id
    return transaction_id


def list_transactions(
    user_id,
    date_from=None,
    date_to=None,
    tipo=None,
    categoria=None,
    limit=500,
):
    statement = select(Transacao).where(Transacao.user_id == user_id)
    if date_from is not None:
        statement = statement.where(Transacao.data_transacao >= date_from)
    if date_to is not None:
        statement = statement.where(Transacao.data_transacao <= date_to)
    if tipo in TIPOS:
        statement = statement.where(Transacao.tipo == tipo)
    if categoria in CATEGORIAS:
        statement = statement.where(Transacao.categoria == categoria)

    statement = statement.order_by(
        Transacao.data_transacao.desc(),
        Transacao.id.desc(),
    )
    if limit is not None:
        statement = statement.limit(limit)

    with user_session(user_id) as session:
        return list(session.scalars(statement).all())


def update_transaction(
    user_id,
    transaction_id,
    descricao,
    valor,
    tipo,
    categoria,
    data_transacao,
):
    descricao, valor = _validar_dados(
        descricao, valor, tipo, categoria, data_transacao
    )
    with user_session(user_id) as session:
        transacao = session.scalar(
            select(Transacao).where(
                Transacao.id == transaction_id,
                Transacao.user_id == user_id,
            )
        )
        if transacao is None:
            return False
        transacao.descricao = descricao
        transacao.valor = valor
        transacao.tipo = tipo
        transacao.categoria = categoria
        transacao.data_transacao = data_transacao
    return True


def delete_transaction(user_id, transaction_id):
    with user_session(user_id) as session:
        transacao = session.scalar(
            select(Transacao).where(
                Transacao.id == transaction_id,
                Transacao.user_id == user_id,
            )
        )
        if transacao is None:
            return False
        session.delete(transacao)
    return True


def get_summary(user_id, date_from, date_to) -> dict[str, Decimal]:
    receitas_expr = func.coalesce(
        func.sum(
            case(
                (Transacao.tipo == "entrada", Transacao.valor),
                else_=Decimal("0.00"),
            )
        ),
        Decimal("0.00"),
    )
    despesas_expr = func.coalesce(
        func.sum(
            case(
                (Transacao.tipo == "saida", Transacao.valor),
                else_=Decimal("0.00"),
            )
        ),
        Decimal("0.00"),
    )
    statement = select(
        receitas_expr.label("receitas"),
        despesas_expr.label("despesas"),
    ).where(
        Transacao.user_id == user_id,
        Transacao.data_transacao >= date_from,
        Transacao.data_transacao <= date_to,
    )

    with user_session(user_id) as session:
        row = session.execute(statement).one()

    receitas = Decimal(row.receitas or 0)
    despesas = Decimal(row.despesas or 0)
    return {
        "receitas": receitas,
        "despesas": despesas,
        "saldo": receitas - despesas,
    }


def get_expenses_by_category(user_id, date_from, date_to):
    statement = (
        select(Transacao.categoria, func.sum(Transacao.valor).label("total"))
        .where(
            Transacao.user_id == user_id,
            Transacao.tipo == "saida",
            Transacao.data_transacao >= date_from,
            Transacao.data_transacao <= date_to,
        )
        .group_by(Transacao.categoria)
        .order_by(func.sum(Transacao.valor).desc())
    )
    with user_session(user_id) as session:
        rows = session.execute(statement).all()
    return [(categoria, Decimal(total)) for categoria, total in rows]


def get_monthly_totals(user_id, date_from, date_to):
    year_expr = extract("year", Transacao.data_transacao)
    month_expr = extract("month", Transacao.data_transacao)
    statement = (
        select(
            year_expr.label("ano"),
            month_expr.label("mes"),
            func.coalesce(
                func.sum(
                    case(
                        (Transacao.tipo == "entrada", Transacao.valor),
                        else_=Decimal("0.00"),
                    )
                ),
                Decimal("0.00"),
            ).label("receitas"),
            func.coalesce(
                func.sum(
                    case(
                        (Transacao.tipo == "saida", Transacao.valor),
                        else_=Decimal("0.00"),
                    )
                ),
                Decimal("0.00"),
            ).label("despesas"),
        )
        .where(
            Transacao.user_id == user_id,
            Transacao.data_transacao >= date_from,
            Transacao.data_transacao <= date_to,
        )
        .group_by(year_expr, month_expr)
        .order_by(year_expr, month_expr)
    )
    with user_session(user_id) as session:
        rows = session.execute(statement).all()

    return [
        {
            "mes": date(int(row.ano), int(row.mes), 1),
            "receitas": Decimal(row.receitas or 0),
            "despesas": Decimal(row.despesas or 0),
        }
        for row in rows
    ]