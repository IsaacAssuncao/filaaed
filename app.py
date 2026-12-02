"""
FilaAED — fila de duvidas da turma.

AED N2, Aplicacao na Nuvem. Grupo 3: Antonio, Isaac, Igor e Leonardo.

Dois containers: este programa (web) e o Postgres (db).
Subir os dois, na pasta deste arquivo:

    docker compose up -d --build

Abrir no navegador, nesta maquina (a porta 8080 ja estava ocupada):

    http://127.0.0.1:8088
"""

import os
import time
from datetime import datetime, timedelta, timezone

import psycopg2
from flask import Flask, jsonify, redirect, render_template, request, url_for
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
app.json.sort_keys = False
# Brasilia fica em UTC-3 o ano inteiro. Nao depende do fuso da imagem.
BRASILIA = timezone(timedelta(hours=-3))

AVISOS = {
    "registrada": "Dúvida registrada na fila.",
    "respondida": "Dúvida marcada como respondida.",
}
ERRO_BANCO = "O container do banco não respondeu. A página web está no ar, mas a fila não pôde ser lida."


def ambiente():
    return {
        "provedor": os.environ.get("PROVEDOR", "Computador local"),
        "maquina": os.environ.get("MAQUINA", "Docker Desktop"),
        "regiao": os.environ.get("REGIAO", "local"),
        "banco_host": os.environ.get("DB_HOST", "db"),
    }


def conectar():
    # A senha vem do ambiente. A porta 5432 nao e publicada para a internet.
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "filaaed"),
        user=os.environ.get("DB_USER", "filaaed"),
        password=os.environ.get("DB_PASSWORD", "filaaed"),
        connect_timeout=5,
    )


class Banco:
    """Abre uma conexao, entrega o cursor e fecha mesmo se a consulta falhar."""

    def __enter__(self):
        self.conn = conectar()
        self.cur = self.conn.cursor(cursor_factory=RealDictCursor)
        return self.cur

    def __exit__(self, tipo, valor, rastreio):
        if tipo is None:
            self.conn.commit()
        else:
            self.conn.rollback()
        self.cur.close()
        self.conn.close()
        return False


def esperar_tabela():
    """O web sobe depois do banco, mas a tabela pode ainda estar sendo criada."""
    ultimo = None
    for tentativa in range(30):
        try:
            with Banco() as cur:
                cur.execute("SELECT COUNT(*) AS total FROM duvidas")
                cur.fetchone()
            print("FilaAED conectada ao banco.", flush=True)
            return
        except psycopg2.Error as exc:
            ultimo = exc
            print("Aguardando o banco (%d/30)..." % (tentativa + 1), flush=True)
            time.sleep(1)
    raise RuntimeError("O banco nao ficou pronto: %s" % ultimo)


def hora_local(valor):
    if not isinstance(valor, datetime):
        return ""
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(BRASILIA).strftime("%d/%m/%Y %H:%M")


def listar():
    with Banco() as cur:
        cur.execute(
            """
            SELECT id, autor, tema, texto, respondida, criada_em
            FROM duvidas
            ORDER BY criada_em DESC
            LIMIT 50
            """
        )
        linhas = cur.fetchall()
    itens = []
    abertas = 0
    for linha in linhas:
        item = dict(linha)
        item["quando"] = hora_local(item["criada_em"])
        if not item["respondida"]:
            abertas += 1
        itens.append(item)
    return itens, abertas, len(itens) - abertas


def limpar(nome, limite):
    texto = " ".join(request.form.get(nome, "").split())
    if not texto or len(texto) > limite:
        return ""
    return texto


def conta(numero, singular, plural):
    palavra = singular if numero == 1 else plural
    return "%d %s" % (numero, palavra)


def pagina(erro="", aviso=""):
    try:
        itens, abertas, respondidas = listar()
    except psycopg2.Error:
        itens, abertas, respondidas = [], 0, 0
        if not erro:
            erro = ERRO_BANCO
    return render_template(
        "index.html",
        itens=itens,
        resumo="%s · %s" % (conta(abertas, "aberta", "abertas"), conta(respondidas, "respondida", "respondidas")),
        erro=erro,
        aviso=aviso,
        **ambiente(),
    )


@app.get("/")
def index():
    aviso = AVISOS.get(request.args.get("ok", ""), "")
    return pagina(aviso=aviso)


@app.post("/duvidas")
def criar():
    autor = limpar("autor", 80)
    tema = limpar("tema", 120)
    texto = limpar("texto", 1000)
    if not autor or not tema or not texto:
        return pagina(erro="Preencha nome, tema e dúvida. O limite é 80, 120 e 1000 caracteres.")
    try:
        with Banco() as cur:
            # %s e parametro. O texto do aluno nao entra colado na frase SQL.
            cur.execute(
                "INSERT INTO duvidas (autor, tema, texto) VALUES (%s, %s, %s)",
                (autor, tema, texto),
            )
    except psycopg2.Error:
        return pagina(erro="Não foi possível gravar. O banco não aceitou a dúvida.")
    return redirect(url_for("index", ok="registrada"))


@app.post("/duvidas/<int:duvida_id>/responder")
def responder(duvida_id):
    try:
        with Banco() as cur:
            cur.execute(
                "UPDATE duvidas SET respondida = TRUE WHERE id = %s",
                (duvida_id,),
            )
    except psycopg2.Error:
        return pagina(erro="Não foi possível marcar. O banco não respondeu.")
    return redirect(url_for("index", ok="respondida"))


def dados_saude(banco):
    info = ambiente()
    return {
        "status": "ok" if banco == "ok" else "erro",
        "servico": "web",
        "banco": banco,
        "banco_host": info["banco_host"],
        "provedor": info["provedor"],
        "maquina": info["maquina"],
        "regiao": info["regiao"],
    }


def prefere_html():
    accept = request.headers.get("Accept", "")
    return "text/html" in accept


@app.get("/saude")
def saude():
    try:
        with Banco() as cur:
            cur.execute("SELECT 1 AS vivo")
            cur.fetchone()
        dados = dados_saude("ok")
        codigo = 200
    except psycopg2.Error:
        dados = dados_saude("indisponivel")
        codigo = 503
    if prefere_html():
        return render_template("saude.html", **dados), codigo
    return jsonify(**dados), codigo


@app.get("/favicon.ico")
def favicon():
    return "", 204


esperar_tabela()
