"""Infraestrutura da AWS para o extrator de faturas (fase 3)."""

import json

import pulumi
import pulumi_aws as aws

config = pulumi.Config()
image_tag = config.require("imageTag")
llm_provider = config.get("llmProvider") or "deepseek"
llm_primary_model = config.get("llmPrimaryModel")
llm_fallback_model = config.get("llmFallbackModel")
regiao = aws.get_region().name

chamador = aws.get_caller_identity()
conta = chamador.account_id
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

resultados = aws.dynamodb.Table(
    "resultados",
    name="extrator-faturas-resultados",
    billing_mode="PAY_PER_REQUEST",
    hash_key="documento_id",
    attributes=[aws.dynamodb.TableAttributeArgs(name="documento_id", type="S")],
)

repositorio = aws.ecr.Repository(
    "api",
    name="extrator-faturas-api",
    image_tag_mutability="MUTABLE",
    image_scanning_configuration=aws.ecr.RepositoryImageScanningConfigurationArgs(
        scan_on_push=True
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
    "AWS_REGION": regiao,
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

aws.lambda_.Permission(
    "function-url-publica",
    action="lambda:InvokeFunction",
    function_name=funcao.name,
    principal="*",
    invoke_function_url_config=aws.lambda_.PermissionInvokeFunctionUrlConfigArgs(
        function_url_auth_type="NONE"
    ),
    function_url_auth_type="NONE",
)

url = aws.lambda_.FunctionUrl(
    "api-url",
    function_name=funcao.name,
    authorization_type="NONE",
)

pulumi.export("function_url", url.function_url)
pulumi.export("bucket_faturas", faturas.bucket)
pulumi.export("tabela_resultados", resultados.name)
pulumi.export("repositorio_ecr", repositorio.repository_url)
