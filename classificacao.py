import math
from dados import carregar_json

resultados = carregar_json("resultados.json")
perguntas = carregar_json("perguntas.json")
desempates = carregar_json("desempates.json")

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
    return None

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
    validos = []
    for chale, pontuacao in pontuacoes.items():
        distancia = abs(pontuacoes[vencedor] - pontuacao)
        contribuicoes = sum(
            1 for id_pergunta, ponto in respostas.items()
            if ponto * pesos[id_pergunta].get(chale, 0) > 0
        )
        if (chale != vencedor
                and distancia <= MARGEM_MENCAO + TOLERANCIA
                and pontuacao >= PONTUACAO_MINIMA_MENCAO - TOLERANCIA
                and contribuicoes >= CONTRIBUICOES_MINIMAS_MENCAO):
            validos.append((distancia, chale))

    if not validos:
        return False
    
    validos.sort()
    if len(validos) > 1 and validos[1][0] - validos[0][0] <= TOLERANCIA:
        return False
    candidato = validos[0][1]

    return candidato, para_porcentagem(pontuacoes[candidato])

# valor provisório: revisar com os dados do piloto
MINIMO_RESPOSTAS_NAO_NEUTRAS = 10

def nao_reclamado(respostas):
    """True quando há poucas respostas não neutras ou nenhum possível
    progenitor tem pontuação positiva."""
    if sum(1 for ponto in respostas.values() if ponto != 0) < MINIMO_RESPOSTAS_NAO_NEUTRAS:
        return True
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

    # o 1º lugar é medido pelo máximo do próprio chalé
    pct_lider = max(
        50 + 50 * primeira_pontuacao / maximo_possivel(chale) for chale in empatados
    )
    teto = math.floor(pct_lider + 1e-9)
    top_5 = []
    for i, (chale, pontuacao) in enumerate(ranking[:5]):
        pct = math.floor(
            pct_lider * (ESCALA + pontuacao) / (ESCALA + primeira_pontuacao) + 1e-9
        )
        if chale not in empatados:
            pct = min(pct, teto - 1)
        top_5.append((f"{i + 1}º posição", chale, pct))

    # com empate, a menção só é calculada depois do desempate
    mencao = False
    if len(empatados) == 1:
        mencao = descobrir_mencao(primeiro_chale, respostas)
        empatados = []
    return top_5, mencao, empatados
