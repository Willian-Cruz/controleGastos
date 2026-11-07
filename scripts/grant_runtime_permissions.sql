-- Execute este arquivo conectado como o proprietario usado para migracoes.
-- Crie fintrack_app pelo SQL Editor: CREATE ROLE fintrack_app LOGIN;
-- Evite criar a role pelo painel/API do Neon, que pode herdar neon_superuser.
-- Esta role e usada pelo Streamlit; nao use a URL administrativa no app hospedado.

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = 'fintrack_app'
    ) THEN
        RAISE EXCEPTION 'Crie a role fintrack_app antes de executar este script.';
    END IF;
    END;
$$;

DO $$
BEGIN
    EXECUTE format(
        'GRANT CONNECT ON DATABASE %I TO fintrack_app',
        current_database()
    );
    END;
$$;

GRANT USAGE ON SCHEMA public TO fintrack_app;
GRANT SELECT, INSERT, UPDATE ON TABLE public.usuarios TO fintrack_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.transacoes TO fintrack_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO fintrack_app;

-- Mantem as permissoes nas novas tabelas e sequencias criadas por esta role
-- administrativa durante futuras migracoes.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO fintrack_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO fintrack_app;
