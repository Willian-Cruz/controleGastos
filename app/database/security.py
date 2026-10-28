from sqlalchemy import Engine


def apply_row_level_security(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.exec_driver_sql("ALTER TABLE transacoes ENABLE ROW LEVEL SECURITY")
        connection.exec_driver_sql("ALTER TABLE transacoes FORCE ROW LEVEL SECURITY")
        connection.exec_driver_sql(
            "DROP POLICY IF EXISTS transacoes_por_usuario ON transacoes"
        )
        connection.exec_driver_sql(
            """
            CREATE POLICY transacoes_por_usuario
            ON transacoes
            USING (
                current_setting('app.user_role', true) = 'admin'
                OR user_id = current_setting('app.user_id', true)
            )
            WITH CHECK (
                current_setting('app.user_role', true) = 'admin'
                OR user_id = current_setting('app.user_id', true)
            )
            """
        )
