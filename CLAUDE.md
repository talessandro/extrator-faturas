# extrator-faturas

Extrator de campos de faturas (PDF) com LLM, com provedor trocável por flag, validação por regra e modelo forte como reserva; projeto para aprender Python/FastAPI construindo.

## Onde as coisas ficam

- `docs/original/` — fontes cruas, preservadas como vieram
- `tac/contexto/regras/<slug>.md` — regras de negócio (RN, CU)
- `tac/contexto/refin-tech/<slug>.refin-tech.md` — decisões técnicas
- `tac/contexto/plano/<slug>.plano.md` — fases, status e registro de execução

## Regras

@.claude/rules/principios.md
@.claude/rules/linguagem.md
@.claude/rules/documentos.md
@.claude/rules/git.md

Fonte crua em `docs/original/`: fora do Git (padrão).

## Provedores

- **DeepSeek** (padrão): ligada em `.claude/settings.local.json`; vale no terminal e no VS Code. Tarefa difícil: `/model deepseek-v4-pro`.
- **Claude**: `tac-provedor claude` num terminal **fora** do Claude Code e abrir sessão nova. Voltar: `deepseek`. Não troque o provedor de dentro da sessão que está usando o projeto: a sessão pode recarregar a configuração na hora e falhar com 422 `tool_definition`.
- **DeepSeek sem conectores** (sessão mais barata): `tac-deepseek` no terminal.
- **Líder:** `/tac:lider` na sessão Claude decide o fluxo, as fases e as tarefas do squad; a execução segue na sessão DeepSeek.

## Como trabalhar

Comece por `/tac:escolher-fluxo`. Verbos: `/tac:brainstorm`, `/tac:regras`, `/tac:refin-tech`, `/tac:plano-de-fases`, `/tac:executar-fase`, `/tac:squad`.

- Projeto pessoal: nenhum conector ou serviço de trabalho.
- Nada da Lemon: nenhum código, dado, documento, conta, repositório ou ferramenta da empresa; tudo do zero, com faturas sintéticas.
- Nenhum segredo em arquivo versionado; chaves no Keychain/variável de ambiente e, na AWS, no SSM Parameter Store.
- Código testado com pytest; repositório público.
