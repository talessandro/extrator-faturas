# Refin-tech — Extrator de faturas

**Complementa:** `tac/contexto/regras/extrator-faturas.md` (v1)

**TL;DR:** FastAPI + Pydantic com `Protocol` de provedor (Claude e DeepSeek), pipeline PDF → texto/OCR → principal → validação → reserva; Pulumi, Lambda em contêiner com Mangum, S3, DynamoDB, SSM e Budgets de US$ 10/mês; deploy por GitHub Actions com OIDC.

> Onde não houver decisão confirmada, marcar como **verificar** e dizer onde verificar.

## 1. Topologia

| Peça | Onde roda | Observação |
|---|---|---|
| API FastAPI (`POST /extract`, `GET /health`) | local (fase 1) → Lambda Mangum + Function URL (fase 3) | RN-03, RN-07 |
| Adaptadores de provedor (Claude, DeepSeek) | dentro da API | RN-09, RN-10; `Protocol` único |
| Extração de texto + OCR local (RapidOCR) | dentro da API | RN-08 |
| Conjunto de faturas sintéticas + gabarito | repositório (`tests/eval/` ou `eval/dataset/`) | RN-12, RN-13 |
| Script de eval | local, linha de comando | RN-14, RN-15 |
| Bucket S3 de PDFs | AWS | RN-16 |
| Tabela DynamoDB de resultados | AWS | RN-16 |
| SSM Parameter Store (SecureString) | AWS | RN-11, RN-16 |
| AWS Budgets | AWS | RN-17 |
| GitHub Actions (lint, tipos, testes, segredos; preview e deploy) | GitHub | RN-18, RN-20 |

## 2. Repositórios e estrutura

```
extrator-faturas/
├── pyproject.toml            # uv, ruff, mypy, pytest
├── src/extrator_faturas/
│   ├── main.py               # FastAPI app + Mangum handler
│   ├── config.py             # Settings (Pydantic): LLM_PROVIDER, modelos
│   ├── dominio.py            # Fatura, ResultadoExtracao, Status
│   ├── validacao.py          # regras RN-04, RN-05
│   ├── extrair_texto.py      # pypdf + OCR (RapidOCR) (RN-08)
│   ├── providers/
│   │   ├── protocol.py       # Protocol Provedor
│   │   ├── claude.py
│   │   └── deepseek.py
│   └── pipeline.py           # RN-03, RN-06
├── tests/                    # pytest + dublês
├── eval/                     # faturas sintéticas, gabarito, script
├── infra/                    # Pulumi Python (fase 3)
├── .github/workflows/        # CI (fase 0), preview/deploy (fase 3)
└── scripts/bootstrap-aws.sh  # bootstrap manual único (fase 3)
```

## 3. Configuração

| Variável | Fase | Origem | Segredo? |
|---|---|---|---|
| `LLM_PROVIDER` | 1 | local env; SSM na AWS | não |
| `LLM_PRIMARY_MODEL` | 1 | local env; SSM na AWS | não |
| `LLM_FALLBACK_MODEL` | 1 | local env; SSM na AWS | não |
| `ANTHROPIC_API_KEY` | 1 | Keychain / env; SSM SecureString na AWS | sim |
| `DEEPSEEK_API_KEY` | 1 | Keychain / env; SSM SecureString na AWS | sim |
| `AWS_REGION` | 3 | AWS | não |

## 4. Segurança

- Chaves só em Keychain, env ou SSM SecureString; nunca em arquivo versionado — RN-11, RN-20.
- CI com busca de segredos nos PRs; `.env` no `.gitignore` — RN-20.
- GitHub → AWS só por OIDC, sem chave de acesso — RN-18.
- Function URL sem autenticação de usuário no v1 (não-objetivo); custo limitado pelo Budgets — RN-17.

## 5. Dados e backup

- Faturas: todas sintéticas, versionadas em `eval/` (texto + escaneadas); não há dado pessoal.
- PDFs enviados na AWS: bucket S3 da fase 3, com retenção a definir (verificar na fase 3).
- Resultados: DynamoDB com chave por documento; backup sob demanda (verificar na fase 3).
- Estado do Pulumi: bucket S3 próprio, sem Pulumi Cloud.

## 6. Integrações externas

- API do provedor de modelo escolhido (Anthropic ou DeepSeek), local e na AWS.
- AWS (S3, DynamoDB, SSM, Lambda, Budgets) — só a partir da fase 3.
- GitHub (repositório público `talessandro`, Actions).

## 7. Decisões técnicas

| ID | Decisão | Alternativa descartada | Por quê |
|---|---|---|---|
| DT-01 | Pulumi em Python | Terraform | mesma linguagem do projeto; aprender IaC em Python |
| DT-02 | Lambda em contêiner (Mangum + Function URL) | Fargate | custo sob demanda e menos infra para operar |
| DT-03 | FastAPI HTTP desde a fase 1 (`POST /extract`) | CLI primeiro | testável via `/docs` e vira Lambda sem mudança |
| DT-04 | OCR local com RapidOCR (ONNX, instalável via uv) para faturas escaneadas; tesseract descartado por exigir binário do sistema e complicar a Lambda | modelo com visão; só texto no v1; tesseract | custo zero de modelo; mesmo pipeline; roda na Lambda como dependência Python |
| DT-05 | Falha explícita quando o reserva falha | retentar 1x; resultado parcial | simples, mensurável e seguro |
| DT-06 | Modelos principal/reserva por variável de ambiente | fixos no código | troca sem mudar código; par escolhido no eval |
| DT-07 | Acerto = 8/8 após normalização | tolerância numérica | critério objetivo e reproduzível |
| DT-08 | AWS Budgets de US$ 10/mês com alertas em 80% e 100% | outro limite | limite definido no brainstorm |
| DT-09 | Conta AWS pessoal criada antes da fase 3, com passo a passo documentado | deixar para a fase 3 | PA-01 fechado pelo usuário |
| DT-10 | Repositório público | privado | decisão do usuário; portfólio |
| DT-14 | Par principal/reserva medido no eval de 2026-12-21: Claude principal `claude-haiku-5-5` (18/20, US$ 0.0026, 1234 ms) e reserva `claude-sonnet-5-5` (19/20, US$ 0.0419, 1667 ms); DeepSeek principal `deepseek-v4-flash` (18/20, US$ 0.0017, 1261 ms) e reserva `deepseek-v4-pro` (19/20, US$ 0.0112, 6619 ms); falhas só em `descricao_itens` (ruído do OCR nas escaneadas) | modelo forte como principal | o principal barato acerta quase igual e custa muito menos; o reserva entra só na falha |
| DT-13 | Tabela de preços por milhão de tokens em `config.py` (`PRECOS_POR_MILHAO`), conferida nas docs em 2026-12-21 (haiku-5-5 acima de 100K tokens: 0,50/2,50; modelo fora da tabela é erro de configuração): haiku-5-5 0.10/0.50, sonnet-5-5 2.00/10.00, deepseek-v4-flash 0.14/0.28, deepseek-v4-pro 0.435/0.87; `deepseek-chat`/`deepseek-reasoner` foram aposentados em 2026-07-24 | custo zero fixo nos adaptadores | RN-07 e RN-14; PA-02 fechado |
| DT-12 | Padrões em camadas (seção 9): `dominio/`, `servicos/`, `provedores/`, `repositorio/`, `api/`, `config.py` | vertical slices; tudo num módulo | separa regra de HTTP e de SDK; segue o método que o Thiago conhece, escrito do zero |
| DT-11 | CI em `.github/workflows/ci.yml`: jobs `testes` (uv sync --frozen + pytest), `lint` (ruff check, ruff format --check, mypy) e `segredos` (gitleaks no histórico do PR); actions fixadas por SHA; `permissions: contents: read` | mais jobs ou serviços externos | RN-20; mínimo e suficiente para revisar PR |

## 9. Padrões de código

Estrutura em camadas, escrita do zero (nenhum trecho de código da Lemon):

| Camada | Pasta | Responsabilidade | Não pode |
|---|---|---|---|
| Domínio | `dominio/` | Modelos Pydantic (`Fatura`, `ResultadoExtracao`, `ErroValidacao`), status e erros | Importar FastAPI, SDK ou I/O |
| Serviços | `servicos/` | Casos de uso e regras: `validacao.py` (RN-04/RN-05), `extracao_texto.py` (RN-08), `pipeline.py` (RN-03/RN-06) | Conhecer HTTP |
| Provedores | `provedores/` | `Protocol` `Provedor` (contrato) + adaptadores `claude.py` e `deepseek.py` + fábrica por `LLM_PROVIDER` | Conhecer domínio de fatura além do contrato |
| Repositório | `repositorio/` | Contrato `ResultadoRepositorio` + `EmMemoria` (v1); DynamoDB na fase 3 | Vazar detalhe de banco para serviços |
| API | `api/` | Rotas FastAPI, schemas de entrada/saída e injeção de dependências | Conter regra de negócio |
| Config | `config.py` | `Settings` (Pydantic BaseSettings) com `LLM_PROVIDER`, modelos e chaves | Guardar segredo em arquivo |

- Contrato antes do consumidor: dependências externas (provedor de modelo, OCR, repositório) entram por `Protocol`; testes usam dublês.
- Dependência aponta para dentro: `api/` → `servicos/` → `dominio/`; nada de `dominio/` importar `api/` ou SDK. Exceção declarada: `servicos/` pode importar `provedores/protocol.py`, porque o `Protocol` é o contrato de infraestrutura do pipeline.
- Um erro de validação é dado (`ErroValidacao`), não exceção; exceção só para falha de configuração ou de infraestrutura.
- Dinheiro sempre em `Decimal`, soma em centavos; datas em `date`.

## 8. Verificar

- [x] Nomes exatos dos modelos por provedor e preços por token — conferidos em 2026-12-21 (DT-13).
- [ ] Pacote de OCR (RapidOCR/onnxruntime) estável dentro de imagem de contêiner Lambda — validar na fase 3.
- [ ] Limite de payload da Function URL para PDF de fatura (6 MB) — validar na fase 3.
- [ ] Retenção de PDFs e resultados na AWS — decidir na fase 3 (hoje: versões não atuais do S3 expiram em 30 dias; versão atual sem expiração).
- [ ] API usar S3 de faturas e DynamoDB de resultados (fase 3 provisiona, mas a API ainda usa repositório em memória) — débito da fase 3.

## 10. Plano da fase 3 — infra e deploy

Aprovado pelo Thiago em 2026-12-28 antes de codar (RN-19).

### Arquitetura

| Peça | Como fica |
|---|---|
| IaC | Pulumi Python em `infra/`, estado em bucket S3 próprio (`pulumi login s3://...`), região `us-east-2` |
| API | Lambda em imagem de contêiner (Dockerfile com FastAPI + Mangum), Function URL, região `us-east-2` |
| Faturas | Bucket S3 privado para PDFs enviados |
| Resultados | Tabela DynamoDB on-demand, chave por documento |
| Chaves | SSM Parameter Store SecureString (`/extrator-faturas/anthropic-api-key` e `/extrator-faturas/deepseek-api-key`), criadas no bootstrap via CloudShell, nunca no repo; Lambda lê via `SSM_PARAM_*` no ambiente (fallback de `obter_chave`) |
| Custo | AWS Budgets de US$ 10/mês com alertas em 80% e 100% criado no console na fase 2b (RN-17); não duplicado em código |
| CI/CD | GitHub Actions com OIDC: PR → `pulumi preview`; merge na `main` → `pulumi up` |
| Bootstrap | Script único manual rodado pelo **AWS CloudShell** (credenciais temporárias): bucket de estado, provedor OIDC, repositório ECR, parâmetros SSM e duas roles (preview por PR e deploy só na main) |

### Custo estimado (us-east-2, dezenas de extrações/mês)

| Serviço | Estimativa mensal |
|---|---|
| Lambda (500 invocações, 1024 MB, ~2 s) | US$ 0,00 (free tier) |
| Function URL | US$ 0,00 |
| ECR (imagem ~600 MB) | ~US$ 0,06 |
| S3 (estado + PDFs, <1 GB) | ~US$ 0,02 |
| DynamoDB (on-demand) | US$ 0,00 (25 GB grátis) |
| SSM Parameter Store (2 SecureString padrão) | US$ 0,00 |
| CloudWatch Logs | US$ 0,00 |
| Budgets | US$ 0,00 |
| **Total AWS** | **≈ US$ 0,10/mês** (cabe nos US$ 100 de créditos do Free Plan) |

APIs de modelo (Claude/DeepSeek) ficam fora da AWS e são pagas por token.

### Critério de pronto
PR mostra `pulumi preview`; merge faz deploy; `POST /extract` funciona pela Function URL com chave vinda do SSM; plano e custo aprovados antes do `up`.
