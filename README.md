# FinTrack — controle de gastos

Aplicação Streamlit para registrar receitas e despesas em PostgreSQL, consultar relatórios e administrar duas contas: um Administrador e um Usuário comum.

## Permissões

- **Administrador:** consulta, inclui, edita e exclui lançamentos de todas as contas; cadastra o usuário comum; redefine a senha e desbloqueia a conta.
- **Usuário comum:** consulta apenas os próprios lançamentos e relatórios. Não pode incluir, editar ou excluir dados financeiros.
- O acesso às linhas também é aplicado pelo Row-Level Security (RLS) do PostgreSQL.
- Após três senhas incorretas consecutivas, a conta é bloqueada. O administrador pode redefinir a senha e desbloquear uma conta comum.
- Toda senha é armazenada com hash PBKDF2. Novas contas precisam trocar a senha no primeiro acesso.

## Preparar o PostgreSQL

Instale PostgreSQL localmente ou crie um banco em um provedor gerenciado. Para criar o banco local, execute na raiz do projeto:

```bash
psql -U postgres -d postgres -f scripts/create_database.sql
```

Configure a conexão em `.streamlit/secrets.toml`:

```toml
[database]
url = "postgresql+psycopg://USUARIO:SENHA@localhost:5432/controle_gastos"
```

Também é possível definir `DATABASE_URL` no ambiente. No Git Bash:

```bash
export DATABASE_URL='postgresql+psycopg://USUARIO:SENHA@localhost:5432/controle_gastos'
```

Se a senha tiver caracteres reservados em URL, codifique-os. Por exemplo, `@` vira `%40`.

Inicialize o esquema e confira a conexão:

```bash
python scripts/init_db.py
python scripts/check_db.py
```

Os scripts leem `DATABASE_URL` primeiro e usam `.streamlit/secrets.toml` como alternativa. O primeiro administrador criado é `admin`, com senha inicial `admin123`; a aplicação exige a troca dessa senha no primeiro acesso. Para escolher outra senha inicial, defina `ADMIN_INITIAL_PASSWORD` antes da primeira inicialização. A senha do administrador não é alterada em inicializações posteriores.

Não disponibilize a aplicação publicamente antes de concluir a troca da senha inicial. `admin123` é uma credencial conhecida.

O usuário PostgreSQL da aplicação precisa criar tabelas, configurar RLS e adicionar políticas durante a inicialização. Use uma conta sem SUPERUSER e sem BYPASSRLS.

## Executar a aplicação

Com Python 3.11 ou superior:

```bash
python -m venv .venv
source .venv/Scripts/activate  # Git Bash no Windows
python -m pip install -r requirements.txt
streamlit run main.py
```

No primeiro acesso, entre com `admin` e a senha inicial. Depois da troca obrigatória, abra **Usuários** para cadastrar a conta comum. A senha temporária definida no cadastro também deve ser trocada no primeiro login.

Se o administrador ficar bloqueado ou perder a senha, redefina-a pelo terminal:

```bash
python scripts/reset_admin.py
```

O comando solicita a nova senha sem exibi-la. Se a conta comum for bloqueada, o administrador pode redefinir a senha na página **Usuários**.

## Testes

Instale as dependências de desenvolvimento e execute os testes:

```bash
python -m pip install -r requirements-dev.txt
pytest -q
```

Os testes de senha e limite de tentativas não precisam do PostgreSQL. Os testes de conexão, tabelas e política RLS usam `DATABASE_URL` ou `.streamlit/secrets.toml` e exigem que o banco esteja inicializado.

## Migração de dados anteriores

Na primeira inicialização, lançamentos antigos do perfil `profile_1` passam para `admin`; os de `profile_2` passam para uma conta comum `usuario`, criada bloqueada. O administrador pode definir uma senha e desbloquear essa conta na página **Usuários**. Outros perfis legados são mantidos em contas bloqueadas para que os dados não sejam perdidos.
