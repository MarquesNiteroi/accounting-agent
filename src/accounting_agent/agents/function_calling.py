"""AccountingAgent 0.3: function calling (Aula 3).

A versão 0.2 decidia com um formato próprio (`Decisao`). Aqui o modelo recebe os
schemas das ferramentas e devolve `tool_calls`. O código executa cada chamada
com segurança e devolve sempre uma `ToolMessage` ligada ao id da chamada.

Baseado no exercício "Aula03_04_exercicio_AccountingAgent_0_3" do curso, com o
plano de contas do desafio do Ciclo 1.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from pydantic import ValidationError

from accounting_agent.tools.erros import ErroFerramenta, ErroTransitorio

PROMPT = """### PAPEL
Você é o AccountingAgent, assistente contábil.
### COMO ESCOLHER AS CONTAS
- Dinheiro em espécie é a conta Caixa. Pix, transferência ou depósito é a conta Bancos.
- Débito: a conta que recebe o valor (a despesa feita, o dinheiro que entrou, o direito a receber).
- Crédito: a conta de onde o valor sai (o dinheiro que saiu, a receita ganha, o direito recebido).
### REGRAS
1. Consulte o plano de contas antes de lançar e use os códigos devolvidos.
2. Nunca invente códigos: o lançamento só existe depois que registrar_lancamento confirmar.
3. Se uma ferramenta devolver ERRO, corrija o que foi apontado e tente de novo.
4. Quando terminar, responda ao usuário sem chamar ferramentas."""


def erro_como_observacao(call: Mapping[str, Any], texto: str) -> ToolMessage:
    return ToolMessage(
        content=f"ERRO: {texto}",
        tool_call_id=call.get("id") or "sem-id",
        name=call.get("name") or "desconhecida",
        status="error",
    )


def resumir_validacao(e: ValidationError) -> str:
    return "; ".join(f"campo '{'.'.join(map(str, d['loc']))}': {d['msg']}" for d in e.errors())


def executar_com_seguranca(
    call: Mapping[str, Any],
    ferramentas: Mapping[str, BaseTool],
    max_tentativas: int = 3,
    espera: float = 0.01,
) -> ToolMessage:
    """Executa uma chamada sem deixar o erro derrubar o loop: devolve SEMPRE uma ToolMessage (TODO 2)."""
    nome = call["name"]
    ferramenta = ferramentas.get(nome)
    if ferramenta is None:
        disponiveis = ", ".join(sorted(ferramentas))
        return erro_como_observacao(call, f"a ferramenta '{nome}' não existe. Use uma destas: {disponiveis}.")

    for tentativa in range(1, max_tentativas + 1):
        try:
            resultado = ferramenta.invoke(call.get("args") or {})
        except ValidationError as e:  # argumento fora do schema: o modelo pode corrigir
            return erro_como_observacao(call, f"argumentos inválidos: {resumir_validacao(e)}")
        except ErroFerramenta as e:  # falha previsível: o modelo pode corrigir
            return erro_como_observacao(call, str(e))
        except ErroTransitorio as e:  # falha temporária: só esta vale repetir
            if tentativa == max_tentativas:
                return erro_como_observacao(call, f"falha temporária depois de {max_tentativas} tentativas: {e}")
            time.sleep(espera * 2 ** (tentativa - 1))  # espera crescente: 1x, 2x, 4x...
        except Exception as e:  # imprevisto: vira observação, nunca derruba o loop
            return erro_como_observacao(call, f"erro inesperado ({type(e).__name__}): {e}")
        else:
            return ToolMessage(content=str(resultado), tool_call_id=call["id"], name=nome)
    raise AssertionError("inalcançável")  # pragma: no cover


def executar_agente(
    objetivo: str,
    modelo: Any,
    ferramentas: Mapping[str, BaseTool],
    max_iteracoes: int = 6,
    max_erros: int = 2,
    validar_final: Callable[[], str | None] | None = None,
) -> dict[str, Any]:
    """O loop com function calling e parada por erros seguidos (TODO 3).

    `validar_final` é uma trava opcional: quando o modelo responde sem chamar
    ferramentas, o código confere se o trabalho foi feito (por exemplo, se há um
    lançamento registrado). Se não foi, recusa a resposta e o loop segue.
    """
    msgs: list[BaseMessage] = [SystemMessage(PROMPT), HumanMessage(objetivo)]
    erros_seguidos = 0
    for i in range(1, max_iteracoes + 1):
        ai: AIMessage = modelo.invoke(msgs)
        msgs.append(ai)
        invalidas = getattr(ai, "invalid_tool_calls", None) or []
        if not ai.tool_calls and not invalidas:
            problema = validar_final() if validar_final else None
            if problema is None:
                return {"status": "concluido", "motivo": "resposta_final", "voltas": i, "msgs": msgs}
            msgs.append(HumanMessage(f"ERRO: resposta final recusada: {problema}"))
            erros_seguidos += 1
            if erros_seguidos >= max_erros:
                return {"status": "interrompido", "motivo": "erros_repetidos", "voltas": i, "msgs": msgs}
            continue

        houve_erro = False
        for call in ai.tool_calls:
            observacao = executar_com_seguranca(call, ferramentas)
            msgs.append(observacao)
            houve_erro = houve_erro or observacao.status == "error"
        for call in invalidas:  # JSON de argumentos quebrado: a chamada também precisa de resposta
            msgs.append(erro_como_observacao(call, f"argumentos em JSON inválido: {call.get('error')}"))
            houve_erro = True

        erros_seguidos = erros_seguidos + 1 if houve_erro else 0
        if erros_seguidos >= max_erros:
            return {"status": "interrompido", "motivo": "erros_repetidos", "voltas": i, "msgs": msgs}

    return {"status": "interrompido", "motivo": "limite_de_iteracoes", "voltas": max_iteracoes, "msgs": msgs}


def rastro(msgs: list[BaseMessage]) -> list[str]:
    """O rastro da execução em linhas legíveis: chamadas, observações e resposta final."""
    linhas: list[str] = []
    volta = 0
    for m in msgs:
        if isinstance(m, AIMessage):
            volta += 1
            for c in m.tool_calls:
                linhas.append(f"Volta {volta}: {c['name']}({c['args']})")
            for c in getattr(m, "invalid_tool_calls", None) or []:
                linhas.append(f"Volta {volta}: chamada inválida {c.get('name')}: {c.get('error')}")
            if not m.tool_calls and not getattr(m, "invalid_tool_calls", None):
                linhas.append(f"Volta {volta}: resposta final: {m.content}")
        elif isinstance(m, ToolMessage):
            linhas.append(f"  {m.status}: {m.content}")
        elif isinstance(m, HumanMessage) and str(m.content).startswith("ERRO: resposta final recusada"):
            linhas.append(f"  código: {m.content}")
    return linhas


def exigir_lancamento(livro: Any) -> Callable[[], str | None]:
    """Trava para `validar_final`: o agente só termina se houver lançamento no livro."""

    def validar() -> str | None:
        if livro.lancamentos:
            return None
        return "nenhum lançamento foi registrado. Consulte as contas e use registrar_lancamento."

    return validar
