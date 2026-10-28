from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'user')", name="ck_usuarios_role_valido"),
        CheckConstraint(
            "failed_attempts BETWEEN 0 AND 3",
            name="ck_usuarios_tentativas_validas",
        ),
        CheckConstraint("length(trim(username)) > 0", name="ck_usuarios_username"),
    )

    username: Mapped[str] = mapped_column(String(255), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    failed_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    is_locked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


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
    user_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            "usuarios.username",
            name="fk_transacoes_usuario",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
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
