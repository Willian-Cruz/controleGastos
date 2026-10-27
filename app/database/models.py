from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Index,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Transacao(Base):
    __tablename__ = "transacoes"
    __table_args__ = (
        CheckConstraint("valor > 0", name="ck_transacoes_valor_positivo"),
        CheckConstraint(
            "tipo IN ('entrada', 'saida')",
            name="ck_transacoes_tipo_valido",
        ),
        CheckConstraint(
            "length(trim(descricao)) > 0",
            name="ck_transacoes_descricao_nao_vazia",
        ),
        Index("ix_transacoes_usuario_data", "user_id", "data_transacao"),
        Index("ix_transacoes_usuario_categoria", "user_id", "categoria"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    descricao: Mapped[str] = mapped_column(String(160), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    categoria: Mapped[str] = mapped_column(String(60), nullable=False)
    data_transacao: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )