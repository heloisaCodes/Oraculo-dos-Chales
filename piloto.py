"""Coleta opcional e anônima do piloto: sem nome, gênero, IP ou cookie."""
import json
import logging
import os
import urllib.request
from datetime import date

VERSAO = "piloto-1"
ARQUIVO = os.path.join("piloto", "respostas.jsonl")


def registrar(respostas, resultado, empate, desempate, mencao):
    _enviar({
        "resultado": resultado,
        "empate": empate, "desempate": desempate, "mencao": mencao, "respostas": respostas,
    })


def registrar_feedback(resultado, nota, comentario):
    _enviar({"tipo": "feedback", "resultado": resultado, "nota": nota, "comentario": comentario})


def _enviar(registro):
    registro = {"versao": VERSAO, "data": date.today().isoformat(), **registro}
    linha = json.dumps(registro, ensure_ascii=False)
    url = os.environ.get("PILOTO_WEBHOOK_URL")
    try:
        if url:
            pedido = urllib.request.Request(url, linha.encode(), {"Content-Type": "application/json"})
            urllib.request.urlopen(pedido, timeout=4).close()
        else:
            os.makedirs("piloto", exist_ok=True)
            with open(ARQUIVO, "a", encoding="utf-8") as arquivo:
                arquivo.write(linha + "\n")
    except (OSError, ValueError):
        # a coleta nunca pode impedir o resultado
        logging.exception("Falha ao registrar resposta do piloto")
