# Plano de fases — Extrator de faturas

**Base:** regras v1 · refin-tech de 2026-12-16

## TL;DR

**Fase atual: fase 2b (conta AWS pessoal); você executa o guia `docs/aws-conta-pessoal.md` e decide seguir para a fase 3.**

**Onde estamos:**
- Regras, refin-tech e plano escritos (2026-12-16).
- Fase 0 mergeada na `main` via PR #1 (2026-12-16).

**O que vem depois:**
- Fase 1 entrega o núcleo de extração; seguir só se os testes com dublê cobrirem RN-01 a RN-11.
- A preparação da conta AWS (fase 2b) vem antes da infra e só começa depois do eval (fase 2).

## Fases

| Fase | Entrega | CU/RN cobertos | Pronto quando | Ponto de decisão | Status |
|---|---|---|---|---|---|
| 0 | Esqueleto FastAPI + Pydantic com `pyproject.toml` e `uv`, `GET /health`, ruff, mypy, pytest e CI (lint, tipos, testes, busca de segredos, actions por SHA) | RN-20 | `/health` responde 200; ruff, mypy e pytest passam local e no CI; PR rodando o CI | seguir / voltar / parar | feito |
| 1 | Núcleo de extração: `POST /extract` recebe PDF, extrai texto (pypdf + OCR local para escaneado), chama provedor por `LLM_PROVIDER` (Claude/DeepSeek atrás de `Protocol`), valida por regra e chama o reserva só na falha; JSON com campos, status, modelo, custo e latência; testes com dublê e faturas sintéticas | CU-01 a CU-04; RN-01 a RN-11 | Pipeline funciona em teste com dublê para os dois provedores e as duas validações (ok e falha explícita); nenhum segredo em arquivo | seguir / voltar / parar | feito |
| 2 | Eval: 20 faturas sintéticas com gabarito (15 texto, 5 escaneadas), script que compara modelos e gera tabela de acerto por campo/fatura, custo e latência; escolha do par principal/reserva pela medição | CU-05; RN-12 a RN-15; fecha PA-02 | Eval roda e imprime tabela; par principal/reserva documentado nas regras/refin-tech | seguir / voltar / parar | feito |
| 2b | Preparação da conta AWS pessoal: guia passo a passo (conta, MFA no root, usuário admin, região, Budgets de US$ 10/mês) e criação da conta pelo Thiago | RN-17, RN-19; fecha PA-01 | Conta criada, MFA ativo, Budgets com alertas em 80% e 100%, ID da conta anotado fora do repo | seguir / voltar / parar | feito (conta criada, MFA root, Budget de 10 USD; usuário admin pendente) |
| 3 | Infra Pulumi (estado em S3 próprio), Lambda em imagem de contêiner com FastAPI/Mangum e Function URL, S3 de PDFs, DynamoDB de resultados, SSM SecureString para chaves, Budgets em código; bootstrap único documentado (OIDC + role de deploy); GitHub Actions com preview no PR e deploy no merge na `main` | CU-06; RN-16 a RN-19 | PR mostra preview da infra; merge faz deploy; `POST /extract` funciona pela Function URL com chave vinda do SSM; plano e custo aprovados antes do apply | seguir / voltar / parar | em andamento (blockers da revisão corrigidos em `fix/fase-3-blockers`; preview/deploy pendem do bootstrap) |
| 4 | Observabilidade e custo: logs estruturados por documento, métricas de custo e latência por provedor, alarme de gasto; documento do que mudaria em produção real | RN-07, RN-17 | Log estruturado por extração e alarme disparando em teste; documento de produção real escrito | seguir / voltar / parar | pendente |

## Critério de abandono

Se uma fase falhar duas vezes seguidas num ponto que não é do domínio (ex.: OCR instável na Lambda), voltar à fase anterior, remover o que causou dano (ex.: a Function URL) e registrar a decisão no refin-tech. Se o custo do eval passar de US$ 10 ou o exercício deixar de contribuir para o objetivo de aprender Python/FastAPI, parar e reavaliar o escopo.

## Registro de execução

| Data | Fase | O que foi feito | Evidência | Decisão |
|---|---|---|---|---|
| 2026-12-16 | — | Regras v1, refin-tech e plano inicial aprovados | `tac/contexto/` | — |
| 2026-12-16 | 0 | Esqueleto FastAPI + Pydantic (`GET /health`), `pyproject.toml` com uv/ruff/mypy/pytest, `uv.lock`, teste de contrato | `uv run pytest -q` → 1 passed; `ruff check .` → All checks passed; `ruff format --check .` → 12 files already formatted; `mypy .` → Success: no issues found in 3 source files | PR #1 mergeado (8f40630); CI verde nos 3 checks |
| 2026-12-16 | 1 | Padrões em camadas (refin-tech seção 9, DT-12); config por env; domínio; validação; extração de texto + OCR local atrás de Protocol; adaptadores Claude/DeepSeek; pipeline; repositório em memória; API `POST /extract`; 17 testes com dublês e faturas sintéticas | `uv run pytest -q` → 17 passed; `ruff check .` → All checks passed; `ruff format --check .` → 35 files already formatted; `mypy .` → Success: no issues found in 25 source files | PR #3 mergeado (0a8212c); CI verde; revisor: aprovado com 6 ressalvas, 0 blockers |
| 2026-12-21 | 2 | Dataset fixo de 20 faturas sintéticas com gabarito (`eval/dataset/`, `eval/gerar_dataset.py`); script `python -m extrator_faturas.eval --provider ... --modelos ...`; normalização, acerto por campo/fatura, custo por tokens (tabela DT-13) e latência; testes com dublês; teste de regressão de provedor desconhecido | `uv run pytest -q` → 40 passed; ruff ok; mypy ok (30 arquivos) | eval real 2026-12-21: Claude haiku 18/20 (US$ 0.002602, 1234 ms) e sonnet 19/20 (US$ 0.041852, 1667 ms); DeepSeek flash 18/20 (US$ 0.001728, 1261 ms) e pro 19/20 (US$ 0.011172, 6619 ms); OCR RapidOCR; pares escolhidos (DT-14) |
| 2026-12-28 | 2b | Conta AWS pessoal criada (Free Plan, US$ 100/183 dias), MFA no root, região `us-east-2`, AWS Budgets de US$ 10/mês com alertas em 80% e 100%; usuário admin `thiago-admin` criado sem acesso ao console, fica pendente; access keys não criadas | Checklist em `docs/aws-conta-pessoal.md` | PA-01 fechado; seguir para a fase 3 com plano e custo aprovados |
| 2026-12-28 | 3 | Plano e custo aprovados (refin-tech seção 10); Dockerfile + handler Mangum; leitura de chave via SSM como fallback; `infra/` Pulumi (S3, DynamoDB, ECR, IAM, Lambda, Function URL); `scripts/bootstrap-aws.sh`; `.github/workflows/deploy.yml`; `docs/aws-fase-3.md` | `uv run pytest -q` → 47 passed; ruff e mypy ok; `bash -n scripts/bootstrap-aws.sh` ok | pendente: rodar bootstrap no CloudShell, criar variáveis no GitHub e abrir PR para o `pulumi preview` |
| 2026-12-28 | 3 | Blockers das revisões corrigidos no PR #13 (Dockerfile Lambda, ECR no bootstrap, roles escopadas, passphrase do Pulumi, guarda de fork, remoção do bridge fora de escopo) | pytest 49 passed; ruff e mypy ok; CI verde; deploy pendente do bootstrap | débito registrado: API ainda usa repositório em memória (S3/DynamoDB provisionados, não usados); retenção de PDFs em aberto |
