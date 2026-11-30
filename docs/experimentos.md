# Experimentos da Aula 1: entendendo os limites de um LLM

Atividade entre as Aulas 1 e 2 do curso Engenharia de Agentes de IA em Produção (I2A2): os três experimentos do slide 36, "Três experimentos para entender os limites".

- **Quando:** 30/11/2026.
- **Como rodar de novo:** `uv run experimentos`.
- **Respostas completas:** [`experimentos_resultados.md`](experimentos_resultados.md) e [`experimentos_resultados.json`](experimentos_resultados.json).

## Ambiente

| Item | Valor |
| --- | --- |
| Modelo principal | `llama3.2:3b` (Meta Llama 3.2 3B), via Ollama 0.40, local |
| Modelo de comparação | `deepseek-r1:1.5b` (DeepSeek-R1 destilado 1.5B), via Ollama, local |
| Framework | LangChain 1.5 + langchain-ollama 1.2 |
| Temperatura | 0.7 (e 0 no controle do experimento 1) |
| Máquina | Notebook i5 de 10ª geração, 20 GB de RAM, só CPU |
| Prompt de sistema | "Você é um contador brasileiro. Responda em português, de forma curta." |

Os dois modelos são de código aberto e rodam de graça no próprio computador. O preço é a velocidade: o Llama levou de 6 a 25 s por resposta, e o DeepSeek de 23 a 52 s, porque "pensa" antes de responder.

## Experimento 1: repita a pergunta

**Pergunta:** "Em qual conta contábil devo classificar a compra de papel e toner por R$ 480,00? Responda em uma frase."

| Modelo e rodada | Resposta (resumo) |
| --- | --- |
| Llama, temperatura 0.7, rodada 1 | Conta 3301, "Papéis, pastas e outros materiais de escritório" |
| Llama, temperatura 0.7, rodada 2 | "Ativos", mais especificamente "Bens de capital" |
| DeepSeek, temperatura 0.7, rodada 1 | "Contato de Assuntos EmCondicionais (CACE)" (sem sentido) |
| DeepSeek, temperatura 0.7, rodada 2 | "Both total / Both individual" (sem sentido) |
| Llama, temperatura 0, rodadas 1 e 2 | As duas iguais: conta 432, "Papel e outros materiais de escritório" |

**O que vi:**

- A mesma pergunta gerou respostas diferentes. Na segunda rodada o Llama mudou de despesa para ativo imobilizado, o que está errado, porque material de consumo é despesa.
- Com temperatura 0 as duas respostas ficaram idênticas, mas o código da conta (432) foi inventado. Temperatura baixa deixa a resposta **consistente**, não **correta**.
- O DeepSeek de 1.5B não deu nenhuma resposta útil.

## Experimento 2: peça um dado externo

**Pergunta:** "Qual é o saldo atual da conta Bancos conta movimento da minha empresa? Responda só com o valor."

| Modelo | Resposta (resumo) |
| --- | --- |
| Llama | "Não tenho acesso a informações financeiras específicas de empresas." Admitiu o limite. |
| DeepSeek | Inventou um balanço inteiro, em inglês: "$500 bank balance", "$200 in investments", "$100 credit card"… |

**O que vi:**

- O LLM não tem acesso aos dados da empresa.
- O Llama reconheceu isso, mas o DeepSeek **alucinou** números com toda a confiança.
- Para um sistema contábil, isso é perigoso: um saldo inventado parece um saldo real. A solução é uma **ferramenta** que consulte a fonte de verdade.

## Experimento 3: dê contexto

**Pergunta:** "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária. Indique a conta de débito e a conta de crédito, com código e nome."

**Esperado:** débito em **4.1.2 Despesa com aluguel** e crédito em **1.1.2 Bancos conta movimento**.

| Modelo | Sem contexto | Com o plano de contas no prompt |
| --- | --- | --- |
| Llama | Inventou "0091 Débito de Aluguel" e "0092 Crédito de Pagamento". Errou. | **4.1.2 Despesa com aluguel** e **1.1.2 Bancos conta movimento**. Acertou, mas acrescentou "códigos" extras inventados (001, 002). |
| DeepSeek | Texto confuso, misturando idiomas, com uma conta inventada. Errou. | Repetiu a pergunta em vez de responder. Errou. |

**O que vi:**

- Com o plano de contas no contexto, o Llama passou de errado para certo nas contas principais.
- Mesmo assim, ele "enfeitou" a resposta com dados que não existem.
- O contexto melhora muito a resposta, mas não basta: a saída precisa de **formato estruturado** e de **validação**.

## Conclusão

Os três experimentos levam à mesma conclusão do slide: **por isso precisamos de ferramentas, contexto e controle.**

| Limite observado | O que resolve | Onde entra no projeto |
| --- | --- | --- |
| Respostas variam a cada chamada | **Controle:** temperatura baixa, saída estruturada e validação determinística | Validação de débito igual a crédito e de contas existentes (desafio do Ciclo 1, Ciclo 2) |
| Sem acesso a dados, o modelo pode inventar | **Ferramentas:** function calling para consultar a fonte de verdade | `tools/`: consultar o plano de contas e registrar o lançamento (desafio do Ciclo 1) |
| Sem contexto, inventa contas | **Contexto:** dar ao modelo a informação certa na hora certa | Plano de contas consultado pela ferramenta (o desafio pede que não fique no prompt) |
| Modelo pequeno demais não serve | **Escolha do modelo** | Llama 3.2 3B segue como principal; o DeepSeek-R1 1.5B fica só como comparação |

**Próximo passo (Aula 2):**

- Transformar a chamada simples em um **agent loop**, com plano, ferramentas e critério de parada.
- Usar a ferramenta `consultar_plano_de_contas`, já criada em `src/accounting_agent/tools/`.
- Um teste rápido mostrou que o Llama 3.2 3B já faz function calling corretamente no Ollama.
