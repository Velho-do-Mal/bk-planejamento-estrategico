"""Regras de negócio do planejamento estratégico: opções, faróis, progresso e níveis de risco."""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from core import db

# ── Opções ──────────────────────────────────────────────────────────────────
PERSPECTIVAS = {
    "financeira": "Financeira",
    "clientes": "Clientes e Mercado",
    "processos": "Processos Internos",
    "aprendizado": "Aprendizado e Crescimento",
}
PERSP_ICON = {"financeira": "payments", "clientes": "groups", "processos": "settings_suggest", "aprendizado": "school"}
PERSP_COLOR = {"financeira": "#2563EB", "clientes": "#14B8A6", "processos": "#F59E0B", "aprendizado": "#8B5CF6"}

STATUS_OBJ = {"em_andamento": "Em andamento", "no_prazo": "No prazo", "em_risco": "Em risco",
              "atingido": "Atingido", "nao_atingido": "Não atingido", "cancelado": "Cancelado"}

SWOT = {"forca": "Força", "fraqueza": "Fraqueza", "oportunidade": "Oportunidade", "ameaca": "Ameaça"}
SWOT_META = {
    "forca": ("Forças", "Internas · positivas", "#10B981", "#ECFDF5", "fitness_center"),
    "fraqueza": ("Fraquezas", "Internas · negativas", "#EF4444", "#FEF2F2", "trending_down"),
    "oportunidade": ("Oportunidades", "Externas · positivas", "#2563EB", "#EFF6FF", "rocket_launch"),
    "ameaca": ("Ameaças", "Externas · negativas", "#F59E0B", "#FFFBEB", "warning"),
}
TOWS = {
    "SO": "SO · Ofensiva (forças × oportunidades)",
    "ST": "ST · Confronto (forças × ameaças)",
    "WO": "WO · Reforço (fraquezas × oportunidades)",
    "WT": "WT · Defensiva (fraquezas × ameaças)",
}
PESTEL = {"politico": "Político", "economico": "Econômico", "social": "Social",
          "tecnologico": "Tecnológico", "ambiental": "Ambiental", "legal": "Legal"}
EFEITO = {"positivo": "Positivo", "negativo": "Negativo", "neutro": "Neutro"}
TENDENCIA = {"crescente": "Crescente", "estavel": "Estável", "decrescente": "Decrescente"}
ESCALA = {1: "1 · Muito baixo", 2: "2 · Baixo", 3: "3 · Médio", 4: "4 · Alto", 5: "5 · Muito alto"}

UNIDADES = {"%": "%", "R$": "R$", "un": "unidade", "h": "horas", "dias": "dias", "pts": "pontos", "x": "índice"}
POLARIDADE = {"maior": "Maior é melhor", "menor": "Menor é melhor"}
FREQUENCIA = {"mensal": "Mensal", "trimestral": "Trimestral", "semestral": "Semestral", "anual": "Anual"}
ACUMULO = {"ultimo": "Último valor", "soma": "Soma no período", "media": "Média no período"}

STATUS_OKR = {"em_andamento": "Em andamento", "atingido": "Atingido", "nao_atingido": "Não atingido", "cancelado": "Cancelado"}
CONFIANCA = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}

STATUS_ACAO = {"nao_iniciado": "Não iniciado", "em_andamento": "Em andamento", "concluido": "Concluído",
               "suspenso": "Suspenso", "cancelado": "Cancelado"}
PRIORIDADE = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}

CAT_RISCO = {"estrategico": "Estratégico", "financeiro": "Financeiro", "operacional": "Operacional",
             "mercado": "Mercado", "regulatorio": "Regulatório", "pessoas": "Pessoas", "tecnologico": "Tecnológico"}
RESPOSTA = {"evitar": "Evitar", "mitigar": "Mitigar", "transferir": "Transferir", "aceitar": "Aceitar"}
STATUS_RISCO = {"aberto": "Aberto", "mitigado": "Mitigado", "materializado": "Materializado", "fechado": "Fechado"}

TIPO_REUNIAO = {"mensal": "RAE mensal", "trimestral": "Revisão trimestral", "anual": "Planejamento anual",
                "extraordinaria": "Extraordinária"}

FAROL = {"verde": "No alvo", "amarelo": "Atenção", "vermelho": "Crítico", "sem_dados": "Sem dados"}
FAROL_COLOR = {"verde": "#10B981", "amarelo": "#F59E0B", "vermelho": "#EF4444", "sem_dados": "#94A3B8"}
FAROL_SCORE = {"verde": 1.0, "amarelo": 0.5, "vermelho": 0.0}

MESES_ABREV = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

IDENTIDADE = [
    ("missao", "Missão", "Por que a empresa existe — o propósito central e para quem ela gera valor.", "flag"),
    ("visao", "Visão", "Onde a empresa quer chegar no horizonte do plano (ambiciosa, mensurável e com prazo).", "visibility"),
    ("valores", "Valores", "Princípios que orientam decisões e comportamentos (um por linha).", "diamond"),
    ("proposito", "Propósito", "O impacto que a empresa quer causar no mundo.", "favorite"),
    ("posicionamento", "Posicionamento", "Como a empresa quer ser percebida pelo mercado frente aos concorrentes.", "my_location"),
    ("proposta_valor", "Proposta de valor", "O que o cliente ganha ao escolher a empresa.", "redeem"),
    ("publico_alvo", "Público-alvo", "Segmentos de clientes prioritários.", "groups"),
    ("diferenciais", "Diferenciais competitivos", "O que é difícil de copiar (um por linha).", "workspace_premium"),
    ("notas", "Notas e premissas", "Premissas macro, cenários e observações do plano.", "sticky_note_2"),
]


# ── Indicadores ─────────────────────────────────────────────────────────────
def atingimento(real: float | None, meta: float | None, polaridade: str) -> float | None:
    if real is None or meta is None or pd.isna(real) or pd.isna(meta):
        return None
    if polaridade == "menor":
        if real <= 0:
            return 1.5 if meta >= 0 else None
        return meta / real
    if meta == 0:
        return 1.0 if real >= 0 else 0.0
    if meta < 0:  # metas negativas (ex.: prejuízo máximo)
        return meta / real if real else 1.5
    return real / meta


def farol_de(ating: float | None, tolerancia: float | None) -> str:
    if ating is None or pd.isna(ating):
        return "sem_dados"
    tol = (tolerancia if tolerancia is not None and not pd.isna(tolerancia) else 10) / 100
    if ating >= 1:
        return "verde"
    if ating >= 1 - tol:
        return "amarelo"
    return "vermelho"


def _agrega(s: pd.Series, modo: str):
    s = s.dropna()
    if s.empty:
        return None
    if modo == "soma":
        return float(s.sum())
    if modo == "media":
        return float(s.mean())
    return float(s.iloc[-1])


def farol_indicadores(ano: int, ate_mes: int | None = None) -> pd.DataFrame:
    """Uma linha por indicador ativo com realizado/meta acumulados no ano, atingimento e farol."""
    ind = db.query("""
        SELECT i.*, o.titulo AS objetivo, o.perspectiva, o.codigo AS obj_codigo, a.nome AS area
        FROM pe_indicadores i
        LEFT JOIN pe_objetivos o ON o.id = i.objetivo_id
        LEFT JOIN pe_areas a ON a.id = i.area_id
        WHERE i.ativo = :t ORDER BY o.perspectiva, i.nome""", {"t": True})
    vals = db.query("SELECT indicador_id, mes, meta, realizado FROM pe_indicador_valores WHERE ano = :a ORDER BY mes",
                    {"a": int(ano)})
    if ate_mes:
        vals = vals[vals["mes"] <= ate_mes]
    rows = []
    for r in ind.to_dict("records"):
        v = vals[vals["indicador_id"] == r["id"]]
        com_real = v[v["realizado"].notna()]
        modo = r.get("acumulo") or "ultimo"
        real = _agrega(com_real["realizado"], modo)
        if com_real.empty:
            meta = r.get("meta_anual")
            ult = None
        else:
            metas = com_real["meta"]
            if modo == "ultimo":
                meta = metas.iloc[-1] if pd.notna(metas.iloc[-1]) else r.get("meta_anual")
            else:
                meta = _agrega(metas, modo)
                if meta is None:
                    meta = r.get("meta_anual")
            ult = int(com_real["mes"].iloc[-1])
        meta = None if meta is None or pd.isna(meta) else float(meta)
        at = atingimento(real, meta, r.get("polaridade") or "maior")
        rows.append({**r, "realizado": real, "meta": meta, "atingimento": at,
                     "farol": farol_de(at, r.get("tolerancia")), "ultimo_mes": ult, "meses_lancados": len(com_real)})
    cols = list(ind.columns) + ["realizado", "meta", "atingimento", "farol", "ultimo_mes", "meses_lancados"]
    return pd.DataFrame(rows, columns=cols)


def status_objetivos(ano: int) -> pd.DataFrame:
    """Objetivos com farol consolidado a partir dos indicadores vinculados."""
    obj = db.query("""SELECT o.*, p.nome AS pilar, a.nome AS area FROM pe_objetivos o
                      LEFT JOIN pe_pilares p ON p.id = o.pilar_id LEFT JOIN pe_areas a ON a.id = o.area_id
                      ORDER BY o.perspectiva, o.codigo, o.titulo""")
    far = farol_indicadores(ano)
    acoes = db.query("SELECT objetivo_id, progresso, status FROM pe_acoes WHERE objetivo_id IS NOT NULL")
    out = []
    for r in obj.to_dict("records"):
        f = far[(far["objetivo_id"] == r["id"]) & (far["farol"] != "sem_dados")]
        score = float(np.mean([FAROL_SCORE[x] for x in f["farol"]])) if len(f) else None
        if score is None:
            fr = "sem_dados"
        elif score >= 0.85:
            fr = "verde"
        elif score >= 0.5:
            fr = "amarelo"
        else:
            fr = "vermelho"
        a = acoes[(acoes["objetivo_id"] == r["id"]) & (acoes["status"] != "cancelado")]
        out.append({**r, "score": score, "farol": fr, "n_indicadores": int((far["objetivo_id"] == r["id"]).sum()),
                    "n_acoes": len(a), "progresso_acoes": float(a["progresso"].fillna(0).mean()) if len(a) else None})
    return pd.DataFrame(out, columns=list(obj.columns) + ["score", "farol", "n_indicadores", "n_acoes", "progresso_acoes"])


# ── OKRs ────────────────────────────────────────────────────────────────────
def progresso_kr(inicial, meta, atual) -> float:
    try:
        inicial, meta, atual = float(inicial or 0), float(meta or 0), float(atual or 0)
    except (TypeError, ValueError):
        return 0.0
    if meta == inicial:
        return 100.0 if atual >= meta else 0.0
    return float(max(0.0, min(1.0, (atual - inicial) / (meta - inicial))) * 100)


def okrs_com_progresso(ciclo: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    okr = db.query("""SELECT k.*, o.titulo AS objetivo, a.nome AS area FROM pe_okrs k
                      LEFT JOIN pe_objetivos o ON o.id = k.objetivo_id LEFT JOIN pe_areas a ON a.id = k.area_id
                      ORDER BY k.ciclo DESC, k.titulo""")
    if ciclo:
        okr = okr[okr["ciclo"] == ciclo]
    kr = db.query("SELECT * FROM pe_krs ORDER BY okr_id, id")
    kr["progresso"] = [progresso_kr(a, b, c) for a, b, c in zip(kr["inicial"], kr["meta"], kr["atual"])] if len(kr) else []
    prog = kr.groupby("okr_id")["progresso"].mean() if len(kr) else pd.Series(dtype=float)
    nkr = kr.groupby("okr_id").size() if len(kr) else pd.Series(dtype=int)
    okr["progresso"] = okr["id"].map(prog).fillna(0.0)
    okr["n_krs"] = okr["id"].map(nkr).fillna(0).astype(int)
    return okr.reset_index(drop=True), kr


# ── Ações ───────────────────────────────────────────────────────────────────
def acoes_df() -> pd.DataFrame:
    df = db.query("""SELECT a.*, o.titulo AS objetivo, o.perspectiva, ar.nome AS area FROM pe_acoes a
                     LEFT JOIN pe_objetivos o ON o.id = a.objetivo_id LEFT JOIN pe_areas ar ON ar.id = a.area_id
                     ORDER BY a.fim IS NULL, a.fim, a.id""")
    hoje = pd.Timestamp(date.today())
    aberta = ~df["status"].isin(["concluido", "cancelado"])
    df["atrasada"] = aberta & df["fim"].notna() & (df["fim"] < hoje)
    df["situacao"] = np.where(df["atrasada"], "atrasado", df["status"])
    return df


# ── Riscos ──────────────────────────────────────────────────────────────────
def nivel_risco(p: int, i: int) -> tuple[str, str]:
    s = int(p or 0) * int(i or 0)
    if s >= 15:
        return "Crítico", "#EF4444"
    if s >= 8:
        return "Alto", "#F97316"
    if s >= 4:
        return "Médio", "#F59E0B"
    return "Baixo", "#10B981"


def fmt_valor(v, unidade: str = "") -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    from core.ui import brl, num
    if unidade == "R$":
        return brl(v)
    dec = 0 if float(v).is_integer() else (1 if abs(v) >= 10 else 2)
    s = num(v, dec)
    return f"{s}%" if unidade == "%" else (f"{s} {unidade}" if unidade else s)
