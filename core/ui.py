"""Design system do Kilovera Planejamento Estratégico: CSS, formatação, cabeçalhos, KPIs, badges e gráficos."""
from __future__ import annotations

import html
import io
from datetime import date, datetime

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ── Paleta ──────────────────────────────────────────────────────────────────
C = {
    "blue": "#2563EB", "blue_l": "#DBEAFE", "teal": "#14B8A6", "teal_l": "#CCFBF1",
    "green": "#10B981", "green_l": "#D1FAE5", "orange": "#F59E0B", "orange_l": "#FEF3C7",
    "red": "#EF4444", "red_l": "#FEE2E2", "purple": "#8B5CF6", "purple_l": "#EDE9FE",
    "gray": "#64748B", "gray_l": "#F1F5F9", "ink": "#0F172A", "muted": "#64748B",
}
SERIES = ["#2563EB", "#14B8A6", "#F59E0B", "#EF4444", "#8B5CF6", "#10B981", "#64748B", "#EC4899"]

import base64 as _b64
from pathlib import Path as _Path

_LOGO_FILE = _Path(__file__).resolve().parent.parent / "assets" / "icon.png"
_LOGO_B64 = _b64.b64encode(_LOGO_FILE.read_bytes()).decode() if _LOGO_FILE.exists() else ""
LOGO_SVG = (f'<img src="data:image/png;base64,{_LOGO_B64}" alt="Kilovera" '
            'style="width:100%;height:100%;object-fit:cover;border-radius:22%;display:block"/>')
LOGO_PATH = str(_LOGO_FILE)

# ── Plotly ──────────────────────────────────────────────────────────────────
_tpl = go.layout.Template()
_tpl.layout = go.Layout(
    font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
    colorway=SERIES,
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=8, r=8, t=36, b=8),
    xaxis=dict(gridcolor="#EEF2F7", linecolor="#E2E8F0", zeroline=False, tickfont=dict(color="#64748B"), automargin=True),
    yaxis=dict(gridcolor="#EEF2F7", linecolor="rgba(0,0,0,0)", zeroline=False, tickfont=dict(color="#64748B")),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
    hoverlabel=dict(bgcolor="#0F172A", font=dict(color="#F8FAFC", family="Inter"), bordercolor="#0F172A"),
    title=dict(font=dict(family="Sora, Inter", size=14, color="#0F172A"), x=0, xanchor="left"),
    separators=",.",
)
pio.templates["bk"] = _tpl
pio.templates.default = "plotly_white+bk"


def chart(fig: go.Figure, height: int = 320, key: str | None = None) -> None:
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "locale": "pt-BR"}, key=key)


# ── Formatação ──────────────────────────────────────────────────────────────
def brl(v, decimals: int = 2) -> str:
    try:
        v = float(v or 0)
    except (TypeError, ValueError):
        v = 0.0
    s = f"{abs(v):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'-' if v < 0 else ''}R$ {s}"


def brl_short(v) -> str:
    v = float(v or 0)
    a = abs(v)
    if a >= 1_000_000:
        s = f"{v/1_000_000:.2f} mi"
    elif a >= 10_000:
        s = f"{v/1_000:.1f} mil"
    else:
        return brl(v)
    return "R$ " + s.replace(".", ",")


def num(v, decimals: int = 0) -> str:
    v = float(v or 0)
    return f"{v:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v, decimals: int = 1) -> str:
    return f"{float(v or 0):.{decimals}f}%".replace(".", ",")


def dt(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT:
        return "—"
    if isinstance(v, str):
        try:
            v = datetime.fromisoformat(v)
        except ValueError:
            return v
    try:
        if pd.isna(v):
            return "—"
    except (TypeError, ValueError):
        pass
    return v.strftime("%d/%m/%Y")


MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
MESES_FULL = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto",
              "Setembro", "Outubro", "Novembro", "Dezembro"]


def ym_label(s: str) -> str:
    y, m = s.split("-")
    return f"{MESES[int(m)-1]}/{y[2:]}"


# ── CSS global ──────────────────────────────────────────────────────────────
_CSS = """
<style>
:root{
  --bk-ink:#0F172A; --bk-muted:#64748B; --bk-line:#E2E8F0; --bk-card:#FFFFFF;
  --bk-blue:#2563EB; --bk-teal:#14B8A6; --bk-shadow:0 1px 2px rgba(15,23,42,.04),0 8px 24px -12px rgba(15,23,42,.12);
}
html, body, [class*="st-"] { -webkit-font-smoothing: antialiased; }
.stMainBlockContainer, [data-testid="stMainBlockContainer"]{ padding-top:1.6rem; padding-bottom:3rem; max-width:1480px; }
header[data-testid="stHeader"]{ background:transparent; }
[data-testid="stSidebarHeader"]{ padding-bottom:.25rem; }
[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"]{ border-color:#1E2B45; }
[data-testid="stSidebarNav"] a span{ font-weight:500; }
[data-testid="stSidebarNav"] header, [data-testid="stNavSectionHeader"]{ color:#64748B !important; letter-spacing:.08em; font-size:.68rem !important; text-transform:uppercase; font-weight:600; }
[data-testid="stSidebarNav"] a[aria-current="page"]{ background:linear-gradient(90deg,rgba(59,130,246,.22),rgba(59,130,246,.06)); }
[data-testid="stSidebarNav"] a[aria-current="page"] span{ color:#F8FAFC !important; }

/* containers com borda = cards */
[data-testid="stVerticalBlockBorderWrapper"], .stVerticalBlock[class*="border"]{ }
div[data-testid="stForm"]{ background:var(--bk-card); box-shadow:var(--bk-shadow); }

/* métricas nativas */
[data-testid="stMetric"]{ background:var(--bk-card); border:1px solid var(--bk-line); border-radius:14px; padding:14px 16px; box-shadow:var(--bk-shadow); }
[data-testid="stMetricValue"]{ font-variant-numeric:tabular-nums; font-weight:650; }

/* tabs */
.stTabs [data-baseweb="tab-list"]{ gap:4px; border-bottom:1px solid var(--bk-line); }
.stTabs [data-baseweb="tab"]{ padding:8px 14px; border-radius:10px 10px 0 0; font-weight:550; }
.stTabs [aria-selected="true"]{ background:#fff; }

/* dataframes */
[data-testid="stDataFrame"]{ border-radius:12px; overflow:hidden; box-shadow:var(--bk-shadow); }

/* botões */
.stButton>button, .stDownloadButton>button, .stFormSubmitButton>button{ font-weight:600; border-radius:10px; }
.stButton>button[kind="primary"], .stFormSubmitButton>button[kind="primary"]{ box-shadow:0 6px 16px -8px rgba(37,99,235,.7); }

/* ── Cabeçalho de página ── */
.bk-ph{ display:flex; align-items:center; gap:14px; margin:0 0 1.1rem 0; }
.bk-ph-icon{ width:46px; height:46px; border-radius:13px; display:flex; align-items:center; justify-content:center;
  background:linear-gradient(135deg,#2563EB,#14B8A6); color:#fff; box-shadow:0 10px 24px -12px rgba(37,99,235,.8); flex:0 0 auto; }
.bk-ph-icon span{ font-family:'Material Symbols Rounded'; font-size:26px; line-height:1; font-variation-settings:'FILL' 1; }
.bk-ph-title{ font-family:Sora,Inter,sans-serif; font-weight:650; font-size:1.55rem; color:var(--bk-ink); letter-spacing:-.02em; line-height:1.15; }
.bk-ph-sub{ color:var(--bk-muted); font-size:.92rem; margin-top:2px; }
.bk-crumb{ color:#94A3B8; font-size:.74rem; text-transform:uppercase; letter-spacing:.09em; font-weight:600; }

/* ── KPI cards ── */
.bk-kpis{ display:grid; grid-template-columns:repeat(auto-fit,minmax(178px,1fr)); gap:14px; margin:.2rem 0 1.1rem; }
.bk-kpi{ background:#fff; border:1px solid var(--bk-line); border-radius:16px; padding:16px 18px; box-shadow:var(--bk-shadow); position:relative; overflow:hidden; }
.bk-kpi:before{ content:""; position:absolute; inset:0 auto 0 0; width:4px; background:var(--acc); }
.bk-kpi-top{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; }
.bk-kpi-label{ color:var(--bk-muted); font-size:.78rem; font-weight:600; text-transform:uppercase; letter-spacing:.05em; }
.bk-kpi-ico{ width:34px; height:34px; border-radius:10px; display:flex; align-items:center; justify-content:center; background:var(--accl); color:var(--acc); }
.bk-kpi-ico span{ font-family:'Material Symbols Rounded'; font-size:20px; font-variation-settings:'FILL' 1; }
.bk-kpi-value{ font-family:Sora,Inter,sans-serif; font-size:clamp(1.05rem,1.3vw,1.45rem); font-weight:650; color:var(--bk-ink); margin-top:6px; font-variant-numeric:tabular-nums; letter-spacing:-.02em; white-space:nowrap; }
.bk-kpi-foot{ font-size:.8rem; color:var(--bk-muted); margin-top:4px; }
.bk-up{ color:#059669; font-weight:600; } .bk-down{ color:#DC2626; font-weight:600; }

/* ── badges ── */
.bk-badge{ display:inline-flex; align-items:center; gap:4px; padding:2px 10px; border-radius:999px; font-size:.75rem; font-weight:600; background:var(--bg); color:var(--fg); white-space:nowrap; }

/* ── seção ── */
.bk-sec{ font-family:Sora,Inter,sans-serif; font-weight:600; font-size:1.02rem; color:var(--bk-ink); margin:.4rem 0 .5rem; display:flex; align-items:center; gap:8px; }
.bk-sec span.ms{ font-family:'Material Symbols Rounded'; color:var(--bk-blue); font-size:20px; font-variation-settings:'FILL' 1; }

/* ── kanban ── */
.bk-col-h{ display:flex; justify-content:space-between; align-items:center; padding:10px 12px; border-radius:12px; background:#fff; border:1px solid var(--bk-line); margin-bottom:8px; border-top:3px solid var(--acc); }
.bk-col-h b{ font-size:.86rem; color:var(--bk-ink); } .bk-col-h small{ color:var(--bk-muted); font-weight:600; }
.bk-card{ background:#fff; border:1px solid var(--bk-line); border-radius:12px; padding:10px 12px; margin-bottom:8px; box-shadow:var(--bk-shadow); }
.bk-card-t{ font-weight:600; color:var(--bk-ink); font-size:.88rem; line-height:1.3; }
.bk-card-s{ color:var(--bk-muted); font-size:.78rem; margin-top:2px; }
.bk-card-v{ font-weight:650; color:var(--bk-blue); font-size:.86rem; margin-top:6px; font-variant-numeric:tabular-nums; }

/* ── listas compactas ── */
.bk-list{ display:flex; flex-direction:column; gap:6px; }
.bk-li{ display:flex; justify-content:space-between; align-items:center; gap:10px; padding:9px 12px; background:#fff; border:1px solid var(--bk-line); border-radius:11px; }
.bk-li-t{ font-weight:550; color:var(--bk-ink); font-size:.86rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.bk-li-s{ color:var(--bk-muted); font-size:.76rem; }
.bk-li-v{ font-weight:650; font-variant-numeric:tabular-nums; font-size:.86rem; white-space:nowrap; }
.bk-empty{ padding:22px; text-align:center; color:#94A3B8; border:1px dashed #CBD5E1; border-radius:12px; background:#FAFBFD; font-size:.88rem; }

/* marca no topo da sidebar */
[data-testid="stSidebarHeader"] > div:first-child{ display:flex; align-items:center; gap:10px; }
img[data-testid="stSidebarLogo"]{ height:38px !important; width:38px; object-fit:cover; border-radius:10px; }
[data-testid="stSidebarHeader"] > div:first-child::after{ content:"Kilovera"; font-family:Sora,Inter,sans-serif; font-weight:700; font-size:1.12rem; color:#F8FAFC; letter-spacing:-.01em; }

/* sidebar user */
.bk-side-brand{ display:flex; align-items:center; gap:10px; padding:2px 4px 6px; }
.bk-side-brand .lg{ width:36px; height:36px; }
.bk-side-brand b{ font-family:Sora,Inter; color:#F8FAFC; font-size:1.05rem; letter-spacing:-.01em; }
.bk-side-brand small{ display:block; color:#64748B; font-size:.7rem; margin-top:-2px; }
.bk-user{ display:flex; align-items:center; gap:10px; padding:10px; border-radius:12px; background:#15213A; border:1px solid #1E2B45; }
.bk-avatar{ width:34px; height:34px; border-radius:50%; background:linear-gradient(135deg,#3B82F6,#14B8A6); color:#fff; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:.85rem; }
.bk-user b{ color:#F1F5F9; font-size:.85rem; display:block; line-height:1.1; } .bk-user small{ color:#64748B; font-size:.72rem; }

/* progress */
.bk-prog{ height:8px; border-radius:99px; background:#EEF2F7; overflow:hidden; }
.bk-prog > div{ height:100%; border-radius:99px; background:linear-gradient(90deg,#2563EB,#14B8A6); }

/* ── planejamento estratégico ── */
.pe-grid{ display:grid; gap:12px; }
.pe-g2{ grid-template-columns:repeat(2,minmax(0,1fr)); } .pe-g3{ grid-template-columns:repeat(3,minmax(0,1fr)); } .pe-g4{ grid-template-columns:repeat(4,minmax(0,1fr)); }
@media (max-width: 900px){ .pe-g2,.pe-g3,.pe-g4{ grid-template-columns:1fr; } }
.pe-box{ background:#fff; border:1px solid var(--bk-line); border-radius:16px; padding:16px 18px; box-shadow:var(--bk-shadow); position:relative; overflow:hidden; }
.pe-box h4{ margin:0 0 6px; font-family:Sora,Inter; font-size:.95rem; color:var(--bk-ink); display:flex; align-items:center; gap:8px; }
.pe-box h4 .ms{ font-family:'Material Symbols Rounded'; font-size:20px; color:var(--acc,#2563EB); font-weight:normal; }
.pe-box p{ margin:0; color:#334155; font-size:.9rem; line-height:1.55; white-space:pre-wrap; }
.pe-box .pe-empty{ color:#94A3B8; font-style:italic; font-size:.85rem; }
.pe-box.hl{ background:linear-gradient(135deg,#0B1324 0%,#1E3A8A 100%); border:none; }
.pe-box.hl h4{ color:#BFDBFE; } .pe-box.hl h4 .ms{ color:#93C5FD; } .pe-box.hl p{ color:#F8FAFC; font-size:1.05rem; font-family:Sora,Inter; font-weight:500; }
.pe-chips{ display:flex; flex-wrap:wrap; gap:6px; margin-top:4px; }
.pe-chip{ background:var(--accl,#EFF6FF); color:var(--acc,#1D4ED8); border-radius:99px; padding:4px 11px; font-size:.8rem; font-weight:600; }
.pe-quad{ border-radius:16px; padding:14px 16px; border:1px solid var(--line); background:var(--bg); min-height:170px; }
.pe-quad-h{ display:flex; align-items:center; gap:8px; font-family:Sora,Inter; font-weight:650; color:var(--fg); font-size:.98rem; }
.pe-quad-h .ms{ font-family:'Material Symbols Rounded'; font-size:20px; font-weight:normal; }
.pe-quad-h small{ font-family:Inter; font-weight:500; color:#64748B; font-size:.74rem; margin-left:auto; }
.pe-quad ul{ margin:8px 0 0; padding:0; list-style:none; }
.pe-quad li{ background:#fff; border-radius:10px; padding:7px 10px; margin-bottom:6px; font-size:.86rem; color:#1E293B; display:flex; gap:8px; justify-content:space-between; box-shadow:0 1px 2px rgba(15,23,42,.05); }
.pe-quad li b{ color:var(--fg); font-size:.75rem; white-space:nowrap; }
.pe-map{ display:flex; flex-direction:column; gap:10px; }
.pe-row{ display:grid; grid-template-columns:170px 1fr; gap:10px; align-items:stretch; }
.pe-row-h{ border-radius:14px; background:var(--acc); color:#fff; padding:12px; display:flex; flex-direction:column; justify-content:center; gap:4px; }
.pe-row-h .ms{ font-family:'Material Symbols Rounded'; font-size:24px; }
.pe-row-h b{ font-family:Sora,Inter; font-size:.9rem; line-height:1.2; }
.pe-row-h small{ opacity:.8; font-size:.72rem; }
.pe-row-b{ border-radius:14px; background:var(--accl); border:1px dashed var(--acc); padding:10px; display:flex; flex-wrap:wrap; gap:10px; align-items:stretch; }
.pe-obj{ background:#fff; border-radius:12px; padding:10px 12px; min-width:190px; flex:1 1 190px; max-width:300px; border-left:5px solid var(--far); box-shadow:0 2px 6px -2px rgba(15,23,42,.12); }
.pe-obj .c{ font-size:.7rem; font-weight:700; color:var(--acc); letter-spacing:.04em; }
.pe-obj .t{ font-weight:600; font-size:.86rem; color:#0F172A; line-height:1.3; margin:2px 0 6px; }
.pe-obj .m{ font-size:.72rem; color:#64748B; display:flex; gap:10px; flex-wrap:wrap; }
.pe-row-b .pe-none{ color:#94A3B8; font-size:.82rem; padding:8px; }
.pe-dot{ display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--c); margin-right:6px; vertical-align:middle; box-shadow:0 0 0 3px color-mix(in srgb, var(--c) 20%, transparent); }
.pe-okr{ background:#fff; border:1px solid var(--bk-line); border-radius:16px; padding:14px 16px; margin-bottom:10px; box-shadow:var(--bk-shadow); }
.pe-okr-h{ display:flex; justify-content:space-between; align-items:flex-start; gap:12px; }
.pe-okr-h b{ font-family:Sora,Inter; font-size:.98rem; color:#0F172A; }
.pe-okr-h .p{ font-family:Sora,Inter; font-weight:700; font-size:1.25rem; color:#2563EB; font-variant-numeric:tabular-nums; }
.pe-okr small{ color:#64748B; font-size:.78rem; }
.pe-kr{ display:grid; grid-template-columns:1fr 150px 54px; gap:10px; align-items:center; padding:6px 0; border-top:1px solid #F1F5F9; font-size:.85rem; color:#334155; }
.pe-kr .v{ text-align:right; font-weight:600; font-variant-numeric:tabular-nums; color:#0F172A; }
</style>
"""

_LOGIN_CSS = """
<style>
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"]{ display:none; }
.stApp{ background: radial-gradient(1200px 600px at 10% -10%, #1D4ED8 0%, transparent 55%),
  radial-gradient(900px 500px at 110% 110%, #0F766E 0%, transparent 55%), #0B1324 !important; }
.stMainBlockContainer{ padding-top:7vh !important; }
.bk-login-brand{ text-align:center; margin-bottom:18px; }
.bk-login-logo{ width:64px; height:64px; margin:0 auto 12px; filter:drop-shadow(0 12px 28px rgba(59,130,246,.55)); }
.bk-login-title{ font-family:Sora,Inter; color:#F8FAFC; font-size:2rem; font-weight:700; letter-spacing:-.03em; }
.bk-login-sub{ color:#94A3B8; font-size:.92rem; }
div[data-testid="stForm"]{ background:rgba(255,255,255,.98); border-radius:18px !important; padding:24px 26px 18px !important; box-shadow:0 30px 80px -30px rgba(0,0,0,.65); border:none !important; }
.bk-login-foot{ text-align:center; color:#475569; font-size:.78rem; margin-top:18px; }
</style>
"""

_FONTS = '<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,0..1,0&display=block" rel="stylesheet">'


def inject_css(login: bool = False) -> None:
    st.html(_FONTS + _CSS + (_LOGIN_CSS if login else ""))


# ── Componentes ─────────────────────────────────────────────────────────────
def page_header(title: str, subtitle: str = "", icon: str = "dashboard", crumb: str = "") -> None:
    crumb_html = f'<div class="bk-crumb">{html.escape(crumb)}</div>' if crumb else ""
    st.html(f"""
    <div class="bk-ph">
      <div class="bk-ph-icon"><span>{icon}</span></div>
      <div>{crumb_html}<div class="bk-ph-title">{html.escape(title)}</div>
      <div class="bk-ph-sub">{html.escape(subtitle)}</div></div>
    </div>""")


def section(title: str, icon: str = "") -> None:
    ico = f'<span class="ms">{icon}</span>' if icon else ""
    st.html(f'<div class="bk-sec">{ico}{html.escape(title)}</div>')


def kpi(label: str, value: str, icon: str = "insights", color: str = "blue", foot: str = "") -> str:
    acc, accl = C.get(color, C["blue"]), C.get(color + "_l", C["blue_l"])
    foot_html = f'<div class="bk-kpi-foot">{foot}</div>' if foot else ""
    return (f'<div class="bk-kpi" style="--acc:{acc};--accl:{accl}"><div class="bk-kpi-top">'
            f'<div class="bk-kpi-label">{html.escape(label)}</div><div class="bk-kpi-ico"><span>{icon}</span></div></div>'
            f'<div class="bk-kpi-value" title="{html.escape(value)}">{html.escape(value)}</div>{foot_html}</div>')


def kpi_row(cards: list[str]) -> None:
    st.html('<div class="bk-kpis">' + "".join(cards) + "</div>")


def delta_html(atual: float, anterior: float, invert: bool = False) -> str:
    if not anterior:
        return '<span style="color:#94A3B8">sem base anterior</span>'
    var = (atual - anterior) / abs(anterior) * 100
    good = var >= 0 if not invert else var <= 0
    arrow = "▲" if var >= 0 else "▼"
    return f'<span class="{"bk-up" if good else "bk-down"}">{arrow} {pct(abs(var))}</span> vs mês anterior'


STATUS_COLORS = {
    # genéricos
    "ativo": "green", "ativa": "green", "inativo": "gray", "pendente": "orange", "realizado": "green",
    "atrasado": "red", "vencido": "red", "cancelado": "gray", "cancelada": "gray",
    # projetos
    "rascunho": "gray", "em_aprovacao": "purple", "planejamento": "blue", "execucao": "teal",
    "monitoramento": "orange", "encerrado": "green", "suspenso": "red",
    # propostas
    "enviada": "blue", "negociacao": "orange", "aprovada": "green", "perdida": "red",
    # leads
    "prospeccao": "blue", "proposta": "purple", "fechamento": "green", "perdido": "red",
    "quente": "red", "medio": "orange", "frio": "blue",
    # compras
    "aberta": "blue", "aprovacao": "orange", "entregue": "teal", "recebida": "green", "encerrada": "gray",
    # rh
    "afastado": "orange", "ferias": "purple", "desligado": "gray", "agendada": "blue", "em_gozo": "teal", "concluida": "green",
    # documentos controle
    "nao_iniciado": "gray", "em_andamento": "blue", "em_analise": "orange", "em_revisao": "purple", "concluido": "green",
    "entrada": "green", "saida": "red",
    # planejamento estratégico
    "no_prazo": "green", "em_risco": "orange", "atingido": "green", "nao_atingido": "red",
    "aberto": "orange", "mitigado": "teal", "fechado": "green", "materializado": "red",
    "verde": "green", "amarelo": "orange", "vermelho": "red", "sem_dados": "gray",
    "alta": "red", "media": "orange", "baixa": "blue",
}


def badge(text: str, color: str | None = None, key: str | None = None) -> str:
    color = color or STATUS_COLORS.get(key or text, "gray")
    return f'<span class="bk-badge" style="--bg:{C[color + "_l"]};--fg:{C[color]}">{html.escape(text)}</span>'


def empty(msg: str = "Nenhum registro encontrado.") -> None:
    st.html(f'<div class="bk-empty">{html.escape(msg)}</div>')


def progress_html(p: float) -> str:
    p = max(0, min(100, float(p or 0)))
    return f'<div class="bk-prog"><div style="width:{p:.0f}%"></div></div>'


def list_items(rows: list[tuple[str, str, str, str]]) -> None:
    """rows: (título, subtítulo, valor, cor do valor)."""
    if not rows:
        empty()
        return
    items = "".join(
        f'<div class="bk-li"><div style="min-width:0"><div class="bk-li-t">{html.escape(t)}</div>'
        f'<div class="bk-li-s">{html.escape(s)}</div></div><div class="bk-li-v" style="color:{c}">{html.escape(v)}</div></div>'
        for t, s, v, c in rows)
    st.html(f'<div class="bk-list">{items}</div>')


def to_excel(sheets: dict[str, pd.DataFrame]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, df in sheets.items():
            out = df.copy()
            for col in out.columns:
                if pd.api.types.is_datetime64_any_dtype(out[col]):
                    out[col] = out[col].dt.date
            out.to_excel(xw, sheet_name=name[:31], index=False)
            ws = xw.sheets[name[:31]]
            for i, col in enumerate(out.columns, start=1):
                width = max([len(str(col))] + [len(str(v)) for v in out[col].head(200).tolist()]) + 2
                ws.column_dimensions[ws.cell(1, i).column_letter].width = min(width, 60)
    return buf.getvalue()


def sidebar_user(user: dict) -> None:
    ini = "".join(p[0] for p in (user.get("nome") or "U").split()[:2]).upper()
    st.html(f"""<div class="bk-user"><div class="bk-avatar">{html.escape(ini)}</div>
      <div><b>{html.escape(user.get('nome',''))}</b><small>@{html.escape(user.get('username',''))}{' · admin' if user.get('admin') else ''}</small></div></div>""")


def first_day(d: date) -> date:
    return d.replace(day=1)


def typed(df: pd.DataFrame, text: list[str] = (), num: list[str] = (), date: list[str] = (), boolean: list[str] = ()) -> pd.DataFrame:
    """Normaliza tipos das colunas para o st.data_editor (evita incompatibilidade de column_config)."""
    df = df.copy()
    for c in text:
        if c in df.columns:
            df[c] = df[c].apply(lambda v: "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v)).astype("object")
    for c in num:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")
    for c in date:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    for c in boolean:
        if c in df.columns:
            df[c] = df[c].fillna(False).astype(bool)
    return df
