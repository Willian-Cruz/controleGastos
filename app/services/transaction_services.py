from datetime import date
from decimal import Decimal

from sqlalchemy import case, extract, func, select

from app.database.connection import user_session
from app.database.models import Transacao
from app.utils.helpers import CATEGORIAS, TIPOS, converter_valor


def _validate_user(user: dict) -> tuple[str, str]:
    if not isinstance(user, dict):
        raise PermissionError("É necessário entrar na conta.")
    username = str(user.get("username", "")).strip()
    role = user.get("role")
    if not username or role not in {"admin", "user"}:
        raise PermissionError("A conta ou o papel de acesso é inválido.")
    return username, role


def _require_admin(user: dict) -> tuple[str, str]:
    identity = _validate_user(user)
    if identity[1] != "admin":
        raise PermissionError("Somente o Administrador pode alterar lançamentos.")
    return identity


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


def add_transaction(
    user,
    descricao,
    valor,
    tipo,
    categoria,
    data_transacao,
    owner_username=None,
):
    username, role = _require_admin(user)
    descricao, valor = _validar_dados(
        descricao, valor, tipo, categoria, data_transacao
    )
    owner_username = str(owner_username or username).strip().lower()
    transacao = Transacao(
        user_id=owner_username,
        descricao=descricao,
        valor=valor,
        tipo=tipo,
        categoria=categoria,
        data_transacao=data_transacao,
    )
    with user_session(username, role) as session:
        session.add(transacao)
        session.flush()
        transaction_id = transacao.id
    return transaction_id


def list_transactions(
    user,
    date_from=None,
    date_to=None,
    tipo=None,
    categoria=None,
    limit=500,
):
    username, role = _validate_user(user)
    statement = select(Transacao)
    if role != "admin":
        statement = statement.where(Transacao.user_id == username)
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

    with user_session(username, role) as session:
        return list(session.scalars(statement).all())


def update_transaction(
    user,
    transaction_id,
    descricao,
    valor,
    tipo,
    categoria,
    data_transacao,
    owner_username=None,
):
    username, role = _require_admin(user)
    descricao, valor = _validar_dados(
        descricao, valor, tipo, categoria, data_transacao
    )
    with user_session(username, role) as session:
        transacao = session.scalar(
            select(Transacao).where(Transacao.id == transaction_id)
        )
        if transacao is None:
            return False
        transacao.descricao = descricao
        transacao.valor = valor
        transacao.tipo = tipo
        transacao.categoria = categoria
        transacao.data_transacao = data_transacao
        if owner_username:
            transacao.user_id = str(owner_username).strip().lower()
    return True


def delete_transaction(user, transaction_id):
    username, role = _require_admin(user)
    with user_session(username, role) as session:
        transacao = session.scalar(
            select(Transacao).where(Transacao.id == transaction_id)
        )
        if transacao is None:
            return False
        session.delete(transacao)
    return True


def get_summary(user, date_from, date_to) -> dict[str, Decimal]:
    username, role = _validate_user(user)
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
        Transacao.data_transacao >= date_from,
        Transacao.data_transacao <= date_to,
    )
    if role != "admin":
        statement = statement.where(Transacao.user_id == username)

    with user_session(username, role) as session:
        row = session.execute(statement).one()

    receitas = Decimal(row.receitas or 0)
    despesas = Decimal(row.despesas or 0)
    return {
        "receitas": receitas,
        "despesas": despesas,
        "saldo": receitas - despesas,
    }


def get_expenses_by_category(user, date_from, date_to):
    username, role = _validate_user(user)
    statement = (
        select(Transacao.categoria, func.sum(Transacao.valor).label("total"))
        .where(
            Transacao.tipo == "saida",
            Transacao.data_transacao >= date_from,
            Transacao.data_transacao <= date_to,
        )
        .group_by(Transacao.categoria)
        .order_by(func.sum(Transacao.valor).desc())
    )
    if role != "admin":
        statement = statement.where(Transacao.user_id == username)
    with user_session(username, role) as session:
        rows = session.execute(statement).all()
    return [(categoria, Decimal(total)) for categoria, total in rows]


def get_monthly_totals(user, date_from, date_to):
    username, role = _validate_user(user)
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
            Transacao.data_transacao >= date_from,
            Transacao.data_transacao <= date_to,
        )
        .group_by(year_expr, month_expr)
        .order_by(year_expr, month_expr)
    )
    if role != "admin":
        statement = statement.where(Transacao.user_id == username)
    with user_session(username, role) as session:
        rows = session.execute(statement).all()

    return [
        {
            "mes": date(int(row.ano), int(row.mes), 1),
            "receitas": Decimal(row.receitas or 0),
            "despesas": Decimal(row.despesas or 0),
        }
        for row in rows
    ]
