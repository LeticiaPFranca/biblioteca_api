# Autor: LETICIA PEREIRA DE FRANCA
import sqlite3
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from routes.auth import admin_required
from database import conectar_banco

livros_bp = Blueprint("livros", __name__)

SELECT_LIVROS = """
    SELECT l.id, l.titulo, l.ano, l.autor_id,
           a.nome AS autor_nome, a.nacionalidade AS autor_nacionalidade
    FROM livros l
    INNER JOIN autores a ON a.id = l.autor_id
"""


def formatar_livro(linha):
    return {
        "id": linha["id"],
        "titulo": linha["titulo"],
        "ano": linha["ano"],
        "autor": {
            "id": linha["autor_id"],
            "nome": linha["autor_nome"],
            "nacionalidade": linha["autor_nacionalidade"],
        },
    }


def validar_livro(dados):
    if not isinstance(dados, dict):
        return None, "Corpo da requisição deve ser um JSON válido."
    titulo = dados.get("titulo")
    ano = dados.get("ano")
    autor_id = dados.get("autor_id")
    if not isinstance(titulo, str) or not titulo.strip():
        return None, "O campo 'titulo' é obrigatório."
    if ano is not None and (isinstance(ano, bool) or not isinstance(ano, int)):
        return None, "O campo 'ano' deve ser um número inteiro."
    if autor_id is None:
        return None, "O campo 'autor_id' é obrigatório."
    if isinstance(autor_id, bool) or not isinstance(autor_id, int):
        return None, "O campo 'autor_id' deve ser um número inteiro."
    return {"titulo": titulo.strip(), "ano": ano, "autor_id": autor_id}, None


def autor_existe(conexao, autor_id):
    return conexao.execute("SELECT id FROM autores WHERE id = ?", (autor_id,)).fetchone() is not None


@livros_bp.route("/livros", methods=["GET"])
@jwt_required()
def listar_livros():
    conexao = conectar_banco()
    try:
        linhas = conexao.execute(SELECT_LIVROS + " ORDER BY l.id").fetchall()
        return jsonify([formatar_livro(l) for l in linhas]), 200
    finally:
        conexao.close()


@livros_bp.route("/livros/<int:id>", methods=["GET"])
@jwt_required()
def consultar_livro(id):
    conexao = conectar_banco()
    try:
        linha = conexao.execute(SELECT_LIVROS + " WHERE l.id = ?", (id,)).fetchone()
        if linha is None:
            return jsonify({"erro": "Livro não encontrado."}), 404
        return jsonify(formatar_livro(linha)), 200
    finally:
        conexao.close()


@livros_bp.route("/livros", methods=["POST"])
@admin_required
def cadastrar_livro():
    dados, erro = validar_livro(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    conexao = conectar_banco()
    try:
        if not autor_existe(conexao, dados["autor_id"]):
            return jsonify({"erro": "O autor informado não existe."}), 404
        cursor = conexao.execute(
            "INSERT INTO livros (titulo, ano, autor_id) VALUES (?, ?, ?)",
            (dados["titulo"], dados["ano"], dados["autor_id"]))
        conexao.commit()
        linha = conexao.execute(SELECT_LIVROS + " WHERE l.id = ?", (cursor.lastrowid,)).fetchone()
        return jsonify({"mensagem": "Livro cadastrado com sucesso.",
                        "livro": formatar_livro(linha)}), 201
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao cadastrar livro."}), 500
    finally:
        conexao.close()


@livros_bp.route("/livros/<int:id>", methods=["PUT"])
@admin_required
def atualizar_livro(id):
    dados, erro = validar_livro(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    conexao = conectar_banco()
    try:
        if conexao.execute("SELECT id FROM livros WHERE id = ?", (id,)).fetchone() is None:
            return jsonify({"erro": "Livro não encontrado."}), 404
        if not autor_existe(conexao, dados["autor_id"]):
            return jsonify({"erro": "O autor informado não existe."}), 404
        conexao.execute("UPDATE livros SET titulo = ?, ano = ?, autor_id = ? WHERE id = ?",
                        (dados["titulo"], dados["ano"], dados["autor_id"], id))
        conexao.commit()
        linha = conexao.execute(SELECT_LIVROS + " WHERE l.id = ?", (id,)).fetchone()
        return jsonify({"mensagem": "Livro atualizado com sucesso.",
                        "livro": formatar_livro(linha)}), 200
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao atualizar livro."}), 500
    finally:
        conexao.close()


@livros_bp.route("/livros/<int:id>", methods=["DELETE"])
@admin_required
def excluir_livro(id):
    conexao = conectar_banco()
    try:
        if conexao.execute("SELECT id FROM livros WHERE id = ?", (id,)).fetchone() is None:
            return jsonify({"erro": "Livro não encontrado."}), 404
        conexao.execute("DELETE FROM livros WHERE id = ?", (id,))
        conexao.commit()
        return jsonify({"mensagem": "Livro excluído com sucesso."}), 200
    except sqlite3.Error:
        conexao.rollback()
        return jsonify({"erro": "Erro ao excluir livro."}), 500
    finally:
        conexao.close()
