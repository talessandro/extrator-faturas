# Regras de Negócio — Extrator de faturas

> Projeto pessoal. Fonte: `docs/original/briefing-inicial.md`, HANDOFF.md e brainstorm de 2026-12-16.

**TL;DR:** o extrator lê uma fatura em PDF, tenta extrair 8 campos obrigatórios com o modelo principal, valida por regra e só então chama o modelo reserva; devolve JSON com campos, status, custo e latência. Campo sensível é `valor_total`; falha do reserva é falha explícita.

## Histórico de Versões

| Versão | Data | Mudança |
|---|---|---|
| v1 | 2026-12-16 | Baseline |

## Contexto

Projeto pessoal para aprender Python/FastAPI na prática, com prova real de uso: extrair campos de faturas com LLM, medir acerto, custo e latência por documento e trocar o provedor por flag. Roda local primeiro e depois na AWS pessoal.

## Objetivos e Não-Objetivos

**Objetivos**
- Extrair os 8 campos de uma fatura PDF e devolver JSON com campos, status, custo e latência.
- Trocar o provedor do modelo por `LLM_PROVIDER=claude|deepseek`, com modelo principal e reserva configuráveis.
- Validar a extração por regra e usar o modelo reserva só quando a validação falha.
- Medir acerto, custo e latência de cada modelo no mesmo conjunto de faturas e escolher o par principal/reserva pela medição.
- Rodar na AWS pessoal com Pulumi, Lambda (Mangum, Function URL), S3, DynamoDB, SSM e AWS Budgets, com deploy por GitHub Actions via OIDC.

**Não-Objetivos (v1)**
- Nenhum código, dado, documento, conta ou ferramenta da Lemon; faturas são sintéticas.
- Sem autenticação de usuários no endpoint.
- Sem interface gráfica; a entrada é o PDF via HTTP e a saída é JSON.

## Glossário

- **Fatura:** documento PDF sintético de cobrança do qual se extraem os campos.
- **Campo:** dado extraído de uma fatura (um dos 8 abaixo).
- **Campo sensível:** campo cuja extração errada tem custo alto; no v1, `valor_total`.
- **Extração:** execução do pipeline sobre uma fatura, com resultado, status, custo e latência.
- **Modelo principal:** modelo barato que tenta a extração primeiro.
- **Modelo reserva:** modelo forte, usado só quando a validação do principal falha.
- **Provedor:** serviço de modelo (Claude ou DeepSeek), escolhido por `LLM_PROVIDER`.
- **Gabarito:** valores corretos de uma fatura sintética, usados para medir acerto.
- **Eval:** rodada que compara modelos sobre o mesmo conjunto de faturas com gabarito.
- **Normalização:** ajuste de formato antes de comparar com o gabarito (trim, caixa, espaços internos colapsados, data ISO, valor em centavos, CNPJ só com dígitos).

## Princípios

1. Nada da Lemon: só dados sintéticos e código do zero.
2. Medir antes de mudar: custo, latência e acerto por documento decidem a troca.
3. Segredo nunca em arquivo; na AWS, SSM Parameter Store; GitHub na AWS só por OIDC.
4. Infraestrutura como código, sem passo manual além do bootstrap documentado.
5. Uma fase por PR, terminando numa decisão humana.

## Usuários

- **Thiago (operador local):** envia um PDF e confere o JSON; roda o eval para escolher modelos.
- **Cliente HTTP (local ou Function URL):** envia o PDF e recebe o resultado da extração.

## Casos de Uso

- **CU-01 Extrair fatura:** o usuário envia um PDF de fatura e recebe JSON com os 8 campos, status, custo e latência.
- **CU-02 Reserva por falha de validação:** se o resultado do modelo principal não passar na validação, o modelo reserva é chamado e seu resultado é validado; o JSON indica qual modelo produziu o resultado final.
- **CU-03 Falha explícita:** se o reserva também não passar na validação, o status é `falhou`, com os erros de validação; o resultado continua contando como erro no eval.
- **CU-04 Trocar provedor por flag:** com `LLM_PROVIDER=claude|deepseek`, o mesmo pedido usa o adaptador do provedor escolhido, sem mudar o resto do pipeline.
- **CU-05 Rodar o eval:** o usuário roda um script que executa os modelos sobre o conjunto fixo de 20 faturas sintéticas e gera tabela de acerto, custo e latência.
- **CU-06 Deploy na AWS pessoal:** PR roda lint, tipos, testes, busca de segredos e preview da infra; merge na `main` faz o deploy.

## Regras de Negócio

### Campos

- **RN-01** A fatura tem 8 campos, todos obrigatórios: `emissor` (razão social), `cnpj_emissor`, `numero_fatura`, `data_emissao`, `data_vencimento`, `descricao_itens`, `valor_itens`, `valor_total`.
- **RN-02** `valor_total` é campo sensível e exige validação reforçada.

### Extração e validação

- **RN-03** O pipeline é: PDF → texto (direto ou OCR local se escaneado) → modelo principal → validação por regra → modelo reserva só se a validação falhar.
- **RN-04** A validação verifica, no mínimo: todos os campos presentes; formato de `cnpj_emissor` (14 dígitos), `numero_fatura` (não vazio), datas válidas, valores monetários válidos; concordância: `data_vencimento` ≥ `data_emissao` e `valor_total` = `valor_itens`.
- **RN-05** O resultado do modelo reserva passa pela mesma validação do principal.
- **RN-06** Se o reserva também falhar, o status é `falhou` e os erros de validação são devolvidos; não há retentativa nem resultado parcial.
- **RN-07** Todo resultado traz: campos, status (`ok` ou `falhou`), modelo usado, custo e latência por documento.
- **RN-08** A mesma fatura pode ser um PDF de texto ou escaneado (imagem); escaneado passa por OCR local antes do modelo.

### Provedor e modelos

- **RN-09** `LLM_PROVIDER=claude|deepseek` escolhe o provedor; sem valor válido, o pedido falha com erro de configuração.
- **RN-10** Modelo principal e reserva vêm de `LLM_PRIMARY_MODEL` e `LLM_FALLBACK_MODEL`, com padrões por provedor definidos na fase 2 pela medição.
- **RN-11** Chaves de modelo nunca ficam em arquivo: local vem do Keychain ou variável de ambiente; na AWS, do SSM Parameter Store.

### Eval

- **RN-12** O conjunto fixo de eval tem 20 faturas sintéticas com gabarito: 15 de texto e 5 escaneadas.
- **RN-13** Um campo conta como certo só se bater exato com o gabarito após normalização (trim, caixa, espaços internos, data ISO, valores em centavos, CNPJ só dígitos); fatura certa = 8/8. Falha de validação conta como fatura errada, mas mantém o acerto por campo.
- **RN-14** O relatório de eval mostra acerto por campo e por fatura, além de custo e latência por modelo.
- **RN-15** O par principal/reserva é escolhido pela medição do eval.

### Infra e segurança

- **RN-16** Infra em Pulumi (Python), estado em bucket S3 próprio, Lambda em imagem de contêiner com FastAPI via Mangum e Function URL, S3 para PDFs, DynamoDB para resultados, SSM para chaves.
- **RN-17** AWS Budgets com alerta em 80% e 100% de US$ 10/mês.
- **RN-18** GitHub Actions autentica na AWS só por OIDC; bootstrap único e manual (provedor OIDC e role de deploy) documentado em script.
- **RN-19** Nenhuma ação na AWS sem aprovação prévia e custo estimado.
- **RN-20** Repositório público no GitHub pessoal `talessandro`; código testado com pytest.

## Pontos em Aberto

| ID | Pergunta | Impacto se ficar aberta |
|---|---|---|
| PA-01 | Fechado em 2026-12-28: conta AWS pessoal criada em `us-east-2`, MFA no root, Budgets de US$ 10/mês | Usuário admin com console fica pendente |
| PA-02 | Fechado em 2026-12-21: preços conferidos nas docs (DT-13) | — |
| PA-03 | Detalhe da regra de concordância para `descricao_itens` (texto livre, só presença) | Não trava: v1 valida só presença |
