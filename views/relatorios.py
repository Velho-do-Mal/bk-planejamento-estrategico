import io
import json
from datetime import date, datetime

import pandas as pd
import streamlit as st

from core import db
from core.pe import (CAT_RISCO, CONFIANCA, EFEITO, FAROL, IDENTIDADE, PERSPECTIVAS, PESTEL, PRIORIDADE, RESPOSTA,
                     STATUS_ACAO, STATUS_OBJ, STATUS_OKR, STATUS_RISCO, SWOT, SWOT_META, TENDENCIA, TIPO_REUNIAO, TOWS,
                     acoes_df, farol_indicadores, fmt_valor, nivel_risco, okrs_com_progresso, status_objetivos)
from core.ui import brl, dt, page_header, section, to_excel

page_header("Relatórios & Backup", "Documento do plano em Word, planilhas em Excel e backup completo em JSON", "summarize", "Análises")

cfg = db.get_config()
empresa = cfg.get("empresa") or "Kilovera"
ano = date.today().year


# ── Word ────────────────────────────────────────────────────────────────────
def gerar_word(ano_ref: int) -> bytes:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    AZUL, TINTA, CINZA = RGBColor(0x1E, 0x3A, 0x8A), RGBColor(0x0F, 0x17, 0x2A), RGBColor(0x64, 0x74, 0x8B)
    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.2)
        s.top_margin = s.bottom_margin = Cm(2)
    st_n = doc.styles["Normal"]
    st_n.font.name, st_n.font.size = "Calibri", Pt(10.5)
    for lvl, size in ((1, 16), (2, 13), (3, 11.5)):
        h = doc.styles[f"Heading {lvl}"]
        h.font.name, h.font.size, h.font.color.rgb, h.font.bold = "Calibri", Pt(size), AZUL, True

    def shade(cell, hex_fill):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), hex_fill)
        tcPr.append(shd)

    def tabela(headers, rows, widths=None):
        if not rows:
            p = doc.add_paragraph("Nenhum registro.")
            p.runs[0].font.color.rgb = CINZA
            p.runs[0].italic = True
            return
        t = doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]
            c.text = ""
            r = c.paragraphs[0].add_run(h)
            r.bold, r.font.size, r.font.color.rgb = True, Pt(9), RGBColor(0xFF, 0xFF, 0xFF)
            shade(c, "1E3A8A")
        for n, row in enumerate(rows):
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""
                run = cells[i].paragraphs[0].add_run("" if v is None else str(v))
                run.font.size = Pt(9)
                if n % 2:
                    shade(cells[i], "F1F5F9")
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        doc.add_paragraph()

    def texto(label, valor):
        p = doc.add_paragraph()
        r = p.add_run(label + ": ")
        r.bold, r.font.color.rgb = True, TINTA
        p.add_run(valor or "—")

    # Capa
    for _ in range(6):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(empresa.upper())
    r.bold, r.font.size, r.font.color.rgb = True, Pt(30), AZUL
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(cfg.get("nome_plano") or "Planejamento Estratégico")
    r.font.size, r.font.color.rgb = Pt(18), TINTA
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Horizonte {cfg.get('horizonte_inicio', '')}–{cfg.get('horizonte_fim', '')} · emitido em {date.today():%d/%m/%Y}")
    r.font.size, r.font.color.rgb = Pt(11), CINZA
    doc.add_page_break()

    # 1. Identidade
    doc.add_heading("1. Identidade estratégica", 1)
    for key, label, _, _ in IDENTIDADE:
        if (cfg.get(key) or "").strip():
            doc.add_heading(label, 3)
            for linha in cfg[key].splitlines():
                if linha.strip():
                    doc.add_paragraph(linha.strip(), style="List Bullet" if key in ("valores", "diferenciais") else None)
    pil = db.query("SELECT nome, descricao FROM pe_pilares ORDER BY ordem, nome")
    if len(pil):
        doc.add_heading("Pilares estratégicos", 3)
        tabela(["Pilar", "Descrição"], pil.values.tolist(), [5, 11.5])
    soc = db.query("SELECT nome, cargo, participacao FROM pe_socios WHERE ativo = :t ORDER BY participacao DESC", {"t": True})
    are = db.query("SELECT nome, responsavel, descricao FROM pe_areas WHERE ativo = :t ORDER BY nome", {"t": True})
    if len(soc) or len(are):
        doc.add_heading("Estrutura", 3)
        if len(soc):
            tabela(["Sócio", "Cargo", "Participação"], [[r.nome, r.cargo, f"{(r.participacao or 0):.2f}%".replace(".", ",")] for r in soc.itertuples()], [7, 6, 3.5])
        if len(are):
            tabela(["Área", "Responsável", "Escopo"], are.fillna("").values.tolist(), [4.5, 4.5, 7.5])

    # 2. Diagnóstico
    doc.add_heading("2. Diagnóstico estratégico", 1)
    sw = db.query("SELECT tipo, descricao, impacto FROM pe_swot ORDER BY impacto DESC")
    doc.add_heading("Análise SWOT", 2)
    for k, label in SWOT.items():
        it = sw[sw["tipo"] == k]
        doc.add_heading(SWOT_META[k][0], 3)
        if len(it):
            for r in it.itertuples():
                doc.add_paragraph(f"{r.descricao} (impacto {r.impacto})", style="List Bullet")
        else:
            doc.add_paragraph("—")
    tw = db.query("SELECT quadrante, descricao FROM pe_tows ORDER BY quadrante")
    if len(tw):
        doc.add_heading("Matriz TOWS (estratégias cruzadas)", 2)
        tabela(["Quadrante", "Estratégia"], [[TOWS[r.quadrante].split("·")[0].strip(), r.descricao] for r in tw.itertuples()], [3, 13.5])
    pe = db.query("SELECT fator, descricao, efeito, relevancia, tendencia FROM pe_pestel ORDER BY fator, relevancia DESC")
    if len(pe):
        doc.add_heading("Análise PESTEL", 2)
        tabela(["Fator", "Descrição", "Efeito", "Relev.", "Tendência"],
               [[PESTEL.get(r.fator), r.descricao, EFEITO.get(r.efeito), r.relevancia, TENDENCIA.get(r.tendencia)] for r in pe.itertuples()],
               [2.6, 8.4, 2, 1.4, 2.4])

    # 3. Mapa estratégico
    doc.add_heading("3. Mapa estratégico (BSC)", 1)
    obj = status_objetivos(ano_ref)
    for k, label in PERSPECTIVAS.items():
        o = obj[obj["perspectiva"] == k]
        doc.add_heading(f"Perspectiva {label}", 2)
        tabela(["Cód.", "Objetivo", "Responsável", "Prazo", "Status", "Farol"],
               [[r["codigo"], r["titulo"], r["responsavel"], dt(r["prazo"]), STATUS_OBJ.get(r["status"], r["status"]), FAROL[r["farol"]]]
                for r in o.to_dict("records")], [1.3, 6.7, 3, 2, 2, 1.8])

    # 4. Indicadores
    doc.add_heading(f"4. Indicadores e metas — {ano_ref}", 1)
    far = farol_indicadores(ano_ref)
    tabela(["Indicador", "Objetivo", "Realizado", "Meta", "Ating.", "Farol"],
           [[r["nome"], r["objetivo"] or "—", fmt_valor(r["realizado"], r["unidade"]), fmt_valor(r["meta"], r["unidade"]),
             "—" if pd.isna(r["atingimento"]) else f"{r['atingimento'] * 100:.0f}%", FAROL[r["farol"]]] for r in far.to_dict("records")],
           [4.8, 4.6, 2, 2, 1.5, 1.8])

    # 5. OKRs
    doc.add_heading("5. OKRs", 1)
    okr, krs = okrs_com_progresso()
    if not len(okr):
        doc.add_paragraph("Nenhum OKR cadastrado.")
    for r in okr.to_dict("records"):
        doc.add_heading(f"{r['ciclo']} · {r['titulo']} — {r['progresso']:.0f}%", 3)
        ks = krs[krs["okr_id"] == r["id"]]
        tabela(["Resultado-chave", "Inicial", "Meta", "Atual", "Progresso", "Confiança"],
               [[k["descricao"], fmt_valor(k["inicial"], k["unidade"]), fmt_valor(k["meta"], k["unidade"]), fmt_valor(k["atual"], k["unidade"]),
                 f"{k['progresso']:.0f}%", CONFIANCA.get(k["confianca"], "")] for k in ks.to_dict("records")], [6.6, 2, 2, 2, 2, 2])

    # 6. Planos de ação
    doc.add_heading("6. Planos de ação (5W2H)", 1)
    ac = acoes_df()
    ac = ac[ac["status"] != "cancelado"]
    tabela(["O quê", "Quem", "Quando", "Quanto", "Status", "%"],
           [[r["titulo"], r["responsavel"], dt(r["fim"]), brl(r["custo"] or 0),
             "Atrasada" if r["atrasada"] else STATUS_ACAO.get(r["status"], r["status"]), f"{int(r['progresso'] or 0)}%"]
            for r in ac.to_dict("records")], [6, 3, 2, 2.4, 2.2, 1.2])

    # 7. Riscos
    doc.add_heading("7. Riscos estratégicos", 1)
    rs = db.query("SELECT * FROM pe_riscos ORDER BY probabilidade * impacto DESC")
    tabela(["Risco", "Categoria", "P×I", "Nível", "Resposta", "Status"],
           [[r.titulo, CAT_RISCO.get(r.categoria), f"{r.probabilidade}×{r.impacto}", nivel_risco(r.probabilidade, r.impacto)[0],
             RESPOSTA.get(r.resposta), STATUS_RISCO.get(r.status)] for r in rs.itertuples()], [6, 2.6, 1.4, 1.8, 2.2, 2.4])

    # 8. Governança
    reu = db.query("SELECT * FROM pe_reunioes ORDER BY data DESC")
    if len(reu):
        doc.add_heading("8. Governança — reuniões de análise", 1)
        tabela(["Data", "Tipo", "Título", "Decisões"],
               [[dt(r.data), TIPO_REUNIAO.get(r.tipo), r.titulo, (r.decisoes or "")[:300]] for r in reu.head(12).itertuples()],
               [2.2, 3, 4.5, 7])

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def gerar_excel(ano_ref: int) -> bytes:
    far = farol_indicadores(ano_ref)
    okr, krs = okrs_com_progresso()
    ac = acoes_df()
    obj = status_objetivos(ano_ref)
    ident = pd.DataFrame([{"Campo": lbl, "Conteúdo": cfg.get(k, "")} for k, lbl, _, _ in IDENTIDADE])
    sheets = {
        "Identidade": ident,
        "SWOT": db.query("SELECT tipo, descricao, impacto FROM pe_swot").assign(tipo=lambda d: d["tipo"].map(SWOT))
                  .rename(columns={"tipo": "Quadrante", "descricao": "Descrição", "impacto": "Impacto"}),
        "PESTEL": db.query("SELECT fator, descricao, efeito, relevancia, tendencia FROM pe_pestel")
                    .assign(fator=lambda d: d["fator"].map(PESTEL), efeito=lambda d: d["efeito"].map(EFEITO)),
        "Objetivos": obj[["codigo", "titulo", "perspectiva", "responsavel", "prazo", "status", "farol"]]
                       .assign(perspectiva=lambda d: d["perspectiva"].map(PERSPECTIVAS), farol=lambda d: d["farol"].map(FAROL),
                               status=lambda d: d["status"].map(STATUS_OBJ)),
        f"Indicadores {ano_ref}": far[["nome", "objetivo", "unidade", "polaridade", "realizado", "meta", "atingimento", "farol", "responsavel"]]
                                    .assign(farol=lambda d: d["farol"].map(FAROL)),
        "Lançamentos": db.query("""SELECT i.nome AS indicador, v.ano, v.mes, v.meta, v.realizado, v.comentario
                                   FROM pe_indicador_valores v JOIN pe_indicadores i ON i.id = v.indicador_id
                                   ORDER BY i.nome, v.ano, v.mes"""),
        "OKRs": okr[["ciclo", "titulo", "responsavel", "status", "progresso"]].assign(status=lambda d: d["status"].map(STATUS_OKR)),
        "Resultados-chave": krs.merge(okr[["id", "titulo"]], left_on="okr_id", right_on="id", how="left")
                               [["titulo", "descricao", "unidade", "inicial", "meta", "atual", "progresso", "confianca"]]
                               if len(krs) else pd.DataFrame(),
        "Planos de ação": ac[["titulo", "porque", "onde", "responsavel", "inicio", "fim", "como", "custo", "status", "progresso", "prioridade"]]
                            .assign(status=lambda d: d["status"].map(STATUS_ACAO), prioridade=lambda d: d["prioridade"].map(PRIORIDADE)),
        "Riscos": db.query("SELECT titulo, categoria, probabilidade, impacto, resposta, responsavel, status, plano FROM pe_riscos"),
        "Reuniões": db.query("SELECT data, tipo, titulo, participantes, decisoes, proxima FROM pe_reunioes ORDER BY data DESC"),
    }
    return to_excel(sheets)


c1, c2, c3 = st.columns(3)
with c1.container(border=True):
    section("Documento do plano", "description")
    st.caption("Relatório completo em Word: identidade, diagnóstico, mapa BSC, indicadores, OKRs, 5W2H, riscos e governança.")
    ano_doc = st.number_input("Ano dos indicadores", 2000, 2100, ano, key="rel_ano")
    if st.button("Gerar Word", icon=":material/description:", width="stretch", key="btn_word"):
        st.session_state["_word"] = gerar_word(int(ano_doc))
    if st.session_state.get("_word"):
        st.download_button("Baixar .docx", st.session_state["_word"], file_name=f"planejamento_estrategico_{date.today():%Y%m%d}.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", type="primary",
                           icon=":material/download:", width="stretch")
with c2.container(border=True):
    section("Planilhas", "table_view")
    st.caption("Todas as informações do plano em uma pasta Excel, uma aba por tema, prontas para análise.")
    ano_xl = st.number_input("Ano dos indicadores", 2000, 2100, ano, key="rel_ano_xl")
    if st.button("Gerar Excel", icon=":material/table_view:", width="stretch", key="btn_xl"):
        st.session_state["_xl"] = gerar_excel(int(ano_xl))
    if st.session_state.get("_xl"):
        st.download_button("Baixar .xlsx", st.session_state["_xl"], file_name=f"planejamento_estrategico_{date.today():%Y%m%d}.xlsx",
                           type="primary", icon=":material/download:", width="stretch")
with c3.container(border=True):
    section("Backup completo", "backup")
    st.caption("Exporta todo o plano (exceto usuários) em JSON. Use para guardar versões ou migrar de banco.")
    payload = {"app": "kilovera-planejamento", "versao": 1, "exportado_em": datetime.now().isoformat(timespec="seconds"),
               "tabelas": None}
    if st.button("Gerar backup JSON", icon=":material/data_object:", width="stretch", key="btn_json"):
        payload["tabelas"] = db.export_all()
        st.session_state["_json"] = json.dumps(payload, ensure_ascii=False, indent=1, default=str).encode("utf-8")
    if st.session_state.get("_json"):
        st.download_button("Baixar .json", st.session_state["_json"], file_name=f"planejamento_backup_{date.today():%Y%m%d}.json",
                           mime="application/json", type="primary", icon=":material/download:", width="stretch")

section("Restaurar backup", "settings_backup_restore")
with st.container(border=True):
    st.warning("A restauração **substitui todo o conteúdo do plano** (identidade, diagnóstico, objetivos, indicadores, OKRs, "
               "ações, riscos e reuniões) pelo conteúdo do arquivo. Usuários não são alterados.", icon=":material/warning:")
    up = st.file_uploader("Arquivo de backup (.json)", type=["json"], key="up_json")
    if up is not None:
        try:
            data = json.loads(up.getvalue().decode("utf-8"))
            tabelas = data.get("tabelas") or {}
            if data.get("app") != "kilovera-planejamento" or not isinstance(tabelas, dict):
                raise ValueError("arquivo não é um backup deste aplicativo")
            resumo = pd.DataFrame([{"Tabela": k.removeprefix("pe_"), "Registros": len(v or [])} for k, v in tabelas.items()])
            st.dataframe(resumo, hide_index=True, width="content")
            st.caption(f"Backup gerado em {data.get('exportado_em', '—')}.")
            ok = st.checkbox("Entendo que os dados atuais do plano serão substituídos.", key="chk_restore")
            restaurar = st.button("Restaurar", type="primary", icon=":material/restore:", disabled=not ok)
        except Exception as e:  # arquivo inválido
            st.error(f"Não foi possível ler o backup: {e}", icon=":material/error:")
            restaurar = False
        if restaurar:
            try:
                counts = db.restore_all(tabelas)
            except Exception as e:
                st.error(f"Falha ao restaurar (nada foi alterado): {e}", icon=":material/error:")
            else:
                st.session_state["_toast"] = f"Backup restaurado: {sum(counts.values())} registros."
                st.rerun()
