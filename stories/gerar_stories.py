"""Gera os stories (1080 x 1920 PNG) de um artigo a partir de um JSON.

Uso:
  python3 gerar_stories.py dados.json pasta_saida --logo caminho/logo.png [--fontes pasta]

Saída: <prefixo>-1.png, <prefixo>-2.png, ... e <prefixo>-roteiro.md (stickers a colocar em cada quadro).
Se a pasta de fontes não tiver Cormorant.ttf, Lato-Regular.ttf e Lato-Bold.ttf, elas são baixadas do google/fonts.

JSON:
{
  "prefixo": "story-rnds",
  "formato": "A5 · Pode ou não pode",
  "categoria": "LGPD e saúde digital",
  "quadros": [ { ...quadro... }, ... ]
}

Quadro (campos comuns): layout, selo (opcional), sticker {tipo, pergunta, opcoes, correta, emoji, url}, chamada (opcional)
Layouts e campos próprios:
  pergunta   titulo, texto
  lista      titulo, itens[], checklist (true = caixas em vez de números)
  comparacao titulo (opcional), colunas: [{titulo, marca ("✓", "✕" ou ""), itens[]}, {...}]
  numero     numero, unidade (opcional), texto
  revelacao  veredito, pergunta (retomada, opcional), texto
  citacao    citacao, assinatura (padrão "MINHA LEITURA")
  link       titulo, texto, referencia
Tipos de sticker: enquete, quiz, slider, perguntas, link, direct (chamada para o direct, sem sticker), nenhum.
Texto e itens aceitam <strong>...</strong> para destaque.
"""
import argparse
import html
import json
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
FONTES = {
    "Cormorant.ttf": "ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf",
    "Lato-Regular.ttf": "ofl/lato/Lato-Regular.ttf",
    "Lato-Bold.ttf": "ofl/lato/Lato-Bold.ttf",
}
# espaço livre (px) reservado para cada sticker do Instagram, e chamada padrão
STICKERS = {
    "enquete": (230, "RESPONDA NA ENQUETE"),
    "quiz": (400, "QUAL É A RESPOSTA?"),
    "slider": (190, "ARRASTE PARA RESPONDER"),
    "perguntas": (300, "MANDE SUA RESPOSTA"),
    "link": (140, "LEIA O ARTIGO COMPLETO"),
    "direct": (40, "ME CONTA NO DIRECT"),
    "nenhum": (0, ""),
}
SELOS = {"link": "NOVO NO BLOG", "revelacao": "RESPOSTA", "citacao": "MINHA LEITURA",
         "numero": "O NÚMERO", "lista": "O ESSENCIAL", "comparacao": "NA PRÁTICA", "pergunta": "PARA PENSAR"}


def esc(t: str) -> str:
    """Escapa o texto, mantendo apenas <strong> como marcação."""
    return html.escape(t or "").replace("&lt;strong&gt;", "<strong>").replace("&lt;/strong&gt;", "</strong>")


def corpo(q: dict) -> str:
    lay = q["layout"]
    if lay in ("pergunta", "link"):
        h = f'<h1 class="titulo">{esc(q["titulo"])}</h1><div class="filete"></div>'
        if q.get("texto"):
            h += f'<p class="texto">{esc(q["texto"])}</p>'
        if lay == "link" and q.get("referencia"):
            h += f'<p class="referencia">{esc(q["referencia"])}</p>'
        return h
    if lay == "lista":
        itens = ""
        for i, it in enumerate(q["itens"], 1):
            marca = '<span class="check">✓</span>' if q.get("checklist") else f'<span class="n">{i}</span>'
            itens += f'<li class="item">{marca}<span>{esc(it)}</span></li>'
        return f'<h1 class="titulo menor">{esc(q["titulo"])}</h1><ol class="lista">{itens}</ol>'
    if lay == "comparacao":
        h = f'<h1 class="titulo menor">{esc(q["titulo"])}</h1>' if q.get("titulo") else ""
        cols = ""
        for c in q["colunas"]:
            m = f'<span class="m">{esc(c.get("marca", ""))}</span>' if c.get("marca") else ""
            lis = "".join(f"<li>{esc(i)}</li>" for i in c["itens"])
            cols += f'<div class="coluna"><h2>{m}{esc(c["titulo"])}</h2><ul>{lis}</ul></div>'
        return h + f'<div class="comparacao">{cols}</div>'
    if lay == "numero":
        un = f'<small>{esc(q["unidade"])}</small>' if q.get("unidade") else ""
        return f'<div class="numero">{esc(q["numero"])}{un}</div><div class="filete"></div><p class="texto">{esc(q["texto"])}</p>'
    if lay == "revelacao":
        h = f'<p class="pergunta-retomada">{esc(q["pergunta"])}</p>' if q.get("pergunta") else ""
        return h + f'<div class="veredito">{esc(q["veredito"])}</div><div class="filete"></div><p class="texto">{esc(q["texto"])}</p>'
    if lay == "citacao":
        ass = esc(q.get("assinatura", "MINHA LEITURA"))
        return f'<div class="aspas">“</div><p class="citacao">{esc(q["citacao"])}</p><p class="assinatura">— {ass}</p>'
    raise ValueError(f"layout desconhecido: {lay}")


def garantir_fontes(pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, caminho in FONTES.items():
        alvo = pasta / nome
        if not alvo.exists() or alvo.stat().st_size < 50_000:
            urllib.request.urlretrieve(f"https://raw.githubusercontent.com/google/fonts/main/{caminho}", alvo)


def roteiro(dados: dict) -> str:
    linhas = [f"# Stories: {dados.get('formato', '')}", ""]
    for i, q in enumerate(dados["quadros"], 1):
        st = q.get("sticker", {"tipo": "nenhum"})
        tipo = st["tipo"]
        linhas.append(f"**Story {i}** ({q['layout']})")
        if tipo == "enquete":
            linhas.append(f"- Sticker de enquete: \"{st['pergunta']}\" | opções: " + " / ".join(st["opcoes"]))
        elif tipo == "quiz":
            ops = [f"{o} (correta)" if j == st.get("correta") else o for j, o in enumerate(st["opcoes"])]
            linhas.append(f"- Sticker de quiz: \"{st['pergunta']}\" | opções: " + " / ".join(ops))
        elif tipo == "slider":
            linhas.append(f"- Sticker de slider: \"{st['pergunta']}\" | emoji: {st.get('emoji', '🔥')}")
        elif tipo == "perguntas":
            linhas.append(f"- Sticker de perguntas: \"{st['pergunta']}\"")
        elif tipo == "link":
            linhas.append(f"- Sticker de link: {st.get('url', '')} | texto do sticker: \"{st.get('pergunta', 'Ler o artigo')}\"")
        elif tipo == "direct":
            linhas.append("- Sem sticker: a chamada já convida a responder pelo direct")
        else:
            linhas.append("- Sem sticker")
        linhas.append("- Coloque o sticker no espaço vazio logo abaixo da seta.") if tipo not in ("nenhum", "direct") else None
        linhas.append("")
    return "\n".join(l for l in linhas if l is not None)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dados")
    ap.add_argument("saida")
    ap.add_argument("--logo", required=True)
    ap.add_argument("--fontes", default=str(BASE / "fontes"))
    a = ap.parse_args()

    dados = json.loads(Path(a.dados).read_text(encoding="utf-8"))
    saida = Path(a.saida).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    fontes = Path(a.fontes).resolve()
    garantir_fontes(fontes)
    modelo = (BASE / "modelo.html").read_text(encoding="utf-8")
    prefixo = dados.get("prefixo", "story")
    problemas = []

    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": 1080, "height": 1920})
        for i, q in enumerate(dados["quadros"], 1):
            tipo = q.get("sticker", {}).get("tipo", "nenhum")
            espaco, chamada_padrao = STICKERS[tipo]
            chamada = q.get("chamada", chamada_padrao)
            seta = '<span class="seta">↓</span>' if tipo not in ("nenhum", "direct") else ""
            chamada_html = f'<div class="chamada">{esc(chamada)}{seta}</div>' if chamada else ""
            if chamada and tipo == "nenhum":
                espaco = 70
            pagina = (modelo
                      .replace("{{fontes}}", fontes.as_uri())
                      .replace("{{logo}}", Path(a.logo).resolve().as_uri())
                      .replace("{{selo}}", esc(q.get("selo", SELOS[q["layout"]])))
                      .replace("{{categoria}}", esc(dados["categoria"]))
                      .replace("{{corpo}}", corpo(q))
                      .replace("{{chamada}}", chamada_html)
                      .replace("{{espaco}}", str(espaco)))
            tmp = saida / "_render.html"
            tmp.write_text(pagina, encoding="utf-8")
            pg.goto(tmp.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            arq = saida / f"{prefixo}-{i}.png"
            pg.screenshot(path=str(arq))
            escala = pg.evaluate("document.body.dataset.escala")
            cabe = pg.evaluate("document.body.dataset.cabe")
            print(f"{arq.name}: layout {q['layout']}, escala {escala}, cabe {cabe}")
            if cabe != "sim" or float(escala) < 0.8:
                problemas.append(f"{arq.name}: texto longo demais (escala {escala}); encurte o texto")
            tmp.unlink()
        nav.close()

    (saida / f"{prefixo}-roteiro.md").write_text(roteiro(dados), encoding="utf-8")
    if problemas:
        print("ATENÇÃO:\n" + "\n".join(problemas))


if __name__ == "__main__":
    main()
