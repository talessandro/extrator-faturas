"""Envia uma revisão para uma nova conversa na API da Anthropic."""

from __future__ import annotations

import argparse
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from anthropic import Anthropic

DEFAULT_BASE_URL = "https://api.anthropic.com"
REVIEW_INSTRUCTION = (
    "Você é o responsável por implementar e revisar este projeto. "
    "Analise criticamente os pontos abaixo, confirme quais são válidos, "
    "proponha correções pequenas e explique quais testes devem ser adicionados.\n\n"
)


def enviar_revisao(
    revisao: str,
    *,
    modelo: str,
    chave: str,
    base_url: str = DEFAULT_BASE_URL,
    cliente: Any | None = None,
) -> str:
    """Envia a revisão e devolve o texto da resposta do Claude.

    ``cliente`` existe para permitir testes sem chamadas de rede. A chave e a URL
    são recebidas explicitamente para evitar ler configurações do Claude Code de
    forma implícita.
    """
    if not revisao.strip():
        raise ValueError("a revisão não pode estar vazia")
    if not modelo.strip():
        raise ValueError("o modelo não pode estar vazio")
    if not chave.strip():
        raise ValueError("a chave da Anthropic não pode estar vazia")

    api = cliente or Anthropic(api_key=chave, base_url=base_url)
    resposta = api.messages.create(
        model=modelo,
        max_tokens=4096,
        messages=[{"role": "user", "content": REVIEW_INSTRUCTION + revisao}],
    )
    return "".join(getattr(bloco, "text", "") for bloco in resposta.content)


def _argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", type=Path, help="arquivo Markdown com os pontos da revisão")
    parser.add_argument(
        "--model",
        default=os.environ.get("CLAUDE_MODEL", ""),
        help="modelo Anthropic; também pode vir de CLAUDE_MODEL",
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("CLAUDE_API_BASE_URL", DEFAULT_BASE_URL),
        help="endpoint Anthropic; por padrão, api.anthropic.com",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos(argv)
    chave = os.environ.get("ANTHROPIC_API_KEY", "")
    if not args.model:
        raise SystemExit("defina CLAUDE_MODEL ou use --model")
    if not chave:
        raise SystemExit("defina ANTHROPIC_API_KEY no ambiente")
    revisao = args.arquivo.read_text(encoding="utf-8")
    print(
        enviar_revisao(
            revisao,
            modelo=args.model,
            chave=chave,
            base_url=args.base_url,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
