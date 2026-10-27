-- Execute conectado ao banco administrativo postgres:
--   psql -U postgres -d postgres -f scripts/create_database.sql
--
-- Se o banco já existir, pule este comando. Em hospedagens gerenciadas,
-- crie/seleciona o banco no painel do provedor.

CREATE DATABASE controle_gastos;