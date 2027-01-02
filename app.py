import os
import random
import threading
import webbrowser
import piloto
from dados import carregar_json, carregar_chales_indexados
from dotenv import load_dotenv
from flask import Flask, render_template, session, redirect, url_for, abort, request
from math import ceil
from questionario import selecionar_ids_etapa, pegar_afirmacoes, valida_respostas
from classificacao import calcular_ganhador, escolher_pergunta, resolver_desempate, descobrir_mencao, nao_reclamado
from perfil import montar_perfil, RESULTADOS



load_dotenv()


app = Flask(__name__, static_folder="public/static", static_url_path="/static")
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]


#carrega os arquivos 
perguntas = carregar_json("perguntas.json")



@app.route('/')  #método GET por padrão
def index():
    return render_template('index.html') #devolve a página html


GENEROS = ["feminino", "masculino", "nao_binario", "outro", "nao_informado"]


@app.route('/inicio', methods=["POST"]) 
def iniciar_quiz():

    # sem o gênero escolhido, mostra primeiro a tela que pergunta
    genero = request.form.get('genero')
    if genero not in GENEROS:
        return render_template('genero.html')

    # começa limpando os dados da tentativa anterior
    session.clear() 

    # usado só para personalizar os textos, não entra na classificação
    session['genero'] = genero
    session['participa_piloto'] = request.form.get('piloto') == 'sim'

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
        
        etapa_form = request.form.get('etapa', type=int)
        if etapa_form and 1 <= etapa_form <= etapa:
            etapa = etapa_form
            ids_etapa = selecionar_ids_etapa(ordem_perguntas, etapa)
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
        session.pop('nao_reclamado', None) # mexeu nas respostas, precisa concluir de novo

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
            _, _, empatados = calcular_ganhador(respostas)

            session['empatados'] = empatados

            # limpa um desempate anterior, caso a pessoa reenvie a última etapa
            session.pop('vencedor_desempate', None)
            session['nao_reclamado'] = nao_reclamado(respostas)

            if session['nao_reclamado']:
                session['empatados'] = []
                return redirect(url_for('revelacao'))

            if empatados:
                return redirect(url_for('desempate'))

            return redirect(url_for('pre_revelacao'))


    return render_template(
    "quiz.html",
    perguntas_etapa=perguntas_etapa,
    etapa=etapa,
    total_etapas=total_etapas,
    respostas=respostas
)


_, CHALES_POR_ID, CHALES_POR_SLUG = carregar_chales_indexados()


# Hera e Ártemis não têm chalé no chales.json
SLUGS_SEM_CHALE = {"2": "hera", "8": "artemis"}


def montar_afinidade(mencao_id):
    dados = RESULTADOS[mencao_id]
    item = CHALES_POR_ID.get(mencao_id)
    slug = item["slug"] if item else SLUGS_SEM_CHALE.get(mencao_id)
    texto = dados.get("texto_mencao")
    if not slug or not texto:
        return None
    # Ártemis aparece para todos; só o convite à Caçada depende do gênero
    convite = mencao_neutra = False
    if mencao_id == "8":
        genero = session.get("genero")
        convite = genero == "feminino"
        mencao_neutra = genero not in ("feminino", "masculino")
    return {"nome": dados["nome"], "slug": slug, "texto": texto,
            "convite": convite, "mencao_neutra": mencao_neutra}


def montar_contexto_resultado(respostas, vencedor_desempate=None,):
    top_5, _, empatados = calcular_ganhador(respostas)

    if vencedor_desempate:
        vencedor_id = str(int(vencedor_desempate))
        top_5 = sorted(
            top_5,
            key=lambda item: (0 if str(int(item[1])) == vencedor_id else 1, -item[2]),
        )
        teto = top_5[0][2] - 1
        top_5 = top_5[:1] + [(pos, chale, min(pct, teto)) for pos, chale, pct in top_5[1:]]
    else:
        vencedor_id = str(int(top_5[0][1]))

    chale_principal = CHALES_POR_ID.get(vencedor_id)
    if not chale_principal:
        chale_principal = next(iter(CHALES_POR_SLUG.values()))

    chale_id_final = chale_principal["id"]
    dados_deus = RESULTADOS[chale_id_final]

    # calculada em cima do vencedor final, inclusive o do desempate
    mencao = descobrir_mencao(chale_id_final, respostas)
    afinidade_especial = None
    if mencao:
        afinidade_especial = montar_afinidade(str(int(mencao[0])))

    maior_pct = max((pct for _, _, pct in top_5), default=1) or 1

    top_afinidades = []
    for _, chale_id, pct in top_5:
        chave = str(int(chale_id))
        chale_item = CHALES_POR_ID.get(chave)
        if not chale_item:
            continue
        top_afinidades.append({
            "nome": chale_item["nome"],
            "porcentagem": pct,
            "barra_pct": round((pct / maior_pct) * 100),
        })

    return {
        "chale": chale_principal,
        "porcentagem_principal": top_5[0][2] if top_5 else 0,
        "top_afinidades": top_afinidades,
        "afinidade_especial": afinidade_especial,
        "descricao_deus": dados_deus.get("descricao"),
        "frase_revelacao": dados_deus.get("frase_revelacao"),
        "empatados": empatados,
        **montar_perfil(chale_id_final, respostas),
    }


def tentativa_concluida():
    # todas respondidas E última etapa enviada com "continuar"
    respostas = session.get("respostas") or {}
    todas = {p["id"] for p in perguntas}
    return set(respostas) == todas and "nao_reclamado" in session


@app.route("/revelacao")
def revelacao():
    if not tentativa_concluida():
        # quem está no meio do quiz volta para onde parou
        return redirect(url_for("quiz"))
    respostas = session["respostas"]
    empatados = session.get("empatados") or []
    if empatados:
        return redirect(url_for("desempate"))

    if session.get("nao_reclamado"):
        registrar_piloto(respostas, None)
        session["resultado_final"] = None
        return render_template("nao_reclamado.html")

    vencedor_desempate = session.get("vencedor_desempate")
    contexto = montar_contexto_resultado(respostas, vencedor_desempate=vencedor_desempate)
    registrar_piloto(respostas, contexto["chale"]["id"])
    session["resultado_final"] = contexto["chale"]["id"]
    return render_template("resultado.html", **contexto)


@app.route("/feedback", methods=["POST"])
def feedback():
    if not tentativa_concluida():
        return redirect(url_for("quiz"))
    nota = request.form.get("nota")
    if nota not in ("sim", "mais_ou_menos", "nao"):
        abort(400)
    if not session.get("feedback_enviado"):
        comentario = request.form.get("comentario", "").strip()[:500]
        piloto.registrar_feedback(session.get("resultado_final"), nota, comentario)
        session["feedback_enviado"] = True
    return redirect(url_for("revelacao") + "#feedback")


def registrar_piloto(respostas, resultado):
    # só com consentimento, e uma única vez por tentativa
    if not session.get("participa_piloto") or session.get("piloto_enviado"):
        return
    mencao = descobrir_mencao(resultado, respostas) if resultado else None
    piloto.registrar(
        respostas,
        resultado,
        empate=bool(calcular_ganhador(respostas)[2]),
        desempate=session.get("vencedor_desempate"),
        mencao=str(int(mencao[0])) if mencao else None,
    )
    session["piloto_enviado"] = True



@app.route("/reclamado")
def pre_revelacao():
    if not tentativa_concluida():
        return redirect(url_for("quiz"))
    if session.get("empatados"):
        return redirect(url_for("desempate"))
    return render_template("pre_revelacao.html")


@app.route("/desempate", methods=["GET", "POST"])
def desempate():
    
    if not tentativa_concluida():
        return redirect(url_for("quiz"))
    
    empatados = session.get("empatados") or []
    if not empatados:
        return redirect(url_for("revelacao"))

    pergunta = escolher_pergunta(empatados)
    if not pergunta:
        # sem pergunta que cubra o empate: não escolhe um chalé arbitrariamente
        session["empatados"] = []
        session["nao_reclamado"] = True
        return redirect(url_for("revelacao"))

    if request.method == "POST":
        escolha = request.form.get("escolha")
        if escolha != "0" and escolha not in pergunta["alternativas"]:
            abort(400)
        session["empatados"] = []
        vencedor = resolver_desempate(empatados, escolha)
        if not vencedor:
            session["nao_reclamado"] = True
            return redirect(url_for("revelacao"))
        session["vencedor_desempate"] = vencedor
        return redirect(url_for("pre_revelacao"))

    return render_template("desempate.html", **pergunta)

if __name__ == "__main__":
    url = "http://127.0.0.1:5000/"
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(debug=True)