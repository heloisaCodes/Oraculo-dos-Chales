import math
import json
from pathlib import Path

#importações do json
pasta_dados = Path(__file__).parent / "dados"
with (pasta_dados / "resultados.json").open("r", encoding="utf-8") as arquivo:
    resultados = json.load(arquivo)
with (pasta_dados / "perguntas.json").open("r", encoding="utf-8") as arquivo:
    perguntas = json.load(arquivo)

#estrutura utilizada para todas as pessoas
pesos = {}
for pergunta in perguntas :
    pesos[pergunta["id"]] = pergunta["pesos"] 

resultado_pergunta = {"Q018": -2, "Q041": 1}#acho q a flask entra aqui eu imaginei assim que a resposta vem ai qlq coisa vc fala


def preencher_respostas(respostas,resultado_pergunta): #esse respostas e o dicionario q tbm e o flask que cria um pra cada pessoa
    for id_pergunta,ponto in resultado_pergunta.items():
        respostas[id_pergunta] = int(ponto)
    return respostas

def calcular_ganhador(respostas):
    chales_pontuacao = {str(i): 0 for i in range(1, 21)}
    chales_quadrados = {str(i): 0 for i in range(1, 21)}

    media = sum(respostas.values())/len(respostas)
    for id_pergunta,ponto in respostas.items():
        for chale,peso in pesos[id_pergunta].items():
            chales_pontuacao[chale] += ( ponto - media ) * peso
            chales_quadrados[chale] += peso ** 2

    chales_normalizados = {}
    for chale in chales_pontuacao:
        denominador = math.sqrt(chales_quadrados[chale])

        if denominador > 0:
            chales_normalizados[chale] = chales_pontuacao[chale] / denominador
        else:
            chales_normalizados[chale] = 0

    chales_permitidos= {
        chale : pontuacao
        for chale, pontuacao in chales_normalizados.items()
        if resultados[chale]["pode_ser_progenitor"]
        
    }

    primeiro_chale = max(chales_permitidos, key=chales_permitidos.get)
    primeira_pontuacao = chales_permitidos[primeiro_chale]

    empatados = [
        (chale, pontuacao)
        for chale, pontuacao in chales_permitidos.items()
        if math.isclose(
            pontuacao, primeira_pontuacao,
            rel_tol=0, abs_tol=1e-9
        )
        ]

    if len(empatados) > 1:
        desempatar(empatados)
    else:
        return resultados[primeiro_chale]["nome"]

def desempatar(empatados):
    print("empate")