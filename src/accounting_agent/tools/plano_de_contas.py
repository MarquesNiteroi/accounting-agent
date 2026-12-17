"""Plano de contas simplificado do desafio do Ciclo 1.

No desafio, o agente deve consultar o plano por meio de uma ferramenta
(function calling), e não tê-lo copiado no prompt. Por isso ele mora aqui,
como dado, e não dentro de nenhum texto de prompt.
"""

import re
import unicodedata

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


def normalizar(texto: str) -> str:
    """Minúsculas e sem acento, para comparar nomes de contas ("Escritório" == "escritorio")."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower().strip()


def _palavras(texto: str) -> list[str]:
    """Palavras de 4 letras ou mais, sem o plural simples ("despesas" vira "despesa")."""
    palavras = [p for p in re.findall(r"[a-z0-9]+", normalizar(texto)) if len(p) >= 4]
    return [p[:-1] if p.endswith("s") and len(p) > 4 else p for p in palavras]


def buscar_contas(termo: str) -> list[dict[str, str]]:
    """Contas cujo nome contém o termo (ou cujo código é o termo), sem diferenciar acentos.

    Se o termo inteiro não aparece em nenhum nome, tenta palavra por palavra, sem
    plural. Assim "despesas" acha as contas "Despesa com ...", em vez de travar o agente.
    """
    alvo = normalizar(termo or "")
    if not alvo:
        return []
    exatas = [c for c in PLANO_DE_CONTAS if alvo in normalizar(c["conta"]) or alvo == c["codigo"]]
    if exatas:
        return exatas
    palavras = _palavras(alvo)
    return [c for c in PLANO_DE_CONTAS if any(p in normalizar(c["conta"]) for p in palavras)]


def conta_existe(codigo: str | None) -> bool:
    """True se o código está no plano de contas."""
    return any(c["codigo"] == codigo for c in PLANO_DE_CONTAS)


_CODIGO = re.compile(r"\s*(\d+(?:\.\d+)+)")


def extrair_codigo(texto: str | None) -> str | None:
    """Poka-yoke: aceita "4.1.2 - Despesa com aluguel" e fica só com o código "4.1.2"."""
    if texto is None:
        return None
    achou = _CODIGO.match(texto)
    return achou.group(1) if achou else texto.strip()
