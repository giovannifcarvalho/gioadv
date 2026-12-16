"""Métricas dos stories semanais: registrar (coleta de quarta), complementar (link e dados manuais) e analisar (terça).

Por que existe: o Instagram só entrega os números de cada story enquanto ele está no ar (24 h). A tarefa
"Coleta de métricas dos stories" roda na quarta cedo, puxa os números pelo Windsor.ai e grava tudo em
desempenho.json com o subcomando "registrar". Na terça seguinte, a tarefa "Stories semanais do artigo" soma os
cliques no link ("complementar") e lê a análise ("analisar") antes de produzir os stories novos.

Uso:
  python3 desempenho.py registrar --data AAAA-MM-DD --linhas stories.json [--navegacao nav.json]
                                  [--seguidores N] [--coletado-em ISO]
  python3 desempenho.py registrar --data AAAA-MM-DD --sem-dados --obs "motivo"
  python3 desempenho.py complementar --ga4 ga4.json --ga4-desde AAAA-MM-DD
  python3 desempenho.py complementar --data AAAA-MM-DD [--toques-link N] [--manual '{"enquete": {"Sim": 9}}'] [--obs "..."]
  python3 desempenho.py analisar --data AAAA-MM-DD [--semanas 8] [--json analise.json]

Entradas do Windsor.ai: o arquivo pode ser a resposta inteira do get_data ({"data": [...]}) ou só a lista de linhas.
- --linhas: campos story_id, story_timestamp, story_permalink, story_reach, story_views, story_replies,
  story_shares, story_interactions.
- --navegacao: campos story_id, story_exits, story_taps_forward, story_taps_back, story_swipe_forward.
- --ga4: campos session_manual_campaign_name, sessions, engaged_sessions, user_engagement_duration.
  O link do story leva utm_campaign=stories-AAAA-MM-DD (data em que os stories foram feitos).

Arquivos (padrão: ao lado deste script): historico.json, desempenho.json e semanas/AAAA-MM-DD.json.
Datas e horas no fuso America/Sao_Paulo.
"""
import argparse
import json
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
TZ = ZoneInfo("America/Sao_Paulo")

CAMPOS = {  # Windsor.ai -> desempenho.json
    "story_reach": "alcance",
    "story_views": "visualizacoes",
    "story_exits": "saidas",
    "story_swipe_forward": "deslizes_avancar",
    "story_taps_forward": "toques_avancar",
    "story_taps_back": "toques_voltar",
    "story_replies": "respostas",
    "story_shares": "compartilhamentos",
    "story_interactions": "interacoes",
}
# limites para não confundir ruído com sinal (conta pequena: poucas dezenas de pessoas por story)
RUIDO_PP = 10.0   # diferença em pontos percentuais abaixo disso = dentro do ruído
RUIDO_ABS = 5     # diferença em números absolutos abaixo de 5 ou de 15% da mediana = dentro do ruído
AMOSTRA_MIN = 30  # alcance do 1º quadro abaixo disso = amostra muito pequena


# ---------- utilidades ----------

def carregar(caminho: Path, padrao):
    if not caminho.exists():
        return padrao
    texto = caminho.read_text(encoding="utf-8").strip()
    return json.loads(texto) if texto else padrao


def salvar(caminho: Path, obj) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def linhas_windsor(caminho):
    if not caminho:
        return []
    obj = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if isinstance(obj, dict):
        obj = obj.get("data") or []
    return [r for r in obj if isinstance(r, dict)]


def num(v):
    if v is None or v == "":
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return int(f) if f.is_integer() else round(f, 1)


def momento(texto: str) -> datetime:
    t = str(texto).strip().replace(" UTC", "").replace("Z", "+00:00")
    if len(t) >= 5 and t[-5] in "+-" and t[-4:].isdigit():  # +0000 -> +00:00
        t = t[:-2] + ":" + t[-2:]
    d = datetime.fromisoformat(t.replace(" ", "T", 1))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(TZ)


def pct(a, b):
    if a is None or not b:
        return None
    return round(100.0 * a / b, 1)


def soma(itens, campo):
    vals = [q.get(campo) for q in itens if q.get(campo) is not None]
    return sum(vals) if vals else None


def mediana(vals):
    vals = [v for v in vals if v is not None]
    return round(statistics.median(vals), 1) if vals else None


def br(d: str) -> str:
    return datetime.strptime(d, "%Y-%m-%d").strftime("%d/%m/%Y")


def fmt(v, sufixo=""):
    if v is None:
        return "–"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return f"{v}{sufixo}"


def entrada_vazia(data_: str, semana: dict) -> dict:
    return {
        "data": data_,
        "artigo": semana.get("artigo"),
        "tema": semana.get("tema"),
        "formato": semana.get("formato"),
        "grupo": semana.get("grupo"),
        "teste": semana.get("teste"),
        "coletado_em": None,
        "seguidores": None,
        "quadros_esperados": semana.get("quadros"),
        "mapeamento": "sem coleta",
        "quadros": [],
        "outros_stories": [],
        "link": {"toques_no_link_app": None, "sessoes_ga4": None, "sessoes_engajadas_ga4": None,
                 "segundos_engajamento_ga4": None},
        "manual": {},
        "observacoes": "",
    }


# ---------- registrar ----------

def cmd_registrar(a) -> None:
    hist = carregar(a.historico, [])
    semana = next((h for h in hist if h.get("data") == a.data), {}) or {}
    esperado = semana.get("quadros")
    arq_semana = a.historico.parent / "semanas" / f"{a.data}.json"
    if esperado is None and arq_semana.exists():
        esperado = len(carregar(arq_semana, {}).get("quadros", [])) or None

    des = carregar(a.desempenho, [])
    anterior = next((e for e in des if e.get("data") == a.data), None)
    e = entrada_vazia(a.data, semana)
    if anterior:  # não perder o que a terça já complementou (link e dados manuais)
        e["link"].update({k: v for k, v in (anterior.get("link") or {}).items() if v is not None})
        e["manual"] = anterior.get("manual") or {}
    e["quadros_esperados"] = esperado
    coletado = momento(a.coletado_em) if a.coletado_em else datetime.now(TZ)
    e["coletado_em"] = coletado.isoformat(timespec="minutes")
    e["seguidores"] = a.seguidores
    e["observacoes"] = a.obs or ""

    if a.sem_dados:
        e["mapeamento"] = "sem dados (a coleta falhou)"
    else:
        por_id = defaultdict(dict)
        for r in linhas_windsor(a.linhas) + linhas_windsor(a.navegacao):
            sid = str(r.get("story_id") or "").strip()
            if not sid:
                continue
            s = por_id[sid]
            for k, v in r.items():
                if k in CAMPOS:
                    v = num(v)
                    if v is not None:
                        s[k] = max(v, s.get(k, v))
                elif v not in (None, "") and k not in s:
                    s[k] = v
        stories = []
        for sid, s in por_id.items():
            if not s.get("story_timestamp"):
                continue
            s["story_id"] = sid
            s["_ts"] = momento(s["story_timestamp"])
            stories.append(s)
        stories.sort(key=lambda s: s["_ts"])
        inicio = datetime.combine(date.fromisoformat(a.data), datetime.min.time(), TZ)
        fim = inicio + timedelta(hours=29)  # até as 5h do dia seguinte
        do_dia = [s for s in stories if inicio <= s["_ts"] < fim]
        fora = [s for s in stories if not (inicio <= s["_ts"] < fim)]
        n = len(do_dia)
        escolhidos, extras = do_dia, []
        if n == 0:
            e["mapeamento"] = "nenhum story encontrado no dia"
        elif not esperado:
            e["mapeamento"] = f"{n} stories no dia; quantidade esperada desconhecida, usei todos"
        elif n == esperado:
            e["mapeamento"] = "exato"
        elif n > esperado:
            i0 = min(range(n - esperado + 1),
                     key=lambda i: (do_dia[i + esperado - 1]["_ts"] - do_dia[i]["_ts"], i))
            escolhidos = do_dia[i0:i0 + esperado]
            extras = do_dia[:i0] + do_dia[i0 + esperado:]
            e["mapeamento"] = (f"incerto: {n} stories no dia e {esperado} quadros esperados; "
                               f"usei os {esperado} publicados em sequência mais curta")
        else:
            e["mapeamento"] = f"incompleto: {n} de {esperado} quadros encontrados"
        for i, s in enumerate(escolhidos, 1):
            q = {"quadro": i, "story_id": s["story_id"], "publicado_em": s["_ts"].isoformat(timespec="minutes"),
                 "horas_no_ar": round((coletado - s["_ts"]).total_seconds() / 3600, 1)}
            for k, nome in CAMPOS.items():
                q[nome] = s.get(k)
            q["permalink"] = s.get("story_permalink")
            e["quadros"].append(q)
        for s in extras + fora:
            e["outros_stories"].append({"story_id": s["story_id"],
                                        "publicado_em": s["_ts"].isoformat(timespec="minutes"),
                                        "alcance": s.get("story_reach")})

    des = [x for x in des if x.get("data") != a.data] + [e]
    des.sort(key=lambda x: x.get("data", ""))
    salvar(a.desempenho, des)
    print(f"Registrado {a.data}: {e['mapeamento']}; {len(e['quadros'])} quadro(s); "
          f"{len(e['outros_stories'])} outro(s) story(s).")
    for q in e["quadros"]:
        print(f"  quadro {q['quadro']}: alcance {fmt(q['alcance'])}, saídas {fmt(q['saidas'])}, "
              f"respostas {fmt(q['respostas'])}, {q['horas_no_ar']} h no ar")


# ---------- complementar ----------

def cmd_complementar(a) -> None:
    des = carregar(a.desempenho, [])
    if a.ga4:
        por_camp = defaultdict(lambda: {"s": 0, "e": 0, "t": 0})
        for r in linhas_windsor(a.ga4):
            camp = str(r.get("session_manual_campaign_name") or "").strip().lower()
            if not camp.startswith("stories-"):
                continue
            c = por_camp[camp]
            c["s"] += num(r.get("sessions")) or 0
            c["e"] += num(r.get("engaged_sessions")) or 0
            c["t"] += num(r.get("user_engagement_duration")) or 0
        for e in des:
            camp = f"stories-{e['data']}"
            link = e.setdefault("link", {})
            if camp in por_camp:
                c = por_camp[camp]
                link.update({"sessoes_ga4": c["s"], "sessoes_engajadas_ga4": c["e"],
                             "segundos_engajamento_ga4": round(c["t"])})
            elif a.ga4_desde and e["data"] >= a.ga4_desde and link.get("sessoes_ga4") is None:
                link.update({"sessoes_ga4": 0, "sessoes_engajadas_ga4": 0, "segundos_engajamento_ga4": 0})
        print("GA4: " + (", ".join(f"{k}: {v['s']} sessões" for k, v in sorted(por_camp.items()))
                         or "nenhuma sessão com utm_campaign stories-*"))
    if a.data:
        e = next((x for x in des if x.get("data") == a.data), None)
        if e is None:
            hist = carregar(a.historico, [])
            e = entrada_vazia(a.data, next((h for h in hist if h.get("data") == a.data), {}) or {})
            des.append(e)
            des.sort(key=lambda x: x.get("data", ""))
        if a.toques_link is not None:
            e.setdefault("link", {})["toques_no_link_app"] = a.toques_link
        if a.manual:
            e.setdefault("manual", {}).update(json.loads(a.manual))
        if a.obs:
            e["observacoes"] = (e.get("observacoes", "") + " " + a.obs).strip()
        print(f"Complementado {a.data}: link {e.get('link')}, manual {e.get('manual')}")
    salvar(a.desempenho, des)


# ---------- analisar ----------

def periodo(e):
    q = e.get("quadros") or []
    if not q or not q[0].get("publicado_em"):
        return None
    h = datetime.fromisoformat(q[0]["publicado_em"]).hour
    return "antes das 9h" if h < 9 else "9h às 12h" if h < 12 else "12h às 18h" if h < 18 else "depois das 18h"


def indicadores(e):
    q = e.get("quadros") or []
    if not q or q[0].get("alcance") is None:
        return None
    q1, ql = q[0], q[-1]
    alc1 = q1["alcance"]
    perda1 = None
    if q1.get("saidas") is not None or q1.get("deslizes_avancar") is not None:
        perda1 = (q1.get("saidas") or 0) + (q1.get("deslizes_avancar") or 0)
    resp, comp, inter = soma(q, "respostas"), soma(q, "compartilhamentos"), soma(q, "interacoes")
    eng = None if resp is None and comp is None and inter is None else (resp or 0) + (comp or 0) + (inter or 0)
    link = e.get("link") or {}
    cliques, fonte = link.get("toques_no_link_app"), "app do Instagram"
    if cliques is None:
        cliques, fonte = link.get("sessoes_ga4"), "GA4 (mínimo: só conta quem aceita cookies)"
    horas = [x["horas_no_ar"] for x in q if x.get("horas_no_ar") is not None]
    return {
        "alcance_q1": alc1,
        "pct_seguidores": pct(alc1, e.get("seguidores")),
        "conclusao": pct(ql.get("alcance"), alc1) if len(q) > 1 else None,
        "perda_q1": pct(perda1, q1.get("visualizacoes") or alc1),
        "respostas": resp,
        "compartilhamentos": comp,
        "interacoes_por_100": pct(eng, alc1),
        "cliques_link": cliques,
        "fonte_cliques": fonte if cliques is not None else None,
        "ctr_link": pct(cliques, ql.get("alcance")),
        "horas_no_ar": min(horas) if horas else None,
        "quadros": len(q),
        "periodo": periodo(e),
    }


ROTULOS = [  # chave, rótulo, é porcentagem
    ("alcance_q1", "Alcance do 1º quadro", False),
    ("pct_seguidores", "Alcance do 1º quadro (% dos seguidores)", True),
    ("conclusao", "Chegaram ao último quadro (%)", True),
    ("perda_q1", "Saíram no 1º quadro (%)", True),
    ("interacoes_por_100", "Respostas + compartilhamentos + interações por 100 pessoas", True),
    ("respostas", "Respostas", False),
    ("cliques_link", "Cliques no link", False),
    ("ctr_link", "Cliques no link (% de quem viu o último quadro)", True),
]


def leitura(valor, med, porcentagem, alcance):
    if valor is None or med is None:
        return "sem comparação"
    dif = round(valor - med, 1)
    limite = RUIDO_PP if porcentagem else max(RUIDO_ABS, 0.15 * abs(med))
    sinal = f"{dif:+g}{' p.p.' if porcentagem else ''}"
    if alcance is not None and alcance < AMOSTRA_MIN:
        return f"{sinal} (amostra muito pequena)"
    if abs(dif) < limite:
        return f"{sinal}: dentro do ruído"
    return f"{sinal}: {'acima' if dif > 0 else 'abaixo'} da mediana"


def grupos(medidas, chave_fn, titulo):
    g = defaultdict(list)
    for e, k in medidas:
        rotulo = chave_fn(e, k)
        if rotulo:
            g[rotulo].append(k)
    if len(g) < 2:
        return []
    out = [f"\n### Por {titulo}\n", "| Grupo | n | Alcance 1º (mediana) | Chegaram ao fim (%) | Interações por 100 | Cliques no link |",
           "|---|---|---|---|---|---|"]
    for rot, ks in sorted(g.items(), key=lambda x: -len(x[1])):
        aviso = " (amostra pequena)" if len(ks) < 3 else ""
        out.append(f"| {rot}{aviso} | {len(ks)} | {fmt(mediana([k['alcance_q1'] for k in ks]))} | "
                   f"{fmt(mediana([k['conclusao'] for k in ks]))} | {fmt(mediana([k['interacoes_por_100'] for k in ks]))} | "
                   f"{fmt(mediana([k['cliques_link'] for k in ks]))} |")
    return out


def cmd_analisar(a) -> None:
    des = carregar(a.desempenho, [])
    e = next((x for x in des if x.get("data") == a.data), None)
    out = [f"# Desempenho dos stories de {br(a.data)}", ""]
    resultado = {"data": a.data, "registro": bool(e)}
    k = indicadores(e) if e else None
    if not e:
        out.append("Sem registro desta semana em desempenho.json: a coleta de quarta não gravou nada "
                   "(tarefa não rodou, falhou antes de gravar ou o push não entrou).")
    else:
        out += [f"- Artigo: {e.get('artigo') or '–'} (tema: {e.get('tema') or '–'})",
                f"- Formato: {e.get('formato') or '–'} ({e.get('grupo') or '–'})",
                f"- Teste da semana: {e.get('teste') or 'nenhum'}",
                f"- Coleta: {e.get('coletado_em') or '–'}; mapeamento: {e.get('mapeamento')}",
                f"- Seguidores na coleta: {fmt(e.get('seguidores'))}"]
        if e.get("observacoes"):
            out.append(f"- Observações: {e['observacoes']}")
        if e.get("manual"):
            out.append(f"- Dados enviados pelo Giovanni: {json.dumps(e['manual'], ensure_ascii=False)}")
        if e.get("outros_stories"):
            out.append(f"- Outros stories no período (fora da sequência): {len(e['outros_stories'])}")
    if k:
        q = e["quadros"]
        out += ["", "## Quadro a quadro", "",
                "| Quadro | Publicado | Alcance | % do 1º | Saídas (%) | Deslizes p/ outra conta | Toques p/ avançar (%) | Toques p/ voltar (%) | Respostas | Compart. | Interações |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for x in q:
            base = x.get("visualizacoes") or x.get("alcance")
            hora = x["publicado_em"][11:16] if x.get("publicado_em") else "–"
            out.append(f"| {x['quadro']} | {hora} ({fmt(x.get('horas_no_ar'))} h no ar) | {fmt(x.get('alcance'))} | "
                       f"{fmt(pct(x.get('alcance'), q[0]['alcance']), '%')} | {fmt(x.get('saidas'))} ({fmt(pct(x.get('saidas'), base), '%')}) | "
                       f"{fmt(x.get('deslizes_avancar'))} | {fmt(x.get('toques_avancar'))} ({fmt(pct(x.get('toques_avancar'), base), '%')}) | "
                       f"{fmt(x.get('toques_voltar'))} ({fmt(pct(x.get('toques_voltar'), base), '%')}) | {fmt(x.get('respostas'))} | "
                       f"{fmt(x.get('compartilhamentos'))} | {fmt(x.get('interacoes'))} |")
        anteriores = [x for x in des if x.get("data", "") < a.data and indicadores(x)][-a.semanas:]
        ks_ant = [indicadores(x) for x in anteriores]
        out += ["", f"## Indicadores x mediana das semanas anteriores (n = {len(ks_ant)})", "",
                "| Indicador | Esta semana | Mediana anterior | Leitura |", "|---|---|---|---|"]
        comparacao = {}
        for chave, rotulo, porcent in ROTULOS:
            med = mediana([x[chave] for x in ks_ant])
            ler = leitura(k[chave], med, porcent, k["alcance_q1"]) if ks_ant else "primeira medição"
            comparacao[chave] = {"semana": k[chave], "mediana": med, "leitura": ler}
            out.append(f"| {rotulo} | {fmt(k[chave], '%' if porcent else '')} | {fmt(med, '%' if porcent else '')} | {ler} |")
        if k["fonte_cliques"]:
            out.append(f"\nCliques no link: fonte {k['fonte_cliques']}.")

        sinais = []
        if k["alcance_q1"] < AMOSTRA_MIN:
            sinais.append(f"Alcance de {k['alcance_q1']} pessoas: amostra muito pequena; trate tudo como indício, não conclusão.")
        if k["horas_no_ar"] is not None and k["horas_no_ar"] < 18:
            sinais.append(f"Coleta com {k['horas_no_ar']} h no ar: os números podem estar incompletos.")
        if e.get("mapeamento") not in ("exato",):
            sinais.append(f"Mapeamento dos quadros: {e.get('mapeamento')}. Confira antes de tirar conclusão por quadro.")
        if k["conclusao"] is not None and k["conclusao"] < 50:
            sinais.append(f"Só {k['conclusao']}% chegaram ao último quadro (o do link).")
        quedas = []
        for i in range(len(q) - 1):
            r = pct(q[i + 1].get("alcance"), q[i].get("alcance"))
            if r is not None:
                quedas.append((round(100 - r, 1), i + 1))
        if quedas:
            pior = max(quedas)
            if pior[0] >= 30:
                sinais.append(f"Maior perda: do quadro {pior[1]} para o {pior[1] + 1} (-{pior[0]}% do alcance).")
        for x in q[:-1]:
            base = x.get("visualizacoes") or x.get("alcance")
            saiu = pct((x.get("saidas") or 0) + (x.get("deslizes_avancar") or 0), base)
            if saiu is not None and saiu >= 15:
                sinais.append(f"Quadro {x['quadro']}: {saiu}% saíram ou pularam para outra conta.")
        for x in q:
            base = x.get("visualizacoes") or x.get("alcance")
            volta = pct(x.get("toques_voltar"), base)
            if volta is not None and volta >= 10:
                sinais.append(f"Quadro {x['quadro']}: {volta}% tocaram para voltar (texto longo para o tempo de tela, "
                              f"ou vontade de reler).")
        if k["cliques_link"] in (0, None):
            sinais.append("Nenhum clique medido no link (o GA4 só conta quem aceita cookies; o print do app é a fonte melhor).")
        if e.get("teste"):
            sem = [indicadores(x) for x in anteriores if not x.get("teste") or x.get("teste") != e.get("teste")]
            if sem:
                sinais.append("Teste \"" + e["teste"] + "\" x semanas sem ele (n = " + str(len(sem)) + "): " + "; ".join(
                    f"{rot.lower()}: {leitura(k[ch], mediana([s[ch] for s in sem]), pc, k['alcance_q1'])}"
                    for ch, rot, pc in ROTULOS if ch in ("conclusao", "interacoes_por_100", "ctr_link")))
        out += ["", "## Sinais automáticos (indícios para a análise, não conclusões)", ""]
        out += [f"- {s}" for s in sinais] or ["- Nenhum sinal fora do comum."]

        medidas = [(x, indicadores(x)) for x in anteriores + [e]]
        if len(medidas) >= 2:
            out += ["", f"## Todas as semanas medidas (n = {len(medidas)})"]
            out += grupos(medidas, lambda x, kk: x.get("grupo"), "grupo")
            out += grupos(medidas, lambda x, kk: x.get("formato"), "formato")
            out += grupos(medidas, lambda x, kk: x.get("tema"), "tema do artigo")
            out += grupos(medidas, lambda x, kk: x.get("teste") or "sem teste", "teste")
            out += grupos(medidas, lambda x, kk: (lambda n: f"{n} quadro{'s' if n != 1 else ''}")(
                x.get("quadros_esperados") or kk["quadros"]), "quantidade de quadros")
            out += grupos(medidas, lambda x, kk: kk["periodo"], "horário de publicação")
        resultado.update({"indicadores": k, "comparacao": comparacao, "sinais": sinais,
                          "semanas_anteriores": len(ks_ant)})
    elif e:
        out.append("\nSem números por quadro nesta semana: " + (e.get("mapeamento") or "sem coleta") + ".")
    texto = "\n".join(out)
    print(texto)
    if a.json:
        resultado["texto"] = texto
        salvar(Path(a.json), resultado)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--historico", type=Path, default=BASE / "historico.json")
    ap.add_argument("--desempenho", type=Path, default=BASE / "desempenho.json")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("registrar")
    r.add_argument("--data", required=True, help="dia em que os stories foram feitos (AAAA-MM-DD)")
    r.add_argument("--linhas")
    r.add_argument("--navegacao")
    r.add_argument("--seguidores", type=int)
    r.add_argument("--coletado-em", dest="coletado_em")
    r.add_argument("--sem-dados", dest="sem_dados", action="store_true")
    r.add_argument("--obs")

    c = sub.add_parser("complementar")
    c.add_argument("--ga4")
    c.add_argument("--ga4-desde", dest="ga4_desde")
    c.add_argument("--data")
    c.add_argument("--toques-link", dest="toques_link", type=int)
    c.add_argument("--manual")
    c.add_argument("--obs")

    n = sub.add_parser("analisar")
    n.add_argument("--data", required=True)
    n.add_argument("--semanas", type=int, default=8)
    n.add_argument("--json")

    a = ap.parse_args()
    if a.cmd == "registrar" and not a.sem_dados and not a.linhas:
        ap.error("registrar precisa de --linhas (ou --sem-dados)")
    {"registrar": cmd_registrar, "complementar": cmd_complementar, "analisar": cmd_analisar}[a.cmd](a)


if __name__ == "__main__":
    main()
