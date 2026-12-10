# Ferramentas de stories (branch `ferramentas-stories`)

Este branch não vai para o site. Ele guarda o gerador dos stories do Instagram usados pela tarefa agendada "Stories semanais" (toda segunda-feira, com o artigo de maior engajamento da semana anterior).

- `CATALOGO.md`: os 16 formatos, os grupos de tom e as regras de texto e da OAB.
- `modelo.html`: o visual (verde #1e392a, dourado #c2a56c, Cormorant Garamond e Lato), com os layouts.
- `gerar_stories.py`: gera os PNGs (1080 x 1920) e o roteiro dos stickers a partir de um JSON.
- `exemplo-quarta-pode-ou-nao-pode.json`: exemplo de JSON.
- `historico.json`: formatos já usados (data, artigo, formato), para não repetir.

Uso:

    pip install playwright && python3 -m playwright install chromium
    python3 stories/gerar_stories.py dados.json saida --logo caminho/para/assets/logo.png

Os commits neste branch levam [CF-Pages-Skip] para o Cloudflare Pages não criar prévia.
