# Fase 3 — Infra e deploy na AWS

**TL;DR:** rode `scripts/bootstrap-aws.sh` uma vez no AWS CloudShell (cria bucket de estado, ECR, OIDC, roles e parâmetros SSM), crie as variáveis `AWS_PREVIEW_ROLE_ARN`, `AWS_DEPLOY_ROLE_ARN` e `PULUMI_STATE_BUCKET` e o secret `PULUMI_CONFIG_PASSPHRASE` no GitHub e reexecute o workflow do PR; PR roda `pulumi preview` e merge na `main` faz deploy da Lambda pela Function URL, com chaves no SSM e sem access key no GitHub.

**Por quê:** atende RN-16 a RN-19 (Pulumi em Python, Lambda em contêiner, S3, DynamoDB, SSM, OIDC, Budgets) com plano e custo aprovados em 2026-12-28.

**Como:**
- **Bootstrap (uma vez, no CloudShell):** abra o AWS CloudShell em `us-east-2`, faça upload de `scripts/bootstrap-aws.sh` (Actions → Upload file) e rode `bash bootstrap-aws.sh`. Ele cria o bucket de estado do Pulumi, o provedor OIDC do GitHub, as roles `GitHubActionsPreviewRole` e `GitHubActionsDeployRole` e pede as chaves de API (sem exibir) para gravar no SSM como SecureString.
- **GitHub:** em Settings → Variables, crie `AWS_PREVIEW_ROLE_ARN`, `AWS_DEPLOY_ROLE_ARN` e `PULUMI_STATE_BUCKET` (impressos no fim do bootstrap), e em Settings → Secrets crie `PULUMI_CONFIG_PASSPHRASE` (uma frase aleatória longa, guardada fora do repo). A role de preview confia em PRs e tem leitura dos recursos e escrita apenas no bucket de estado; a de deploy confia só na `main` e tem permissões escopadas aos recursos do projeto.
- **CI/CD:** `.github/workflows/deploy.yml`; PR → `pulumi preview`; push na `main` → build da imagem, push no ECR e `pulumi up`.
- **Budgets:** o orçamento de US$ 10/mês com alertas em 80% e 100% já foi criado no console na fase 2b (não duplicado em código).

**O que vem depois:** validar o `pulumi preview` no primeiro PR da fase 3; depois rodar `POST /extract` pela Function URL com o `curl` abaixo:
```bash
curl -X POST "$FUNCTION_URL/extract" -F "arquivo=@eval/dataset/faturas/texto-01.pdf"
```
