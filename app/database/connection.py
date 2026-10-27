from contextlib import contextmanager
from typing import Iterator
import os

import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import Base
from app.database.security import apply_row_level_security


def normalize_database_url(url: str) -> str:
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgres://")
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgresql://")

    if not url.startswith("postgresql+psycopg://"):
        raise ValueError(
            "Use uma URL PostgreSQL no formato postgresql+psycopg://..."
        )
    return url


def get_database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        try:
            url = str(st.secrets["database"]["url"]).strip()
        except Exception as error:
            raise RuntimeError(
                "Configure DATABASE_URL ou [database].url em .streamlit/secrets.toml."
            ) from error
    return normalize_database_url(url)


@st.cache_resource(show_spinner=False)
def get_engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


@st.cache_resource(show_spinner=False)
def get_session_factory(database_url: str):
    return sessionmaker(
        bind=get_engine(database_url),
        autoflush=False,
        expire_on_commit=False,
    )


@st.cache_resource(show_spinner=False)
def _initialize_database(database_url: str) -> bool:
    engine = get_engine(database_url)
    Base.metadata.create_all(bind=engine)
    apply_row_level_security(engine)
    return True


def initialize_database() -> None:
    _initialize_database(get_database_url())


@contextmanager
def user_session(user_id: str) -> Iterator[Session]:
    if not user_id:
        raise ValueError("A sessão exige o identificador do perfil.")

    factory = get_session_factory(get_database_url())
    session = factory()
    try:
        with session.begin():
            session.execute(
                text("SELECT set_config('app.user_id', :user_id, true)"),
                {"user_id": user_id},
            )
            yield session
    finally:
        session.close()