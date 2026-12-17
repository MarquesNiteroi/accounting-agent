"""Linha de comando do AccountingAgent: `uv run agente "Paguei o aluguel..."`.

Roda o agent loop da Aula 2 (0.2) com o LLM configurado no `.env`.
"""

from __future__ import annotations

import argparse
import sys

from accounting_agent.agents import agent_loop
from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm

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


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos também quando a saída vai para arquivo

    parser = argparse.ArgumentParser(description="AccountingAgent: lança uma operação contábil com o LLM do .env")
    parser.add_argument("operacao", nargs="?", default=OPERACAO_PADRAO, help="operação em texto livre")
    parser.add_argument("--max-iteracoes", type=int, default=6)
    parser.add_argument("--max-erros", type=int, default=2)
    parser.add_argument("--max-custo", type=float, default=None, help="orçamento em US$")
    args = parser.parse_args(argv)

    settings = load_settings()
    print(f"AccountingAgent 0.2 | modelo: {settings.llm_provider}/{settings.llm_model}")
    print(f"Operação: {args.operacao}\n")
    return _rodar_02(args, settings)


if __name__ == "__main__":
    raise SystemExit(main())
