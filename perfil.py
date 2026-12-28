"""Perfil de semideus: radar e textos das características do chalé vencedor.
Não interfere na classificação."""
import math
from dados import carregar_json

RESULTADOS = carregar_json("resultados.json")
TEXTOS = carregar_json("caracteristicas.json")
PERGUNTAS = {p["id"]: p for p in carregar_json("perguntas.json")}

CX, CY, RAIO = 280, 225, 112


def direcao(id_pergunta, chave):
    """+1 ou -1. Usa "caracteristicas" do perguntas.json; se não houver,
    deduz pelo sinal dos pesos (todos negativos = afirmação invertida)."""
    pergunta = PERGUNTAS[id_pergunta]
    definida = pergunta.get("caracteristicas", {}).get(chave)
    if definida is not None:
        return definida
    return -1 if all(v < 0 for v in pergunta["pesos"].values()) else 1


def calcular_tracos(chale_id, respostas):
    tracos = {}
    for chave, info in RESULTADOS[chale_id].get("caracteristicas_radar", {}).items():
        notas = [25 * (respostas[q] * direcao(q, chave) + 2)
                 for q in info["perguntas"] if q in respostas]
        if notas:
            tracos[chave] = (info["nome"], round(sum(notas) / len(notas)))
    return tracos


def _nivel(valor):
    return "alta" if valor > 50 else "baixa" if valor < 50 else "neutra"


def montar_textos(chale_id, tracos):
    dados = RESULTADOS[chale_id]
    textos, usados = [], set()
    for combo in dados.get("combinacoes_narrativas", []):
        cond = combo["condicoes"]
        if all(c in tracos and _nivel(tracos[c][1]) == n for c, n in cond.items()):
            textos.append(combo["texto"])
            usados.update(cond)
            break
    # completa com as características mais marcantes, na ordem de prioridade
    ordem = [c for c in dados.get("prioridade_narrativa", [])
             if c in tracos and c not in usados and _nivel(tracos[c][1]) != "neutra"]
    ordem.sort(key=lambda c: abs(tracos[c][1] - 50), reverse=True)
    for chave in ordem[:2]:
        nivel = _nivel(tracos[chave][1])
        base = {**TEXTOS.get(chave, {}), **dados.get("interpretacoes_radar", {}).get(chave, {})}
        partes = [base.get(f"interpretacao_{nivel}"), base.get(f"orientacao_{nivel}")]
        texto = " ".join(p for p in partes if p)
        if texto:
            textos.append(texto)
    return textos


def _ponto(i, total, fracao, raio=RAIO):
    ang = math.radians(-90 + 360 / total * i)
    return CX + raio * fracao * math.cos(ang), CY + raio * fracao * math.sin(ang)


def _txt(pontos):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)


def montar_radar(valores):
    n = len(valores)
    if n < 3:
        return None
    rotulos, pontos = [], []
    for i, (nome, v) in enumerate(valores):
        ang = math.radians(-90 + 360 / n * i)
        cos, sen = math.cos(ang), math.sin(ang)
        x, y = _ponto(i, n, 1, RAIO + 24)
        linhas = nome.split() if len(nome) > 16 else [nome]
        extra = 23 * (len(linhas) - 1)
        if sen < -0.5:
            y -= 18 + extra
        elif sen > 0.5:
            y += 18
        rotulos.append({
            "nome": nome, "linhas": linhas, "valor": v,
            "x": round(x, 1), "y_nome": round(y, 1), "y_valor": round(y + extra + 22, 1),
            "ancora": "middle" if abs(cos) < 0.2 else ("start" if cos > 0 else "end"),
        })
        px, py = _ponto(i, n, max(v, 8) / 100)
        pontos.append((px, py))
    eixos = [_ponto(i, n, 1) for i in range(n)]
    return {
        "aneis": [_txt([_ponto(i, n, k / 4) for i in range(n)]) for k in (1, 2, 3, 4)],
        "eixos": [{"x": round(x, 1), "y": round(y, 1)} for x, y in eixos],
        "area": _txt(pontos),
        "pontos": [{"x": round(x, 1), "y": round(y, 1)} for x, y in pontos],
        "rotulos": rotulos, "cx": CX, "cy": CY,
    }


def montar_perfil(chale_id, respostas):
    tracos = calcular_tracos(chale_id, respostas)
    return {"radar": montar_radar(list(tracos.values())),
            "textos_perfil": montar_textos(chale_id, tracos)}