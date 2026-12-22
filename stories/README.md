# Ferramentas de stories (branch `ferramentas-stories`)

Este branch não vai para o site. Ele guarda o gerador dos stories do Instagram usados pela tarefa agendada "Stories semanais do artigo" (toda terça-feira, com o artigo cujo tema mais rendeu no Instagram como um todo na semana anterior) e a medição de desempenho desses stories.

- `CATALOGO.md`: os 16 formatos, os grupos de tom e as regras de texto e da OAB.
- `modelo.html`: o visual (verde #1e392a, dourado #c2a56c, Cormorant Garamond e Lato), com os layouts.
- `gerar_stories.py`: gera os PNGs (1080 x 1920) e o roteiro dos stickers a partir de um JSON.
- `exemplo-quarta-pode-ou-nao-pode.json`: exemplo de JSON.
- `historico.json`: o que foi feito em cada semana (data, artigo, grupo, formato, quantidade de quadros, teste da semana e campanha do link), para não repetir formato e para a análise.
- `semanas/AAAA-MM-DD.json`: o JSON exato dos quadros de cada semana, para a análise da semana seguinte cruzar texto e números (e, se preciso, gerar as imagens de novo).
- `desempenho.json`: os números de cada quadro, gravados pela tarefa "Coleta de métricas dos stories" na quarta cedo (o Instagram só entrega esses números enquanto o story está no ar, 24 h), mais os toques no link (prints do app; a tarefa não usa o Google Analytics nem o Search Console).
- `desempenho.py`: registra a coleta (`registrar`), soma cliques e dados enviados pelo Giovanni (`complementar`) e gera a análise da semana (`analisar`).
- `APRENDIZADOS.md`: o arquivo vivo do que os números ensinaram, do teste em andamento e das regras aprovadas pelo Giovanni.

Uso:

    pip install playwright && python3 -m playwright install chromium
    python3 stories/gerar_stories.py dados.json saida --logo caminho/para/assets/logo.png
    python3 stories/desempenho.py analisar --data AAAA-MM-DD

Os commits neste branch levam [CF-Pages-Skip] para o Cloudflare Pages não criar prévia.
