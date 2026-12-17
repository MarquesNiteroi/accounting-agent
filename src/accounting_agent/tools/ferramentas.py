"""Ferramentas do AccountingAgent 0.3 no formato do LangChain (function calling).

O modelo recebe o nome, a descrição e o schema de cada ferramenta e devolve
`tool_calls`. Quem executa é o código (agents/function_calling.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel, Field

from accounting_agent.tools.erros import ErroFerramenta
from accounting_agent.tools.plano_de_contas import buscar_contas, conta_existe, extrair_codigo


@dataclass
class Livro:
    """Livro de lançamentos em memória: número do lançamento -> dados."""

    lancamentos: dict[int, dict[str, Any]] = field(default_factory=dict)
    proximo: int = 1

    def registrar(self, dados: dict[str, Any]) -> int:
        numero = self.proximo
        self.proximo += 1
        self.lancamentos[numero] = dados
        return numero


class LancamentoArgs(BaseModel):
    debito: str = Field(description="Código da conta debitada, como '4.1.2'.")
    credito: str = Field(description="Código da conta creditada, como '1.1.2'.")
    valor: float = Field(gt=0, description="Valor em reais, maior que zero.")
    historico: str = Field(description="Texto curto explicando a operação.")


class EstornoArgs(BaseModel):
    """Argumentos do estorno (TODO 1)."""

    numero: int = Field(
        gt=0,
        description="Número do lançamento a desfazer, o mesmo que registrar_lancamento devolveu (por exemplo, 1).",
    )
    motivo: str = Field(
        min_length=5,
        description="Por que o lançamento está sendo desfeito, em uma frase curta.",
    )


def reais(valor: float) -> str:
    """1234.5 -> "R$ 1.234,50"."""
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def criar_ferramentas(livro: Livro) -> dict[str, BaseTool]:
    """As três ferramentas do agente, ligadas a um livro de lançamentos."""

    @tool(parse_docstring=True)
    def consultar_plano_de_contas(termo: str) -> str:
        """Busca contas contábeis pelo nome e devolve os códigos.

        Args:
            termo: Parte do nome da conta, por exemplo 'aluguel' ou 'banco'.
        """
        achados = buscar_contas(termo)
        if not achados:
            raise ErroFerramenta(f"nenhuma conta encontrada para '{termo}'. Tente outro termo.")
        return "; ".join(f"{c['codigo']} - {c['conta']}" for c in achados)

    @tool(args_schema=LancamentoArgs)
    def registrar_lancamento(debito: str, credito: str, valor: float, historico: str) -> str:
        """Cria um NOVO lançamento em partidas dobradas, com códigos do plano de contas."""
        debito, credito = extrair_codigo(debito), extrair_codigo(credito)
        for conta in (debito, credito):
            if not conta_existe(conta):
                raise ErroFerramenta(f"conta inexistente: {conta}. Consulte o plano de contas.")
        if debito == credito:
            raise ErroFerramenta(
                "débito e crédito precisam ser contas diferentes. Consulte a conta da outra ponta."
            )
        dados = {"debito": debito, "credito": credito, "valor": valor, "historico": historico}
        numero = livro.registrar(dados)
        return f"lançamento {numero} registrado: D {debito} / C {credito} / {reais(valor)}"

    @tool(args_schema=EstornoArgs)
    def estornar_lancamento(numero: int, motivo: str) -> str:
        """Desfaz um lançamento JÁ registrado, pelo número que registrar_lancamento devolveu.

        Use só quando o usuário pedir para cancelar ou corrigir um lançamento que já existe.
        Para lançar uma operação nova, use registrar_lancamento.
        """
        if numero not in livro.lancamentos:
            raise ErroFerramenta(f"lançamento {numero} não existe.")
        livro.lancamentos.pop(numero)
        return f"lançamento {numero} estornado: {motivo}"

    return {t.name: t for t in (consultar_plano_de_contas, registrar_lancamento, estornar_lancamento)}
