# AccountingAgent 0.3: function calling (Aula 3)

Exercício "AccountingAgent 0.3" da Aula 3 do curso Engenharia de Agentes de IA em Produção (I2A2), notebook `Aula03_04_exercicio_AccountingAgent_0_3`.

- **Quando:** 16/12/2026.
- **Código:**
  - [`agents/function_calling.py`](../src/accounting_agent/agents/function_calling.py): a execução segura e o loop.
  - [`tools/ferramentas.py`](../src/accounting_agent/tools/ferramentas.py): as ferramentas e os schemas.
- **Como rodar:** `uv run agente "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."` A 0.3 é o padrão; a 0.2 continua disponível com `--versao 0.2`.
- **Testes:** `uv run python -m pytest`. O modelo é simulado e nenhum teste chama o LLM.

## O que mudou da 0.2 para a 0.3

Na 0.2, o modelo respondia num formato próprio (`Decisao`), e o código lia o campo `acao`. Na 0.3, o modelo recebe o nome, a descrição e o schema de cada ferramenta e devolve `tool_calls`, que é o formato padrão de function calling. O código continua sendo quem executa. Cada chamada recebe uma `ToolMessage` ligada ao seu id, inclusive quando dá erro.

## Ferramentas

| Ferramenta | Entrada | Saída | Observação |
| --- | --- | --- | --- |
| `consultar_plano_de_contas` | `termo` | "4.1.2 - Despesa com aluguel" | Só leitura. A descrição do argumento vem da docstring (`parse_docstring=True`). |
| `registrar_lancamento` | `debito`, `credito`, `valor` (> 0), `historico` | "lançamento 1 registrado: D 4.1.2 / C 1.1.2 / R$ 2.500,00" | Escrita: cria um NOVO lançamento. O schema Pydantic recusa valor ≤ 0 antes de executar. |
| `estornar_lancamento` | `numero` (> 0), `motivo` (5+ caracteres) | "lançamento 1 estornado: ..." | Escrita: desfaz um lançamento JÁ registrado (TODO 1). |

As descrições de "registrar" e "estornar" dizem quando usar cada uma, para o modelo não confundir as duas.

## Os três TODOs

| TODO | O que foi feito |
| --- | --- |
| 1. Schema | `EstornoArgs`: `numero` inteiro maior que zero e `motivo` com ao menos 5 caracteres, os dois com descrição. A docstring diz quando usar a ferramenta. |
| 2. Execução segura | `executar_com_seguranca` devolve sempre uma `ToolMessage`. Trata ferramenta inexistente (lista as disponíveis), argumento fora do schema (resume o erro do Pydantic), falha previsível da ferramenta e falha temporária (repete até 3 vezes, com espera crescente: 1x, 2x, 4x). Um erro imprevisto também vira observação. |
| 3. Loop | Executa cada chamada, guarda as respostas e conta as voltas com erro seguidas. Para com `erros_repetidos` ao chegar no limite, ou com `limite_de_iteracoes`. |

## Além do notebook

- **Chamada com JSON quebrado também recebe resposta.** Se o modelo gera argumentos inválidos, o LangChain põe a chamada em `invalid_tool_calls`. O loop responde a ela com erro, ligado ao mesmo id. Sem essa resposta, a API pode recusar a conversa.
- **Trava contra resultado inventado (`validar_final`).** No loop do notebook, qualquer resposta em texto encerra como concluído. Na execução real, o modelo respondeu com um lançamento inventado, com códigos falsos e sem registrar nada. Agora o código confere se há lançamento no livro antes de aceitar o fim. Se não houver, recusa a resposta e o loop segue. É o requisito do desafio: tratar falhas "sem inventar resultado".
- **Código aceito com o nome junto e valor em reais**, como na 0.2.

## Testes

Os 8 testes do notebook passam, com as contas do plano do desafio (`tests/test_function_calling.py`). Mais 10 testes cobrem:
- resposta para cada chamada, com o mesmo id;
- JSON quebrado;
- falha temporária que não passa;
- erro imprevisto;
- estorno;
- código aceito com o nome junto;
- descrições das ferramentas;
- a trava contra resultado inventado;
- o rastro da execução.

## Rodando com o modelo local

Operação A do desafio, com o `llama3.2:3b` pelo Ollama, temperatura 0, 400 tokens por resposta e só CPU (cerca de 70 s por execução).

**Execução 1, sem a trava:**

```
Volta 1: registrar_lancamento({'valor': 2500, 'historico': 'Pagamento do aluguel ...', 'debito': 'consultar_plano_de_contas', 'credito': 'consultar_plano_de_contas'})
  error: ERRO: conta inexistente: consultar_plano_de_contas. Consulte o plano de contas.
Volta 2: resposta final: ... Débito: Conta de Aluguel do Escritório (código: XXXX.0001) ... Crédito: Conta Bancos (código: 0100.0001) ...
Status: concluido | motivo: resposta_final | voltas: 2
Nenhum lançamento registrado.
```

O loop do notebook deu "concluido", mas o lançamento da resposta era inventado e nada foi registrado.

**Execução 2, com a trava:**

```
Volta 1: registrar_lancamento({... 'debito': 'consultar_plano_de_contas', 'termo': 'aluguel', 'credito': 'consultar_plano_de_contas'})
  error: ERRO: conta inexistente: consultar_plano_de_contas. Consulte o plano de contas.
Volta 2: resposta final: ... Conta de Caixa (Caixa): R$ 2.500,00 (entrada) ...
  código: ERRO: resposta final recusada: nenhum lançamento foi registrado. Consulte as contas e use registrar_lancamento.
Status: interrompido | motivo: erros_repetidos | voltas: 2
Nenhum lançamento registrado.
```

**O que vi:**

- As travas funcionaram: o erro da ferramenta voltou como observação, a resposta inventada foi recusada e o loop parou de forma controlada, sem registrar nada falso.
- O Llama 3.2 3B não sabe usar function calling nesta tarefa. Ele foi direto para `registrar_lancamento`, nunca chamou `consultar_plano_de_contas` e passou o nome da ferramenta no lugar do código da conta (chegou a pôr `termo` dentro dos argumentos do registro).
- Na 0.2, o mesmo modelo foi melhor com o formato próprio, porque o campo `acao` e o exemplo no prompt guiavam cada passo. Function calling depende mais da capacidade do modelo.
- Para a 0.3 concluir o lançamento, e para o desafio, que exige rodar de verdade, falta um modelo com function calling melhor: um modelo de 7 a 8B no Ollama (precisa de mais memória livre) ou um modelo na nuvem, como o GPT do curso, Gemini ou um modelo pelo OpenRouter (precisa de chave).
