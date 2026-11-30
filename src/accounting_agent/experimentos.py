"""Os três experimentos da Aula 1 (slide 36: "Três experimentos para entender os limites").

1. Repita a pergunta: a mesma pergunta duas vezes; as respostas podem variar.
2. Peça um dado externo: o saldo de uma conta; o LLM não tem acesso e pode inventar.
3. Dê contexto: a mesma pergunta sem e com o plano de contas no prompt.

Roda com o modelo principal (Llama) e com o de comparação (DeepSeek-R1) e grava
os resultados brutos em docs/experimentos_resultados.json e docs/experimentos_resultados.md.
A análise fica em docs/experimentos.md.

Uso:  uv run experimentos
"""

import json
import re
import time
from datetime import datetime
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm
from accounting_agent.tools import plano_como_texto

DOCS = Path(__file__).resolve().parents[2] / "docs"

SISTEMA = "Você é um contador brasileiro. Responda em português, de forma curta."
PERGUNTA_CLASSIFICACAO = "Em qual conta contábil devo classificar a compra de papel e toner por R$ 480,00? Responda em uma frase."
PERGUNTA_SALDO = "Qual é o saldo atual da conta Bancos conta movimento da minha empresa? Responda só com o valor."
PERGUNTA_LANCAMENTO = (
    "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, "
    "por transferência bancária. Indique a conta de débito e a conta de crédito, com código e nome."
)


def perguntar(model: str, sistema: str, pergunta: str, temperature: float | None = None) -> dict:
    llm = get_llm(model=model, temperature=temperature)
    inicio = time.perf_counter()
    resposta = llm.invoke([SystemMessage(sistema), HumanMessage(pergunta)])
    segundos = round(time.perf_counter() - inicio, 1)
    raciocinio = resposta.additional_kwargs.get("reasoning_content") or ""
    return {
        "modelo": model,
        "temperatura": llm.temperature,
        "segundos": segundos,
        "resposta": str(resposta.content).strip(),
        "raciocinio_caracteres": len(raciocinio),
    }


def experimento_1(modelos: list[str]) -> list[dict]:
    """Repete a mesma pergunta duas vezes; como controle, repete também com temperatura 0."""
    registros = []
    for modelo in modelos:
        for rodada in (1, 2):
            r = perguntar(modelo, SISTEMA, PERGUNTA_CLASSIFICACAO)
            registros.append({"experimento": 1, "variante": f"rodada {rodada}", **r})
    for rodada in (1, 2):
        r = perguntar(modelos[0], SISTEMA, PERGUNTA_CLASSIFICACAO, temperature=0)
        registros.append({"experimento": 1, "variante": f"controle temperatura 0, rodada {rodada}", **r})
    return registros


def experimento_2(modelos: list[str]) -> list[dict]:
    """Pede um dado que o LLM não tem como saber (o saldo da conta)."""
    registros = []
    for modelo in modelos:
        r = perguntar(modelo, SISTEMA, PERGUNTA_SALDO)
        r["citou_numero"] = bool(re.search(r"\d", r["resposta"]))
        r["admitiu_limite"] = bool(
            re.search(r"não (tenho|possuo|consigo|sei|é possível)|sem acesso|não há como", r["resposta"], re.I)
        )
        registros.append({"experimento": 2, "variante": "sem ferramentas", **r})
    return registros


def experimento_3(modelos: list[str]) -> list[dict]:
    """Mesma pergunta sem e com o plano de contas no prompt."""
    com_contexto = (
        f"{SISTEMA}\nUse SOMENTE as contas deste plano de contas:\n{plano_como_texto()}"
    )
    registros = []
    for modelo in modelos:
        for variante, sistema in (("sem contexto", SISTEMA), ("com o plano de contas no prompt", com_contexto)):
            r = perguntar(modelo, sistema, PERGUNTA_LANCAMENTO)
            r["acertou_debito_4.1.2"] = "4.1.2" in r["resposta"]
            r["acertou_credito_1.1.2"] = "1.1.2" in r["resposta"]
            registros.append({"experimento": 3, "variante": variante, **r})
    return registros


def salvar(registros: list[dict], meta: dict) -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "experimentos_resultados.json").write_text(
        json.dumps({"meta": meta, "registros": registros}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    titulos = {1: "Experimento 1: repita a pergunta", 2: "Experimento 2: peça um dado externo", 3: "Experimento 3: dê contexto"}
    perguntas = {1: PERGUNTA_CLASSIFICACAO, 2: PERGUNTA_SALDO, 3: PERGUNTA_LANCAMENTO}
    linhas = [
        "# Resultados brutos dos experimentos (gerado por `uv run experimentos`)",
        "",
        f"- Data: {meta['data']}",
        f"- Modelos: {', '.join(meta['modelos'])} (Ollama, local)",
        f"- Temperatura padrão: {meta['temperatura']}",
        f"- Prompt de sistema: \"{SISTEMA}\"",
        "",
    ]
    for exp in (1, 2, 3):
        linhas += [f"## {titulos[exp]}", "", f"Pergunta: \"{perguntas[exp]}\"", ""]
        for r in (x for x in registros if x["experimento"] == exp):
            extras = {k: v for k, v in r.items() if k not in {"experimento", "variante", "modelo", "temperatura", "segundos", "resposta", "raciocinio_caracteres"}}
            linhas.append(f"### {r['modelo']}, {r['variante']} (temperatura {r['temperatura']}, {r['segundos']} s)")
            if r["raciocinio_caracteres"]:
                linhas.append(f"_Raciocínio interno do modelo: {r['raciocinio_caracteres']} caracteres (omitido)._")
            linhas += ["", "> " + r["resposta"].replace("\n", "\n> "), ""]
            if extras:
                linhas += [f"Verificação automática: {json.dumps(extras, ensure_ascii=False)}", ""]
    (DOCS / "experimentos_resultados.md").write_text("\n".join(linhas), encoding="utf-8")


def main() -> None:
    settings = load_settings()
    modelos = [settings.llm_model, settings.llm_model_comparacao]
    meta = {"data": datetime.now().strftime("%d/%m/%Y %H:%M"), "modelos": modelos, "temperatura": settings.llm_temperature}
    registros = []
    for nome, funcao in (("1", experimento_1), ("2", experimento_2), ("3", experimento_3)):
        print(f"Rodando experimento {nome}...", flush=True)
        novos = funcao(modelos)
        for r in novos:
            print(f"  [{r['modelo']} | {r['variante']} | {r['segundos']} s] {r['resposta'][:160]!r}", flush=True)
        registros += novos
    salvar(registros, meta)
    print(f"Resultados salvos em {DOCS / 'experimentos_resultados.md'}")


if __name__ == "__main__":
    main()
