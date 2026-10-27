from sqlalchemy import Engine


def apply_row_level_security(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.exec_driver_sql("ALTER TABLE transacoes ENABLE ROW LEVEL SECURITY")
        connection.exec_driver_sql("ALTER TABLE transacoes FORCE ROW LEVEL SECURITY")
        connection.exec_driver_sql(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1
                    FROM pg_policies
                    WHERE schemaname = current_schema()
                      AND tablename = 'transacoes'
                      AND policyname = 'transacoes_por_usuario'
                ) THEN
                    CREATE POLICY transacoes_por_usuario
                    ON transacoes
                    USING (user_id = current_setting('app.user_id', true))
                    WITH CHECK (user_id = current_setting('app.user_id', true));
                END IF;
            END
            $$;
            """
        )