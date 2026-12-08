from datetime import date

import pandas as pd
import streamlit as st

from core import db
from core.crud import F, crud
from core.pe import TIPO_REUNIAO
from core.ui import dt, kpi, kpi_row, page_header, section

page_header("Reuniões de Análise Estratégica", "Pautas, atas e decisões das RAEs e revisões do plano", "groups", "Execução")

df = db.query("SELECT * FROM pe_reunioes ORDER BY data DESC")
hoje = pd.Timestamp(date.today())
prox = df["proxima"].dropna()
prox_fut = prox[prox >= hoje].min() if len(prox) else None
ult = df["data"].max() if len(df) else None

kpi_row([
    kpi("Reuniões registradas", str(len(df)), "groups", "blue"),
    kpi("Este ano", str(int((df["data"].dt.year == hoje.year).sum()) if len(df) else 0), "event", "teal"),
    kpi("Última reunião", dt(ult) if ult is not None and pd.notna(ult) else "—", "history", "purple"),
    kpi("Próxima prevista", dt(prox_fut) if prox_fut is not None and pd.notna(prox_fut) else "—", "event_upcoming", "orange"),
])

rec = crud("pe_reunioes", [
    F("data", "Data", "date", required=True, default="today", width="small"),
    F("tipo", "Tipo", "select", options=TIPO_REUNIAO, default="mensal"),
    F("titulo", "Título", required=True, width="large"),
    F("participantes", "Participantes", "textarea", list=False),
    F("pauta", "Pauta", "textarea", list=False),
    F("ata", "Ata / discussões", "textarea", list=False),
    F("decisoes", "Decisões e encaminhamentos", "textarea", list=False),
    F("proxima", "Próxima reunião", "date"),
], "Reunião", df=df, search=["titulo", "pauta", "ata", "decisoes"], filters=["tipo"], label_field="titulo")

if rec:
    section(f"{rec['titulo']} · {dt(rec['data'])}", "description")
    c1, c2 = st.columns(2)
    for col, (k, label) in zip([c1, c2, c1, c2], [("participantes", "Participantes"), ("pauta", "Pauta"),
                                                  ("ata", "Ata"), ("decisoes", "Decisões e encaminhamentos")]):
        with col.container(border=True):
            st.markdown(f"**{label}**")
            st.markdown(str(rec.get(k) or "_não informado_").replace("\n", "  \n"))
