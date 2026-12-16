# Linguagem

- Regras de negócio e critérios de pronto usam os termos do domínio do projeto, não termos técnicos.
- Termo novo entra no Glossário das regras (`tac/contexto/regras/<slug>.md`) antes de ser usado em outro documento.
- Um termo, um significado. Sinônimo vira o termo oficial.

## Termos

| Termo | Significado |
|---|---|
| Fatura | Documento PDF sintético de cobrança do qual se extraem os campos |
| Campo | Dado extraído de uma fatura (ex.: valor, vencimento) |
| Campo sensível | Campo cuja extração errada tem custo alto e exige validação reforçada |
| Extração | Execução do pipeline sobre uma fatura, com resultado, status, custo e latência |
| Modelo principal | Modelo barato que tenta a extração primeiro |
| Modelo reserva | Modelo forte, usado só quando a validação do principal falha |
| Provedor | Serviço de modelo (Claude ou DeepSeek), escolhido por `LLM_PROVIDER` |
| Gabarito | Valores corretos de uma fatura sintética, usados para medir acerto |
| Eval | Rodada que compara modelos sobre o mesmo conjunto de faturas com gabarito |
