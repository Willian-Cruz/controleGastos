# FinTrack — controle de gastos

Aplicação Streamlit para dois perfis de gastos separados, com persistência no PostgreSQL e relatórios por período e categoria.

## Funcionalidades

- Cadastro, edição e exclusão de receitas e despesas.
- Perfil selecionável para manter os lançamentos separados.
- Dashboard com receitas, despesas, saldo, gastos por categoria e movimento mensal.
- Relatório filtrado por período com exportação CSV.
- Valores armazenados em NUMERIC(12, 2).
- Row-Level Security no PostgreSQL, usando o perfil selecionado como escopo das consultas.

O seletor de perfil não é autenticação. Qualquer pessoa que consiga abrir o app poderá selecionar os dois perfis. Não publique o app para acesso externo até adicionar login.

## Estrutura

- main.py: entrada do Streamlit e seleção do perfil.
- app/database/: modelos SQLAlchemy, conexão, esquema e política RLS.
- app/services/transaction_services.py: validação e operações de dados.
- app/ui.py: formulário, consultas e relatórios.
- scripts/create_database.sql: criação do banco vazio.
- scripts/init_db.py: criação da tabela e política RLS.
- scripts/check_db.py: teste rápido de conexão e esquema.
- tests/test_database.py: testes unitários e de integração PostgreSQL.

## Preparar o PostgreSQL

1. Instale PostgreSQL localmente ou crie um banco em um provedor gerenciado.
2. Para criar o banco local, conecte-se ao banco administrativo postgres e execute:

       psql -U postgres -d postgres -f scripts/create_database.sql

3. Defina a variável de ambiente com a URL do banco. Exemplo no PowerShell:

       $env:DATABASE_URL = "postgresql+psycopg://fintrack_app:senha@localhost:5432/controle_gastos"

   Exemplo no Git Bash:

       export DATABASE_URL="postgresql+psycopg://fintrack_app:senha@localhost:5432/controle_gastos"

4. Inicialize tabela e Row-Level Security:

       python scripts/init_db.py

5. Confira a conexão:

       python scripts/check_db.py

A conta PostgreSQL precisa criar a tabela e configurar RLS. Use uma conta sem SUPERUSER e sem BYPASSRLS.

## Executar o app

1. Instale Python 3.11 ou superior.
2. Crie e ative um ambiente virtual:

       py -m venv .venv
       .\.venv\Scripts\Activate.ps1

3. Instale as dependências:

       python -m pip install -r requirements.txt
       python -m pip install -r requirements-dev.txt

4. Copie .streamlit/secrets.toml.example para .streamlit/secrets.toml e configure database.url, caso prefira usar secrets em vez de DATABASE_URL.
5. Inicie a aplicação:

       streamlit run main.py

## Executar testes

Com DATABASE_URL configurada e o esquema inicializado:

       pytest -q

Os testes de URL executam sem banco. Os testes de conexão e tabela são ignorados quando DATABASE_URL não está definida; quando ela está definida, qualquer falha de conexão ou de esquema aparece como falha de teste.

## Dados e segurança

Cada lançamento guarda um identificador de perfil (profile_1 ou profile_2). Todas as operações filtram por esse identificador, e o PostgreSQL aplica RLS usando a variável de sessão app.user_id.

Como não há autenticação nesta versão, essa separação organiza os dados e não impede que uma pessoa escolha o outro perfil. Adicione autenticação antes de disponibilizar o app publicamente.

O projeto usa PostgreSQL. Não encontrei um arquivo despesas.db na raiz; nenhum dado SQLite foi migrado.