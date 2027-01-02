"""Uso: python analisar_piloto.py [arquivo com um JSON por linha]"""
import json
import sys
from collections import Counter
from statistics import StatisticsError, correlation

import piloto
from perfil import RESULTADOS

caminho = sys.argv[1] if len(sys.argv) > 1 else piloto.ARQUIVO
with open(caminho, encoding="utf-8-sig") as arquivo:
    dados = [json.loads(linha.strip()) for linha in arquivo if linha.strip().startswith("{")]
feedbacks = [d for d in dados if d.get("tipo") == "feedback"]
dados = [d for d in dados if d.get("tipo") != "feedback"]
print("Feedbacks:", len(feedbacks), dict(Counter(f["nota"] for f in feedbacks)))
for f in feedbacks:
    if f["comentario"]:
        print(f"  [{f['nota']}] {f['comentario']}")
total = len(dados)
if not total:
    sys.exit("Nenhuma resposta encontrada.")


def pct(n):
    return f"{n} ({100 * n / total:.1f}%)"


print("Participações:", total)
print("Não reclamados:", pct(sum(d["resultado"] is None for d in dados)))
print("Com empate:", pct(sum(d["empate"] for d in dados)))
print("Com menção secundária:", pct(sum(d["mencao"] is not None for d in dados)))
print("\nResultados")
for chave, n in Counter(d["resultado"] for d in dados).most_common():
    print(f"  {RESULTADOS[chave]['nome'] if chave else 'Não Reclamado'}: {pct(n)}")

print("\nAfirmações com mais respostas neutras")
neutras = Counter(q for d in dados for q, v in d["respostas"].items() if v == 0)
for q, n in neutras.most_common(8):
    print(f"  {q}: {pct(n)}")

print("\nSobreposição entre pares (correlação; perto de 1 ou -1 é muito parecido)")
for a, b in [("Q028", "Q041"), ("Q107", "Q172"), ("Q156", "Q353"), ("Q352", "Q353")]:
    try:
        r = correlation([d["respostas"][a] for d in dados], [d["respostas"][b] for d in dados])
        print(f"  {a} x {b}: {r:.2f}")
    except StatisticsError:
        print(f"  {a} x {b}: dados insuficientes")
if total < 100:
    print("\nAviso: com menos de 100 participações, trate os números como indícios.")
