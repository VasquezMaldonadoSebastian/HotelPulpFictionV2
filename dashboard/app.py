"""
PulpFiction 2.0 — VAT reconciliation report for Hotel Pulp Fiction
==================================================================
Stack: Streamlit + Plotly + SQLite
100% synthetic data. The duplicated-VAT incident is simulated
(see data/migrations/001_iva_declarado.sql).
"""

import calendar
import os
import sqlite3
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "pulp-fiction-v2.db")

st.set_page_config(
    page_title="Hotel Pulp Fiction — Conciliación de IVA",
    page_icon="📑",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ──────────────────────────────────────────────
# DESIGN TOKENS (report style)
# ──────────────────────────────────────────────
C = {
    "navy": "#0E2A47",
    "paper": "#F4F5F7",
    "card": "#FFFFFF",
    "ink": "#14212E",
    "ink2": "#3B4957",
    "muted": "#6A7684",
    "line": "#E1E5EA",
    "line2": "#C9D0D8",
    "data": "#1F4E79",
    "data2": "#9DB4CC",
    "data_soft": "#EAF0F6",
    "bad": "#B4441B",
    "bad_soft": "#FBEFE9",
    "band": "rgba(180,68,27,.07)",
    "ok": "#2E7A4E",
    "sun": "#C9962E",
    "font": "'IBM Plex Sans', 'Segoe UI', Arial, sans-serif",
}

TIPO_LABEL = {"Credito": "Crédito", "Debito": "Débito", "Efectivo": "Efectivo"}
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGO = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
               "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
SOURCE = "Fuente: boletas electrónicas (base sintética)."

# ──────────────────────────────────────────────
# CSS
# ──────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500&display=swap');

html, body, .stApp, .stMarkdown, button, input, textarea, label, p {{ font-family: {C["font"]}; }}
.stApp {{ background: {C["paper"]}; color: {C["ink"]}; overflow-x: hidden; }}
header[data-testid="stHeader"], [data-testid="stToolbar"], footer, #MainMenu, .stDeployButton {{ display: none !important; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding: 0 40px 56px !important; max-width: 1240px; }}

/* Full-bleed navy masthead (title, meta and filters) */
.st-key-mast {{
    background: {C["navy"]}; box-shadow: 0 0 0 100vmax {C["navy"]};
    clip-path: inset(0 -100vmax); padding: 22px 0 1.4rem; margin-top: -1rem;
}}
.st-key-mast label p {{ color: #9DB4CC !important; font-size: 11px !important; text-transform: uppercase; letter-spacing: .5px; }}
.st-key-mast [data-baseweb="input"], .st-key-mast [data-baseweb="select"] > div {{ border-radius: 3px !important; }}
.mast-row {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; color: #fff; }}
.eyebrow {{ font-size: 11px; letter-spacing: 1.4px; text-transform: uppercase; color: #9DB4CC; font-weight: 600; }}
.mast-title {{ font-size: 26px; font-weight: 600; letter-spacing: -.3px; margin: 6px 0 0; color: #fff; }}
.meta {{ display: flex; gap: 28px; font-size: 12px; color: #C7D4E2; }}
.meta b {{ display: block; color: #fff; font-weight: 600; font-size: 13px; }}

/* Tabs continue the navy band (react-aria DOM in Streamlit >=1.5x, baseweb in older versions) */
.stTabs [role="tablist"] {{
    background: {C["navy"]}; box-shadow: 0 0 0 100vmax {C["navy"]};
    clip-path: inset(-1.2rem -100vmax 0 -100vmax); gap: 4px; margin-top: -1rem; border: 0 !important;
}}
.stTabs [role="tab"] {{ color: #9DB4CC !important; padding: 10px 16px !important; height: auto; background: transparent !important; border: 0 !important; }}
.stTabs [role="tab"] p {{ font-size: 14px; font-weight: 500; color: inherit !important; }}
.stTabs [role="tab"]:hover {{ color: #fff !important; }}
.stTabs [role="tab"][aria-selected="true"] {{ color: #fff !important; box-shadow: inset 0 -3px 0 #fff; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
.stTabs [role="tabpanel"] {{ padding-top: 28px; }}

/* Panels */
div[class*="st-key-panel"] {{
    background: {C["card"]}; border: 1px solid {C["line"]}; border-radius: 4px; padding: 22px 24px 16px;
}}
.ph {{ margin-bottom: 4px; padding-bottom: 12px; border-bottom: 1px solid {C["line"]};
       display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; flex-wrap: wrap; }}
.ph h3 {{ font-size: 16px; font-weight: 600; margin: 2px 0 0; padding: 0; color: {C["ink"]}; }}
.ph p {{ margin: 2px 0 0; font-size: 13px; color: {C["muted"]}; }}
.fig {{ font-size: 11px; font-weight: 600; color: {C["data"]}; letter-spacing: .6px; text-transform: uppercase; }}
.src {{ font-size: 11px; color: {C["muted"]}; padding-top: 8px; border-top: 1px dashed {C["line"]}; }}
.legend {{ display: flex; gap: 16px; font-size: 12px; color: {C["ink2"]}; flex-wrap: wrap; }}
.legend i {{ display: inline-block; width: 12px; height: 8px; margin-right: 6px; }}

/* Executive summary */
.exec {{ display: grid; grid-template-columns: 1.25fr 1fr; background: {C["card"]}; border: 1px solid {C["line"]}; border-radius: 4px; }}
.exec .txt {{ padding: 28px 32px; border-right: 1px solid {C["line"]}; }}
.sec-tag {{ font-size: 11px; letter-spacing: 1.2px; text-transform: uppercase; font-weight: 600; color: {C["muted"]}; }}
.exec h2 {{ font-size: 28px; line-height: 1.2; font-weight: 600; letter-spacing: -.4px; margin: 10px 0 12px; padding: 0; color: {C["ink"]}; }}
.exec h2 span {{ color: {C["bad"]}; }}
.exec p {{ color: {C["ink2"]}; margin: 0 0 10px; max-width: 560px; }}
.exec ul {{ margin: 14px 0 0; padding: 0; list-style: none; color: {C["ink2"]}; font-size: 13px; }}
.exec li {{ padding: 6px 0 6px 18px; position: relative; border-top: 1px solid {C["line"]}; margin: 0; }}
.exec li::before {{ content: ""; position: absolute; left: 0; top: 14px; width: 8px; height: 2px; background: {C["data"]}; }}
.kgrid {{ display: grid; grid-template-columns: 1fr 1fr; }}
.k {{ padding: 22px 26px; border-bottom: 1px solid {C["line"]}; }}
.kgrid .k:nth-child(odd) {{ border-right: 1px solid {C["line"]}; }}
.kgrid .k:nth-last-child(-n+2) {{ border-bottom: 0; }}
.k .l {{ font-size: 12px; color: {C["muted"]}; }}
.k .v {{ font-size: 26px; font-weight: 600; letter-spacing: -.4px; margin-top: 4px; color: {C["ink"]}; font-variant-numeric: tabular-nums; }}
.k .n {{ font-size: 12px; color: {C["muted"]}; }}
.k.alert {{ background: {C["bad_soft"]}; }}
.k.alert .v {{ color: {C["bad"]}; }}
.kpis4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); background: {C["card"]}; border: 1px solid {C["line"]}; border-radius: 4px; }}
.kpis4 .k {{ border-bottom: 0; border-right: 1px solid {C["line"]}; }}
.kpis4 .k:last-child {{ border-right: 0; }}

/* Timeline */
.tl {{ display: grid; gap: 2px; padding-top: 40px; }}
.tl .m {{ position: relative; text-align: center; }}
.tl .sum {{ height: 3px; margin-bottom: 3px; }}
.tl .sum.on {{ background: {C["sun"]}; }}
.tl .cell {{ height: 30px; background: {C["data_soft"]}; }}
.tl .cell.bad {{ background: {C["bad"]}; }}
.tl .cell.part {{ background: repeating-linear-gradient(45deg, {C["data_soft"]} 0 3px, #fff 3px 6px); }}
.tl .lbl {{ font-size: 10px; color: {C["muted"]}; margin-top: 4px; }}
.tl .yr {{ font-size: 11px; font-weight: 600; text-align: left; white-space: nowrap; color: {C["ink2"]}; border-left: 1px solid {C["line2"]}; padding-left: 3px; margin-top: 2px; }}
.tl .pin {{ position: absolute; bottom: 100%; left: 50%; transform: translateX(-50%); margin-bottom: 8px; font-size: 11px; font-weight: 600; white-space: nowrap; color: {C["ink"]}; }}
.tl .pin::after {{ content: ""; position: absolute; left: 50%; top: 100%; width: 1px; height: 8px; background: {C["ink2"]}; }}

/* Tables */
.pay {{ width: 100%; border-collapse: collapse; }}
.pay td {{ padding: 12px 0; border-bottom: 1px solid {C["line"]}; vertical-align: middle; }}
.pay td:first-child {{ width: 76px; font-weight: 500; }}
.pay td:last-child {{ width: 104px; text-align: right; font-weight: 600; }}
.pay .bar {{ height: 12px; background: {C["data_soft"]}; margin-right: 12px; }}
.pay .bar span {{ display: block; height: 100%; background: {C["bad"]}; }}
.note {{ margin-top: 16px; font-size: 13px; color: {C["ink2"]}; border-left: 3px solid {C["data"]}; padding: 4px 0 4px 12px; }}
.scroll {{ max-height: 380px; overflow: auto; }}
.tbl {{ width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; }}
.tbl th {{ text-align: left; color: {C["ink2"]}; font-size: 12px; font-weight: 600; padding: 9px 12px; border-bottom: 2px solid {C["ink"]}; background: {C["card"]}; position: sticky; top: 0; }}
.tbl td {{ padding: 8px 12px; border-bottom: 1px solid {C["line"]}; }}
.tbl td.n, .tbl th.n {{ text-align: right; }}
.tbl tr.err td {{ background: {C["band"]}; }}
.tbl tr.err td.d {{ color: {C["bad"]}; font-weight: 600; }}
.st {{ font-size: 12px; white-space: nowrap; }}
.st::before {{ content: ""; display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 6px; vertical-align: 1px; background: {C["ok"]}; }}
.st.bad {{ color: {C["bad"]}; font-weight: 600; }} .st.bad::before {{ background: {C["bad"]}; }}
.st.part {{ color: {C["muted"]}; }} .st.part::before {{ background: {C["sun"]}; }}

.foot {{ display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; color: {C["muted"]}; font-size: 12px; border-top: 1px solid {C["line2"]}; padding-top: 14px; margin-top: 16px; }}

@media (max-width: 960px) {{
    .block-container, [data-testid="stMainBlockContainer"] {{ padding: 0 16px 40px !important; }}
    .exec, .kpis4 {{ grid-template-columns: 1fr; }}
    .exec .txt {{ border-right: 0; border-bottom: 1px solid {C["line"]}; }}
    .tl {{ grid-template-columns: repeat(15, minmax(0, 1fr)) !important; row-gap: 26px; }}
    .meta {{ gap: 16px; }}
}}
</style>
""", unsafe_allow_html=True)

if not os.path.exists(DB_PATH):
    st.error("Base de datos no encontrada: se requiere `data/pulp-fiction-v2.db`.")
    st.stop()


# ──────────────────────────────────────────────
# DATA
# ──────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_receipts() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM boletas ORDER BY fecha, hora", conn)
    conn.close()
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["periodo"] = df["fecha"].dt.to_period("M")
    df["hora_num"] = df["hora"].str.slice(0, 2).astype(int)
    df["exceso"] = df["iva_declarado"] - df["iva"]
    return df


# ──────────────────────────────────────────────
# FORMAT HELPERS (es-CL)
# ──────────────────────────────────────────────
def money(v) -> str:
    return "$" + f"{int(round(v)):,}".replace(",", ".")


def num(v) -> str:
    return f"{int(round(v)):,}".replace(",", ".")


def mm(v) -> str:
    return "$" + f"{v / 1e6:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") + " MM"


def pct(v) -> str:
    return f"{v:.1f}".replace(".", ",") + "%"


def month_label(p: pd.Period) -> str:
    return f"{MESES[p.month - 1]} {str(p.year)[2:]}"


def month_long(p: pd.Period) -> str:
    return f"{MESES_LARGO[p.month - 1]} de {p.year}"


def panel_head(fig_label: str, title: str, desc: str, legend: str = "") -> str:
    leg = f'<div class="legend">{legend}</div>' if legend else ""
    return (f'<div class="ph"><div><div class="fig">{fig_label}</div><h3>{title}</h3>'
            f'<p>{desc}</p></div>{leg}</div>')


def legend_item(color: str, text: str, height: int = 8) -> str:
    return f'<span><i style="background:{color};height:{height}px"></i>{text}</span>'


def chart_style(fig: go.Figure, height: int = 300) -> go.Figure:
    fig.update_layout(
        height=height, separators=",.",
        paper_bgcolor=C["card"], plot_bgcolor=C["card"],
        font=dict(family=C["font"], size=11, color=C["muted"]),
        margin=dict(l=8, r=8, t=12, b=8), showlegend=False,
        hoverlabel=dict(bgcolor=C["navy"], font=dict(color="#fff", family=C["font"]), bordercolor=C["navy"]),
    )
    fig.update_xaxes(showgrid=False, linecolor=C["line2"], ticks="", tickfont=dict(color=C["muted"]))
    fig.update_yaxes(gridcolor=C["line"], zeroline=False, tickfont=dict(color=C["muted"]))
    return fig


def month_axis(fig: go.Figure, labels) -> go.Figure:
    """Horizontal month ticks, one every quarter, so labels never rotate."""
    labels = list(labels)
    step = 3 if len(labels) > 12 else 1
    fig.update_xaxes(tickangle=0, tickmode="array", tickvals=labels[::step])
    return fig


PLOT_CFG = {"displayModeBar": False}

# ──────────────────────────────────────────────
# MASTHEAD + FILTERS
# ──────────────────────────────────────────────
df_raw = load_receipts()
f_min, f_max = df_raw["fecha"].min().date(), df_raw["fecha"].max().date()
last_period = df_raw["periodo"].max()
partial_period = last_period if f_max.day < calendar.monthrange(f_max.year, f_max.month)[1] else None

with st.container(key="mast"):
    st.html(f"""
    <div class="mast-row">
      <div>
        <div class="eyebrow">Informe de conciliación tributaria</div>
        <div class="mast-title">Hotel Pulp Fiction · IVA en boletas electrónicas</div>
      </div>
      <div class="meta">
        <div>Período<b>{month_label(df_raw["periodo"].min()).capitalize()} – {month_label(last_period).capitalize()}</b></div>
        <div>Registros<b>{num(len(df_raw))} boletas</b></div>
        <div>Fuente<b>Base sintética</b></div>
      </div>
    </div>
    """)
    cf = st.columns([1, 1, 1, 1, 2])
    with cf[0]:
        fecha_desde = st.date_input("Desde", f_min, min_value=f_min, max_value=f_max, format="DD/MM/YYYY")
    with cf[1]:
        fecha_hasta = st.date_input("Hasta", f_max, min_value=f_min, max_value=f_max, format="DD/MM/YYYY")
    with cf[2]:
        tipo_sel = st.selectbox("Tipo de pago", ["Todos", "Credito", "Debito", "Efectivo"],
                                format_func=lambda t: TIPO_LABEL.get(t, t))
    with cf[3]:
        marcas = sorted(df_raw["marca_tarjeta"].dropna().unique().tolist())
        marca_sel = st.selectbox("Marca", ["Todas"] + marcas)

mask = (df_raw["fecha"].dt.date >= fecha_desde) & (df_raw["fecha"].dt.date <= fecha_hasta)
if tipo_sel != "Todos":
    mask &= df_raw["tipo_pago"] == tipo_sel
if marca_sel != "Todas":
    mask &= df_raw["marca_tarjeta"] == marca_sel
df = df_raw[mask].copy()

tab_iva, tab_ventas, tab_detalle = st.tabs(["Conciliación IVA", "Ventas y medios de pago", "Detalle de boletas"])

if df.empty:
    with tab_iva:
        st.warning("No hay boletas para los filtros seleccionados.")
    st.stop()

# Monthly reconciliation over the selected date range (months without receipts stay at 0)
periods = pd.period_range(pd.Period(fecha_desde, "M"), pd.Period(fecha_hasta, "M"), freq="M")
monthly = (df.groupby("periodo")
             .agg(neto=("monto_neto", "sum"), iva=("iva", "sum"), exceso=("exceso", "sum"))
             .reindex(periods, fill_value=0))
monthly["declarado"] = monthly["iva"] + monthly["exceso"]
monthly["label"] = [month_label(p) for p in monthly.index]

iva_ok, exceso = df["iva"].sum(), df["exceso"].sum()
err_months = monthly[monthly["exceso"] > 0]

# Error window from the full dataset (for timeline pins and chart shading)
err_all = df_raw[df_raw["exceso"] > 0]["periodo"]
err_from, err_to = (err_all.min(), err_all.max()) if not err_all.empty else (None, None)

# ==================== TAB: VAT RECONCILIATION ====================
with tab_iva:
    if exceso > 0:
        headline = (f"Se declararon <span>{mm(exceso)}</span> de IVA en exceso "
                    f"durante el verano {err_from.year}–{str(err_to.year)[2:]}.")
        lead = (f"Entre {month_long(err_from)} y {month_long(err_to)}, las ventas pagadas con tarjeta de "
                f"crédito y débito registraron el IVA dos veces. A partir de {month_long(err_to + 1)} "
                f"las declaraciones vuelven a cuadrar.")
        share = 100 * exceso / err_months["iva"].sum()
        bullets = [
            "El error se limita a pagos con tarjeta: los pagos en efectivo cuadran en todos los meses.",
            "Los demás veranos del período no presentan diferencias: no es un efecto estacional.",
            f"En los meses afectados, el IVA declarado superó al correcto en {pct(share)}.",
        ]
    else:
        headline = "Sin diferencias de IVA en la selección."
        lead = "Para los filtros seleccionados, el IVA declarado coincide con el IVA correcto (19% del neto)."
        bullets = ["El período con error es dic 2024 – mar 2025 en pagos con tarjeta."]

    exc_note = pct(100 * exceso / iva_ok) + " sobre el IVA correcto" if iva_ok else "—"
    months_note = (f"{month_label(err_months.index.min()).capitalize()} – {month_label(err_months.index.max()).capitalize()}"
                   if not err_months.empty else "Ninguno en la selección")
    st.html(f"""
    <div class="exec">
      <div class="txt">
        <div class="sec-tag">Resumen ejecutivo</div>
        <h2>{headline}</h2>
        <p>{lead}</p>
        <ul>{"".join(f"<li>{b}</li>" for b in bullets)}</ul>
      </div>
      <div class="kgrid">
        <div class="k alert"><div class="l">IVA declarado en exceso</div><div class="v">{mm(exceso)}</div><div class="n">{exc_note}</div></div>
        <div class="k"><div class="l">Meses afectados</div><div class="v">{len(err_months)} de {len(monthly)}</div><div class="n">{months_note}</div></div>
        <div class="k"><div class="l">IVA correcto (19% del neto)</div><div class="v">{mm(iva_ok)}</div><div class="n">Selección actual</div></div>
        <div class="k"><div class="l">IVA declarado</div><div class="v">{mm(iva_ok + exceso)}</div><div class="n">Selección actual</div></div>
      </div>
    </div>
    """)

    # Figure 1 — timeline
    with st.container(key="panel_timeline"):
        cells = []
        for p, row in monthly.iterrows():
            summer = p.month in (12, 1, 2, 3)
            state = "part" if p == partial_period else ("bad" if row["exceso"] > 0 else "")
            pin = ""
            if err_from is not None and p == err_from:
                pin = '<span class="pin">Inicio del error</span>'
            elif err_to is not None and p == err_to + 1:
                pin = '<span class="pin">Corrección</span>'
            tip = month_label(p) + (f" · exceso {money(row['exceso'])}" if row["exceso"] > 0 else "")
            year = f'<div class="yr">{p.year}</div>' if p.month == 1 else ""
            cells.append(f'<div class="m" title="{tip}">{pin}<div class="sum{" on" if summer else ""}"></div>'
                         f'<div class="cell {state}"></div><div class="lbl">{MESES[p.month - 1][0].upper()}</div>{year}</div>')
        legend = (legend_item(C["data_soft"], "Cuadra") + legend_item(C["bad"], "IVA duplicado")
                  + legend_item(C["sun"], "Verano", 3))
        st.html(panel_head("Figura 1", "Cronología del error",
                           "Estado de la conciliación por mes. La franja superior marca los meses de verano (dic–mar).",
                           legend)
                + f'<div class="tl" style="grid-template-columns:repeat({len(monthly)},minmax(0,1fr))">{"".join(cells)}</div>')
        partial_txt = f" {month_label(partial_period).capitalize()} es un mes parcial." if partial_period else ""
        st.html(f'<div class="src">{SOURCE}{partial_txt}</div>')

    col_a, col_b = st.columns([1.7, 1], gap="medium")
    with col_a, st.container(key="panel_monthly"):
        legend = legend_item(C["data"], "IVA correcto") + legend_item(C["bad"], "Exceso")
        st.html(panel_head("Figura 2", "IVA correcto e IVA declarado en exceso, por mes",
                           "Millones de pesos. La zona sombreada es el período con error.", legend))
        fig = go.Figure()
        fig.add_bar(x=monthly["label"], y=monthly["iva"] / 1e6, name="IVA correcto", marker_color=C["data"],
                    customdata=[money(v) for v in monthly["iva"]], hovertemplate="IVA correcto: %{customdata}<extra></extra>")
        fig.add_bar(x=monthly["label"], y=monthly["exceso"] / 1e6, name="Exceso", marker_color=C["bad"],
                    customdata=[money(v) for v in monthly["exceso"]], hovertemplate="Exceso: %{customdata}<extra></extra>")
        fig.update_layout(barmode="stack", bargap=0.25, hovermode="x unified")
        if not err_months.empty:
            i0 = monthly.index.get_loc(err_months.index.min())
            i1 = monthly.index.get_loc(err_months.index.max())
            fig.add_vrect(x0=i0 - 0.5, x1=i1 + 0.5, fillcolor=C["band"], line_width=0, layer="below",
                          annotation_text="Período con error", annotation_position="top",
                          annotation_font=dict(color=C["bad"], size=11, family=C["font"]))
        fig.update_yaxes(ticksuffix=" M", range=[0, monthly["declarado"].max() / 1e6 * 1.15])
        month_axis(fig, monthly["label"])
        st.plotly_chart(chart_style(fig), config=PLOT_CFG, use_container_width=True)
        st.html(f'<div class="src">{SOURCE}</div>')

    with col_b, st.container(key="panel_bytype"):
        st.html(panel_head("Figura 3", "Exceso por medio de pago", "Distribución del IVA declarado en exceso."))
        by_type = df.groupby("tipo_pago")["exceso"].sum().reindex(["Credito", "Debito", "Efectivo"], fill_value=0)
        top = by_type.max() or 1
        def amount_cell(v):
            return f'<span style="color:{C["bad"]}">{mm(v)}</span>' if v > 0 else '<span class="st">Cuadra</span>'

        rows = "".join(
            f'<tr><td>{TIPO_LABEL[t]}</td><td><div class="bar"><span style="width:{100 * v / top:.1f}%"></span></div></td>'
            f'<td>{amount_cell(v)}</td></tr>'
            for t, v in by_type.items()
        )
        st.html(f'<table class="pay">{rows}</table>'
                '<div class="note">El efectivo no presenta diferencias, lo que sitúa el origen del error '
                'en el flujo de pagos con tarjeta.</div>')
        st.html(f'<div class="src">{SOURCE}</div>')

    with st.container(key="panel_recon"):
        st.html(panel_head("Tabla 1", "Conciliación mensual",
                           "IVA declarado contra IVA correcto, del mes más reciente al más antiguo."))
        trs = []
        for p, r in monthly.iloc[::-1].iterrows():
            if p == partial_period:
                state = '<span class="st part">Parcial</span>'
            elif r["exceso"] > 0:
                state = '<span class="st bad">Duplicado</span>'
            else:
                state = '<span class="st">Cuadra</span>'
            diff = "+" + money(r["exceso"]) if r["exceso"] > 0 else "—"
            trs.append(f'<tr class="{"err" if r["exceso"] > 0 else ""}"><td>{r["label"]}</td>'
                       f'<td class="n">{money(r["neto"])}</td><td class="n">{money(r["iva"])}</td>'
                       f'<td class="n">{money(r["declarado"])}</td><td class="n d">{diff}</td><td>{state}</td></tr>')
        st.html('<div class="scroll"><table class="tbl"><thead><tr><th>Período</th><th class="n">Neto</th>'
                '<th class="n">IVA correcto</th><th class="n">IVA declarado</th><th class="n">Diferencia</th>'
                f'<th>Estado</th></tr></thead><tbody>{"".join(trs)}</tbody></table></div>')

# ==================== TAB: SALES & PAYMENT METHODS ====================
with tab_ventas:
    n_card = int((df["tipo_pago"] != "Efectivo").sum())
    st.html(f"""
    <div class="kpis4">
      <div class="k"><div class="l">Ventas totales</div><div class="v">{mm(df["total"].sum())}</div></div>
      <div class="k"><div class="l">Boletas emitidas</div><div class="v">{num(len(df))}</div></div>
      <div class="k"><div class="l">Ticket promedio</div><div class="v">{money(df["total"].mean())}</div></div>
      <div class="k"><div class="l">Pagos con tarjeta</div><div class="v">{pct(100 * n_card / len(df))}</div><div class="n">{num(n_card)} boletas</div></div>
    </div>
    """)

    col_a, col_b = st.columns([1.7, 1], gap="medium")
    with col_a, st.container(key="panel_sales"):
        partial_note = (f"{month_label(partial_period).capitalize()} es parcial (hasta el {f_max:%d-%m}) "
                        "y se muestra con línea punteada.") if partial_period in monthly.index else "Período seleccionado."
        st.html(panel_head("Figura 4", "Ventas netas por mes", partial_note))
        y = monthly["neto"] / 1e6
        hover = [money(v) for v in monthly["neto"]]
        fig = go.Figure()
        cut = len(monthly) - 1 if partial_period in monthly.index and len(monthly) > 1 else len(monthly)
        fig.add_scatter(x=monthly["label"][:cut], y=y[:cut], mode="lines", fill="tozeroy",
                        line=dict(color=C["data"], width=2), fillcolor="rgba(31,78,121,.07)",
                        customdata=hover[:cut], hovertemplate="%{x}: %{customdata}<extra></extra>")
        if cut < len(monthly):
            fig.add_scatter(x=monthly["label"][cut - 1:], y=y[cut - 1:], mode="lines",
                            line=dict(color=C["data"], width=2, dash="dash"),
                            customdata=hover[cut - 1:], hovertemplate="%{x}: %{customdata}<extra></extra>")
        fig.update_yaxes(ticksuffix=" M")
        month_axis(fig, monthly["label"])
        st.plotly_chart(chart_style(fig), config=PLOT_CFG, use_container_width=True)
        st.html(f'<div class="src">{SOURCE}</div>')

    with col_b, st.container(key="panel_mix"):
        st.html(panel_head("Figura 5", "Ventas netas por tipo de pago", "Selección actual."))
        mix = df.groupby("tipo_pago")["monto_neto"].sum().reindex(["Efectivo", "Debito", "Credito"]).dropna()
        fig = go.Figure(go.Bar(
            x=mix.values / 1e6, y=[TIPO_LABEL[t] for t in mix.index], orientation="h",
            marker_color=[C["data2"] if t == "Efectivo" else C["data"] for t in mix.index],
            customdata=[money(v) for v in mix.values], hovertemplate="%{y}: %{customdata}<extra></extra>"))
        fig.update_xaxes(ticksuffix=" M", gridcolor=C["line"], showgrid=True)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(chart_style(fig), config=PLOT_CFG, use_container_width=True)
        st.html(f'<div class="src">{SOURCE}</div>')

    col_c, col_d = st.columns([1.7, 1], gap="medium")
    with col_c, st.container(key="panel_heat"):
        st.html(panel_head("Figura 6", "Actividad por día y hora", "Cantidad de boletas emitidas."))
        heat = (df.assign(dia=df["fecha"].dt.dayofweek)
                  .pivot_table(index="dia", columns="hora_num", values="numero_boleta", aggfunc="count", fill_value=0)
                  .reindex(range(7), fill_value=0))
        fig = go.Figure(go.Heatmap(
            z=heat.values, x=[f"{h:02d}:00" for h in heat.columns], y=DIAS,
            colorscale=[[0, C["data_soft"]], [1, C["navy"]]], showscale=False, xgap=2, ygap=2,
            hovertemplate="%{y} %{x}: %{z} boletas<extra></extra>"))
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(linecolor=C["card"])
        st.plotly_chart(chart_style(fig, 280), config=PLOT_CFG, use_container_width=True)
        st.html(f'<div class="src">{SOURCE}</div>')

    with col_d, st.container(key="panel_brands"):
        st.html(panel_head("Figura 7", "Boletas por marca de tarjeta", "Solo pagos con tarjeta."))
        brands = df["marca_tarjeta"].dropna().value_counts().sort_values()
        if brands.empty:
            st.html('<p class="src">Sin pagos con tarjeta en la selección.</p>')
        else:
            fig = go.Figure(go.Bar(x=brands.values, y=brands.index, orientation="h", marker_color=C["data"],
                                   hovertemplate="%{y}: %{x} boletas<extra></extra>"))
            fig.update_xaxes(gridcolor=C["line"], showgrid=True, tickformat=",d")
            fig.update_yaxes(showgrid=False)
            st.plotly_chart(chart_style(fig, 280), config=PLOT_CFG, use_container_width=True)
        st.html(f'<div class="src">{SOURCE}</div>')

    with st.container(key="panel_tips"):
        st.html(panel_head("Tabla 2", "Propinas por tipo de pago", "Solo boletas con propina."))
        tips = (df[df["propina"] > 0].groupby("tipo_pago")
                  .agg(n=("propina", "size"), total=("propina", "sum"), prom=("propina", "mean")))
        trs = "".join(
            f'<tr><td>{TIPO_LABEL[t]}</td><td class="n">{num(r["n"])}</td>'
            f'<td class="n">{money(r["total"])}</td><td class="n">{money(r["prom"])}</td></tr>'
            for t, r in tips.iterrows()
        )
        st.html('<table class="tbl"><thead><tr><th>Tipo de pago</th><th class="n">Boletas con propina</th>'
                f'<th class="n">Total</th><th class="n">Promedio</th></tr></thead><tbody>{trs}</tbody></table>')

# ==================== TAB: RECEIPT DETAIL ====================
with tab_detalle:
    with st.container(key="panel_detail"):
        st.html(panel_head("Tabla 3", "Detalle de boletas",
                           "Cada boleta con su IVA correcto, el declarado y su estado."))
        query = st.text_input("Buscar", placeholder="Buscar por N° de boleta…", label_visibility="collapsed")
        detail = df[["numero_boleta", "fecha", "hora", "tipo_pago", "marca_tarjeta", "total",
                     "iva", "iva_declarado", "exceso"]].copy()
        if query:
            detail = detail[detail["numero_boleta"].str.contains(query.strip(), case=False, na=False)]
        detail["tipo_pago"] = detail["tipo_pago"].map(TIPO_LABEL)
        detail["marca_tarjeta"] = detail["marca_tarjeta"].fillna("—")
        detail["estado"] = detail["exceso"].map(lambda v: "Duplicado" if v > 0 else "Cuadra")
        detail = detail.sort_values(["fecha", "hora"], ascending=False)
        st.dataframe(
            detail, hide_index=True, use_container_width=True, height=520,
            column_config={
                "numero_boleta": "N° boleta",
                "fecha": st.column_config.DateColumn("Fecha", format="DD-MM-YYYY"),
                "hora": "Hora",
                "tipo_pago": "Tipo",
                "marca_tarjeta": "Marca",
                "total": st.column_config.NumberColumn("Total ($)", format="localized"),
                "iva": st.column_config.NumberColumn("IVA correcto ($)", format="localized"),
                "iva_declarado": st.column_config.NumberColumn("IVA declarado ($)", format="localized"),
                "exceso": st.column_config.NumberColumn("Diferencia ($)", format="localized"),
                "estado": "Estado",
            },
        )
        st.html(f'<div class="src">{num(len(detail))} de {num(len(df))} boletas · {SOURCE}</div>')

# ──────────────────────────────────────────────
# FOOTER
# ──────────────────────────────────────────────
st.html('<div class="foot"><span>Hotel Pulp Fiction · Proyecto de portafolio</span>'
        '<span>Datos 100% sintéticos. El error simulado no corresponde a ninguna empresa real.</span></div>')
