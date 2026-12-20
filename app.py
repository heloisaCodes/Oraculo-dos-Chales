import os
import random
from dados import carregar_json
from dotenv import load_dotenv
from flask import Flask, render_template, session, redirect, url_for, abort, request
from math import ceil
from questionario import selecionar_ids_etapa, pegar_afirmacoes, valida_respostas
from classificacao import calcular_ganhador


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
    session['ordem_perguntas'] = ids_perguntas

    #aqui criamos uma chave que armazena as respostas do participante na sessão
    session['respostas'] = {}  #vazio = participante não respondeu nada ainda

    session['etapa_atual'] = 1 


    return redirect(url_for("quiz"))

#agora a rota tem o endereço fixo
@app.route('/chamado', methods=['GET','POST']) 
def quiz():
    #caso o acesso venha sem uma tentativa
    if 'ordem_perguntas' not in session or 'respostas' not in session: 

        return redirect(url_for('index')) #volta para a página inicial

    if 'etapa_atual' not in session:

        return redirect(url_for('index')) #volta para a página inicial


    #recupera as informações da sessão
    ordem_perguntas = session['ordem_perguntas']
    respostas = session['respostas']
    etapa = session['etapa_atual']

    #etapas são referentes as páginas
    total_etapas = ceil(len(ordem_perguntas)/2)  #divide a quant de perguntas pela quant de perguntas por página

    if not 1 <= etapa <= total_etapas:  # etapa inexistnete

        return abort(404) #retorna o erro

    ids_etapa = selecionar_ids_etapa(ordem_perguntas, etapa) #seleciona as perguntas de cada etapa
    perguntas_etapa = pegar_afirmacoes(ids_etapa, perguntas) #pega as afirmações



    if request.method == 'POST':

        acao = request.form.get('acao') 
        acoes = ['voltar', 'continuar']

        if acao not in acoes:
            abort(400)

        if acao == 'continuar':
            obrigatorias = True

        else: 
            obrigatorias = False
        
        respostas_etapa = valida_respostas(ids_etapa, request.form, obrigatorias)

        if respostas_etapa is False:

            abort(400)

        respostas.update(respostas_etapa)   #atualiza o dicionario que começa vazio
        session['respostas'] = respostas # atualiza a sessão do flask

        if acao == 'voltar':

            if etapa > 1:

                etapa -= 1
                session['etapa_atual'] = etapa
                
            return redirect(url_for('quiz'))

        if etapa < total_etapas:

            etapa += 1
            session['etapa_atual'] = etapa

            return redirect(url_for('quiz'))

        else:
            if set(respostas) != set(ordem_perguntas):
                abort(400)

            top_3, mencao, empatados = calcular_ganhador(respostas)

            session['top_3'] = top_3
            session['mencao'] = mencao
            session['empatados'] = empatados

            if empatados:
                return redirect(url_for('desempate'))

            return redirect(url_for('revelacao'))


    return render_template(
    "quiz.html",
    perguntas_etapa=perguntas_etapa,
    etapa=etapa,
    total_etapas=total_etapas,
    respostas=respostas
)


if __name__ == "__main__":
    app.run(debug=True)