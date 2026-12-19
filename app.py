import os
import random
from dados import carregar_json
from dotenv import load_dotenv
from flask import Flask, render_template, session, redirect, url_for, abort
from math import ceil



load_dotenv()


app = Flask(__name__) #cria a aplicação flask
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]


#carrega os arquivos 
perguntas = carregar_json("perguntas.json")



@app.route('/')  #método GET por padrão
def index():
    return render_template('index.html') #devolve a página html


@app.route('/inicio', methods=["POST"]) 
def iniciar_quiz():

    # começa limpando os dados da tentativa anterior
    session.clear() 

    #armazena em uma lista cada id da pergunta
    ids_perguntas = [pergunta["id"] for pergunta in perguntas] 

    #embaralha a ordem da lista de ids
    random.shuffle(ids_perguntas)
    
    #aramazena a ordem atual na sessao para que ela permaneça a mesma durante a tentativa(sessão)
    session["ordem_perguntas"] = ids_perguntas

    #aqui criamos uma chave que armazena as respostas do participante na sessão
    session["respostas"] = {}  #vazio = participante não respondeu nada ainda


    return redirect(url_for("quiz", etapa=1))

#rota atende a vários endereços
@app.route('/quiz/<int:etapa>') #uma parte do endereço será variável e um número inteiro
def quiz(etapa):
    #caso o acesso venha sem uma tentativa
    if 'ordem_perguntas' not in session or  'respostas' not in session: 

        return redirect(url_for('index')) #volta para a página inicial

    #recupera as informações da sessão
    ordem_perguntas = session['ordem_perguntas']
    respostas = session['respostas']

    #etapas são referentes as páginas
    total_etapas = ceil(len(perguntas)/2)  #divide a quant de perguntas pela quant de perguntas por página

    if not 1 <= etapa <= total_etapas:  # etapa inexistnete

        return abort(404) #retorna o erro

    #CÁLCULOS PARA SELECIONAR AS PERGUNTAS DA ETAPA

    #usamos slice para pegar 2 perguntas (quantidade de perguntas por página/etapa)

    # aqui calculamos o inicio e o fim do fatiamente para qualquer etapa (recebemos o num da etapa pelo URL)
    fim = etapa * 2  # os indices do fatiamento mudam conforme a etapa
    inicio = fim - 2

    #lista contendo os ids da pergunta da etapa atual
    ids_etapa = ordem_perguntas[inicio:fim] 

    #como temos apenas os ids, pegamos as perguntas referentes
    perguntas_etapa = [] 

    for id_procurado in ids_etapa: 
        for pergunta in perguntas: 
            if pergunta['id'] == id_procurado: 
                pergunta = {
                    'id' : pergunta['id'],
                    'afirmacao' : pergunta['afirmacao']
                    }

                perguntas_etapa.append(pergunta)


    return render_template(
    "quiz.html",
    perguntas_etapa=perguntas_etapa,
    etapa=etapa,
    total_etapas=total_etapas,
    respostas=respostas
)


if __name__ == "__main__":
    app.run(debug=True)