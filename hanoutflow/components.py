"""Composants d'interface réutilisables (cartes, listes, graphiques)."""

from __future__ import annotations

import html
import re
from datetime import date

import plotly.graph_objects as go
import streamlit as st

from hanoutflow.formatting import format_date_long, format_mad, format_number
from hanoutflow.theme import (
    ACCENT, BORDER, CHART_COLORS, INK, MUTED, PRIMARY, icon,
)

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def _html(markup: str) -> str:
    """Supprime les lignes vides : elles coupent les blocs HTML de Markdown."""
    return re.sub(r"\n(?:[ \t]*\n)+", "\n", markup.strip())


# --------------------------------------------------------------------------- HTML
def page_header(title: str, subtitle: str = "", overline: str = "", right: str = "") -> None:
    right_html = f'<div class="hf-head-right">{right}</div>' if right else ""
    overline_html = f'<div class="hf-overline">{html.escape(overline)}</div>' if overline else ""
    st.markdown(
        _html(f"""
        <div class="hf-page-head">
          <div>{overline_html}<h1>{html.escape(title)}</h1>
          <p>{html.escape(subtitle)}</p></div>
          {right_html}
        </div>
        """),
        unsafe_allow_html=True,
    )


def hero(eyebrow: str, title: str, subtitle: str, chips: list[str] | None = None,
         variant: str = "") -> None:
    chips_html = ""
    if chips:
        chips_html = '<div class="hf-hero-chips">' + "".join(
            f'<span class="hf-chip">{c}</span>' for c in chips
        ) + "</div>"
    extra = " hf-hero-ai" if variant == "ai" else ""
    st.markdown(
        _html(f"""
        <div class="hf-hero{extra}">
          <div class="hf-hero-inner">
            <div>
              <div class="hf-eyebrow">{html.escape(eyebrow)}</div>
              <h1>{title}</h1>
              <p>{html.escape(subtitle)}</p>
              {chips_html}
            </div>
          </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def kpi_card(
    label: str,
    value: str,
    icon_name: str = "trend",
    tone: str = "green",
    delta: float | None = None,
    hint: str = "",
    delta_suffix: str = "",
    invert: bool = False,
) -> str:
    if delta is None:
        foot = f'<span>{html.escape(hint)}</span>'
    else:
        if abs(delta) < 0.05:
            cls, arrow = "flat", "→"
        elif delta > 0:
            cls, arrow = "up", "↑"
        else:
            cls, arrow = "down", "↓"
        if invert:
            cls = {"up": "down", "down": "up", "flat": "flat"}[cls]
        delta_text = f"{abs(delta):.1f} %".replace(".", ",")
        suffix = f" {html.escape(delta_suffix)}" if delta_suffix else ""
        foot = (
            f'<span class="hf-delta {cls}">{arrow} {delta_text}</span>'
            f"<span>{html.escape(hint)}{suffix}</span>"
        )
    return f"""
      <div class="hf-kpi {tone}">
        <div class="hf-kpi-top">
          <span class="hf-kpi-label">{html.escape(label)}</span>
          <span class="hf-kpi-icon">{icon(icon_name)}</span>
        </div>
        <div class="hf-kpi-value">{value}</div>
        <div class="hf-kpi-sub">{foot}</div>
      </div>
    """


def kpi_grid(cards: list[dict]) -> None:
    blocks = "".join(
        kpi_card(
            c["label"], c["value"], c.get("icon", "trend"), c.get("tone", "green"),
            c.get("delta"), c.get("hint", ""), c.get("delta_suffix", ""),
            c.get("invert", False),
        )
        for c in cards
    )
    st.markdown(_html(f'<div class="hf-kpi-grid">{blocks}</div>'), unsafe_allow_html=True)


def section(title: str, subtitle: str = "", right: str = "") -> None:
    st.markdown(
        f"""
        <div class="hf-section">
          <div><h3>{html.escape(title)}</h3>
          {f'<p>{html.escape(subtitle)}</p>' if subtitle else ''}</div>
          <div>{right}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge(text: str, tone: str = "green") -> str:
    return f'<span class="hf-badge {tone}">{html.escape(text)}</span>'


def insight_banner(insight: dict | None, link_label: str = "Voir dans Hanout AI →") -> None:
    if not insight:
        return
    st.markdown(
        f"""
        <div class="hf-insight">
          <div class="hf-insight-icon">{insight.get('icon', '✨')}</div>
          <div>
            <h4>{html.escape(insight['title'])}</h4>
            <p>{html.escape(insight['detail'])}</p>
            <span class="hf-link">{html.escape(link_label)}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def list_rows(rows: list[dict]) -> None:
    """rows : [{title, subtitle, value, subvalue, avatar, tone}]"""
    body = ""
    for r in rows:
        avatar = r.get("avatar") or r["title"][:1].upper()
        tone = r.get("tone", "")
        body += f"""
          <div class="hf-list-row">
            <div class="hf-avatar {tone}">{html.escape(str(avatar))}</div>
            <div class="hf-list-main">
              <b>{html.escape(r['title'])}</b>
              <span>{html.escape(r.get('subtitle', ''))}</span>
            </div>
            <div class="hf-list-value">{r.get('value', '')}
              <small>{html.escape(r.get('subvalue', ''))}</small>
            </div>
          </div>
        """
    st.markdown(_html(f'<div class="hf-list">{body}</div>'), unsafe_allow_html=True)


def bar_rows(items: list[dict], value_key: str = "revenue", label_key: str = "product_name",
             meta_key: str | None = None, gold: bool = False, money: bool = True) -> None:
    if not items:
        empty_state("📊", "Pas encore de données", "Les produits vendus apparaîtront ici.")
        return
    max_value = max((float(i.get(value_key, 0)) for i in items), default=1) or 1
    body = ""
    for item in items:
        value = float(item.get(value_key, 0) or 0)
        width = max(2.0, value / max_value * 100)
        label = str(item.get(label_key, ""))
        meta = str(item.get(meta_key, "")) if meta_key else ""
        display = format_mad(value, decimals=0) if money else format_number(value)
        body += f"""
          <div class="hf-bar-row">
            <div class="hf-bar-name" title="{html.escape(label)}">{html.escape(label)}</div>
            <div class="hf-bar-track"><div class="hf-bar-fill {'gold' if gold else ''}" style="width:{width:.1f}%"></div></div>
            <div class="hf-bar-value">{display}</div>
          </div>
        """
    st.markdown(_html(body), unsafe_allow_html=True)


def empty_state(emoji: str, title: str, text: str) -> None:
    st.markdown(
        f"""
        <div class="hf-empty">
          <div class="hf-empty-icon">{emoji}</div>
          <b>{html.escape(title)}</b>
          <p>{html.escape(text)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def ring(score: float, label: str = "santé", color: str = PRIMARY, size: int = 124) -> str:
    return f"""
      <div class="hf-ring" style="--p:{max(0, min(100, score))}; --size:{size}px; --ring-color:{color}">
        <div class="hf-ring-inner"><b>{int(round(score))}</b><span>{html.escape(label)}</span></div>
      </div>
    """


def score_card(score: float, label: str, tone: str, detail: str) -> None:
    colors = {"good": PRIMARY, "warning": ACCENT, "critical": "#C4553B"}
    st.markdown(
        f"""
        <div class="hf-score-card">
          {ring(score, 'santé', colors.get(tone, PRIMARY))}
          <div class="hf-score-text">
            <h3>{html.escape(label)}</h3>
            <p>{html.escape(detail)}</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def receipt_html(sale: dict, shop: dict) -> str:
    items = "".join(
        f"<tr><td>{html.escape(i['product_name'])}<br><span class='hf-muted'>"
        f"{format_number(i['quantity'])} × {format_mad(i['unit_price'])}</span></td>"
        f"<td class='r'>{format_mad(i['total'])}</td></tr>"
        for i in sale.get("items", [])
    )
    discount = ""
    if sale.get("discount", 0) > 0:
        discount = (
            f"<tr><td>Remise</td><td class='r'>-{format_mad(sale['discount'])}</td></tr>"
        )
    client = (
        f"<tr><td>Client</td><td class='r'>{html.escape(sale['client_name'])}</td></tr>"
        if sale.get("client_name") else ""
    )
    credit = ""
    if sale.get("total", 0) - sale.get("paid", 0) > 0.009:
        credit = (
            f"<tr><td>Reste à crédit</td><td class='r'>"
            f"{format_mad(sale['total'] - sale['paid'])}</td></tr>"
        )
    return _html(f"""
      <div class="hf-receipt">
        <div style="text-align:center">
          <b>{html.escape(shop.get('shop_name', 'Mon commerce'))}</b><br>
          <span class="hf-muted">{html.escape(shop.get('address', ''))}<br>
          {html.escape(shop.get('phone', ''))}</span>
        </div>
        <hr>
        <table>
          <tr><td>Ticket n° {sale['id']}</td><td class="r">{
              html.escape(str(sale.get('date', ''))[8:10] + '/' + str(sale.get('date', ''))[5:7]
                          + '/' + str(sale.get('date', ''))[0:4])}</td></tr>
          {client}
        </table>
        <hr>
        <table>{items}</table>
        <hr>
        <table>
          <tr><td>Sous-total</td><td class="r">{format_mad(sale.get('subtotal', 0))}</td></tr>
          {discount}
          <tr><td><b>TOTAL</b></td><td class="r"><b>{format_mad(sale.get('total', 0))}</b></td></tr>
          <tr><td>Payé</td><td class="r">{format_mad(sale.get('paid', 0))}</td></tr>
          {credit}
        </table>
        <hr>
        <div style="text-align:center" class="hf-muted">
          Merci de votre visite, à bientôt !
        </div>
      </div>
    """)


# --------------------------------------------------------------------------- graphiques
def _layout(height: int = 300, legend: bool = False) -> dict:
    return dict(
        height=height,
        margin=dict(l=6, r=10, t=14, b=6),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Manrope, -apple-system, sans-serif", size=11, color=MUTED),
        hoverlabel=dict(
            bgcolor="#FFFFFF", bordercolor=BORDER,
            font=dict(family="Manrope, sans-serif", size=12, color=INK),
        ),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    font=dict(size=11)),
        hovermode="x unified",
        xaxis=dict(showgrid=False, zeroline=False, linecolor=BORDER,
                   tickfont=dict(size=10.5)),
        yaxis=dict(showgrid=True, gridcolor="#EFEAE1", zeroline=False,
                   tickformat=",.0f", tickfont=dict(size=10.5)),
    )


def sales_chart(series: list[dict], height: int = 300) -> None:
    labels = [s["label"] for s in series]
    revenue = [s["revenue"] for s in series]
    profit = [s["profit"] for s in series]
    fig = go.Figure()
    fig.add_bar(
        x=labels, y=revenue, name="Ventes",
        marker_color=PRIMARY, marker_line_width=0, opacity=0.92,
        text=[format_mad(v, 0) for v in revenue],
        hovertemplate="%{text}<extra>Ventes</extra>",
    )
    fig.add_scatter(
        x=labels, y=profit, name="Bénéfice net", mode="lines+markers",
        line=dict(color=ACCENT, width=2.6), marker=dict(size=5, color=ACCENT),
        text=[format_mad(v, 0) for v in profit],
        hovertemplate="%{text}<extra>Bénéfice net</extra>",
    )
    fig.update_layout(**_layout(height, legend=True))
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def top_products_chart(products: list[dict], height: int = 300) -> None:
    if not products:
        empty_state("📦", "Aucune vente sur la période", "Enregistrez des ventes pour voir vos best-sellers.")
        return
    names = [p["product_name"][:26] + ("…" if len(p["product_name"]) > 26 else "")
             for p in reversed(products)]
    values = [p["revenue"] for p in reversed(products)]
    fig = go.Figure(go.Bar(
        x=values, y=names, orientation="h",
        marker=dict(color=PRIMARY, cornerradius=6),
        text=[format_mad(v, 0) for v in values],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>%{text}<extra></extra>",
    ))
    layout = _layout(height)
    layout["margin"] = dict(l=6, r=64, t=8, b=6)
    layout["hovermode"] = "closest"
    layout["xaxis"]["showgrid"] = True
    layout["xaxis"]["gridcolor"] = "#F1ECE3"
    layout["yaxis"]["showgrid"] = False
    layout["xaxis"]["tickformat"] = ",.0f"
    fig.update_layout(**layout)
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def donut_chart(labels: list[str], values: list[float], height: int = 290,
                center_text: str = "") -> None:
    if not values or sum(values) <= 0:
        empty_state("🍩", "Pas de données", "La répartition apparaîtra ici.")
        return
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.64,
        marker=dict(colors=CHART_COLORS, line=dict(color="#FFFFFF", width=2)),
        textinfo="none",
        hovertemplate="%{label}<br>%{percent}<extra></extra>",
        sort=False,
    ))
    layout = _layout(height, legend=True)
    layout["legend"] = dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.0,
                            font=dict(size=10.5))
    layout["hovermode"] = "closest"
    layout["margin"] = dict(l=4, r=4, t=10, b=10)
    fig.update_layout(**layout)
    if center_text:
        fig.add_annotation(
            text=center_text, x=0.5, y=0.5, showarrow=False,
            font=dict(size=13, color=INK, family="Manrope, sans-serif"),
        )
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def simple_bar(labels: list[str], values: list[float], height: int = 280,
               color: str = PRIMARY, horizontal: bool = False) -> None:
    fig = go.Figure(go.Bar(
        x=values if horizontal else labels,
        y=labels if horizontal else values,
        orientation="h" if horizontal else "v",
        marker=dict(color=color, cornerradius=6),
        text=[format_mad(v, 0) for v in values],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x}<br>%{text}<extra></extra>" if horizontal
        else "%{x}<br>%{text}<extra></extra>",
    ))
    layout = _layout(height)
    layout["margin"] = dict(l=6, r=20, t=10, b=8)
    layout["hovermode"] = "closest"
    fig.update_layout(**layout)
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def monthly_chart(series: list[dict], height: int = 290) -> None:
    labels = [s["label"] for s in series]
    fig = go.Figure()
    fig.add_bar(x=labels, y=[s["revenue"] for s in series], name="Ventes",
                marker_color=PRIMARY, marker_line_width=0)
    fig.add_bar(x=labels, y=[s["profit"] for s in series], name="Bénéfice net",
                marker_color=ACCENT, marker_line_width=0)
    fig.update_layout(**_layout(height, legend=True))
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.12)
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def stock_gauge_figure(used_pct: float, height: int = 220) -> None:
    fig = go.Figure(go.Pie(
        values=[used_pct, 100 - used_pct], hole=0.72,
        marker=dict(colors=[ACCENT, "#F0ECE4"]),
        textinfo="none", hoverinfo="skip", sort=False,
    ))
    fig.update_layout(**_layout(height))
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4), showlegend=False)
    fig.add_annotation(text=f"<b>{used_pct:.0f}%</b>", x=0.5, y=0.5,
                       showarrow=False, font=dict(size=22, color=INK))
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def today_label() -> str:
    return format_date_long(date.today())
