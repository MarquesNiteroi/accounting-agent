"""Linha de comando do AccountingAgent: `uv run agente "Paguei o aluguel..."`.

`--versao 0.3` (padrão) usa function calling; `--versao 0.2` usa o agent loop da Aula 2.
"""

from __future__ import annotations

import argparse
import sys

from accounting_agent.agents import agent_loop, function_calling
from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm
from accounting_agent.tools import Livro, criar_ferramentas, reais

OPERACAO_PADRAO = "Paguei o aluguel de R$ 2.500,00 pelo banco."


def _rodar_02(args, settings) -> int:
    llm = get_llm(temperature=0, settings=settings, max_tokens=400)
    decisor = agent_loop.criar_decisor_llm(
        llm, settings.llm_preco_entrada_por_milhao, settings.llm_preco_saida_por_milhao
    )
    estado = agent_loop.executar_agente(
        args.operacao,
        decisor,
        max_iteracoes=args.max_iteracoes,
        max_erros=args.max_erros,
        max_custo=args.max_custo,
    )
    return 0 if estado.status == "concluido" else 1


def _rodar_03(args, settings) -> int:
    livro = Livro()
    ferramentas = criar_ferramentas(livro)
    modelo = get_llm(temperature=0, settings=settings, max_tokens=400).bind_tools(list(ferramentas.values()))
    r = function_calling.executar_agente(
        args.operacao,
        modelo,
        ferramentas,
        max_iteracoes=args.max_iteracoes,
        max_erros=args.max_erros,
        validar_final=function_calling.exigir_lancamento(livro),
    )
    print("\n".join(function_calling.rastro(r["msgs"])))
    print(f"\nStatus: {r['status']} | motivo: {r['motivo']} | voltas: {r['voltas']}")
    for numero, l in livro.lancamentos.items():
        print(f"Lançamento {numero}: D {l['debito']} / C {l['credito']} / {reais(l['valor'])} / {l['historico']}")
    if not livro.lancamentos:
        print("Nenhum lançamento registrado.")
    return 0 if r["status"] == "concluido" else 1


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos também quando a saída vai para arquivo

    parser = argparse.ArgumentParser(description="AccountingAgent: lança uma operação contábil com o LLM do .env")
    parser.add_argument("operacao", nargs="?", default=OPERACAO_PADRAO, help="operação em texto livre")
    parser.add_argument("--versao", choices=["0.2", "0.3"], default="0.3")
    parser.add_argument("--max-iteracoes", type=int, default=6)
    parser.add_argument("--max-erros", type=int, default=2)
    parser.add_argument("--max-custo", type=float, default=None, help="orçamento em US$ (só na 0.2)")
    args = parser.parse_args(argv)

    settings = load_settings()
    print(f"AccountingAgent {args.versao} | modelo: {settings.llm_provider}/{settings.llm_model}")
    print(f"Operação: {args.operacao}\n")
    return _rodar_03(args, settings) if args.versao == "0.3" else _rodar_02(args, settings)


if __name__ == "__main__":
    raise SystemExit(main())
