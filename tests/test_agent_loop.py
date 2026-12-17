"""Testes do AccountingAgent 0.2 (agent loop da Aula 2).

Usam um decisor roteirizado, como no notebook do curso: nenhum teste chama o LLM.
Os cenários são os do exercício, com as contas do plano do desafio
(aluguel 4.1.2 e bancos 1.1.2 no lugar de energia 4.1.05 e bancos 1.1.01).
"""

import pytest

from accounting_agent.agents.agent_loop import (
    Decisao,
    Estado,
    criar_decisor_llm,
    executar,
    executar_agente,
    montar_mensagens,
    verificar_parada,
)
from accounting_agent.tools import ErroFerramenta, buscar_contas

OBJETIVO = "Paguei o aluguel de R$ 2.500,00 pelo banco."


def D(acao, **kw):
    return Decisao(pensamento="(decisão roteirizada)", acao=acao, **kw)


def roteiro(decisoes, custo_por_chamada=0.0):
    """Decisor falso: devolve as decisões em ordem e repete a última. Não chama o LLM."""
    fila = list(decisoes)

    def decisor(estado):
        estado.custo_estimado += custo_por_chamada
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return decisor


LANCAR = dict(debito="4.1.2", credito="1.1.2", valor=2500.0, historico="Aluguel pago pelo banco")

CENARIOS = {
    "sucesso": (
        [
            D("consultar_plano_de_contas", termo="aluguel"),
            D("consultar_plano_de_contas", termo="banco"),
            D("registrar_lancamento", **LANCAR),
            D("finalizar", resposta_final="Lançado."),
        ],
        "concluido",
    ),
    "finalizar_cedo": (
        [
            D("finalizar", resposta_final="Pronto."),
            D("consultar_plano_de_contas", termo="aluguel"),
            D("consultar_plano_de_contas", termo="banco"),
            D("registrar_lancamento", **LANCAR),
            D("finalizar", resposta_final="Lançado."),
        ],
        "concluido",
    ),
    "limite_de_iteracoes": (
        [
            D("consultar_plano_de_contas", termo=t)
            for t in ["aluguel", "banco", "caixa", "material", "fornecedor", "cliente", "receita"]
        ],
        "limite_de_iteracoes",
    ),
    "sem_progresso": ([D("consultar_plano_de_contas", termo="aluguel")], "sem_progresso"),
    "erros_repetidos": (
        [
            D("registrar_lancamento", debito="9.9.99", credito="1.1.2", valor=100.0),
            D("registrar_lancamento", debito="8.8.88", credito="1.1.2", valor=100.0),
        ],
        "erros_repetidos",
    ),
    "aguardando_aprovacao": (
        [
            D("consultar_plano_de_contas", termo="aluguel"),
            D("registrar_lancamento", debito="4.1.2", credito="1.1.2", valor=25000.0),
        ],
        "aguardando_aprovacao",
    ),
}


@pytest.mark.parametrize("nome", list(CENARIOS))
def test_cenarios_do_exercicio(nome):
    decisoes, esperado = CENARIOS[nome]

    estado = executar_agente(OBJETIVO, roteiro(decisoes), verbose=False)

    assert estado.motivo_parada == esperado


def test_sucesso_grava_o_lancamento_certo():
    estado = executar_agente(OBJETIVO, roteiro(CENARIOS["sucesso"][0]), verbose=False)

    assert estado.status == "concluido"
    assert estado.iteracao == 4
    assert estado.lancamento == {**LANCAR}


# --- TODO 1: estado ----------------------------------------------------------


def test_registrar_soma_iteracao_e_zera_erros_depois_de_um_acerto():
    estado = Estado(OBJETIVO)

    estado.registrar(None, "ERRO: x", erro=True)
    estado.registrar(None, "ERRO: y", erro=True)
    assert (estado.iteracao, estado.erros_seguidos) == (2, 2)

    estado.registrar(D("consultar_plano_de_contas", termo="aluguel"), "ok")
    assert (estado.iteracao, estado.erros_seguidos, len(estado.passos)) == (3, 0, 3)


def test_repetiu_acao_ignora_o_pensamento_e_saidas_invalidas():
    estado = Estado(OBJETIVO)
    a = Decisao(pensamento="primeiro", acao="consultar_plano_de_contas", termo="aluguel")
    b = Decisao(pensamento="segundo", acao="consultar_plano_de_contas", termo="aluguel")

    estado.registrar(a, "ok")
    assert not estado.repetiu_acao()  # menos de 2 passos
    estado.registrar(b, "ok")
    assert estado.repetiu_acao()  # pensamentos diferentes, mesma ação
    estado.registrar(None, "ERRO: saída inválida")
    assert not estado.repetiu_acao()  # uma das decisões é None


# --- TODO 2: condição de término -------------------------------------------------


def test_ordem_dos_criterios_de_parada():
    estado = Estado(OBJETIVO)
    assert verificar_parada(estado) is None

    estado.erros_seguidos = 2
    assert verificar_parada(estado) == "erros_repetidos"

    estado.iteracao = 6  # o limite de iterações vem antes dos erros
    assert verificar_parada(estado) == "limite_de_iteracoes"


# --- TODO 3: tratamento de erro --------------------------------------------------


def test_erro_da_ferramenta_vira_observacao_e_o_loop_segue():
    decisoes = [
        D("registrar_lancamento", debito="9.9.99", credito="1.1.2", valor=2500.0),
        D("consultar_plano_de_contas", termo="aluguel"),
        D("registrar_lancamento", **LANCAR),
        D("finalizar", resposta_final="Lançado."),
    ]

    estado = executar_agente(OBJETIVO, roteiro(decisoes), verbose=False)

    assert estado.passos[0][1].startswith("ERRO: conta inexistente: 9.9.99.")
    assert estado.status == "concluido"


def test_aceita_codigo_com_o_nome_da_conta_junto():
    estado = Estado(OBJETIVO)
    decisao = D("registrar_lancamento", debito="4.1.2 - Despesa com aluguel", credito=" 1.1.2", valor=2500.0)

    executar(decisao, estado)

    assert (estado.lancamento["debito"], estado.lancamento["credito"]) == ("4.1.2", "1.1.2")


def test_saida_invalida_do_modelo_conta_como_erro():
    def decisor_quebrado(estado):
        raise ValueError("JSON quebrado")

    estado = executar_agente(OBJETIVO, decisor_quebrado, verbose=False)

    assert estado.motivo_parada == "erros_repetidos"
    assert estado.passos[0] == (None, "ERRO: saída inválida do modelo (ValueError)")


# --- Ferramentas ---------------------------------------------------------------


def test_busca_ignora_acentos_e_maiusculas():
    assert [c["codigo"] for c in buscar_contas("ESCRITORIO")] == ["4.1.1"]
    assert [c["codigo"] for c in buscar_contas("serviços")] == ["3.1.1"]
    assert buscar_contas("") == []


def test_busca_tenta_palavra_por_palavra_sem_plural():
    # Termos que o Llama 3.2 3B usou de verdade e que antes não achavam nada
    assert [c["codigo"] for c in buscar_contas("despesas")] == ["4.1.1", "4.1.2"]
    assert [c["codigo"] for c in buscar_contas("caixa pix ou conta bancos")] == ["1.1.1", "1.1.2"]
    assert buscar_contas("energia elétrica") == []


@pytest.mark.parametrize(
    ("decisao", "mensagem"),
    [
        (D("consultar_plano_de_contas", termo="energia"), "nenhuma conta encontrada"),
        (D("consultar_plano_de_contas"), "informe 'termo'"),
        (D("registrar_lancamento", debito="4.1.2", credito="4.1.2", valor=10.0), "contas diferentes"),
        (D("registrar_lancamento", debito="4.1.2", credito="1.1.2", valor=0.0), "maior que zero"),
        (D("finalizar", resposta_final="ok"), "nenhum lançamento"),
    ],
)
def test_ferramentas_recusam_entradas_invalidas(decisao, mensagem):
    with pytest.raises(ErroFerramenta, match=mensagem):
        executar(decisao, Estado(OBJETIVO))


def test_contexto_e_projecao_do_estado():
    estado = Estado(OBJETIVO)
    estado.registrar(D("consultar_plano_de_contas", termo="aluguel"), "4.1.2 - Despesa com aluguel")
    estado.registrar(None, "ERRO: saída inválida do modelo (ValueError)", erro=True)

    papeis = [papel for papel, _ in montar_mensagens(estado)]

    assert papeis == ["system", "human", "ai", "human", "human"]


# --- Desafio extra: orçamento -------------------------------------------------------


def test_para_quando_o_orcamento_acaba():
    decisoes = CENARIOS["limite_de_iteracoes"][0]

    estado = executar_agente(
        OBJETIVO, roteiro(decisoes, custo_por_chamada=0.004), max_custo=0.01, verbose=False
    )

    assert estado.motivo_parada == "orcamento_esgotado"
    assert estado.iteracao == 3


def test_decisor_llm_soma_o_custo_dos_tokens():
    class RawFalso:
        usage_metadata = {"input_tokens": 1000, "output_tokens": 200}

    class EstruturadoFalso:
        def invoke(self, mensagens):
            return {"raw": RawFalso(), "parsed": D("finalizar", resposta_final="ok"), "parsing_error": None}

    class LLMFalso:
        def with_structured_output(self, schema, include_raw=False):
            return EstruturadoFalso()

    estado = Estado(OBJETIVO)
    decidir = criar_decisor_llm(LLMFalso(), preco_entrada_por_milhao=1.0, preco_saida_por_milhao=4.0)

    decidir(estado)

    assert estado.custo_estimado == pytest.approx((1000 * 1.0 + 200 * 4.0) / 1_000_000)
