"""Componente CRUD padronizado: tabela com busca/filtros, seleção, formulários em diálogo,
exclusão com confirmação e exportação para Excel. Todos os cadastros do ERP usam este componente."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Callable

import pandas as pd
import streamlit as st

from core import db
from core.ui import empty, to_excel


@dataclass
class F:
    name: str
    label: str
    kind: str = "text"          # text | textarea | int | float | money | date | select | fk | bool | email | pct
    options: dict | None = None  # select: {valor: rótulo}
    fk: str | None = None        # tabela referenciada
    fk_label: str = "nome"
    fk_where: str = ""
    required: bool = False
    list: bool = True
    form: bool = True
    default: Any = None
    help: str | None = None
    full: bool = False           # ocupa a linha inteira no formulário
    width: str | None = None     # small | medium | large na tabela


def _fk_opts(f: F) -> dict[int, str]:
    return db.options(f.fk, f.fk_label, f.fk_where)


def display_df(df: pd.DataFrame, fields: list[F], cache: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Converte códigos em rótulos e monta column_config."""
    cache = cache or {}
    out = pd.DataFrame(index=df.index)
    cfg: dict[str, Any] = {}
    for f in fields:
        if not f.list or f.name not in df.columns:
            continue
        s = df[f.name]
        if f.kind == "fk":
            opts = cache.setdefault(f.name, _fk_opts(f))
            out[f.label] = s.map(lambda v: opts.get(int(v)) if pd.notna(v) else None)
            cfg[f.label] = st.column_config.TextColumn(f.label, width=f.width)
        elif f.kind == "select":
            out[f.label] = s.map(lambda v: (f.options or {}).get(v, v))
            cfg[f.label] = st.column_config.TextColumn(f.label, width=f.width)
        elif f.kind == "money":
            out[f.label] = pd.to_numeric(s, errors="coerce")
            cfg[f.label] = st.column_config.NumberColumn(f"{f.label} (R$)", format="localized", width=f.width)
        elif f.kind in ("int", "float"):
            out[f.label] = pd.to_numeric(s, errors="coerce")
            cfg[f.label] = st.column_config.NumberColumn(f.label, format="localized", width=f.width)
        elif f.kind == "pct":
            out[f.label] = pd.to_numeric(s, errors="coerce").fillna(0)
            cfg[f.label] = st.column_config.ProgressColumn(f.label, min_value=0, max_value=100, format="%d%%", width=f.width)
        elif f.kind == "date":
            out[f.label] = pd.to_datetime(s, errors="coerce")
            cfg[f.label] = st.column_config.DateColumn(f.label, format="DD/MM/YYYY", width=f.width)
        elif f.kind == "bool":
            out[f.label] = s.fillna(False).astype(bool)
            cfg[f.label] = st.column_config.CheckboxColumn(f.label, width=f.width)
        elif f.kind == "email":
            out[f.label] = s
            cfg[f.label] = st.column_config.TextColumn(f.label, width=f.width)
        else:
            out[f.label] = s
            cfg[f.label] = st.column_config.TextColumn(f.label, width=f.width)
        if f.kind in ("fk", "select", "text", "email", "textarea"):
            out[f.label] = out[f.label].fillna("").astype(str).replace({"None": "", "nan": ""})
    return out, cfg


def _to_date(v) -> date | None:
    if v is None or v is pd.NaT:
        return None
    if isinstance(v, float) and pd.isna(v):
        return None
    if isinstance(v, pd.Timestamp):
        return None if pd.isna(v) else v.date()
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, str) and v:
        try:
            return datetime.fromisoformat(v[:10]).date()
        except ValueError:
            return None
    return None


def render_field(f: F, current: Any, key: str) -> Any:
    label = f.label + (" *" if f.required else "")
    k = f"{key}_{f.name}"
    if f.kind == "textarea":
        return st.text_area(label, value=current or "", key=k, help=f.help, height=90)
    if f.kind in ("money", "float"):
        v = float(current) if current not in (None, "") and not pd.isna(current) else float(f.default or 0)
        return st.number_input(label, value=v, step=0.01 if f.kind == "money" else 0.1, format="%.2f", key=k, help=f.help)
    if f.kind in ("int", "pct"):
        v = int(current) if current not in (None, "") and not pd.isna(current) else int(f.default or 0)
        if f.kind == "pct":
            return st.slider(label, 0, 100, v, key=k, help=f.help)
        return st.number_input(label, value=v, step=1, key=k, help=f.help)
    if f.kind == "date":
        d = _to_date(current)
        if d is None and f.default == "today":
            d = date.today()
        return st.date_input(label, value=d, format="DD/MM/YYYY", key=k, help=f.help)
    if f.kind == "bool":
        v = bool(current) if current is not None and not (isinstance(current, float) and pd.isna(current)) else bool(f.default if f.default is not None else True)
        return st.toggle(label, value=v, key=k, help=f.help)
    if f.kind == "select":
        opts = list((f.options or {}).keys())
        cur = current if current in opts else (f.default if f.default in opts else (opts[0] if opts else None))
        return st.selectbox(label, opts, index=opts.index(cur) if cur in opts else 0,
                            format_func=lambda v: (f.options or {}).get(v, v), key=k, help=f.help)
    if f.kind == "fk":
        opts = _fk_opts(f)
        keys: list = [None] + list(opts.keys())
        cur = int(current) if current is not None and not (isinstance(current, float) and pd.isna(current)) else None
        return st.selectbox(label, keys, index=keys.index(cur) if cur in keys else 0,
                            format_func=lambda v: "— selecione —" if v is None else opts.get(v, str(v)), key=k, help=f.help)
    return st.text_input(label, value=current or "", key=k, help=f.help)


def form_fields(fields: list[F], row: dict | None, key: str, cols: int = 2) -> dict:
    values: dict = {}
    form_fs = [f for f in fields if f.form]
    i = 0
    grid = None
    for f in form_fs:
        if f.full or f.kind == "textarea":
            values[f.name] = render_field(f, (row or {}).get(f.name, f.default if f.kind not in ("date",) else None), key)
            i = 0
            grid = None
            continue
        if i % cols == 0:
            grid = st.columns(cols)
        with grid[i % cols]:
            values[f.name] = render_field(f, (row or {}).get(f.name, f.default if f.kind not in ("date",) else None), key)
        i += 1
    return values


def validate(fields: list[F], values: dict) -> list[str]:
    errs = []
    for f in fields:
        if f.form and f.required:
            v = values.get(f.name)
            if v is None or (isinstance(v, str) and not v.strip()):
                errs.append(f"Preencha **{f.label}**.")
        if f.kind == "email" and values.get(f.name) and "@" not in str(values.get(f.name)):
            errs.append(f"**{f.label}** inválido.")
    return errs


def open_form(table: str, fields: list[F], singular: str, row_id: int | None = None,
              before_save: Callable[[dict, int | None], dict] | None = None,
              after_save: Callable[[int, dict, bool], None] | None = None, key: str = "frm") -> None:
    title = f"Editar {singular}" if row_id else f"Novo(a) {singular}"

    def _body():
        row = db.get_row(table, row_id) if row_id else None
        with st.form(f"{key}_form", border=False):
            values = form_fields(fields, row, f"{key}_{row_id or 'new'}")
            c1, c2 = st.columns([1, 1])
            ok = c1.form_submit_button("Salvar", type="primary", icon=":material/save:", width="stretch")
            cancel = c2.form_submit_button("Cancelar", width="stretch")
        if cancel:
            st.rerun()
        if ok:
            errs = validate(fields, values)
            if errs:
                for e in errs:
                    st.error(e, icon=":material/error:")
                return
            for f in fields:
                if f.kind in ("text", "textarea", "email") and isinstance(values.get(f.name), str):
                    values[f.name] = values[f.name].strip()
            try:
                if before_save:
                    values = before_save(values, row_id)
                if row_id:
                    db.update_row(table, row_id, values)
                    rid, created = row_id, False
                else:
                    rid, created = db.insert_row(table, values), True
                if after_save:
                    after_save(rid, values, created)
            except ValueError as e:
                st.error(str(e), icon=":material/error:")
                return
            st.session_state["_toast"] = f"{singular} {'salvo(a)' if not created else 'criado(a)'} com sucesso."
            st.rerun()

    st.dialog(title, width="large")(_body)()


def confirm_delete(table: str, row_id: int, label: str, on_delete: Callable[[int], None] | None = None,
                   clear_keys: list[str] | None = None) -> None:
    def _body():
        st.warning(f"Excluir **{label}**? Esta ação não pode ser desfeita.", icon=":material/warning:")
        c1, c2 = st.columns(2)
        if c1.button("Excluir", type="primary", icon=":material/delete:", width="stretch"):
            try:
                if on_delete:
                    on_delete(row_id)
                db.delete_row(table, row_id)
            except Exception as e:  # FK/integridade
                st.error(f"Não foi possível excluir: {e}")
                return
            st.session_state["_toast"] = "Registro excluído."
            for k in [f"sel_{table}"] + (clear_keys or []):
                st.session_state.pop(k, None)
            st.rerun()
        if c2.button("Cancelar", width="stretch"):
            st.rerun()

    st.dialog("Confirmar exclusão")(_body)()


def show_toast() -> None:
    msg = st.session_state.pop("_toast", None)
    if msg:
        st.toast(msg, icon=":material/check_circle:")


def opcoes(df: pd.DataFrame, *cols: str, limite: int = 90) -> dict[int, str]:
    """{id: rótulo} para escolher um registro numa lista (junta as colunas informadas)."""
    out: dict[int, str] = {}
    for r in df.to_dict("records"):
        partes = [str(r.get(c)).strip() for c in cols if r.get(c) is not None and str(r.get(c)).strip() not in ("", "nan", "None", "NaT")]
        txt = " · ".join(partes) or f"#{int(r['id'])}"
        out[int(r["id"])] = txt if len(txt) <= limite else txt[:limite - 1] + "…"
    return out


def record_bar(table: str, fields: list[F], singular: str, opts: dict[int, str], *, key: str,
               data: pd.DataFrame | None = None, selected: int | None = None,
               before_save: Callable | None = None, after_save: Callable | None = None,
               on_delete: Callable | None = None,
               actions: list[tuple[str, str, Callable[[int, dict], None]]] | None = None,
               titulo: str | None = None) -> dict | None:
    """Barra sempre visível para escolher um registro e editar/excluir (funciona bem no celular)."""
    pick = f"pick_{key}"
    if st.session_state.get(pick) is not None and st.session_state[pick] not in opts:
        st.session_state.pop(pick)
    with st.container(border=True):
        if titulo:
            st.markdown(f"**{titulo}**")
        bar = st.columns([3] + [1.15] * (2 + len(actions or [])), vertical_alignment="center")
        if selected is not None and selected in opts:
            rid = selected
            bar[0].markdown(f"**Selecionado:** {opts[rid]}")
        else:
            rid = bar[0].selectbox(singular, list(opts), index=None, format_func=lambda i: opts.get(i, str(i)), key=pick,
                                   placeholder=f"Escolha para editar ou excluir ({len(opts)})…", label_visibility="collapsed")
        rec = None
        if rid is not None:
            if data is not None and "id" in data.columns and (data["id"] == rid).any():
                rec = data[data["id"] == rid].iloc[0].to_dict()
            else:
                rec = db.get_row(table, rid) or {"id": rid}
        if bar[1].button("Editar", icon=":material/edit:", key=f"ed_{key}", width="stretch", disabled=rid is None):
            open_form(table, fields, singular, rid, before_save, after_save, key=f"frm_{key}")
        for i, (alabel, aicon, fn) in enumerate(actions or []):
            if bar[2 + i].button(alabel, icon=aicon, key=f"act_{key}_{i}", width="stretch", disabled=rid is None):
                fn(rid, rec)
        if bar[-1].button("Excluir", icon=":material/delete:", key=f"del_{key}", width="stretch", disabled=rid is None):
            confirm_delete(table, rid, opts.get(rid, f"#{rid}"), on_delete, clear_keys=[pick, f"df_{key}"])
    return rec


def crud(
    table: str,
    fields: list[F],
    singular: str,
    *,
    key: str | None = None,
    sql: str | None = None,
    search: list[str] | None = None,
    filters: list[str] | None = None,
    order: str = "id DESC",
    before_save: Callable | None = None,
    after_save: Callable | None = None,
    on_delete: Callable | None = None,
    actions: list[tuple[str, str, Callable[[int, dict], None]]] | None = None,
    transform: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
    extra_cols: dict[str, Any] | None = None,
    height: int | None = None,
    allow_new: bool = True,
    label_field: str = "nome",
    df: pd.DataFrame | None = None,
) -> dict | None:
    """Renderiza a tela completa. Retorna o registro selecionado (dict) ou None."""
    key = key or table
    data = df if df is not None else db.query(sql or f"SELECT * FROM {table} ORDER BY {order}")
    if transform is not None:
        data = transform(data)

    # ── barra de filtros ──
    search = search if search is not None else [label_field]
    filters = filters or []
    n_f = len(filters)
    cols = st.columns([2.2] + [1.2] * n_f + [0.9, 0.9] if allow_new else [2.2] + [1.2] * n_f + [0.9])
    q = cols[0].text_input("Buscar", placeholder="🔎  Buscar…", key=f"q_{key}", label_visibility="collapsed")
    fmap = {f.name: f for f in fields}
    for i, fname in enumerate(filters):
        f = fmap[fname]
        if f.kind == "fk":
            opts = _fk_opts(f)
        elif f.kind == "bool":
            opts = {True: "Sim", False: "Não"}
        else:
            opts = f.options or {}
        sel = cols[1 + i].multiselect(f.label, list(opts.keys()), format_func=lambda v, o=opts: o.get(v, v),
                                      placeholder=f.label, key=f"f_{key}_{fname}", label_visibility="collapsed")
        if sel and fname in data.columns:
            data = data[data[fname].isin(sel)]
    if q and len(data):
        mask = pd.Series(False, index=data.index)
        for c in search:
            if c in data.columns:
                mask |= data[c].astype(str).str.contains(q, case=False, na=False, regex=False)
        data = data[mask]

    exp_col = cols[-1] if not allow_new else cols[-2]
    if allow_new and cols[-1].button("Novo", type="primary", icon=":material/add:", key=f"new_{key}", width="stretch"):
        open_form(table, fields, singular, None, before_save, after_save, key=f"frm_{key}")

    disp, cfg = display_df(data, fields)
    if extra_cols:
        for label, (series, colcfg) in extra_cols.items():
            disp[label] = series.reindex(data.index) if isinstance(series, pd.Series) else series
            cfg[label] = colcfg
    exp_col.download_button("Excel", data=to_excel({singular[:31]: disp}) if len(disp) else b"",
                            file_name=f"{table}_{date.today():%Y%m%d}.xlsx", icon=":material/download:",
                            key=f"xl_{key}", width="stretch", disabled=not len(disp))

    if not len(data):
        empty(f"Nenhum(a) {singular.lower()} encontrado(a).")
        return None

    ev = st.dataframe(disp, hide_index=True, width="stretch", column_config=cfg, on_select="rerun",
                      selection_mode="single-row", key=f"df_{key}", height=height or min(38 + 35 * len(disp), 520))
    st.caption(f"{len(disp)} registro(s) · clique na caixa à esquerda de uma linha ou escolha abaixo para editar ou excluir")
    sel_state = (ev.get("selection") if isinstance(ev, dict) else getattr(ev, "selection", None)) or {}
    rows = list(sel_state.get("rows", []) if isinstance(sel_state, dict) else getattr(sel_state, "rows", []))
    if rows and rows[0] >= len(data):  # seleção obsoleta após filtro/exclusão
        rows = []
    selected = int(data.iloc[rows[0]]["id"]) if rows else None
    # rótulo da lista: as duas primeiras colunas visíveis (ex.: "Fraqueza · Dependência de clientes")
    vis = [c for c in disp.columns if disp[c].dtype == object][:2] or list(disp.columns[:1])
    opts = {int(i): " · ".join(str(disp.iloc[n][c]) for c in vis if str(disp.iloc[n][c]).strip() not in ("", "nan", "None"))
            or str(data.iloc[n].get(label_field) or f"#{int(i)}")
            for n, i in enumerate(data["id"])}
    opts = {k: (v if len(v) <= 90 else v[:89] + "…") for k, v in opts.items()}
    return record_bar(table, fields, singular, opts, key=key, data=data, selected=selected, before_save=before_save,
                      after_save=after_save, on_delete=on_delete, actions=actions)
