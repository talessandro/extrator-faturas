"""Infraestrutura da AWS para o extrator de faturas (fase 3)."""

import json
import os

import pulumi
import pulumi_aws as aws

config = pulumi.Config()
image_tag = os.environ.get("IMAGE_TAG") or config.require("imageTag")
llm_provider = config.get("llmProvider") or os.environ.get("LLM_PROVIDER") or "deepseek"
llm_primary_model = config.get("llmPrimaryModel") or os.environ.get("LLM_PRIMARY_MODEL")
llm_fallback_model = config.get("llmFallbackModel") or os.environ.get("LLM_FALLBACK_MODEL")

regiao = config.get("awsRegion") or os.environ.get("AWS_REGION")
if not regiao:
    raise pulumi.RunError("defina AWS_REGION ou a config awsRegion da stack")
conta = aws.get_caller_identity().account_id
parametros = {
    "claude": "/extrator-faturas/anthropic-api-key",
    "deepseek": "/extrator-faturas/deepseek-api-key",
}

faturas = aws.s3.Bucket(
    "faturas-pdf",
    bucket=f"extrator-faturas-pdf-{conta}",
    force_destroy=False,
    versioning=aws.s3.BucketVersioningArgs(enabled=True),
    server_side_encryption_configuration=aws.s3.BucketServerSideEncryptionConfigurationArgs(
        rule=aws.s3.BucketServerSideEncryptionConfigurationRuleArgs(
            apply_server_side_encryption_by_default=aws.s3.BucketServerSideEncryptionConfigurationRuleApplyServerSideEncryptionByDefaultArgs(
                sse_algorithm="AES256"
            )
        )
    ),
)
aws.s3.BucketPublicAccessBlock(
    "faturas-bloqueio-publico",
    bucket=faturas.id,
    block_public_acls=True,
    block_public_policy=True,
    ignore_public_acls=True,
    restrict_public_buckets=True,
)
aws.s3.BucketLifecycleConfigurationV2(
    "faturas-ciclo-vida",
    bucket=faturas.id,
    rules=[
        aws.s3.BucketLifecycleConfigurationV2RuleArgs(
            id="expirar-versoes-antigas",
            status="Enabled",
            filter=aws.s3.BucketLifecycleConfigurationV2RuleFilterArgs(prefix=""),
            noncurrent_version_expiration=aws.s3.BucketLifecycleConfigurationV2RuleNoncurrentVersionExpirationArgs(
                noncurrent_days=30
            ),
        )
    ],
)

resultados = aws.dynamodb.Table(
    "resultados",
    name="extrator-faturas-resultados",
    billing_mode="PAY_PER_REQUEST",
    hash_key="documento_id",
    attributes=[aws.dynamodb.TableAttributeArgs(name="documento_id", type="S")],
    point_in_time_recovery=aws.dynamodb.TablePointInTimeRecoveryArgs(enabled=False),
)

# O repositório ECR é criado no bootstrap (o primeiro push acontece antes do pulumi up).
repositorio = aws.ecr.get_repository(name="extrator-faturas-api")
aws.ecr.LifecyclePolicy(
    "api-ciclo-vida",
    repository=repositorio.name,
    policy=json.dumps(
        {
            "rules": [
                {
                    "rulePriority": 1,
                    "description": "manter as 5 imagens mais recentes",
                    "selection": {
                        "tagStatus": "any",
                        "countType": "imageCountMoreThan",
                        "countNumber": 5,
                    },
                    "action": {"type": "expire"},
                }
            ]
        }
    ),
)

execucao_lambda = aws.iam.Role(
    "lambda-execucao",
    name="extrator-faturas-lambda-execucao",
    assume_role_policy=json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }
            ],
        }
    ),
)
aws.iam.RolePolicyAttachment(
    "lambda-logs",
    role=execucao_lambda.name,
    policy_arn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
)
aws.iam.RolePolicy(
    "lambda-ecr",
    role=execucao_lambda.id,
    policy=json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": ["ecr:GetAuthorizationToken"],
                    "Resource": "*",
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "ecr:BatchCheckLayerAvailability",
                        "ecr:BatchGetImage",
                        "ecr:GetDownloadUrlForLayer",
                    ],
                    "Resource": repositorio.arn,
                },
            ],
        }
    ),
)
aws.iam.RolePolicy(
    "lambda-ssm",
    role=execucao_lambda.id,
    policy=json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": "ssm:GetParameter",
                    "Resource": [
                        f"arn:aws:ssm:{regiao}:{conta}:parameter{parametros['claude']}",
                        f"arn:aws:ssm:{regiao}:{conta}:parameter{parametros['deepseek']}",
                    ],
                }
            ],
        }
    ),
)

ambiente = {
    "LLM_PROVIDER": llm_provider,
    "SSM_PARAM_ANTHROPIC_API_KEY": parametros["claude"],
    "SSM_PARAM_DEEPSEEK_API_KEY": parametros["deepseek"],
    "S3_BUCKET_FATURAS": faturas.bucket,
    "DYNAMODB_TABELA_RESULTADOS": resultados.name,
}
if llm_primary_model:
    ambiente["LLM_PRIMARY_MODEL"] = llm_primary_model
if llm_fallback_model:
    ambiente["LLM_FALLBACK_MODEL"] = llm_fallback_model

funcao = aws.lambda_.Function(
    "api",
    name="extrator-faturas-api",
    package_type="Image",
    image_uri=repositorio.repository_url.apply(lambda url: f"{url}:{image_tag}"),
    role=execucao_lambda.arn,
    timeout=120,
    memory_size=1024,
    environment=aws.lambda_.FunctionEnvironmentArgs(variables=ambiente),
)

url = aws.lambda_.FunctionUrl(
    "api-url",
    function_name=funcao.name,
    authorization_type="NONE",
)

aws.lambda_.Permission(
    "function-url-invoke-url",
    action="lambda:InvokeFunctionUrl",
    function=funcao.name,
    principal="*",
    function_url_auth_type="NONE",
    opts=pulumi.ResourceOptions(depends_on=[url]),
)
aws.lambda_.Permission(
    "function-url-invoke",
    action="lambda:InvokeFunction",
    function=funcao.name,
    principal="*",
    opts=pulumi.ResourceOptions(depends_on=[url]),
)

pulumi.export("function_url", url.function_url)
pulumi.export("bucket_faturas", faturas.bucket)
pulumi.export("tabela_resultados", resultados.name)
pulumi.export("repositorio_ecr", repositorio.repository_url)
