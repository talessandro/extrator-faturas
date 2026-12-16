# Princípios

1. **Nada da Lemon.** Só dados sintéticos e código escrito do zero; se algo parecer vir da empresa, parar e perguntar.
2. **Medir antes de mudar.** Custo, latência e acerto por documento decidem a troca de modelo ou provedor.
3. **Segredo nunca em arquivo.** Keychain ou variável de ambiente; na AWS, SSM Parameter Store; GitHub na AWS só por OIDC.
4. **Infraestrutura como código,** sem passo manual além do bootstrap documentado.
5. **Uma fase por PR.** Cada fase termina numa decisão humana: seguir, refazer, voltar ou parar.
