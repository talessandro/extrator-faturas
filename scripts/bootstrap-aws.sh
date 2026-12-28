#!/usr/bin/env bash
# Bootstrap único da AWS pessoal (fase 3), para rodar no AWS CloudShell em us-east-2.
# Cria: bucket de estado do Pulumi, provedor OIDC do GitHub, roles de preview (leitura)
# e deploy (só main), e parâmetros SSM das chaves (lê sem exibir).
set -euo pipefail

REGIAO="${REGIAO:-us-east-2}"
REPO_GITHUB="${REPO_GITHUB:-talessandro/extrator-faturas}"
export AWS_REGION="$REGIAO" AWS_DEFAULT_REGION="$REGIAO"

CONTA="$(aws sts get-caller-identity --query Account --output text)"
BUCKET_ESTADO="${NOME_BUCKET_ESTADO:-extrator-faturas-state-${CONTA}-${REGIAO}}"
BUCKET_FATURAS="extrator-faturas-pdf-${CONTA}"
TABELA="extrator-faturas-resultados"
REPO_ECR="extrator-faturas-api"
ROLE_DEPLOY="GitHubActionsDeployRole"
ROLE_PREVIEW="GitHubActionsPreviewRole"
PROVEDOR_OIDC="arn:aws:iam::${CONTA}:oidc-provider/token.actions.githubusercontent.com"

echo "Conta ${CONTA}, região ${REGIAO}"

# 1. Bucket de estado do Pulumi
if ! aws s3api head-bucket --bucket "$BUCKET_ESTADO" 2>/dev/null; then
  aws s3api create-bucket --bucket "$BUCKET_ESTADO" --region "$REGIAO" \
    --create-bucket-configuration LocationConstraint="$REGIAO" >/dev/null
fi
aws s3api put-bucket-versioning --bucket "$BUCKET_ESTADO" --versioning-configuration Status=Enabled
aws s3api put-public-access-block --bucket "$BUCKET_ESTADO" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-encryption --bucket "$BUCKET_ESTADO" \
  --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

# 1b. Repositório ECR (o primeiro push da imagem acontece antes do pulumi up)
if ! aws ecr describe-repositories --repository-names "$REPO_ECR" --region "$REGIAO" >/dev/null 2>&1; then
  aws ecr create-repository --repository-name "$REPO_ECR" --region "$REGIAO" \
    --image-tag-mutability IMMUTABLE --image-scanning-configuration scanOnPush=true >/dev/null
fi

# 2. Provedor OIDC do GitHub
if ! aws iam get-open-id-connect-provider --open-id-connect-provider-arn "$PROVEDOR_OIDC" 2>/dev/null; then
  aws iam create-open-id-connect-provider \
    --url https://token.actions.githubusercontent.com \
    --client-id-list sts.amazonaws.com >/dev/null
fi

criar_role_oidc() {
  local nome="$1" sub="$2" politica="$3"
  local confianca
  confianca=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"Federated": "${PROVEDOR_OIDC}"},
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
        "StringLike": {"token.actions.githubusercontent.com:sub": "${sub}"}
      }
    }
  ]
}
JSON
)
  if aws iam get-role --role-name "$nome" >/dev/null 2>&1; then
    aws iam update-assume-role-policy --role-name "$nome" --policy-document "$confianca"
  else
    aws iam create-role --role-name "$nome" --assume-role-policy-document "$confianca" >/dev/null
  fi
  if [ "$nome" = "$ROLE_DEPLOY" ] && aws iam get-role-policy --role-name "$nome" --policy-name DeployExtratorFaturas >/dev/null 2>&1; then
    aws iam delete-role-policy --role-name "$nome" --policy-name DeployExtratorFaturas
  fi
  aws iam put-role-policy --role-name "$nome" --policy-name "${nome}Policy" --policy-document "$politica"
}

# 3. Role de preview: só PRs; apenas leitura do estado e dos recursos do projeto
POLITICA_PREVIEW=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:AbortMultipartUpload"], "Resource": "arn:aws:s3:::${BUCKET_ESTADO}/*"},
    {"Effect": "Allow", "Action": ["s3:ListBucket", "s3:GetBucketLocation", "s3:GetBucketVersioning"], "Resource": "arn:aws:s3:::${BUCKET_ESTADO}"},
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket", "s3:GetBucketLocation", "s3:GetBucketVersioning", "s3:GetBucketLifecycleConfiguration", "s3:GetBucketPublicAccessBlock", "s3:GetEncryptionConfiguration"], "Resource": ["arn:aws:s3:::${BUCKET_FATURAS}", "arn:aws:s3:::${BUCKET_FATURAS}/*"]},
    {"Effect": "Allow", "Action": ["dynamodb:DescribeTable", "dynamodb:DescribeTimeToLive", "dynamodb:DescribeContinuousBackups", "dynamodb:ListTagsOfResource"], "Resource": "arn:aws:dynamodb:${REGIAO}:${CONTA}:table/${TABELA}"},
    {"Effect": "Allow", "Action": ["lambda:GetFunction", "lambda:GetFunctionConfiguration", "lambda:GetPolicy", "lambda:GetFunctionUrlConfig", "lambda:ListTags"], "Resource": "arn:aws:lambda:${REGIAO}:${CONTA}:function:extrator-faturas-*"},
    {"Effect": "Allow", "Action": ["ecr:DescribeRepositories", "ecr:DescribeImages", "ecr:GetLifecyclePolicy", "ecr:GetRepositoryPolicy"], "Resource": "arn:aws:ecr:${REGIAO}:${CONTA}:repository/${REPO_ECR}"},
    {"Effect": "Allow", "Action": ["iam:GetRole", "iam:GetRolePolicy", "iam:ListRolePolicies", "iam:ListAttachedRolePolicies", "iam:ListInstanceProfilesForRole", "iam:ListRoleTags"], "Resource": "arn:aws:iam::${CONTA}:role/extrator-faturas-*"},
    {"Effect": "Allow", "Action": ["logs:DescribeLogGroups"], "Resource": "arn:aws:logs:${REGIAO}:${CONTA}:log-group:/aws/lambda/extrator-faturas-*"}
  ]
}
JSON
)
criar_role_oidc "$ROLE_PREVIEW" "repo:${REPO_GITHUB}:pull_request" "$POLITICA_PREVIEW"

# 4. Role de deploy: só a main; permissões escopadas aos recursos do projeto
POLITICA_DEPLOY=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:*"], "Resource": ["arn:aws:s3:::${BUCKET_ESTADO}", "arn:aws:s3:::${BUCKET_ESTADO}/*", "arn:aws:s3:::${BUCKET_FATURAS}", "arn:aws:s3:::${BUCKET_FATURAS}/*"]},
    {"Effect": "Allow", "Action": ["dynamodb:CreateTable", "dynamodb:DeleteTable", "dynamodb:DescribeTable", "dynamodb:DescribeTimeToLive", "dynamodb:DescribeContinuousBackups", "dynamodb:UpdateTable", "dynamodb:ListTagsOfResource", "dynamodb:TagResource", "dynamodb:UntagResource"], "Resource": "arn:aws:dynamodb:${REGIAO}:${CONTA}:table/${TABELA}"},
    {"Effect": "Allow", "Action": ["ecr:DescribeRepositories", "ecr:DescribeImages", "ecr:PutLifecyclePolicy", "ecr:GetLifecyclePolicy", "ecr:GetRepositoryPolicy", "ecr:SetRepositoryPolicy", "ecr:TagResource", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], "Resource": "arn:aws:ecr:${REGIAO}:${CONTA}:repository/${REPO_ECR}"},
    {"Effect": "Allow", "Action": ["ecr:GetAuthorizationToken"], "Resource": "*"},
    {"Effect": "Allow", "Action": ["lambda:CreateFunction", "lambda:DeleteFunction", "lambda:GetFunction", "lambda:GetFunctionConfiguration", "lambda:UpdateFunctionCode", "lambda:UpdateFunctionConfiguration", "lambda:AddPermission", "lambda:RemovePermission", "lambda:GetPolicy", "lambda:CreateFunctionUrlConfig", "lambda:UpdateFunctionUrlConfig", "lambda:DeleteFunctionUrlConfig", "lambda:GetFunctionUrlConfig", "lambda:TagResource", "lambda:UntagResource", "lambda:ListTags"], "Resource": "arn:aws:lambda:${REGIAO}:${CONTA}:function:extrator-faturas-*"},
    {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:DescribeLogGroups", "logs:PutRetentionPolicy", "logs:TagResource"], "Resource": "arn:aws:logs:${REGIAO}:${CONTA}:log-group:/aws/lambda/extrator-faturas-*"},
    {"Effect": "Allow", "Action": ["iam:GetRole", "iam:CreateRole", "iam:DeleteRole", "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:GetRolePolicy", "iam:ListRolePolicies", "iam:ListAttachedRolePolicies", "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:PassRole", "iam:TagRole", "iam:UntagRole", "iam:ListRoleTags", "iam:UpdateAssumeRolePolicy"], "Resource": "arn:aws:iam::${CONTA}:role/extrator-faturas-*"},
    {"Effect": "Allow", "Action": ["iam:ListInstanceProfilesForRole"], "Resource": "arn:aws:iam::${CONTA}:role/extrator-faturas-*"}
  ]
}
JSON
)
criar_role_oidc "$ROLE_DEPLOY" "repo:${REPO_GITHUB}:ref:refs/heads/main" "$POLITICA_DEPLOY"

# 5. Parâmetros SSM das chaves (lidas sem exibir)
criar_parametro() {
  local nome="$1" descricao="$2" valor
  if aws ssm get-parameter --name "$nome" --region "$REGIAO" >/dev/null 2>&1; then
    echo "Parâmetro $nome já existe"
    return
  fi
  read -r -s -p "Cole o valor de $nome (não aparece na tela): " valor
  echo
  if [ -n "$valor" ]; then
    aws ssm put-parameter --name "$nome" --type SecureString --value "$valor" \
      --description "$descricao" --region "$REGIAO" >/dev/null
    echo "Parâmetro $nome criado"
  else
    echo "Sem valor; crie depois em SSM > Parameter Store"
  fi
}
criar_parametro "/extrator-faturas/anthropic-api-key" "Chave da API Anthropic"
criar_parametro "/extrator-faturas/deepseek-api-key" "Chave da API DeepSeek"

echo "Bootstrap concluído."
echo "PULUMI_STATE_BUCKET=${BUCKET_ESTADO}"
echo "AWS_PREVIEW_ROLE_ARN=$(aws iam get-role --role-name "$ROLE_PREVIEW" --query 'Role.Arn' --output text)"
echo "AWS_DEPLOY_ROLE_ARN=$(aws iam get-role --role-name "$ROLE_DEPLOY" --query 'Role.Arn' --output text)"
