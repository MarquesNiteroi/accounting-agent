# AccountingAgent (MeuAssistenteContábil)

Projeto integrador do curso **Engenharia de Agentes de IA em Produção** (I2A2 Brasil, Série IA para Experts).

A ideia é um agente que recebe uma operação contábil em texto livre e entrega o lançamento em partidas dobradas, construído ciclo a ciclo ao longo do curso.

**Versão atual: 0.1.** Tem a estrutura inicial, a primeira chamada a um LLM e os três experimentos da Aula 1. A versão 0.4, do desafio do Ciclo 1, vem depois.

## Qual LLM é usado

Um modelo de código aberto rodando no próprio computador, pelo [Ollama](https://ollama.com). Não tem custo e não precisa de chave de API.

| Papel | Modelo |
| --- | --- |
| Principal | `llama3.2:3b` (Meta Llama 3.2, 3B) |
| Comparação nos experimentos | `deepseek-r1:1.5b` (DeepSeek-R1 destilado, 1.5B) |

Para usar o GPT da OpenAI, como nos slides do curso, siga estes passos:
1. Instale o extra com `uv sync --extra openai`.
2. No `.env`, defina `LLM_PROVIDER=openai` e `LLM_MODEL` com o modelo desejado.
3. Também no `.env`, preencha `OPENAI_API_KEY`.

## Estrutura

```
accounting-agent/
├── pyproject.toml
├── README.md
├── .env.example
├── src/accounting_agent/
│   ├── config.py              # configurações lidas do .env
│   ├── llm/                   # fábrica do LLM (get_llm)
│   ├── agents/                # agentes (agent loop do desafio do Ciclo 1)
│   ├── tools/                 # ferramentas (plano de contas)
│   ├── skills/                # habilidades (Ciclo 2)
│   ├── primeira_chamada.py    # primeira chamada ao LLM
│   └── experimentos.py        # os três experimentos da Aula 1
├── tests/
└── docs/
    └── experimentos.md        # registro e análise dos experimentos
```

## Como rodar

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e [Ollama](https://ollama.com).

```bash
ollama pull llama3.2:3b
ollama pull deepseek-r1:1.5b

cp .env.example .env      # no Windows: copy .env.example .env
uv sync

uv run primeira-chamada   # primeira chamada ao LLM
uv run experimentos       # roda os três experimentos e grava docs/experimentos_resultados.*
uv run python -m pytest   # testes (o de integração é pulado se o Ollama não estiver rodando)
```

## Atividade da Aula 1

- [x] Repositório no GitHub com a estrutura do projeto (slide 37)
- [x] Primeira chamada a um LLM dentro do projeto (`uv run primeira-chamada`)
- [x] Três experimentos registrados em [`docs/experimentos.md`](docs/experimentos.md)

Resumo dos experimentos:

- A mesma pergunta gera respostas diferentes.
- Sem acesso aos dados, o modelo pode inventar números.
- Com o plano de contas no contexto, o Llama acertou o lançamento: débito 4.1.2 e crédito 1.1.2.

Ou seja, um agente precisa de ferramentas, contexto e controle.

## Boas práticas adotadas

- Um ambiente virtual por projeto (`uv`, pasta `.venv`).
- Segredos fora do código: variáveis de ambiente, com o `.env` no `.gitignore`.
- Git desde o primeiro commit.
- Licença MIT.

## Nota

Desenvolvido com apoio de IA (Claude Code) como ferramenta de programação.

## Licença

[MIT](LICENSE)
