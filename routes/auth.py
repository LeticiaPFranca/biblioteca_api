# Autor: LETICIA PEREIRA DE FRANCA
import re
import sqlite3
from functools import wraps
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (create_access_token, get_jwt_identity, jwt_required,
                                verify_jwt_in_request, get_jwt)
from werkzeug.security import check_password_hash, generate_password_hash
from database import conectar_banco

auth_bp = Blueprint("auth", __name__)

PERFIS_VALIDOS = ("usuario", "administrador")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _texto(valor):
    return isinstance(valor, str) and valor.strip() != ""


def _requisicao_de_admin():
    """True se a requisição traz um token JWT válido de um administrador."""
    try:
        verify_jwt_in_request(optional=True)
        return get_jwt().get("perfil") == "administrador"
    except Exception:
        return False


def admin_required(funcao):
    """Exige JWT válido E perfil 'administrador' (403 para usuário comum)."""
    @wraps(funcao)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        if get_jwt().get("perfil") != "administrador":
            return jsonify({"erro": "Acesso negado: apenas administradores."}), 403
        return funcao(*args, **kwargs)
    return wrapper


@auth_bp.route("/cadastro", methods=["POST"])
def cadastro():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Corpo da requisição deve ser um JSON válido."}), 400

    nome, email, senha = dados.get("nome"), dados.get("email"), dados.get("senha")
    perfil = dados.get("perfil", "usuario")

    if not _texto(nome) or not _texto(email) or not _texto(senha):
        return jsonify({"erro": "Os campos 'nome', 'email' e 'senha' são obrigatórios."}), 400
    email = email.strip().lower()
    if not EMAIL_REGEX.match(email):
        return jsonify({"erro": "E-mail inválido."}), 400
    if len(senha) < 6:
        return jsonify({"erro": "A senha deve ter pelo menos 6 caracteres."}), 400
    if perfil not in PERFIS_VALIDOS:
        return jsonify({"erro": "Perfil inválido. Use 'usuario' ou 'administrador'."}), 400

    conexao = conectar_banco()
    try:
        # Segurança: só cria administrador se ainda não existir nenhum
        # (primeiro acesso) ou se quem chama já for administrador.
        if perfil == "administrador":
            ja_existe_admin = conexao.execute(
                "SELECT 1 FROM usuarios WHERE perfil = 'administrador' LIMIT 1").fetchone()
            if ja_existe_admin and not _requisicao_de_admin():
                return jsonify({"erro": "Apenas administradores podem criar outro administrador."}), 403

        cursor = conexao.execute(
            "INSERT INTO usuarios (nome, email, senha, perfil) VALUES (?, ?, ?, ?)",
            (nome.strip(), email, generate_password_hash(senha), perfil))
        conexao.commit()
        return jsonify({"mensagem": "Usuário cadastrado com sucesso.",
                        "usuario": {"id": cursor.lastrowid, "nome": nome.strip(),
                                    "email": email, "perfil": perfil}}), 201
    except sqlite3.IntegrityError:
        conexao.rollback()
        return jsonify({"erro": "Já existe um usuário com este e-mail."}), 409
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao cadastrar usuário."}), 500
    finally:
        conexao.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Corpo da requisição deve ser um JSON válido."}), 400

    email, senha = dados.get("email"), dados.get("senha")
    if not _texto(email) or not _texto(senha):
        return jsonify({"erro": "Os campos 'email' e 'senha' são obrigatórios."}), 400

    conexao = conectar_banco()
    try:
        usuario = conexao.execute("SELECT * FROM usuarios WHERE email = ?",
                                  (email.strip().lower(),)).fetchone()
    finally:
        conexao.close()

    if usuario is None or not check_password_hash(usuario["senha"], senha):
        return jsonify({"erro": "E-mail ou senha incorretos."}), 401

    # A identidade do JWT deve ser string (exigência do PyJWT recente).
    token = create_access_token(identity=str(usuario["id"]),
                                additional_claims={"perfil": usuario["perfil"]})
    return jsonify({"mensagem": "Login realizado com sucesso.", "access_token": token}), 200


@auth_bp.route("/perfil", methods=["GET"])
@jwt_required()
def perfil():
    conexao = conectar_banco()
    try:
        usuario = conexao.execute("SELECT id, nome, email, perfil FROM usuarios WHERE id = ?",
                                  (int(get_jwt_identity()),)).fetchone()
    finally:
        conexao.close()
    if usuario is None:
        return jsonify({"erro": "Usuário não encontrado."}), 404
    return jsonify(dict(usuario)), 200
