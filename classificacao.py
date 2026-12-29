import math
import json
from pathlib import Path

#importações do json
pasta_dados = Path(__file__).parent / "dados"
with (pasta_dados / "resultados.json").open("r", encoding="utf-8") as arquivo:
    resultados = json.load(arquivo)
with (pasta_dados / "perguntas.json").open("r", encoding="utf-8") as arquivo:
    perguntas = json.load(arquivo)
with (pasta_dados / "desempates.json").open("r", encoding="utf-8") as arquivo:
    desempates = json.load(arquivo)

#estrutura utilizada para todas as pessoas
pesos = {}
for pergunta in perguntas :
    pesos[pergunta["id"]] = pergunta["pesos"] 

# resultado_pergunta = {"Q018": -2, "Q041": 1}acho q a flask entra aqui eu imaginei assim que a resposta vem ai qlq coisa vc fala
def maximo_possivel(chale):
    valores = [p[chale] for p in pesos.values() if chale in p]
    if not valores:
        return 0
    return 2 * sum(abs(v) for v in valores) / math.sqrt(sum(v ** 2 for v in valores))

#maior pontuação normalizada que algum progenitor consegue alcançar
ESCALA = max(
    maximo_possivel(chale)
    for chale, dados in resultados.items()
    if chale != "nao_reclamado" and dados["pode_ser_progenitor"]
)

def para_porcentagem(pontuacao):
    return round(50 + 50 * pontuacao / ESCALA)

def escolher_pergunta(empatados_ids):
    for grupo in desempates["grupos"]:
        alternativas = {}
        for chale, texto in grupo["alternativas"].items():
            if chale in empatados_ids:
                alternativas[chale] = texto

        if len(alternativas) == len(empatados_ids):
            return {
                "cenario": grupo["cenario"],
                "pergunta": grupo["pergunta"],
                "alternativas": alternativas,
                "recusa": desempates["alternativa_recusa"],
            }
    return None  

def resolver_desempate(empatados_ids, escolha):
    if escolha in empatados_ids:
        return escolha
    return 0   

MARGEM_MENCAO = 0.25
PONTUACAO_MINIMA_MENCAO = 2
CONTRIBUICOES_MINIMAS_MENCAO = 3
TOLERANCIA = 1e-9  # evita erro de arredondamento nas comparações

def normalizar_pontuacoes(respostas):
    somas = {str(i): 0 for i in range(1, 21)}
    quadrados = {str(i): 0 for i in range(1, 21)}
    for id_pergunta, ponto in respostas.items():
        for chale, peso in pesos[id_pergunta].items():
            somas[chale] += ponto * peso
            quadrados[chale] += peso ** 2
    return {
        chale: somas[chale] / math.sqrt(quadrados[chale]) if quadrados[chale] else 0
        for chale in somas
    }

def descobrir_mencao(vencedor, respostas):
    """Chamar só com o vencedor já definido (direto ou pelo desempate).
    Devolve (id, porcentagem) ou False. Hera e Ártemis também concorrem."""
    pontuacoes = normalizar_pontuacoes(respostas)

    dentro_da_margem = [
        chale for chale, pontuacao in pontuacoes.items()
        if chale != vencedor
        and abs(pontuacoes[vencedor] - pontuacao) <= MARGEM_MENCAO + TOLERANCIA
    ]
    if len(dentro_da_margem) != 1:
        return False
    candidato = dentro_da_margem[0]

    if pontuacoes[candidato] < PONTUACAO_MINIMA_MENCAO - TOLERANCIA:
        return False

    contribuicoes = sum(
        1 for id_pergunta, ponto in respostas.items()
        if ponto * pesos[id_pergunta].get(candidato, 0) > 0
    )
    if contribuicoes < CONTRIBUICOES_MINIMAS_MENCAO:
        return False

    return candidato, para_porcentagem(pontuacoes[candidato])

def preencher_respostas(respostas,resultado_pergunta): #esse respostas e o dicionario q tbm e o flask que cria um pra cada pessoa
    for id_pergunta,ponto in resultado_pergunta.items():
        respostas[id_pergunta] = int(ponto)
    return respostas

def nao_reclamado(respostas):
    """True quando nenhum possível progenitor tem pontuação positiva."""
    pontuacoes = normalizar_pontuacoes(respostas)
    maior = max(
        pontuacao for chale, pontuacao in pontuacoes.items()
        if resultados[chale]["pode_ser_progenitor"]
    )
    return maior <= TOLERANCIA

def calcular_ganhador(respostas):
    chales_normalizados = normalizar_pontuacoes(respostas)

    chales_permitidos= {
        chale : pontuacao
        for chale, pontuacao in chales_normalizados.items()
        if resultados[chale]["pode_ser_progenitor"]
        
    }

    primeiro_chale = max(chales_permitidos, key=chales_permitidos.get)
    primeira_pontuacao = chales_permitidos[primeiro_chale]

    empatados = [
        chale
        for chale, pontuacao in chales_permitidos.items()
        if math.isclose(
            pontuacao, primeira_pontuacao,
            rel_tol=0, abs_tol=1e-9
        )
        ]

    ranking = sorted(chales_permitidos.items(), key=lambda par: par[1], reverse=True)
    top_5 = [
        (f"{i + 1}º posição", chale, para_porcentagem(pontuacao))
        for i, (chale, pontuacao) in enumerate(ranking[:5])
    ]

    # com empate, a menção só é calculada depois do desempate
    mencao = False
    if len(empatados) == 1:
        mencao = descobrir_mencao(primeiro_chale, respostas)
    if len(empatados) == 1:
        empatados = []
    return top_5, mencao, empatados

def reordenar_top3(top_3, vencedor):
    if not vencedor:
        return top_3

    top_3_temp = []

    for item in top_3:
        if item[1] == vencedor:
            top_3_temp.append(item)


    for item in top_3:
        if item[1] != vencedor:
            top_3_temp.append(item)

    top_3_final = []
    for i in range(len(top_3_temp)):
        top_3_final.append((f"{i + 1}º posição", top_3_temp[i][1], top_3_temp[i][2]))

    return top_3_final