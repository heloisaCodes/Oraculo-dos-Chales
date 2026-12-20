 #usamos slice para pegar 2 perguntas (quantidade de perguntas por página/etapa)
def selecionar_ids_etapa(ordem_perguntas, etapa):

     # aqui calculamos o inicio e o fim do fatiamente para qualquer etapa 
    fim = etapa * 2      # os indices do fatiamento mudam conforme a etapa
    inicio = fim - 2

    ids_etapa = ordem_perguntas[inicio:fim]  #lista contendo os ids da pergunta da etapa atual

    return ids_etapa

#como temos apenas os ids, pegamos as perguntas referentes
def pegar_afirmacoes(ids_etapa, perguntas):
    perguntas_etapa = {}
    
    for id_procurado in ids_etapa:

        for pergunta in perguntas: 
    
            if pergunta['id'] == id_procurado:
    
                perguntas_etapa[id_procurado] = pergunta['afirmacao']


    return perguntas_etapa

def valida_respostas(ids_etapa, formulario, obrigatorias=True):

    respostas_etapa = {}
    valores_validos = ["-2", "-1", "0", "1", "2"]
    
    for id_pergunta in ids_etapa:
        resposta = formulario.getlist(id_pergunta)

        if len(resposta) > 0 or obrigatorias: #verifica perguntas sem resposta
    
            if len(resposta) != 1:

                return False
                
            resposta = resposta[0]

            if resposta not in valores_validos:
            
                return False
    
            resposta = int(resposta)
            respostas_etapa[id_pergunta] = resposta


    return respostas_etapa


