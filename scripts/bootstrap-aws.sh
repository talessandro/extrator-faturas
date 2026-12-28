#!/usr/bin/env bash
# Bootstrap único da AWS pessoal (fase 3), para rodar no AWS CloudShell.
# Cria: bucket de estado do Pulumi, provedor OIDC do GitHub, role de deploy,
# repositório ECR e parâmetros SSM (pede as chaves sem exibir).
set -euo pipefail

REGIAO="${REGIAO:-us-east-2}"
REPO_GITHUB="${REPO_GITHUB:-talessandro/extrator-faturas}"
NOME_BUCKET_ESTADO="${NOME_BUCKET_ESTADO:-}"

CONTA="$(aws sts get-caller-identity --query Account --output text)"
BUCKET_ESTADO="${NOME_BUCKET_ESTADO:-extrator-faturas-state-${CONTA}-${REGIAO}}"
ROLE_DEPLOY="GitHubActionsDeployRole"
PROVEDOR_OIDC="arn:aws:iam::${CONTA}:oidc-provider/token.actions.githubusercontent.com"

echo "Conta ${CONTA}, região ${REGIAO}"

# 1. Bucket de estado do Pulumi
if ! aws s3api head-bucket --bucket "$BUCKET_ESTADO" 2>/dev/null; then
  aws s3api create-bucket --bucket "$BUCKET_ESTADO" --region "$REGIAO" \
    --create-bucket-configuration LocationConstraint="$REGIAO" >/dev/null
fi
aws s3api put-bucket-versioning --bucket "$BUCKET_ESTADO" --versioning-configuration Status=Enabled

# 2. Provedor OIDC do GitHub
if ! aws iam get-open-id-connect-provider --open-id-connect-provider-arn "$PROVEDOR_OIDC" 2>/dev/null; then
  aws iam create-open-id-connect-provider \
    --url https://token.actions.githubusercontent.com \
    --client-id-list sts.amazonaws.com >/dev/null
fi

# 3. Role de deploy (confia no GitHub para a main e para PRs do repo)
POLITICA_CONFIANCA=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"Federated": "${PROVEDOR_OIDC}"},
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
        "StringLike": {
          "token.actions.githubusercontent.com:sub": [
            "repo:${REPO_GITHUB}:ref:refs/heads/main",
            "repo:${REPO_GITHUB}:pull_request"
          ]
        }
      }
    }
  ]
}
JSON
)
if ! aws iam get-role --role-name "$ROLE_DEPLOY" >/dev/null 2>&1; then
  aws iam create-role --role-name "$ROLE_DEPLOY" \
    --assume-role-policy-document "$POLITICA_CONFIANCA" >/dev/null
fi

# Política de deploy: ECR, S3, DynamoDB, Lambda, SSM (leitura), Logs, IAM limitado
POLITICA_DEPLOY=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["ecr:*", "s3:*", "dynamodb:*", "lambda:*", "logs:*", "ssm:GetParameter", "ssm:PutParameter"], "Resource": "*"},
    {"Effect": "Allow", "Action": ["iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole", "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:ListRolePolicies", "iam:GetRolePolicy", "iam:ListAttachedRolePolicies", "iam:CreatePolicy", "iam:DeletePolicy", "iam:GetPolicy", "iam:ListPolicyVersions", "iam:CreatePolicyVersion", "iam:DeletePolicyVersion", "iam:GetPolicyVersion"], "Resource": "*"}
  ]
}
JSON
)
aws iam put-role-policy --role-name "$ROLE_DEPLOY" \
  --policy-name DeployExtratorFaturas --policy-document "$POLITICA_DEPLOY"

# 4. Parâmetros SSM das chaves (lidas sem exibir)
criar_parametro() {
  local nome="$1" descricao="$2"
  if aws ssm get-parameter --name "$nome" >/dev/null 2>&1; then
    echo "Parâmetro $nome já existe"
    return
  fi
  read -r -s -p "Cole o valor de $nome (não aparece na tela): " valor
  echo
  if [ -n "$valor" ]; then
    aws ssm put-parameter --name "$nome" --type SecureString --value "$valor" \
      --description "$descricao" >/dev/null
    echo "Parâmetro $nome criado"
  else
    echo "Sem valor; crie depois em SSM > Parameter Store"
  fi
}
criar_parametro "/extrator-faturas/anthropic-api-key" "Chave da API Anthropic"
criar_parametro "/extrator-faturas/deepseek-api-key" "Chave da API DeepSeek"

echo "Bootstrap concluído."
echo "BUCKET_ESTADO=${BUCKET_ESTADO}"
aws iam get-role --role-name "$ROLE_DEPLOY" --query 'Role.Arn' --output text
