import os
import random
import threading
import webbrowser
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

            top_5, mencao, empatados = calcular_ganhador(respostas)

            session['top_5'] = top_5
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



from classificacao import calcular_ganhador
from dados import carregar_chales_indexados

_, CHALES_POR_ID, CHALES_POR_SLUG = carregar_chales_indexados()


def montar_contexto_resultado(respostas, vencedor_desempate=None):
    top_5, mencao, empatados = calcular_ganhador(respostas)

    if vencedor_desempate:
        vencedor_id = str(int(vencedor_desempate))
        top_5 = sorted(
            top_5,
            key=lambda item: (0 if str(int(item[1])) == vencedor_id else 1, -item[2]),
        )
    else:
        vencedor_id = str(int(top_5[0][1]))

    chale_principal = CHALES_POR_ID.get(vencedor_id)
    if not chale_principal:
        chale_principal = next(iter(CHALES_POR_SLUG.values()))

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
        "mencao": mencao,
        "empatados": empatados,
    }


@app.route("/revelacao")
def revelacao():
    respostas = session.get("respostas")
    if not respostas:
        return redirect(url_for("index"))

    empatados = session.get("empatados") or []
    if empatados:
        return redirect(url_for("desempate"))

    vencedor_desempate = session.get("vencedor_desempate")
    contexto = montar_contexto_resultado(respostas, vencedor_desempate=vencedor_desempate)
    return render_template("resultado.html", **contexto)


@app.route("/desempate")
def desempate():
    empatados = session.get("empatados") or []
    if not empatados:
        return redirect(url_for("revelacao"))
    return "<h1>Desempate pendente</h1><p>O ecrã de desempate ainda será montado.</p>", 200


# ==================================================================
#  ROTA TEMPORÁRIA: PREVIEW DOS DEUSES (só para testar o visual)
#  No site de verdade, o deus só é revelado no fim do quiz.
#  Para remover: apague este bloco inteiro, até o "FIM DO PREVIEW",
#  e troque o endereço no final do arquivo.
# ==================================================================

def _respostas_simuladas_para_slug(slug):
    rng = random.Random(slug)
    return {p["id"]: rng.choice([-2, -1, 0, 1, 2]) for p in perguntas}


def _montar_preview_deus(slug):
    chale_principal = CHALES_POR_SLUG[slug]
    respostas_sim = _respostas_simuladas_para_slug(slug)
    contexto = montar_contexto_resultado(respostas_sim)
    contexto["chale"] = chale_principal
    return contexto


@app.route("/preview-deuses")
def preview_deuses():
    chales = sorted(CHALES_POR_SLUG.values(), key=lambda c: str(c["numero"]).zfill(2))
    cartoes = "".join(
        f'<a href="/preview/{c["slug"]}"><small>Chalé {c["numero"]}</small>{c["nome"]}</a>'
        for c in chales
    )
    estilo = """
        body { margin: 0; padding: 32px 16px; background: #172820; color: #F0E4CE;
               font-family: Georgia, serif; text-align: center; }
        h1 { color: #D9AD63; margin: 0 0 8px; }
        .aviso { display: inline-block; border: 1px dashed #D3865A; color: #D3865A;
                 border-radius: 8px; padding: 6px 12px; font-family: sans-serif; font-size: 13px; }
        nav { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
              gap: 12px; max-width: 760px; margin: 24px auto 0; }
        nav a { display: block; padding: 16px 8px; background: #33281F; color: #F0E4CE;
                border: 1px solid #D9AD6355; border-radius: 12px; text-decoration: none; font-size: 20px; }
        nav a:hover, nav a:focus-visible { border-color: #D9AD63; }
        small { display: block; color: #D9AD63; font: 12px sans-serif; margin-bottom: 4px; }
    """
    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Preview temporário</title><style>{estilo}</style></head><body>"
        "<h1>Preview dos Chalés</h1>"
        '<p class="aviso">Página temporária de teste, não faz parte do quiz</p>'
        f"<nav>{cartoes}</nav></body></html>"
    )


@app.route("/preview/<slug>")
def preview_chale(slug):
    if slug not in CHALES_POR_SLUG:
        abort(404)
    contexto = _montar_preview_deus(slug)
    return render_template("resultado.html", **contexto)

@app.route("/preview-nao-reclamado")
def preview_nao_reclamado():
    return render_template("nao_reclamado.html")

# ======================== FIM DO PREVIEW ==========================


if __name__ == "__main__":
    # TEMPORÁRIO: sem o preview, use "http://127.0.0.1:5000/"
    url = "http://127.0.0.1:5000/preview-deuses"
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(debug=True)