"""Plano de contas simplificado do desafio do Ciclo 1.

No desafio, o agente deve consultar o plano por meio de uma ferramenta
(function calling), e não tê-lo copiado no prompt. Por isso ele mora aqui,
como dado, e não dentro de nenhum texto de prompt.
"""

PLANO_DE_CONTAS: list[dict[str, str]] = [
    {"codigo": "1.1.1", "conta": "Caixa", "grupo": "Ativo"},
    {"codigo": "1.1.2", "conta": "Bancos conta movimento", "grupo": "Ativo"},
    {"codigo": "1.1.3", "conta": "Clientes (duplicatas a receber)", "grupo": "Ativo"},
    {"codigo": "2.1.1", "conta": "Fornecedores", "grupo": "Passivo"},
    {"codigo": "3.1.1", "conta": "Receita de serviços", "grupo": "Receita"},
    {"codigo": "4.1.1", "conta": "Despesa com material de escritório", "grupo": "Despesa"},
    {"codigo": "4.1.2", "conta": "Despesa com aluguel", "grupo": "Despesa"},
]


def consultar_plano_de_contas(grupo: str | None = None) -> list[dict[str, str]]:
    """Retorna as contas do plano, opcionalmente filtradas pelo grupo (Ativo, Passivo, Receita, Despesa)."""
    if not grupo:
        return list(PLANO_DE_CONTAS)
    alvo = grupo.strip().lower()
    return [c for c in PLANO_DE_CONTAS if c["grupo"].lower() == alvo]


def plano_como_texto() -> str:
    """Plano em texto, uma conta por linha (usado no experimento 3 para dar contexto ao LLM)."""
    return "\n".join(f"{c['codigo']} - {c['conta']} ({c['grupo']})" for c in PLANO_DE_CONTAS)
