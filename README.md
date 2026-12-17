# AccountingAgent (MeuAssistenteContábil)

Projeto integrador do curso **Engenharia de Agentes de IA em Produção** (I2A2 Brasil, Série IA para Experts).

A ideia é um agente que recebe uma operação contábil em texto livre e entrega o lançamento em partidas dobradas, construído ciclo a ciclo ao longo do curso.

**Versão atual: 0.3.** O agente usa function calling: o modelo recebe os schemas das ferramentas e pede chamadas, e o código executa cada uma com segurança. A versão 0.4, do desafio do Ciclo 1, vem depois.

| Versão | Aula | O que entrou |
| --- | --- | --- |
| 0.1 | Aula 1 | Estrutura, primeira chamada a um LLM e três experimentos |
| 0.2 | Aula 2 | Agent loop com estado, condição de término, tratamento de erro e pausa para aprovação humana |
| 0.3 | Aula 3 | Function calling com três ferramentas (consultar, registrar, estornar), execução segura com nova tentativa e trava contra resultado inventado |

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
│   ├── agents/
│   │   ├── agent_loop.py      # 0.2: estado, decisão do modelo, ações e o loop
│   │   ├── function_calling.py  # 0.3: execução segura das tool_calls e o loop
│   │   └── cli.py             # comando `uv run agente`
│   ├── tools/                 # plano de contas, ferramentas do LangChain, erros previsíveis
│   ├── skills/                # habilidades (Ciclo 2)
│   ├── primeira_chamada.py    # primeira chamada ao LLM
│   └── experimentos.py        # os três experimentos da Aula 1
├── tests/
└── docs/
    ├── experimentos.md        # registro e análise dos experimentos
    ├── agent_loop_aula2.md    # 0.2: como o loop funciona e execuções reais
    └── function_calling_aula3.md  # 0.3: ferramentas, execução segura e execuções reais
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
uv run agente "Paguei o aluguel de R$ 2.500,00 pelo banco."   # 0.3, function calling
uv run agente --versao 0.2 "Paguei o aluguel de R$ 2.500,00 pelo banco."   # o agent loop da Aula 2
uv run python -m pytest   # testes (os de integração são pulados se o Ollama não estiver rodando)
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

## Atividade da Aula 2

Exercício "AccountingAgent 0.2 (Agent Loop)", feito em [`agents/agent_loop.py`](src/accounting_agent/agents/agent_loop.py). Detalhes e execuções reais em [`docs/agent_loop_aula2.md`](docs/agent_loop_aula2.md).

- [x] TODO 1: estado (`registrar` e `repetiu_acao`)
- [x] TODO 2: condição de término (`verificar_parada`)
- [x] TODO 3: o erro da ferramenta vira observação, e o loop segue
- [x] Os seis cenários do notebook passam (`tests/test_agent_loop.py`), adaptados ao plano de contas do desafio
- [x] Desafio extra: `custo_estimado` no estado e parada por orçamento (`--max-custo`)
- [x] Agente rodado com o modelo local (Llama 3.2 3B)

## Atividade da Aula 3

Exercício "AccountingAgent 0.3", feito em [`agents/function_calling.py`](src/accounting_agent/agents/function_calling.py) e [`tools/ferramentas.py`](src/accounting_agent/tools/ferramentas.py). Detalhes e execuções reais em [`docs/function_calling_aula3.md`](docs/function_calling_aula3.md).

- [x] TODO 1: schema da ferramenta `estornar_lancamento`
- [x] TODO 2: execução segura (ferramenta inexistente, argumento inválido, falha da ferramenta e nova tentativa com espera crescente na falha temporária)
- [x] TODO 3: loop com parada por erros seguidos
- [x] Os 8 testes do notebook passam (`tests/test_function_calling.py`), mais 10 testes extras
- [x] Rodado com o modelo local: as travas funcionam, mas o Llama 3.2 3B não usa bem as ferramentas (veja o documento)

## Boas práticas adotadas

- Um ambiente virtual por projeto (`uv`, pasta `.venv`).
- Segredos fora do código: variáveis de ambiente, com o `.env` no `.gitignore`.
- Git desde o primeiro commit.
- Licença MIT.

## Nota

Desenvolvido com apoio de IA (Claude Code) como ferramenta de programação.

## Licença

[MIT](LICENSE)
