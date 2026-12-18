"""Copia os números da semana do Google Analytics (GA4) e do Search Console para uma
planilha privada do Google Sheets, que a revisão semanal do blog lê às sextas-feiras.

Roda no GitHub Actions (.github/workflows/metricas-semanais.yml). Os números NÃO ficam
no repositório, que é público: vão só para a planilha.

Variáveis de ambiente (cadastradas como segredos do repositório).
Acesso com a conta Google do Giovanni (OAuth, o modo em uso):
  GOOGLE_OAUTH_CLIENT_ID, GOOGLE_OAUTH_CLIENT_SECRET e GOOGLE_OAUTH_REFRESH_TOKEN
Ou, alternativa, com uma conta de serviço do Google Cloud:
  GOOGLE_SA_KEY     conteúdo do arquivo JSON da conta de serviço
Sempre:
  GA4_PROPERTY_ID   número da propriedade do GA4 (ex.: 494492840)
  GSC_SITE          propriedade do Search Console (ex.: sc-domain:giovannidecarvalho.adv.br)
  SHEET_ID          o código da planilha (o trecho entre /d/ e /edit no endereço)

Abas que o script reescreve a cada execução (as demais abas da planilha ficam intactas):
  info            data da execução e janelas usadas
  ga4_totais      sessões, sessões engajadas e tempo de engajamento por semana (sem quebra)
  ga4_paginas     por dia e página, de D-29 a D-1
  ga4_canais      por semana, página de entrada e canal
  ga4_eventos     eventos por dia e página, de D-29 a D-1
  gsc_paginas     por dia e página, de D-29 a D-3
  gsc_consultas   por semana, consulta e página
D = dia da execução, no fuso America/Sao_Paulo.
"""

import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

from google.oauth2 import credentials as user_credentials
from google.oauth2 import service_account
from googleapiclient.discovery import build

ESCOPOS = [
    "https://www.googleapis.com/auth/analytics.readonly",
    "https://www.googleapis.com/auth/webmasters.readonly",
    "https://www.googleapis.com/auth/spreadsheets",
]


def janelas(hoje):
    d = lambda n: (hoje - dt.timedelta(days=n)).isoformat()
    return {
        "ga4_semana_medida": (d(7), d(1)),
        "ga4_semana_anterior": (d(14), d(8)),
        "ga4_28_dias": (d(29), d(1)),
        "gsc_semana_medida": (d(9), d(3)),
        "gsc_semana_anterior": (d(16), d(10)),
        "gsc_28_dias": (d(29), d(3)),
    }


# ---------- GA4 ----------

def ga4_relatorio(ga, prop, inicio, fim, dimensoes, metricas):
    linhas, offset = [], 0
    while True:
        corpo = {
            "dateRanges": [{"startDate": inicio, "endDate": fim}],
            "dimensions": [{"name": x} for x in dimensoes],
            "metrics": [{"name": x} for x in metricas],
            "limit": 100000,
            "offset": offset,
        }
        r = ga.properties().runReport(property=f"properties/{prop}", body=corpo).execute()
        for row in r.get("rows", []):
            linhas.append([v["value"] for v in row.get("dimensionValues", [])]
                          + [v["value"] for v in row.get("metricValues", [])])
        offset += 100000
        if offset >= int(r.get("rowCount", 0)):
            return linhas


def data_ga4(valor):  # 20261217 -> 2026-12-17
    return f"{valor[:4]}-{valor[4:6]}-{valor[6:]}"


# ---------- Search Console ----------

def gsc_consulta(sc, site, inicio, fim, dimensoes):
    linhas, inicio_linha = [], 0
    while True:
        corpo = {"startDate": inicio, "endDate": fim, "dimensions": dimensoes,
                 "rowLimit": 25000, "startRow": inicio_linha, "dataState": "final"}
        r = sc.searchanalytics().query(siteUrl=site, body=corpo).execute()
        rows = r.get("rows", [])
        for row in rows:
            linhas.append(row["keys"] + [row["clicks"], row["impressions"], round(row["position"], 2)])
        if len(rows) < 25000:
            return linhas
        inicio_linha += 25000


# ---------- Planilha ----------

def numero(v):
    """Converte "12" e "3.5" em número, para a planilha não guardar texto."""
    if isinstance(v, str):
        try:
            return int(v)
        except ValueError:
            try:
                return float(v)
            except ValueError:
                return v
    return v


def gravar_abas(sheets, sheet_id, abas):
    existentes = {s["properties"]["title"] for s in
                  sheets.spreadsheets().get(spreadsheetId=sheet_id).execute()["sheets"]}
    novas = [{"addSheet": {"properties": {"title": t}}} for t in abas if t not in existentes]
    if novas:
        sheets.spreadsheets().batchUpdate(spreadsheetId=sheet_id, body={"requests": novas}).execute()
    for titulo, valores in abas.items():
        sheets.spreadsheets().values().clear(spreadsheetId=sheet_id, range=f"'{titulo}'").execute()
        sheets.spreadsheets().values().update(
            spreadsheetId=sheet_id, range=f"'{titulo}'!A1",
            valueInputOption="RAW", body={"values": [valores[0]] + [[numero(c) for c in l] for l in valores[1:]]}).execute()
        print(f"{titulo}: {len(valores) - 1} linha(s)")


def main():
    oauth = ("GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_SECRET", "GOOGLE_OAUTH_REFRESH_TOKEN")
    usa_oauth = not os.environ.get("GOOGLE_SA_KEY")  # sem chave de conta de serviço, usa a conta Google
    exigidos = (oauth if usa_oauth else ("GOOGLE_SA_KEY",)) + ("GA4_PROPERTY_ID", "GSC_SITE", "SHEET_ID")
    faltando = [v for v in exigidos if not os.environ.get(v)]
    if faltando:
        sys.exit("Faltam os segredos: " + ", ".join(faltando))

    if usa_oauth:
        cred = user_credentials.Credentials(
            None,
            refresh_token=os.environ["GOOGLE_OAUTH_REFRESH_TOKEN"].strip(),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.environ["GOOGLE_OAUTH_CLIENT_ID"].strip(),
            client_secret=os.environ["GOOGLE_OAUTH_CLIENT_SECRET"].strip(),
            scopes=ESCOPOS)
    else:
        cred = service_account.Credentials.from_service_account_info(
            json.loads(os.environ["GOOGLE_SA_KEY"]), scopes=ESCOPOS)
    ga = build("analyticsdata", "v1beta", credentials=cred, cache_discovery=False)
    sc = build("searchconsole", "v1", credentials=cred, cache_discovery=False)
    sheets = build("sheets", "v4", credentials=cred, cache_discovery=False)
    prop, site, sheet_id = os.environ["GA4_PROPERTY_ID"], os.environ["GSC_SITE"], os.environ["SHEET_ID"]

    agora = dt.datetime.now(ZoneInfo("America/Sao_Paulo"))
    j = janelas(agora.date())
    abas = {}

    abas["info"] = [["campo", "valor"], ["executado_em", agora.isoformat(timespec="minutes")],
                    ["propriedade_ga4", prop], ["site_search_console", site]] + \
                   [[k, f"{a} a {b}"] for k, (a, b) in j.items()]

    # 1. GA4: totais por semana, sem quebra
    tot = [["semana", "inicio", "fim", "sessions", "engaged_sessions", "user_engagement_duration"]]
    for nome in ("ga4_semana_medida", "ga4_semana_anterior"):
        a, b = j[nome]
        r = ga4_relatorio(ga, prop, a, b, [], ["sessions", "engagedSessions", "userEngagementDuration"])
        tot.append([nome, a, b] + (r[0] if r else ["0", "0", "0"]))
    abas["ga4_totais"] = tot

    a, b = j["ga4_28_dias"]
    # 2. GA4: por dia e página
    r = ga4_relatorio(ga, prop, a, b, ["date", "pagePath"],
                      ["screenPageViews", "sessions", "engagedSessions", "userEngagementDuration"])
    abas["ga4_paginas"] = [["date", "page_path", "screen_page_views", "sessions", "engaged_sessions",
                            "user_engagement_duration"]] + [[data_ga4(x[0])] + x[1:] for x in sorted(r)]

    # 4. GA4: eventos por dia e página
    r = ga4_relatorio(ga, prop, a, b, ["date", "pagePath", "eventName"], ["eventCount"])
    abas["ga4_eventos"] = [["date", "page_path", "event_name", "event_count"]] + \
                          [[data_ga4(x[0])] + x[1:] for x in sorted(r)]

    # 3. GA4: página de entrada e canal, por semana
    can = [["semana", "landing_page", "session_default_channel_group", "sessions", "engaged_sessions"]]
    for nome in ("ga4_semana_medida", "ga4_semana_anterior"):
        a2, b2 = j[nome]
        for x in ga4_relatorio(ga, prop, a2, b2, ["landingPage", "sessionDefaultChannelGroup"],
                               ["sessions", "engagedSessions"]):
            can.append([nome] + x)
    abas["ga4_canais"] = can

    # 5. Search Console: por dia e página
    a, b = j["gsc_28_dias"]
    abas["gsc_paginas"] = [["date", "page", "clicks", "impressions", "position"]] + \
                          sorted(gsc_consulta(sc, site, a, b, ["date", "page"]))

    # 6. Search Console: consulta e página, por semana
    q = [["semana", "query", "page", "clicks", "impressions", "position"]]
    for nome in ("gsc_semana_medida", "gsc_semana_anterior"):
        a2, b2 = j[nome]
        for x in gsc_consulta(sc, site, a2, b2, ["query", "page"]):
            q.append([nome] + x)
    abas["gsc_consultas"] = q

    gravar_abas(sheets, sheet_id, abas)
    print("Planilha atualizada.")


if __name__ == "__main__":
    main()
