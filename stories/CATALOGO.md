# Catálogo de formatos de stories

Uma vez por semana, às terças-feiras, o artigo do blog cujo **tema teve o melhor desempenho no Instagram como um todo** (busca no vidIQ, não só a conta do Giovanni) entre os publicados nos 7 dias anteriores vira uma sequência de stories (1080 x 1920). O formato é o que **melhor combina com o tema do artigo** e varia de uma semana para outra. O último quadro é sempre o story com o link do artigo (layout `link`).

O desempenho de cada semana é medido quadro a quadro (`desempenho.json`) e o que os números ensinam fica em `APRENDIZADOS.md`. As regras aprovadas pelo Giovanni nesse arquivo valem sobre as preferências deste catálogo, mas nunca sobre os limites da OAB, a fidelidade ao artigo e o último quadro com o link.

## Grupos (tom)

| Grupo | Objetivo | Esforço pedido ao seguidor |
|---|---|---|
| CONVERSA | puxar conversa, sem densidade | um toque (enquete, termômetro) |
| AUTORIDADE | mostrar domínio técnico, ensinar a regra | pensar um pouco (quiz, lista, comparação, pergunta) |
| LEVE | humor, cotidiano, conversa no direct | rir, completar, contar uma história |

Os grupos não dependem mais do dia da semana (até 10/12/2026 dependiam). Servem para variar o tom de uma semana para outra.

## Formatos

Notação dos quadros: `layout (+ sticker)`. Os layouts estão descritos em `gerar_stories.py`.

### CONVERSA

**C1 · Enquete rápida**: uma pergunta simples sobre o tema, com resposta de um toque.
- Quadro 1: `pergunta` + enquete com 2 opções curtas.
- Quadro 2: `link`.
- Funciona quando o artigo tem uma pergunta de sim ou não clara ("Seu contrato prevê isso?").

**C2 · Termômetro**: o seguidor diz o quanto o tema o preocupa ou o surpreende.
- Quadro 1: `pergunta` + slider de emoji (😬, 🤯, 🔥 conforme o tom).
- Quadro 2: `link`.
- Funciona para mudanças de regra, prazos e custos.

**C3 · Isso ou aquilo**: duas escolhas lado a lado, sem resposta certa.
- Quadro 1: `comparacao` (duas colunas, sem ✓/✕) + enquete com as duas opções.
- Quadro 2: `link`.
- Funciona quando o artigo opõe dois caminhos (CLT ou PJ, mútuo ou SAFE, construir ou comprar).

**C4 · Já aconteceu com você?**: uma situação concreta do dia a dia de uma startup.
- Quadro 1: `pergunta` com a situação + enquete "Já aconteceu / Ainda não".
- Quadro 2: `link`.
- Funciona quando o artigo trata de um problema comum (cliente que não paga, sócio que sai).

**C5 · Concorda ou discorda?**: a "Minha leitura" do artigo, em uma frase forte.
- Quadro 1: `citacao` + enquete "Concordo / Discordo".
- Quadro 2: `link`.
- Funciona quando o artigo tem uma opinião clara e defensável.

### AUTORIDADE

**A1 · Quiz**: uma pergunta técnica com 3 ou 4 alternativas e uma correta.
- Quadro 1: `pergunta` + quiz.
- Quadro 2: `revelacao` (resposta + explicação curta, sem sticker).
- Quadro 3: `link`.

**A2 · Mito ou verdade**: uma crença comum sobre o tema, para o seguidor julgar.
- Quadro 1: `pergunta` com a afirmação entre aspas + quiz "Mito / Verdade".
- Quadro 2: `revelacao` ("Mito." ou "Verdade." + explicação).
- Quadro 3: `link`.

**A3 · Três pontos que mudam**: o essencial do artigo em 3 itens.
- Quadro 1: `lista` (3 itens) + enquete "Qual deles pesa mais para você?" com as opções 1, 2 e 3 (rótulo curto de cada item).
- Quadro 2: `link`.

**A4 · Checklist**: o checklist "o que revisar" do artigo.
- Quadro 1: `lista` (3 a 5 itens, com marcação de checklist) + slider de emoji "Quão pronta está sua empresa?" (✅).
- Quadro 2: `link`.

**A5 · Pode ou não pode**: o limite da regra em exemplos práticos.
- Quadro 1: `pergunta` com um caso ("Cobrar por prontuário consultado pode?") + quiz "Pode / Não pode / Depende".
- Quadro 2: `comparacao` com colunas "Pode" (✓) e "Não pode" (✕), 2 a 3 itens cada.
- Quadro 3: `link`.

**A6 · O número que importa**: um prazo, percentual ou valor central do artigo.
- Quadro 1: `numero` (o número em destaque + legenda) + quiz ou enquete sobre o que ele significa.
- Quadro 2: `link`.
- Só use se o número estiver confirmado no artigo.

**A7 · Pergunte ao advogado**: caixa de perguntas sobre o tema.
- Quadro 1: `pergunta` ("Ficou dúvida sobre X?") + caixa de perguntas.
- Quadro 2: `link`.
- As respostas, quando houver, são dadas em stories posteriores, sempre em termos gerais, sem analisar caso concreto.

### LEVE

**L1 · Analogia do cotidiano**: a regra explicada com algo do dia a dia.
- Quadro 1: `citacao` com a analogia ("É como trocar de operadora levando o número.") + slider de emoji 😅.
- Quadro 2: `link`.

**L2 · Em 10 segundos**: o artigo inteiro em uma ou duas frases.
- Quadro 1: `pergunta` com título "Se você só tem 10 segundos:" e o resumo no texto + slider de emoji 💡.
- Quadro 2: `link`.

**L3 · Me conta no direct**: uma pergunta de experiência para responder em mensagem.
- Quadro 1: `pergunta` com a pergunta + chamada "ME CONTA NO DIRECT" (sticker `direct`, sem sticker do Instagram).
- Quadro 2: `link`.
- Pergunte sobre experiência ou opinião, nunca peça detalhes de um caso para analisar.

**L4 · Complete a frase**: uma frase com lacuna para o seguidor completar.
- Quadro 1: `pergunta` com a frase e uma lacuna "____" + caixa de perguntas.
- Quadro 2: `link`.

## Como escolher

1. O artigo vem pronto da tarefa agendada: o do tema que mais rendeu no Instagram como um todo na semana anterior.
2. Descarte os formatos usados nas últimas 4 semanas (arquivo `historico.json`) e os formatos em pausa em `APRENDIZADOS.md`.
3. Entre os que sobraram, de qualquer grupo, escolha o que o conteúdo do artigo sustenta melhor: só use número, mito, caso de "pode ou não pode" ou dois caminhos se o artigo tiver isso de verdade.
4. Se dois formatos couberem igualmente bem, desempate pelo desempenho medido: prefira o grupo com mais gente chegando ao último quadro e mais interações por 100 pessoas, desde que cada grupo comparado tenha pelo menos 2 semanas medidas e a diferença passe do ruído (ver `APRENDIZADOS.md`). Sem isso, prefira um grupo diferente do usado na semana anterior.
5. Se nenhum formato couber, escolha o usado há mais tempo.
6. Registre a escolha e o motivo em uma linha.

## Regras de texto

- Título: até 70 caracteres. Texto: até 180 caracteres. Itens de lista e de comparação: até 60 caracteres.
- Opções de enquete e de quiz: até 24 caracteres cada.
- Use `<strong>` para destacar um trecho do texto, no máximo uma vez por quadro.
- Linguagem do Instagram do Giovanni: direta, opinativa, sem juridiquês, sem tom de coach ou de vendedor.
- O quadro `link` repete a categoria e o título curto da capa do artigo, traz 1 ou 2 frases do ângulo e as normas centrais na referência.

## Limites da OAB (Provimento 205/2021 e Código de Ética)

- Conteúdo informativo. Nada de oferta de serviço, preço, promessa de resultado, "contrate", "agende", "especialista" ou "gratuito".
- Enquetes, perguntas e direct servem para conversa e opinião, não para captar caso. Não peça detalhes de situações concretas.
- Não opine sobre o mérito de processo em curso e não cite pessoas identificadas em acusações.
- Só use números, prazos e normas que estejam no artigo.
