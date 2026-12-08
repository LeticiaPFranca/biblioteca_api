# Autor: LETICIA PEREIRA DE FRANCA
import os
from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import HTTPException
from database import criar_tabelas
from routes.autores import autores_bp
from routes.livros import livros_bp
from routes.auth import auth_bp

app = Flask(__name__)

# Configurações do JWT (use a variável de ambiente JWT_SECRET_KEY em produção)
app.config["JWT_SECRET_KEY"] = os.environ.get(
    "JWT_SECRET_KEY", "chave-secreta-super-segura-biblioteca-2024-dev")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = 3600  # 1 hora
app.config["JSON_AS_ASCII"] = False  # (Flask 3 usa app.json.ensure_ascii; mantido por compatibilidade)
app.json.ensure_ascii = False

jwt = JWTManager(app)


# Tratamento padronizado de erros JWT
@jwt.unauthorized_loader
def token_ausente(motivo):
    return jsonify({"erro": "Token de autenticação ausente ou inválido.", "detalhes": motivo}), 401


@jwt.invalid_token_loader
def token_invalido(motivo):
    return jsonify({"erro": "Token inválido.", "detalhes": motivo}), 401


@jwt.expired_token_loader
def token_expirado(jwt_header, jwt_payload):
    return jsonify({"erro": "O token expirou. Faça login novamente."}), 401


# Tratamento global de erros HTTP
@app.errorhandler(404)
def rota_nao_encontrada(erro):
    return jsonify({"erro": "Recurso ou endpoint não encontrado."}), 404


@app.errorhandler(405)
def metodo_nao_permitido(erro):
    return jsonify({"erro": "Método HTTP não permitido para esta rota."}), 405


@app.errorhandler(HTTPException)
def erro_http(erro):
    return jsonify({"erro": erro.description}), erro.code


@app.errorhandler(Exception)
def erro_interno(erro):
    app.logger.exception(erro)
    return jsonify({"erro": "Erro interno no servidor."}), 500


# Registro dos Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(autores_bp)
app.register_blueprint(livros_bp)


@app.route("/", methods=["GET"])
def inicio():
    return jsonify({"mensagem": "API de Gerenciamento de Biblioteca", "versao": "1.0"}), 200


# Garante as tabelas também ao rodar com `flask run`
criar_tabelas()

if __name__ == "__main__":
    app.run(debug=True)
