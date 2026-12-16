# Git

- **Identidade pessoal neste repo:** `talessandro <thiago.alessandro@gmail.com>`, configurada com `git config` local. Antes do primeiro commit numa máquina nova, conferir `git config user.email`; e-mail de trabalho aqui é erro.
- **Conta GitHub pessoal:** `talessandro` (não a `thiagoalessandro-oss`). Push e PR usam o token dessa conta (`gh auth token --user talessandro`), nunca a conta ativa de trabalho.
- **Fluxo:** uma branch por fase (`fase-<n>-<slug-curto>`) → PR para a `main` pelo `/tac:abrir-pr` → `/tac:revisar`: sem blocker e com CI verde, **merge automático** (squash, só do commit revisado); com blocker, label `sem-auto-merge`. Nunca commit direto na `main`. O Claude nunca aprova PR e nunca remove a label `sem-auto-merge`. Sem CI no repo, não há merge automático.
- **Nenhum segredo commitado:** `.env`, chaves, tokens e backups ficam no `.gitignore`. Antes de commitar, conferir `git status` e o diff.
- **Fonte crua (`docs/original/`)** segue a escolha registrada no `CLAUDE.md` (fora do Git por padrão).
- **Commit só quando o usuário pedir**, depois do gate do `qa` e do aceite. **Nenhuma funcionalidade sem teste** (código e teste no mesmo commit).
- **Conventional Commits:** `feat:`, `fix:`, `chore:`, `refactor:`, `test:`, `docs:` + descrição curta no imperativo. Um commit por entrega; não misturar entregas.
- **Remote:** conferir `git remote -v` antes de um push; o destino é a conta pessoal.
