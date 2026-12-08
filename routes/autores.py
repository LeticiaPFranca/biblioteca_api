# Autor: LETICIA PEREIRA DE FRANCA
import sqlite3
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from database import conectar_banco

autores_bp = Blueprint("autores", __name__)


def validar_autor(dados):
    """Retorna (dados_limpos, erro)."""
    if not isinstance(dados, dict):
        return None, "Corpo da requisição deve ser um JSON válido."
    nome = dados.get("nome")
    nacionalidade = dados.get("nacionalidade")
    if not isinstance(nome, str) or not nome.strip():
        return None, "O campo 'nome' é obrigatório."
    if nacionalidade is not None and not isinstance(nacionalidade, str):
        return None, "O campo 'nacionalidade' deve ser texto."
    return {"nome": nome.strip(),
            "nacionalidade": nacionalidade.strip() if nacionalidade else None}, None


@autores_bp.route("/autores", methods=["GET"])
@jwt_required()
def listar_autores():
    conexao = conectar_banco()
    try:
        linhas = conexao.execute("SELECT * FROM autores ORDER BY id").fetchall()
        return jsonify([dict(l) for l in linhas]), 200
    finally:
        conexao.close()


@autores_bp.route("/autores/<int:id>", methods=["GET"])
@jwt_required()
def consultar_autor(id):
    conexao = conectar_banco()
    try:
        autor = conexao.execute("SELECT * FROM autores WHERE id = ?", (id,)).fetchone()
        if autor is None:
            return jsonify({"erro": "Autor não encontrado."}), 404
        return jsonify(dict(autor)), 200
    finally:
        conexao.close()


@autores_bp.route("/autores", methods=["POST"])
@jwt_required()
def cadastrar_autor():
    dados, erro = validar_autor(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    conexao = conectar_banco()
    try:
        cursor = conexao.execute(
            "INSERT INTO autores (nome, nacionalidade) VALUES (?, ?)",
            (dados["nome"], dados["nacionalidade"]))
        conexao.commit()
        return jsonify({"mensagem": "Autor cadastrado com sucesso.",
                        "autor": {"id": cursor.lastrowid, **dados}}), 201
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao cadastrar autor."}), 500
    finally:
        conexao.close()


@autores_bp.route("/autores/<int:id>", methods=["PUT"])
@jwt_required()
def atualizar_autor(id):
    dados, erro = validar_autor(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    conexao = conectar_banco()
    try:
        if conexao.execute("SELECT id FROM autores WHERE id = ?", (id,)).fetchone() is None:
            return jsonify({"erro": "Autor não encontrado."}), 404
        conexao.execute("UPDATE autores SET nome = ?, nacionalidade = ? WHERE id = ?",
                        (dados["nome"], dados["nacionalidade"], id))
        conexao.commit()
        return jsonify({"mensagem": "Autor atualizado com sucesso.",
                        "autor": {"id": id, **dados}}), 200
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao atualizar autor."}), 500
    finally:
        conexao.close()


@autores_bp.route("/autores/<int:id>", methods=["DELETE"])
@jwt_required()
def excluir_autor(id):
    conexao = conectar_banco()
    try:
        if conexao.execute("SELECT id FROM autores WHERE id = ?", (id,)).fetchone() is None:
            return jsonify({"erro": "Autor não encontrado."}), 404
        try:
            conexao.execute("DELETE FROM autores WHERE id = ?", (id,))
            conexao.commit()
        except sqlite3.IntegrityError:
            conexao.rollback()
            return jsonify({"erro": "Não é possível excluir: o autor possui livros cadastrados."}), 409
        return jsonify({"mensagem": "Autor excluído com sucesso."}), 200
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao excluir autor."}), 500
    finally:
        conexao.close()
