# Autor: LETICIA PEREIRA DE FRANCA
"""Testes automatizados da API da Biblioteca (pytest + test client do Flask).

Executar a partir da pasta biblioteca_api:  pytest -v
Usa um banco temporário: o biblioteca.db real não é alterado.
"""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database  # noqa: E402

_dir_tmp = tempfile.mkdtemp()
database.DB_NAME = os.path.join(_dir_tmp, "import.db")  # evita tocar no banco real ao importar o app

from app import app  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Cliente de teste com banco novo e vazio a cada teste."""
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "teste.db"))
    database.criar_tabelas()
    app.config["TESTING"] = True
    return app.test_client()


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def cadastrar_e_logar(client, nome, email, perfil="usuario", token_admin=None):
    cab = auth(token_admin) if token_admin else {}
    client.post("/cadastro", json={"nome": nome, "email": email, "senha": "123456",
                                   "perfil": perfil}, headers=cab)
    r = client.post("/login", json={"email": email, "senha": "123456"})
    return r.get_json()["access_token"]


@pytest.fixture
def token_admin(client):
    return cadastrar_e_logar(client, "Admin", "admin@teste.com", "administrador")


@pytest.fixture
def token_user(client, token_admin):
    return cadastrar_e_logar(client, "Maria", "maria@teste.com")


@pytest.fixture
def autor_id(client, token_user):
    r = client.post("/autores", json={"nome": "Machado de Assis", "nacionalidade": "Brasileira"},
                    headers=auth(token_user))
    return r.get_json()["autor"]["id"]


@pytest.fixture
def livro_id(client, token_admin, autor_id):
    r = client.post("/livros", json={"titulo": "Dom Casmurro", "ano": 1899, "autor_id": autor_id},
                    headers=auth(token_admin))
    return r.get_json()["livro"]["id"]


# ---------------------------------------------------------------- 1. Cadastrar autor
def test_01_cadastrar_autor_sucesso(client, token_user):
    r = client.post("/autores", json={"nome": "Clarice Lispector", "nacionalidade": "Brasileira"},
                    headers=auth(token_user))
    assert r.status_code == 201
    assert r.get_json()["autor"]["nome"] == "Clarice Lispector"


def test_01_cadastrar_autor_erro_sem_nome(client, token_user):
    r = client.post("/autores", json={"nacionalidade": "Brasileira"}, headers=auth(token_user))
    assert r.status_code == 400
    assert "nome" in r.get_json()["erro"]


# ---------------------------------------------------------------- 2. Listar autores
def test_02_listar_autores_sucesso(client, token_user, autor_id):
    r = client.get("/autores", headers=auth(token_user))
    assert r.status_code == 200
    assert len(r.get_json()) == 1


def test_02_listar_autores_erro_sem_token(client):
    assert client.get("/autores").status_code == 401


# ---------------------------------------------------------------- 3. Consultar autor por id
def test_03_consultar_autor_sucesso(client, token_user, autor_id):
    r = client.get(f"/autores/{autor_id}", headers=auth(token_user))
    assert r.status_code == 200
    assert r.get_json()["nome"] == "Machado de Assis"


# ---------------------------------------------------------------- 4. Atualizar autor
def test_04_atualizar_autor_sucesso(client, token_user, autor_id):
    r = client.put(f"/autores/{autor_id}", json={"nome": "Machado", "nacionalidade": "BR"},
                   headers=auth(token_user))
    assert r.status_code == 200
    assert client.get(f"/autores/{autor_id}", headers=auth(token_user)).get_json()["nome"] == "Machado"


def test_04_atualizar_autor_erro_inexistente(client, token_user):
    r = client.put("/autores/999", json={"nome": "X"}, headers=auth(token_user))
    assert r.status_code == 404


def test_04_atualizar_autor_erro_sem_nome(client, token_user, autor_id):
    r = client.put(f"/autores/{autor_id}", json={"nome": ""}, headers=auth(token_user))
    assert r.status_code == 400


# ---------------------------------------------------------------- 5. Excluir autor
def test_05_excluir_autor_sucesso(client, token_user, autor_id):
    assert client.delete(f"/autores/{autor_id}", headers=auth(token_user)).status_code == 200
    assert client.get(f"/autores/{autor_id}", headers=auth(token_user)).status_code == 404


def test_05_excluir_autor_erro_inexistente(client, token_user):
    assert client.delete("/autores/999", headers=auth(token_user)).status_code == 404


def test_05_excluir_autor_erro_com_livros(client, token_admin, autor_id, livro_id):
    r = client.delete(f"/autores/{autor_id}", headers=auth(token_admin))
    assert r.status_code == 409


# ---------------------------------------------------------------- 6. Cadastrar livro
def test_06_cadastrar_livro_sucesso(client, token_admin, autor_id):
    r = client.post("/livros", json={"titulo": "Memórias Póstumas", "ano": 1881, "autor_id": autor_id},
                    headers=auth(token_admin))
    assert r.status_code == 201
    assert r.get_json()["livro"]["autor"]["id"] == autor_id


def test_06_cadastrar_livro_erro_autor_inexistente(client, token_admin):
    r = client.post("/livros", json={"titulo": "X", "autor_id": 999}, headers=auth(token_admin))
    assert r.status_code == 404


def test_06_cadastrar_livro_erro_sem_titulo(client, token_admin, autor_id):
    r = client.post("/livros", json={"autor_id": autor_id}, headers=auth(token_admin))
    assert r.status_code == 400


# ---------------------------------------------------------------- 7. Consultar livros com autores (JOIN)
def test_07_listar_livros_com_autor(client, token_user, livro_id):
    r = client.get("/livros", headers=auth(token_user))
    assert r.status_code == 200
    livro = r.get_json()[0]
    assert livro["titulo"] == "Dom Casmurro"
    assert livro["autor"]["nome"] == "Machado de Assis"


def test_07_consultar_livro_com_autor(client, token_user, livro_id):
    r = client.get(f"/livros/{livro_id}", headers=auth(token_user))
    assert r.status_code == 200
    assert r.get_json()["autor"]["nacionalidade"] == "Brasileira"


# ---------------------------------------------------------------- 8. Atualizar livro
def test_08_atualizar_livro_sucesso(client, token_admin, autor_id, livro_id):
    r = client.put(f"/livros/{livro_id}", json={"titulo": "Dom Casmurro (2ª ed.)", "ano": 1900,
                                                "autor_id": autor_id}, headers=auth(token_admin))
    assert r.status_code == 200
    assert r.get_json()["livro"]["ano"] == 1900


def test_08_atualizar_livro_erro_inexistente(client, token_admin, autor_id):
    r = client.put("/livros/999", json={"titulo": "X", "autor_id": autor_id}, headers=auth(token_admin))
    assert r.status_code == 404


# ---------------------------------------------------------------- 9. Excluir livro
def test_09_excluir_livro_sucesso(client, token_admin, livro_id):
    assert client.delete(f"/livros/{livro_id}", headers=auth(token_admin)).status_code == 200
    assert client.get(f"/livros/{livro_id}", headers=auth(token_admin)).status_code == 404


def test_09_excluir_livro_erro_inexistente(client, token_admin):
    assert client.delete("/livros/999", headers=auth(token_admin)).status_code == 404


# ---------------------------------------------------------------- 10. Cadastrar usuário
def test_10_cadastrar_usuario_sucesso(client):
    r = client.post("/cadastro", json={"nome": "João", "email": "joao@teste.com", "senha": "123456"})
    assert r.status_code == 201
    assert r.get_json()["usuario"]["perfil"] == "usuario"
    assert "senha" not in r.get_json()["usuario"]


def test_10_cadastrar_usuario_erro_email_duplicado(client):
    dados = {"nome": "João", "email": "joao@teste.com", "senha": "123456"}
    client.post("/cadastro", json=dados)
    assert client.post("/cadastro", json=dados).status_code == 409


def test_10_cadastrar_usuario_erro_campos_obrigatorios(client):
    assert client.post("/cadastro", json={"nome": "João"}).status_code == 400


def test_10_senha_armazenada_com_hash(client):
    client.post("/cadastro", json={"nome": "João", "email": "joao@teste.com", "senha": "123456"})
    conexao = database.conectar_banco()
    senha = conexao.execute("SELECT senha FROM usuarios").fetchone()["senha"]
    conexao.close()
    assert senha != "123456" and senha.startswith(("scrypt:", "pbkdf2:"))


# ---------------------------------------------------------------- 11. Login e JWT
def test_11_login_sucesso_retorna_jwt(client):
    client.post("/cadastro", json={"nome": "João", "email": "joao@teste.com", "senha": "123456"})
    r = client.post("/login", json={"email": "joao@teste.com", "senha": "123456"})
    assert r.status_code == 200
    assert r.get_json()["access_token"].count(".") == 2  # formato header.payload.assinatura


def test_11_login_erro_senha_incorreta(client):
    client.post("/cadastro", json={"nome": "João", "email": "joao@teste.com", "senha": "123456"})
    r = client.post("/login", json={"email": "joao@teste.com", "senha": "errada"})
    assert r.status_code == 401


# ---------------------------------------------------------------- 12. /perfil com token
def test_12_perfil_com_token_valido(client, token_user):
    r = client.get("/perfil", headers=auth(token_user))
    assert r.status_code == 200
    assert r.get_json()["email"] == "maria@teste.com"
    assert "senha" not in r.get_json()


# ---------------------------------------------------------------- 13. /perfil sem token
def test_13_perfil_sem_token(client):
    r = client.get("/perfil")
    assert r.status_code == 401


def test_13_perfil_com_token_invalido(client):
    assert client.get("/perfil", headers=auth("token.invalido.aqui")).status_code == 401


# ---------------------------------------------------------------- 14. Livro como usuário comum
def test_14_cadastrar_livro_usuario_comum_negado(client, token_user, autor_id):
    r = client.post("/livros", json={"titulo": "Proibido", "autor_id": autor_id}, headers=auth(token_user))
    assert r.status_code == 403


def test_14_cadastrar_livro_sem_token_negado(client, autor_id):
    r = client.post("/livros", json={"titulo": "Proibido", "autor_id": autor_id})
    assert r.status_code == 401


# ---------------------------------------------------------------- 15. Livro como administrador
def test_15_cadastrar_livro_administrador_sucesso(client, token_admin, autor_id):
    r = client.post("/livros", json={"titulo": "Quincas Borba", "ano": 1891, "autor_id": autor_id},
                    headers=auth(token_admin))
    assert r.status_code == 201


def test_15_usuario_comum_nao_vira_admin_no_cadastro(client, token_admin):
    r = client.post("/cadastro", json={"nome": "Hacker", "email": "h@teste.com", "senha": "123456",
                                       "perfil": "administrador"})
    assert r.status_code == 403


# ---------------------------------------------------------------- 16. Registro inexistente
def test_16_consultar_autor_inexistente(client, token_user):
    r = client.get("/autores/999", headers=auth(token_user))
    assert r.status_code == 404
    assert "erro" in r.get_json()


def test_16_consultar_livro_inexistente(client, token_user):
    assert client.get("/livros/999", headers=auth(token_user)).status_code == 404


def test_16_rota_inexistente(client):
    assert client.get("/rota-que-nao-existe").status_code == 404
