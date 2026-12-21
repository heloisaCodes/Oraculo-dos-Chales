import json
from pathlib import Path

PASTA_DADOS = Path(__file__).resolve().parent / "dados"


def carregar_json(nome_arquivo):
    with open(PASTA_DADOS / nome_arquivo, "r", encoding="utf-8") as f:
        dados = json.load(f)

    return dados


def carregar_chales_indexados(nome_arquivo="chales.json"):
    chales = carregar_json(nome_arquivo)
    chales_por_id = {}
    chales_por_slug = {}

    for chale in chales:
        id_normalizado = str(int(chale["numero"]))
        item = {**chale, "id": id_normalizado}
        chales_por_id[id_normalizado] = item
        chales_por_slug[chale["slug"]] = item

    return chales, chales_por_id, chales_por_slug