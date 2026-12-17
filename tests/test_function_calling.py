"""Testes do AccountingAgent 0.3 (function calling, Aula 3).

Os testes 1 a 8 são os do notebook do curso, com as contas do plano do desafio
(aluguel 4.1.2 e bancos 1.1.2 no lugar de energia 4.1.05 e bancos 1.1.01).
Usam um modelo simulado: nenhum chama o LLM.
"""

import pytest
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from accounting_agent.agents.function_calling import (
    executar_agente,
    executar_com_seguranca,
    exigir_lancamento,
    rastro,
)
from accounting_agent.tools import ErroTransitorio, EstornoArgs, Livro, criar_ferramentas


class ModeloSimulado:
    """Modelo de mentira, com um roteiro de respostas. Não usa a API."""

    def __init__(self, roteiro):
        self.roteiro = list(roteiro)

    def invoke(self, msgs):
        return self.roteiro.pop(0)


def chamada(nome, args, id_):
    return {"name": nome, "args": args, "id": id_, "type": "tool_call"}


@pytest.fixture
def livro():
    return Livro()


@pytest.fixture
def ferramentas(livro):
    return criar_ferramentas(livro)


LANCAR = {"debito": "4.1.2", "credito": "1.1.2", "valor": 2500, "historico": "aluguel"}


# --- Os oito testes do notebook --------------------------------------------------


def test_1_argumento_invalido_vira_observacao(ferramentas):
    m = executar_com_seguranca(chamada("registrar_lancamento", {**LANCAR, "valor": -1}, "a"), ferramentas)

    assert m.status == "error" and "valor" in m.content


def test_2_ferramenta_inexistente_vira_observacao(ferramentas):
    m = executar_com_seguranca(chamada("pagar", {}, "b"), ferramentas)

    assert m.status == "error" and "não existe" in m.content
    assert "registrar_lancamento" in m.content  # lista as disponíveis


def test_3_falha_da_ferramenta_vira_observacao(ferramentas):
    m = executar_com_seguranca(chamada("registrar_lancamento", {**LANCAR, "debito": "9.9.99"}, "c"), ferramentas)

    assert m.status == "error" and "9.9.99" in m.content


def test_4_falha_temporaria_e_repetida():
    tentativas = {"n": 0}

    @tool
    def instavel(x: str) -> str:
        """Falha duas vezes e depois funciona."""
        tentativas["n"] += 1
        if tentativas["n"] <= 2:
            raise ErroTransitorio("timeout")
        return "ok"

    m = executar_com_seguranca(chamada("instavel", {"x": "a"}, "d"), {"instavel": instavel})

    assert m.status == "success" and tentativas["n"] == 3


def test_5_schema_do_estorno():
    esquema = EstornoArgs.model_json_schema()

    assert set(esquema["required"]) == {"numero", "motivo"}
    assert esquema["properties"]["numero"].get("exclusiveMinimum") == 0
    assert esquema["properties"]["motivo"].get("minLength") == 5
    assert all(p.get("description") for p in esquema["properties"].values())


def test_6_agente_corrige_o_erro_e_conclui(livro, ferramentas):
    modelo = ModeloSimulado(
        [
            AIMessage(content="", tool_calls=[chamada("registrar_lancamento", {**LANCAR, "debito": "9.9.99"}, "1")]),
            AIMessage(content="", tool_calls=[chamada("consultar_plano_de_contas", {"termo": "aluguel"}, "2")]),
            AIMessage(content="", tool_calls=[chamada("registrar_lancamento", LANCAR, "3")]),
            AIMessage(content="Lançamento 1 registrado."),
        ]
    )

    r = executar_agente("Paguei o aluguel de R$ 2.500,00 pelo banco.", modelo, ferramentas)

    assert r["status"] == "concluido" and r["voltas"] == 4
    assert livro.lancamentos == {1: {"debito": "4.1.2", "credito": "1.1.2", "valor": 2500.0, "historico": "aluguel"}}


def test_7_para_por_erros_seguidos(ferramentas):
    teimoso = ModeloSimulado([AIMessage(content="", tool_calls=[chamada("pagar", {}, str(i))]) for i in range(6)])

    r = executar_agente("x", teimoso, ferramentas)

    assert r["motivo"] == "erros_repetidos" and r["voltas"] == 2


def test_8_para_pelo_limite_de_iteracoes(ferramentas):
    sem_fim = ModeloSimulado(
        [AIMessage(content="", tool_calls=[chamada("consultar_plano_de_contas", {"termo": "caixa"}, str(i))]) for i in range(10)]
    )

    r = executar_agente("x", sem_fim, ferramentas, max_iteracoes=4)

    assert r["motivo"] == "limite_de_iteracoes" and r["voltas"] == 4


# --- Além do notebook -------------------------------------------------------------------


def test_cada_chamada_recebe_uma_resposta_com_o_mesmo_id(ferramentas):
    modelo = ModeloSimulado(
        [
            AIMessage(
                content="",
                tool_calls=[
                    chamada("consultar_plano_de_contas", {"termo": "aluguel"}, "x1"),
                    chamada("consultar_plano_de_contas", {"termo": "banco"}, "x2"),
                ],
            ),
            AIMessage(content="Pronto."),
        ]
    )

    r = executar_agente("x", modelo, ferramentas)

    ids = [m.tool_call_id for m in r["msgs"] if m.type == "tool"]
    assert ids == ["x1", "x2"]


def test_json_quebrado_tambem_recebe_resposta_e_conta_como_erro(ferramentas):
    quebrada = AIMessage(
        content="",
        invalid_tool_calls=[
            {"name": "registrar_lancamento", "args": "{debito: 4.1.2", "id": "q1", "error": "JSON inválido", "type": "invalid_tool_call"}
        ],
    )
    modelo = ModeloSimulado([quebrada, quebrada])

    r = executar_agente("x", modelo, ferramentas)

    respostas = [m for m in r["msgs"] if m.type == "tool"]
    assert [m.tool_call_id for m in respostas] == ["q1", "q1"]
    assert all(m.status == "error" for m in respostas)
    assert r["motivo"] == "erros_repetidos"


def test_falha_temporaria_que_nao_passa_vira_erro():
    @tool
    def fora_do_ar(x: str) -> str:
        """Sempre falha."""
        raise ErroTransitorio("timeout")

    m = executar_com_seguranca(chamada("fora_do_ar", {"x": "a"}, "e"), {"fora_do_ar": fora_do_ar})

    assert m.status == "error" and "3 tentativas" in m.content


def test_erro_imprevisto_nao_derruba_o_loop():
    @tool
    def quebrada(x: str) -> str:
        """Quebra com um erro que ninguém previu."""
        raise KeyError("x")

    m = executar_com_seguranca(chamada("quebrada", {"x": "a"}, "f"), {"quebrada": quebrada})

    assert m.status == "error" and "KeyError" in m.content


def test_estorno(livro, ferramentas):
    executar_com_seguranca(chamada("registrar_lancamento", LANCAR, "1"), ferramentas)

    curto = executar_com_seguranca(chamada("estornar_lancamento", {"numero": 1, "motivo": "erro"}, "2"), ferramentas)
    inexistente = executar_com_seguranca(
        chamada("estornar_lancamento", {"numero": 9, "motivo": "lançado em duplicidade"}, "3"), ferramentas
    )
    ok = executar_com_seguranca(
        chamada("estornar_lancamento", {"numero": 1, "motivo": "lançado em duplicidade"}, "4"), ferramentas
    )

    assert curto.status == "error" and "motivo" in curto.content
    assert inexistente.status == "error" and "não existe" in inexistente.content
    assert ok.status == "success" and livro.lancamentos == {}


def test_aceita_codigo_com_nome_e_mostra_valor_em_reais(livro, ferramentas):
    m = executar_com_seguranca(
        chamada("registrar_lancamento", {**LANCAR, "debito": "4.1.2 - Despesa com aluguel"}, "g"), ferramentas
    )

    assert m.status == "success"
    assert m.content == "lançamento 1 registrado: D 4.1.2 / C 1.1.2 / R$ 2.500,00"


def test_descricoes_dizem_quando_usar_cada_ferramenta(ferramentas):
    assert "NOVO" in ferramentas["registrar_lancamento"].description
    assert "JÁ registrado" in ferramentas["estornar_lancamento"].description
    schema = ferramentas["consultar_plano_de_contas"].args_schema.model_json_schema()
    assert "aluguel" in schema["properties"]["termo"]["description"]  # veio da docstring (parse_docstring)


def test_trava_recusa_resposta_final_sem_lancamento(livro, ferramentas):
    # Foi o que o Llama 3.2 3B fez de verdade: respondeu com um lançamento inventado, sem registrar nada
    modelo = ModeloSimulado(
        [
            AIMessage(content="Débito conta XXXX.0001, crédito 0100.0001."),
            AIMessage(content="", tool_calls=[chamada("registrar_lancamento", LANCAR, "1")]),
            AIMessage(content="Lançamento 1 registrado."),
        ]
    )

    r = executar_agente("x", modelo, ferramentas, validar_final=exigir_lancamento(livro))

    assert r["status"] == "concluido" and r["voltas"] == 3
    assert "resposta final recusada" in r["msgs"][3].content
    assert len(livro.lancamentos) == 1


def test_trava_para_se_o_modelo_insiste_em_inventar(livro, ferramentas):
    modelo = ModeloSimulado([AIMessage(content="Débito XXXX, crédito YYYY.") for _ in range(3)])

    r = executar_agente("x", modelo, ferramentas, validar_final=exigir_lancamento(livro))

    assert r["status"] == "interrompido" and r["motivo"] == "erros_repetidos" and r["voltas"] == 2


def test_rastro_legivel(ferramentas):
    modelo = ModeloSimulado(
        [
            AIMessage(content="", tool_calls=[chamada("consultar_plano_de_contas", {"termo": "aluguel"}, "1")]),
            AIMessage(content="Feito."),
        ]
    )

    linhas = rastro(executar_agente("x", modelo, ferramentas)["msgs"])

    assert linhas == [
        "Volta 1: consultar_plano_de_contas({'termo': 'aluguel'})",
        "  success: 4.1.2 - Despesa com aluguel",
        "Volta 2: resposta final: Feito.",
    ]
