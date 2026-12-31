import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SECRET_KEY", "teste")

import app as site
import classificacao as c
from dados import carregar_json

IDS = [p["id"] for p in c.perguntas]


def respostas(quantas=0, valor=2):
    return {i: (valor if n < quantas else 0) for n, i in enumerate(IDS)}


def test_tudo_neutro_nao_e_reclamado():
    assert c.nao_reclamado(respostas())


def test_abaixo_do_minimo_nao_e_reclamado():
    assert c.nao_reclamado(respostas(c.MINIMO_RESPOSTAS_NAO_NEUTRAS - 1))


def test_a_partir_do_minimo_e_reclamado():
    assert not c.nao_reclamado(respostas(c.MINIMO_RESPOSTAS_NAO_NEUTRAS))


def test_toda_caracteristica_do_radar_tem_interpretacao():
    gerais = carregar_json("caracteristicas.json")
    for dados in c.resultados.values():
        for chave in dados.get("caracteristicas_radar", {}):
            texto = {**gerais.get(chave, {}), **dados.get("interpretacoes_radar", {}).get(chave, {})}
            assert texto.get("interpretacao_alta"), (dados["nome"], chave)
            assert texto.get("interpretacao_baixa"), (dados["nome"], chave)


def test_empate_sem_pergunta_nao_escolhe_chale(monkeypatch):
    monkeypatch.setattr(site, "escolher_pergunta", lambda empatados: None)
    cliente = site.app.test_client()
    with cliente.session_transaction() as sessao:
        sessao.update(respostas=respostas(len(IDS)), empatados=["1", "6"], nao_reclamado=False)

    resposta = cliente.get("/desempate", follow_redirects=True)

    assert resposta.request.path == "/revelacao"
    assert "Não Reclamado" in resposta.get_data(as_text=True)
