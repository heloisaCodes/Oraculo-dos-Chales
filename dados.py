import json
from pathlib import Path

PASTA_DADOS = Path(__file__).resolve().parent / "dados"

def carregar_json(nome_arquivo):
    with open(PASTA_DADOS / nome_arquivo, "r", encoding="utf-8") as f:
        dados = json.load(f)

    return dados