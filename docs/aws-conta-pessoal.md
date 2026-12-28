# Conta AWS pessoal — passo a passo

**TL;DR:** crie a conta AWS pessoal com MFA no root, um usuário admin com MFA, região `us-east-2` e AWS Budgets de US$ 10/mês com alertas em 80% e 100%; no fim anote o ID da conta para a fase 3.

**Por quê:** a fase 3 (Pulumi, Lambda, S3, DynamoDB, SSM) usa essa conta; o limite de gasto (RN-17) e o bootstrap único (RN-18) dependem dela.

**Regra:** nenhuma senha, código MFA ou chave de acesso vai para arquivo do repositório nem para o chat.

## 1. Criar a conta

| Campo | Valor |
|---|---|
| E-mail | seu e-mail pessoal (não use e-mail da Lemon) |
| Nome da conta | `extrator-faturas-pessoal` (ou outro que preferir) |
| Senha | única, guardada no gerenciador de senhas |

1. Acesse [aws.amazon.com](https://aws.amazon.com) → **Create an AWS Account**.
2. Escolha o tipo de conta **Personal** e informe um cartão de crédito/débito para verificação (cobra ~US$ 1 e estorna).
3. Escolha o plano **Basic support** (gratuito).
4. Entre no console e selecione a região **US East (Ohio) — `us-east-2`** no canto superior direito.

## 2. MFA no usuário root

1. Conta → **Security credentials** → seção **Multi-factor authentication (MFA)** → **Assign MFA device**.
2. Escolha **Authenticator app** (Google Authenticator, 1Password etc.) e escaneie o QR code.
3. Guarde os códigos de recuperação fora do repositório.
4. Não crie access keys para o root.

## 3. Usuário admin com MFA

1. **IAM** → **Users** → **Create user** → nome `thiago-admin` → marque **Provide user access to the AWS Management Console** → senha forte (o console pede troca no primeiro login).
2. Em **Permissions options**, escolha **Attach policies directly** → `AdministratorAccess`.
3. No usuário criado, **Security credentials** → **Assign MFA device** (mesmo app ou outro).
4. Faça login com esse usuário em vez do root no dia a dia.
5. Não crie access keys agora: o deploy usa OIDC (RN-18).

## 4. AWS Budgets de US$ 10/mês (RN-17)

1. **Billing and Cost Management** → **Budgets** → **Create budget**.
2. **Use a template (simplified)** → **Monthly cost budget**.
3. Nome: `extrator-faturas-mensal`; valor: **10 USD**.
4. E-mail de alerta: seu e-mail pessoal.
5. Alertas: **80%** (8 USD) e **100%** (10 USD).
6. Confira que o orçamento aparece na lista com o valor de 10 USD.

## 5. Anotar para a fase 3

Sem colocar em arquivo versionado: anote o **ID da conta** (12 dígitos, aparece no menu do usuário, canto superior direito) e a **região** `us-east-2`. O ID será usado no bootstrap do Pulumi/OIDC.

## Checklist de pronto

- [ ] Conta criada e login com usuário admin (`thiago-admin`) funcionando
- [ ] MFA ativo no root e no usuário admin
- [ ] Região `us-east-2` selecionada
- [ ] Budget de 10 USD/mês com alertas em 80% e 100%
- [ ] Nenhuma access key criada; nenhum segredo no repositório
