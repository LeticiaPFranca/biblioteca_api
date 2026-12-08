<!-- Autor: LETICIA PEREIRA DE FRANCA -->
# API REST - Gerenciamento de Biblioteca

API RESTful em Python com Flask, SQLite e autenticação JWT para gerenciar autores, livros e usuários.

## Estrutura do Projeto

```text
biblioteca_api/
├── app.py            # Criação do app, JWT, handlers de erro e Blueprints
├── database.py       # Conexão SQLite e criação das tabelas
├── biblioteca.db     # Banco de dados SQLite
├── requirements.txt
├── README.md
└── routes/
    ├── __init__.py
    ├── autores.py    # CRUD de autores
    ├── livros.py     # CRUD de livros (JOIN com autores)
    └── auth.py       # Cadastro, login e perfil
```

## Como executar

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                   # http://127.0.0.1:5000
```

Opcional: defina `JWT_SECRET_KEY` como variável de ambiente em produção.

## Banco de dados

| Tabela   | Campos |
|----------|--------|
| autores  | id (PK), nome (NOT NULL), nacionalidade |
| livros   | id (PK), titulo (NOT NULL), ano, autor_id (FK -> autores.id) |
| usuarios | id (PK), nome (NOT NULL), email (UNIQUE), senha (hash), perfil (`usuario` ou `administrador`) |

## Autenticação

1. `POST /cadastro` com `{"nome", "email", "senha"}` (opcional `perfil`).
2. `POST /login` com `{"email", "senha"}` -> retorna `access_token`.
3. Envie `Authorization: Bearer <token>` nas rotas protegidas.

Senhas são armazenadas com `generate_password_hash()`. O perfil `administrador` só pode ser criado
no primeiro acesso (quando ainda não há admin) ou por outro administrador autenticado.

## Endpoints

| Método | Endpoint | Descrição | Auth |
|--------|----------|-----------|------|
| POST | /cadastro | Cadastrar usuário | Não |
| POST | /login | Login (retorna JWT) | Não |
| GET | /perfil | Perfil do usuário autenticado | Sim |
| GET | /autores | Listar autores | Sim |
| GET | /autores/<id> | Consultar autor | Sim |
| POST | /autores | Cadastrar autor | Sim |
| PUT | /autores/<id> | Atualizar autor | Sim |
| DELETE | /autores/<id> | Excluir autor | Sim |
| GET | /livros | Listar livros (com dados do autor, via JOIN) | Sim |
| GET | /livros/<id> | Consultar livro (com autor) | Sim |
| POST | /livros | Cadastrar livro | Admin |
| PUT | /livros/<id> | Atualizar livro | Admin |
| DELETE | /livros/<id> | Excluir livro | Admin |

Rotas marcadas como **Sim** exigem JWT válido; rotas marcadas como **Admin** exigem JWT de um usuário com perfil `administrador` (usuário comum recebe 403).

## Códigos HTTP

200 OK · 201 Created · 400 dados inválidos · 401 não autenticado / credenciais inválidas ·
403 sem permissão · 404 não encontrado · 405 método não permitido · 409 conflito
(e-mail duplicado, autor com livros) · 500 erro interno.

## Exemplo

```bash
curl -X POST localhost:5000/cadastro -H "Content-Type: application/json" \
  -d '{"nome":"Ana","email":"ana@x.com","senha":"123456"}'
curl -X POST localhost:5000/login -H "Content-Type: application/json" \
  -d '{"email":"ana@x.com","senha":"123456"}'
curl -X POST localhost:5000/autores -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" -d '{"nome":"Machado de Assis","nacionalidade":"Brasileira"}'
curl -X POST localhost:5000/livros -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" -d '{"titulo":"Dom Casmurro","ano":1899,"autor_id":1}'
```

## Testes

```bash
pip install -r requirements.txt
pytest -v
```

Os testes (`tests/test_api.py`) usam um banco temporário e cobrem os 16 cenários da atividade,
com casos de sucesso e de erro. Autor: LETICIA PEREIRA DE FRANCA
