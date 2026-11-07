# FinTrack — Controle de gastos

## Resumo

FinTrack é uma aplicação web em Streamlit para registrar receitas e despesas, consultar um painel por período e exportar relatórios CSV. Os dados ficam no PostgreSQL e são associados a uma conta.

A configuração normal tem duas contas e dois papéis: um Administrador e um Usuário comum. O administrador gerencia todos os lançamentos; o usuário comum consulta somente os próprios dados.

## Funcionalidades implementadas

- Login por usuário e senha, com sessão mantida pelo Streamlit.
- Administrador inicial `admin`, senha inicial `admin123`. A primeira autenticação exige a troca por uma senha de pelo menos 12 caracteres.
- Senhas persistidas como hash PBKDF2-SHA256 com salt aleatório; não são armazenadas em texto puro.
- Bloqueio persistente da conta após três senhas incorretas consecutivas. Um login correto zera as tentativas.
- O administrador cadastra uma conta comum, redefine sua senha e a desbloqueia. A conta comum também troca a senha no primeiro acesso.
- Administrador pode incluir, consultar, editar, excluir e reatribuir lançamentos de qualquer conta.
- Usuário comum pode consultar o próprio painel, lançamentos e relatórios; a interface e os serviços recusam alterações.
- Row-Level Security (RLS) no PostgreSQL reforça o escopo dos lançamentos por usuário e papel.
- Painel com receitas, despesas, saldo, despesas por categoria e movimento mensal; relatório por período com exportação CSV.
- Validações de descrição, tipo, categoria, data e valor positivo. Valores monetários usam `NUMERIC(12, 2)`.

`admin123` é uma senha conhecida. Troque-a antes de disponibilizar o app publicamente. Para definir outra senha inicial, configure `ADMIN_INITIAL_PASSWORD` antes da primeira inicialização do banco. Essa variável só é usada quando a conta `admin` ainda não existe; inicializações posteriores não redefinem a senha.

## Modelo de dados

### `usuarios`

- `username`: chave primária e login.
- `display_name`: nome mostrado na interface.
- `password_hash`: hash PBKDF2 da senha.
- `role`: `admin` ou `user`.
- `failed_attempts`, `is_locked`: estado do bloqueio de login.
- `must_change_password`: exige troca de senha no próximo acesso.
- `created_at`: data de criação.

### `transacoes`

- `id`: identificador da transação.
- `user_id`: chave estrangeira para `usuarios.username`.
- `descricao`, `valor`, `tipo`, `categoria`, `data_transacao`, `criado_em`.
- `tipo` aceita `entrada` e `saida`; categorias são definidas em `app/utils/helpers.py`.

O usuário comum só vê linhas em que `user_id` corresponde ao próprio login. O Administrador vê todas. A política PostgreSQL usa as configurações transacionais `app.user_id` e `app.user_role`.

## Estrutura do código

| Caminho | Responsabilidade |
| --- | --- |
| `main.py` | Verifica conexão, esquema e RLS; exige login e monta a navegação conforme o papel. |
| `app/auth_ui.py` | Formulário de login e troca de senha. |
| `app/user_admin_ui.py` | Cadastro, redefinição de senha e desbloqueio da conta comum. |
| `app/ui.py` | Lançamentos, painel e relatórios. |
| `app/services/auth_services.py` | Autenticação, tentativas, criação e manutenção de contas. |
| `app/services/transaction_services.py` | Consultas e operações de lançamentos; valida o papel antes de gravar. |
| `app/security/passwords.py` | Hash, verificação e regras de senha/bloqueio. |
| `app/database/models.py` | Modelos SQLAlchemy de `usuarios` e `transacoes`. |
| `app/database/connection.py` | URL PostgreSQL, engine, sessões e contexto de RLS. |
| `app/database/bootstrap.py` | Criação do esquema, conta inicial, migração de perfis antigos e RLS. |
| `app/database/security.py` | Política de RLS para administrador e usuário comum. |
| `app/database/schema.sql` | Esquema SQL de referência para instalação manual. |
| `scripts/create_database.sql` | Cria o banco vazio `controle_gastos`. |
| `scripts/init_db.py` | Inicializa tabelas, administrador, migrações e RLS. |
| `scripts/grant_runtime_permissions.sql` | Concede à role usada pelo app apenas permissões de leitura e gravação. |
| `scripts/check_db.py` | Testa conexão, tabelas e política de RLS. |
| `scripts/reset_admin.py` | Recupera a senha e desbloqueia o administrador pelo terminal. |
| `tests/` | Testes de senha, bloqueio, permissões e integração PostgreSQL. |

## Requisitos

- Python 3.11 ou superior.
- PostgreSQL local ou hospedado.
- Uma conexão administrativa para inicializar o esquema e executar migrações.
- Uma role PostgreSQL de execução do app, sem `SUPERUSER`, `BYPASSRLS` ou permissões de DDL.
- Dependências em `requirements.txt`; `requirements-dev.txt` inclui as dependências da aplicação e `pytest`.

## Configurar e executar

Execute os comandos a partir da raiz do projeto. No Git Bash para Windows:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
```

No PowerShell, ative o ambiente com `.\.venv\Scripts\Activate.ps1`.

### 1. Criar o banco

Se o banco ainda não existir, conecte-se ao banco administrativo PostgreSQL e execute:

```bash
psql -U postgres -d postgres -f scripts/create_database.sql
```

Se `controle_gastos` já existir ou o provedor gerenciado já o criou, pule este passo.

### 2. Configurar a conexão

Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e configure:

```toml
[database]
url = "postgresql+psycopg://USUARIO:SENHA_CODIFICADA@localhost:5432/controle_gastos"
```

O arquivo `.streamlit/secrets.toml` é local e está ignorado pelo Git. Não o adicione ao repositório. Para executar o app, use nele a URL pooled da role `fintrack_app`. A variável de ambiente `DATABASE_URL` tem precedência sobre o arquivo e deve ser usada temporariamente com a conexão administrativa ao aplicar migrações.

Git Bash:

```bash
export DATABASE_URL='postgresql+psycopg://USUARIO:SENHA_CODIFICADA@localhost:5432/controle_gastos'
```

PowerShell:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://USUARIO:SENHA_CODIFICADA@localhost:5432/controle_gastos"
```

Se a senha tiver caracteres reservados em URL, codifique-os; por exemplo, `@` vira `%40`. Nunca publique credenciais reais.

### 3. Inicializar o esquema e conferir a conexão

Execute a inicialização manualmente, usando a conexão administrativa do banco. Em produção, não coloque essa URL administrativa nos Secrets do Streamlit.

```bash
# URL direta da role proprietária: use somente durante a migração local.
export DATABASE_URL='postgresql+psycopg://ADMIN:SENHA_CODIFICADA@HOST_DIRETO/controle_gastos?sslmode=require'
export ADMIN_INITIAL_PASSWORD='defina-uma-senha-forte-aqui'
python scripts/init_db.py
unset DATABASE_URL
# Agora usa a URL pooled fintrack_app do secrets.toml.
python scripts/check_db.py
unset ADMIN_INITIAL_PASSWORD
```

No PowerShell, defina `$env:DATABASE_URL` com a conexão direta administrativa e `$env:ADMIN_INITIAL_PASSWORD` antes de rodar `python scripts/init_db.py`. Depois remova `DATABASE_URL` do ambiente para que `scripts/check_db.py` valide a URL pooled em `.streamlit/secrets.toml`.

Os scripts consultam `DATABASE_URL` primeiro e, se ela não estiver definida, procuram `[database].url` em `.streamlit/secrets.toml`. `init_db.py` é idempotente para o esquema e não troca a senha de uma conta `admin` existente. Para uma instalação nova, defina `ADMIN_INITIAL_PASSWORD` antes da primeira execução; ela será a senha temporária do `admin`, que precisará trocá-la no primeiro acesso.

No Neon, crie a role de aplicação pelo SQL Editor, conectado como proprietário do banco: `CREATE ROLE fintrack_app LOGIN;`. Evite criá-la pelo painel/API do Neon, pois esse fluxo pode conceder associação a `neon_superuser`. Depois execute `scripts/grant_runtime_permissions.sql` como proprietário das tabelas. Se precisar definir ou trocar a senha, use `\password fintrack_app` em uma sessão `psql` administrativa. O Streamlit deve usar a URL pooled dessa role; mantenha a conexão administrativa apenas para migrações. Execute novamente o script de permissões depois de alterações no esquema.

### 4. Iniciar o app

```bash
streamlit run main.py
```

No primeiro acesso a um banco novo, entre com `admin` e a senha inicial configurada e escolha uma nova senha. Em **Usuários**, o administrador cadastra a conta comum e informa uma senha temporária de pelo menos 12 caracteres. A pessoa deverá trocá-la ao entrar.

## Publicar gratuitamente

Uma combinação adequada para uso pessoal com poucos acessos é GitHub privado, Streamlit Community Cloud e Neon Free. Os planos gratuitos podem hibernar ou limitar recursos e não oferecem garantia de disponibilidade. Faça cópias periódicas do PostgreSQL com `pg_dump` e mantenha-as fora do repositório.

1. Envie o código para um repositório privado no GitHub. Confirme que `.streamlit/secrets.toml`, `.env` e URLs com senhas não estão versionados.
2. Crie um projeto PostgreSQL no Neon. Use a conexão administrativa somente na sua máquina para executar `scripts/init_db.py` e preparar o esquema. Defina uma senha inicial forte em `ADMIN_INITIAL_PASSWORD` antes de criar a conta `admin`.
3. No SQL Editor do Neon, conectado como proprietário, crie a role com `CREATE ROLE fintrack_app LOGIN;` e rode `scripts/grant_runtime_permissions.sql` usando a conexão administrativa. Defina a senha com `\password fintrack_app` em `psql` se necessário.
4. Em `share.streamlit.io`, crie um app apontando para o repositório privado, branch de publicação e `main.py`.
5. Nos Secrets do app, informe a conexão PostgreSQL copiada do Neon para a role `fintrack_app`. Prefira a URL de conexão com pooling e SSL. O formato aceito pelo projeto é `postgresql+psycopg://...`; as URLs `postgres://` e `postgresql://` do provedor são normalizadas automaticamente.

   ```toml
   [database]
   url = "postgresql://fintrack_app:SENHA_CODIFICADA@HOST-POOLER/BASE?sslmode=require"
   ```

6. Deixe o app privado no Streamlit e convide por e-mail somente as pessoas autorizadas. O login interno do FinTrack continua exigindo as contas `admin` e usuário comum.
7. Depois da publicação, teste os dois perfis e faça um backup inicial. O app apenas verifica a conexão, as tabelas e a política RLS ao iniciar; alterações de esquema devem ser aplicadas manualmente com `scripts/init_db.py` antes de publicar a versão que as exige.

Consulte os limites atuais antes de publicar: [hibernação do Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app), [compartilhamento privado no Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app) e [plano gratuito do Neon](https://neon.com/pricing).

## Bloqueio e recuperação

- Depois de três erros, a conta fica bloqueada até uma redefinição.
- Para a conta comum, o Administrador usa a página **Usuários**, escolhe uma nova senha e desbloqueia a conta. A pessoa troca essa senha ao entrar.
- Se o Administrador ficar bloqueado ou esquecer a senha, execute na raiz:

  ```bash
  python scripts/reset_admin.py
  ```

  O script pede a nova senha sem exibi-la, exige pelo menos 12 caracteres e limpa o bloqueio. Ele precisa da mesma configuração PostgreSQL (`DATABASE_URL` ou `.streamlit/secrets.toml`).

## Migração de dados do seletor antigo

Na primeira inicialização após a atualização, `app/database/bootstrap.py` migra os antigos identificadores:

- `profile_1` passa para a conta `admin`.
- `profile_2` passa para `usuario`, uma conta comum criada bloqueada. O administrador redefine a senha dessa conta em **Usuários**.
- Outros identificadores antigos são preservados em contas bloqueadas quando ainda não existe uma conta correspondente.

A migração desativa RLS temporariamente para remapear os dados, adiciona a chave estrangeira que faltava e reaplica RLS. Ela não remove lançamentos. O projeto usa PostgreSQL; não foi feita migração de SQLite porque não havia `despesas.db` na raiz examinada.

## Testes

Instale `requirements-dev.txt` e execute:

```bash
pytest -q
```

Os testes de senha, bloqueio e permissões não precisam de um banco real. Os testes de integração em `tests/test_database.py` executam `SELECT 1` e verificam tabelas/RLS; precisam de um PostgreSQL já inicializado e de `DATABASE_URL` ou `.streamlit/secrets.toml` válido. Esses testes de integração fazem consultas de leitura.

### Estado da última verificação

Em 2026-11-05, as validações manuais de sintaxe, modelos, hash, bloqueio e permissões passaram. Em 2026-11-07, a conexão Neon também foi validada com `psql` pela URL pooled de `fintrack_app`: `SELECT 1` passou; a role conecta, usa o schema e consulta as tabelas necessárias, sem ser superusuária, sem `BYPASSRLS` e sem permissão para criar objetos. O arquivo `.streamlit/secrets.toml` contém a URL pooled local e continua ignorado pelo Git. `pytest` e `scripts/check_db.py` não foram executados: o Python da Microsoft Store não pôde ser iniciado neste ambiente. Execute-os no seu ambiente virtual local para completar a validação da aplicação.

## Regras para futuras alterações

1. Use `app/database/models.py` como definição ORM e mantenha `app/database/schema.sql` alinhado.
2. Alterações compatíveis com bancos existentes também precisam de uma migração idempotente em `app/database/bootstrap.py`; `create_all()` não altera tabelas existentes.
3. Toda leitura de lançamentos deve respeitar o usuário e o papel. Use `user_session(username, role)` e mantenha o filtro por `user_id` nos serviços; RLS é uma segunda barreira.
4. Toda inclusão, edição ou exclusão de lançamento deve exigir `role == "admin"` no serviço, além de ocultar os controles na interface.
5. Nunca grave ou registre senhas em texto puro. Use `app/security/passwords.py`; mantenha os testes atualizados.
6. A configuração normal é uma conta `admin` e uma conta `user`. Só altere esse limite se o requisito de quantidade de usuários mudar.
7. Mantenha os scripts e este README alinhados: conexão (`get_database_url`), inicialização (`init_db.py`), verificação (`check_db.py`), recuperação (`reset_admin.py`) e instruções de instalação.
