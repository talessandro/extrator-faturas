# Bridge de revisão para Claude

**TL;DR:** `claude-review` envia um Markdown para uma nova conversa na API Anthropic; a chave fica somente no ambiente e o endpoint padrão é `api.anthropic.com`.

## Configuração

Exporte a chave fora do repositório e escolha explicitamente o modelo:

```bash
export ANTHROPIC_API_KEY='...'
export CLAUDE_MODEL='modelo-confirmado-na-documentação-da-Anthropic'
```

O bridge ignora o `ANTHROPIC_BASE_URL` usado por configurações do Claude Code e usa `https://api.anthropic.com` por padrão. Para um endpoint compatível alternativo, use `CLAUDE_API_BASE_URL` conscientemente.

## Uso

Crie um arquivo Markdown com a revisão e execute:

```bash
uv run claude-review ./revisao.md
```

Também é possível informar o modelo na chamada:

```bash
uv run claude-review ./revisao.md --model 'modelo-confirmado-na-documentação-da-Anthropic'
```

O comando imprime somente a resposta do Claude. Ele não salva a chave, a revisão ou a resposta no projeto.
