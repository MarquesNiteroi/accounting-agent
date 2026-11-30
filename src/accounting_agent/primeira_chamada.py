"""Primeira chamada a um LLM dentro do projeto (atividade da Aula 1).

Mesmo exemplo do slide 35 ("Mão na massa 1"), com prompt e cadeia do LangChain,
mas usando o modelo configurado no .env em vez do Colab.

Uso:  uv run primeira-chamada
"""

import time

from langchain_core.prompts import ChatPromptTemplate

from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm


def main() -> None:
    settings = load_settings()
    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "Você é um contador."),
            ("human", "Classifique: {descricao}"),
        ]
    )
    chain = prompt | llm

    inicio = time.perf_counter()
    resposta = chain.invoke({"descricao": "papel e toner, R$ 480"})
    segundos = time.perf_counter() - inicio

    print(f"Modelo: {settings.llm_model} ({settings.llm_provider}) | {segundos:.1f} s")
    print("Resposta:")
    print(resposta.content)


if __name__ == "__main__":
    main()
