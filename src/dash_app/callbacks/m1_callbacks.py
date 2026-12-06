"""
Callbacks Module 01: Tổng quan kho, Lọc nâng cao, Scatter Tên ngắn & Quản lý Đơn giữ chỗ (Hỗ trợ đa ngôn ngữ VI | EN).
"""
from typing import Any, Dict, List
import dash
from dash import ALL, Input, Output, State, html
import plotly.graph_objects as go

from src.dash_app.components.charts import apply_stock_sense_layout, empty_figure
from src.dash_app.components.layout_shell import (
    format_vnd_compact,
    format_vnd_full,
    get_brand_badge_class,
    get_short_product_name,
)
from src.dash_app.pages.m1_overview import build_m1_filter_options
from src.utils.i18n import (
    DEFAULT_LANG,
    matches_product_search,
    normalize_lang,
    t,
    t_product_name,
    t_shelf,
    t_status,
)

KPI_BASE = "kpi-card cursor-pointer bg-white rounded-2xl p-4 xl:p-5 shadow-xs flex flex-col justify-between relative group min-w-0"
KPI_ACTIVE_BORDER = f"{KPI_BASE} border-2 border-slate-900"
KPI_IDLE_BORDER = f"{KPI_BASE} border border-slate-200/90 hover:border-slate-300"

PILL_ACTIVE = (
    "filter-pill px-2.5 xl:px-3 py-1.5 rounded-lg text-xs font-semibold transition-all "
    "bg-slate-900 text-white flex items-center gap-1.5 cursor-pointer shadow-xs whitespace-nowrap"
)
PILL_IDLE = (
    "filter-pill px-2.5 xl:px-3 py-1.5 rounded-lg text-xs font-medium transition-all "
    "bg-slate-100/80 hover:bg-slate-200/70 text-slate-700 flex items-center gap-1.5 cursor-pointer whitespace-nowrap"
)

ORDER_TAB_ACTIVE = "px-3 py-1.5 rounded-lg font-semibold bg-white text-slate-900 shadow-2xs transition cursor-pointer"
ORDER_TAB_IDLE = "px-3 py-1.5 rounded-lg font-medium text-slate-600 hover:text-slate-900 transition cursor-pointer"


def _derive_category_and_shelf(category_path: str) -> tuple:
    cat = category_path or ""
    if "Tivi" in cat:
        return "Tivi", "Kệ A1"
    if "Điều hòa" in cat:
        return "Điều hòa", "Kệ B1"
    if "Tủ lạnh" in cat:
        return "Tủ lạnh", "Sảnh C1"
    if "Máy giặt" in cat:
        return "Máy giặt", "Kho D1"
    return "Khác", "Kho chung"


def _build_m1_kpi_cards(
    inv_kpis: Dict[str, Any],
    ord_kpis: Dict[str, Any],
    matrix_rows: List[Dict[str, Any]],
    active_filter: str,
    role: str,
    lang: str = DEFAULT_LANG,
) -> List[html.Div]:
    norm_lang = normalize_lang(lang)
    total_cap = inv_kpis.get("total_capital")
    overstock_cap = inv_kpis.get("overstock_capital")
    held_cap_est = sum(float(r["res"]) * float(r["cost_price"]) for r in matrix_rows)

    over_pct = round((overstock_cap / total_cap) * 100, 1) if total_cap else 74.0
    held_pct = round((held_cap_est / total_cap) * 100, 1) if total_cap else 11.3
    good_pct = max(0.0, round(100.0 - over_pct - held_pct, 1))

    urgent_low_no_po = sum(1 for r in matrix_rows if r["soh"] <= r["min_stock"] and r["inc"] == 0)
    incoming_cnt = sum(1 for r in matrix_rows if r["inc"] > 0)
    stagnant_cnt = sum(1 for r in matrix_rows if r["soh"] > r["max_stock"])
    exp_cap_formatted = format_vnd_compact(ord_kpis.get("expired_capital"), role, lang=norm_lang)
    exp_cap_badge = t("m1.kpis.locked_cap_badge", norm_lang, amount=exp_cap_formatted)

    return [
        # Card 1: Tổng vốn kho + Progress bar 3 phân đoạn
        html.Div(
            id="kpi-all",
            n_clicks=0,
            className=KPI_ACTIVE_BORDER if active_filter == "all" else KPI_IDLE_BORDER,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(t("m1.kpis.total_capital_title", norm_lang)),
                                html.Span(
                                    t("m1.kpis.core_skus_badge", norm_lang, soh=inv_kpis["total_soh"]),
                                    className="bg-slate-100 text-slate-600 text-[11px] font-medium px-1.5 py-0.5 rounded-md normal-case tracking-normal",
                                ),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(format_vnd_compact(total_cap, role, lang=norm_lang), className="text-2xl xl:text-[28px] font-bold tracking-tight text-slate-900 cost-val leading-tight"),
                                html.Span(
                                    t("m1.kpis.good_turnover_badge", norm_lang, pct=f"{good_pct:.0f}"),
                                    className="text-[11px] font-medium text-emerald-700 bg-emerald-50 border border-emerald-200/60 px-2 py-0.5 rounded-md",
                                ),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1",
                        ),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(t("m1.kpis.capital_health_label", norm_lang)),
                                html.Span(
                                    t("m1.kpis.locked_held_pct", norm_lang, pct=f"{over_pct + held_pct:.0f}"),
                                    className="text-rose-600 font-semibold",
                                ),
                            ],
                            className="flex flex-wrap justify-between gap-x-2 gap-y-0.5 text-[11px] text-slate-500 font-medium mb-1.5",
                        ),
                        html.Div(
                            [
                                html.Div(style={"width": f"{over_pct}%"}, className="bg-rose-500 h-full rounded-l-full transition-all"),
                                html.Div(style={"width": f"{held_pct}%"}, className="bg-amber-400 h-full transition-all"),
                                html.Div(style={"width": f"{good_pct}%"}, className="bg-emerald-500 h-full rounded-r-full transition-all"),
                            ],
                            className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden flex gap-0.5 p-0.5",
                        ),
                        html.Div(
                            [
                                html.Span([html.Span(className="w-2 h-2 rounded-full bg-rose-500"), t("m1.kpis.legend_over", norm_lang, pct=f"{over_pct:.0f}")], className="flex items-center gap-1"),
                                html.Span([html.Span(className="w-2 h-2 rounded-full bg-amber-400"), t("m1.kpis.legend_held", norm_lang, pct=f"{held_pct:.0f}")], className="flex items-center gap-1"),
                                html.Span([html.Span(className="w-2 h-2 rounded-full bg-emerald-500"), t("m1.kpis.legend_good", norm_lang, pct=f"{good_pct:.0f}")], className="flex items-center gap-1"),
                            ],
                            className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-[11px] text-slate-500 mt-2",
                        ),
                    ],
                    className="mt-4 pt-3 border-t border-slate-100 min-w-0",
                ),
            ],
        ),
        # Card 2: Vốn chôn vượt trần
        html.Div(
            id="kpi-stagnant",
            n_clicks=0,
            className=KPI_ACTIVE_BORDER if active_filter == "stagnant" else KPI_IDLE_BORDER,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span([html.Span(className="w-2 h-2 rounded-full bg-rose-500 shrink-0"), t("m1.kpis.stagnant_title", norm_lang)], className="flex items-center gap-1.5"),
                                html.Span(t("m1.kpis.stagnant_count_badge", norm_lang, count=stagnant_cnt), className="text-slate-500 text-[11px] font-medium normal-case tracking-normal"),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(format_vnd_compact(overstock_cap, role, lang=norm_lang), className="text-2xl xl:text-[28px] font-bold tracking-tight text-rose-600 cost-val leading-tight"),
                                html.Span(t("m1.kpis.capital_share_badge", norm_lang, pct=f"{over_pct:.1f}"), className="text-[11px] font-semibold text-rose-700 bg-rose-50 border border-rose-200/60 px-2 py-0.5 rounded-md"),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1",
                        ),
                        html.P(t("m1.kpis.stagnant_desc", norm_lang), className="text-xs text-slate-500 mt-2"),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [
                        html.Span(t("m1.kpis.stagnant_hint", norm_lang, count=stagnant_cnt), className="text-xs text-slate-400"),
                        html.Span([t("m1.kpis.stagnant_cta", norm_lang), html.I(className="ph-bold ph-arrow-right")], className="text-xs font-semibold text-rose-600 flex items-center gap-1"),
                    ],
                    className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-x-2 gap-y-1",
                ),
            ],
        ),
        # Card 3: Đơn giữ quá hạn -> Mác lượng vốn đang kẹt + Link xuống tab Gấp
        html.Div(
            id="kpi-held",
            n_clicks=0,
            className=KPI_ACTIVE_BORDER if active_filter == "held" else KPI_IDLE_BORDER,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span([html.Span(className="w-2 h-2 rounded-full bg-amber-500 shrink-0"), t("m1.kpis.held_title", norm_lang)], className="flex items-center gap-1.5"),
                                html.Span(t("m1.kpis.held_units_badge", norm_lang, units=ord_kpis["reserved_units_count"]), className="text-slate-500 text-[11px] font-medium normal-case tracking-normal"),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(t("m1.kpis.expired_orders_count", norm_lang, count=ord_kpis["expired_orders_count"]), className="text-2xl xl:text-[28px] font-bold tracking-tight text-amber-600 leading-tight"),
                                html.Span(exp_cap_badge, className="text-[11px] font-semibold text-amber-800 bg-amber-50 border border-amber-200/70 px-2 py-0.5 rounded-md cost-val"),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1",
                        ),
                        html.P(
                            t(
                                "m1.kpis.held_desc",
                                norm_lang,
                                reserved=ord_kpis["reserved_orders_count"],
                                installment=ord_kpis["installment_orders_count"],
                            ),
                            className="text-xs text-slate-500 mt-2",
                        ),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [
                        html.Span(t("m1.kpis.held_hint", norm_lang), className="text-xs text-slate-400"),
                        html.Button(
                            [t("m1.kpis.held_cta", norm_lang, count=ord_kpis["expired_orders_count"]), html.I(className="ph-bold ph-arrow-right")],
                            id="btn-kpi-held-goto-expired",
                            n_clicks=0,
                            className="text-xs font-semibold text-amber-600 hover:text-amber-800 flex items-center gap-1 cursor-pointer bg-transparent border-0 p-0",
                        ),
                    ],
                    className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-x-2 gap-y-1",
                ),
            ],
        ),
        # Card 4: Sắp hết & Đang về
        html.Div(
            id="kpi-low",
            n_clicks=0,
            className=KPI_ACTIVE_BORDER if active_filter == "low" else KPI_IDLE_BORDER,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span([html.Span(className="w-2 h-2 rounded-full bg-blue-600 shrink-0"), t("m1.kpis.low_title", norm_lang)], className="flex items-center gap-1.5"),
                                html.Span(t("m1.kpis.stockout_badge", norm_lang, count=inv_kpis["stockout_count"]), className="text-rose-600 bg-rose-50 font-semibold px-1.5 py-0.5 rounded-md normal-case tracking-normal text-[11px]"),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(t("m1.kpis.no_po_count", norm_lang, count=urgent_low_no_po), className="text-2xl xl:text-[28px] font-bold tracking-tight text-slate-900 leading-tight"),
                                html.Span(t("m1.kpis.incoming_badge", norm_lang, count=incoming_cnt), className="text-[11px] font-semibold text-blue-700 bg-blue-50 border border-blue-200/60 px-2 py-0.5 rounded-md"),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1",
                        ),
                        html.P(t("m1.kpis.in_transit_desc", norm_lang, units=ord_kpis["in_transit_units"]), className="text-xs text-slate-500 mt-2"),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [
                        html.Span(t("m1.kpis.low_hint", norm_lang), className="text-xs text-slate-400"),
                        html.Span([t("m1.kpis.low_cta", norm_lang), html.I(className="ph-bold ph-arrow-right")], className="text-xs font-semibold text-blue-600 flex items-center gap-1"),
                    ],
                    className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-x-2 gap-y-1",
                ),
            ],
        ),
    ]


def _build_m1_scatter_figure(merged_df: Any, role: str, lang: str = DEFAULT_LANG) -> go.Figure:
    """Biểu đồ Scatter Full-width với tên ngắn chống đè chữ & Tooltip chi tiết 4 trường."""
    norm_lang = normalize_lang(lang)
    if merged_df.empty:
        return empty_figure(t("m1.charts.no_data", norm_lang), height=340, lang=norm_lang)

    df = merged_df.sort_values(by=["soh", "sale_price"], ascending=[True, True]).reset_index(drop=True)
    status_palette = {
        "Cảnh báo: Tồn kho quá cao": (t("m1.charts.legend_overstock", norm_lang), "#E11D48"),
        "Cảnh báo: Cần nhập gấp": (t("m1.charts.legend_low", norm_lang), "#D97706"),
        "Tồn kho an toàn": (t("m1.charts.legend_healthy", norm_lang), "#059669"),
    }
    pos_cycle = ["top center", "bottom center", "top right", "bottom left", "top left", "bottom right"]

    fig = go.Figure()
    for raw_status, (legend_label, hex_color) in status_palette.items():
        sub = df[df["inventory_status"] == raw_status]
        if sub.empty:
            continue
        texts: List[str] = []
        positions: List[str] = []
        customs: List[List[Any]] = []
        sizes: List[float] = []
        for idx, row in sub.iterrows():
            short_lbl = get_short_product_name(row["product_name"], row["product_code"], lang=norm_lang)
            full_lbl = t_product_name(row["product_code"], row["product_name"], lang=norm_lang)
            texts.append(short_lbl)
            positions.append(pos_cycle[int(idx) % len(pos_cycle)])
            sizes.append(max(16.0, min(44.0, float(row["soh"]) * 1.6 + 12.0)))
            price_txt = format_vnd_full(float(row["sale_price"]), "ROLE_OWNER", lang=norm_lang)
            customs.append([
                full_lbl,
                row["product_code"],
                price_txt,
                int(row["soh"]),
                int(row["avl"]),
            ])

        fig.add_trace(
            go.Scatter(
                x=sub["soh"].tolist(),
                y=sub["sale_price"].tolist(),
                mode="markers+text",
                name=legend_label,
                text=texts,
                textposition=positions,
                textfont=dict(size=10, color="#1E293B", family="Inter, sans-serif"),
                marker=dict(size=sizes, color=hex_color, opacity=0.84, line=dict(width=1.5, color="#FFFFFF")),
                customdata=customs,
                hovertemplate=t("m1.charts.scatter_hover", norm_lang),
            )
        )

    max_soh = max(24.0, float(df["soh"].max()) * 1.15)
    max_price = max(30_000_000.0, float(df["sale_price"].max()) * 1.16)
    fig.update_xaxes(title_text=t("m1.charts.scatter_x", norm_lang), range=[-1.8, max_soh])
    fig.update_yaxes(title_text=t("m1.charts.scatter_y", norm_lang), range=[-1_000_000, max_price])
    fig.update_layout(legend=dict(title_text="", orientation="h", yanchor="bottom", y=1.03, xanchor="left", x=0))
    return apply_stock_sense_layout(fig, height=340, margin=dict(l=54, r=24, t=42, b=38))


def render_m1_kpis_and_table(
    services: Dict[str, Any],
    filter_key: str = "all",
    search: str = "",
    brand_filter: str = "ALL",
    category_filter: str = "ALL",
    shelf_filter: str = "ALL",
    order_filter: str = "all",
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Tính toán toàn bộ KPI Cards, Bảng, Ma trận full-width và Quản lý đơn giữ chỗ từ SQLite."""
    norm_lang = normalize_lang(lang)
    inv_svc = services["inventory"]
    ord_svc = services["order"]

    inv_kpis = inv_svc.get_kpis(role=role)
    ord_kpis = ord_svc.get_order_flow_kpis(role=role)
    df_flow = ord_svc.get_inventory_flow_matrix()
    df_prods = inv_svc.get_products_dataframe(role="ROLE_OWNER")[["product_code", "min_stock", "max_stock", "capital_tied"]]
    merged = df_flow.merge(df_prods, on="product_code", how="left")
    matrix_rows = merged.to_dict(orient="records")

    brand_options = sorted({r["brand"] for r in matrix_rows if r.get("brand")})

    counts = {
        "all": len(matrix_rows),
        "stagnant": sum(1 for r in matrix_rows if r["soh"] > r["max_stock"]),
        "low": sum(1 for r in matrix_rows if r["soh"] <= r["min_stock"] or r["avl"] <= r["min_stock"]),
        "held": sum(1 for r in matrix_rows if r["res"] > 0),
        "incoming": sum(1 for r in matrix_rows if r["inc"] > 0),
        "healthy": sum(1 for r in matrix_rows if r["min_stock"] < r["soh"] <= r["max_stock"]),
    }

    kw = (search or "").strip()
    filtered_rows = []
    for r in matrix_rows:
        cat_short, shelf_lbl = _derive_category_and_shelf(r.get("category_path", ""))
        r["cat_short"] = cat_short
        r["shelf_lbl"] = shelf_lbl

        if filter_key == "stagnant" and not (r["soh"] > r["max_stock"]):
            continue
        if filter_key == "low" and not (r["soh"] <= r["min_stock"] or r["avl"] <= r["min_stock"]):
            continue
        if filter_key == "held" and not (r["res"] > 0):
            continue
        if filter_key == "incoming" and not (r["inc"] > 0):
            continue
        if filter_key == "healthy" and not (r["min_stock"] < r["soh"] <= r["max_stock"]):
            continue
        if brand_filter and brand_filter != "ALL" and r.get("brand") != brand_filter:
            continue
        if category_filter and category_filter != "ALL" and cat_short != category_filter:
            continue
        if shelf_filter and shelf_filter != "ALL" and shelf_lbl != shelf_filter:
            continue
        if kw and not matches_product_search(
            kw,
            sku=str(r["product_code"]),
            name_vi=str(r["product_name"]),
            brand=str(r.get("brand") or ""),
            extra_texts=[str(r.get("category_path") or ""), shelf_lbl],
        ):
            continue
        filtered_rows.append(r)

    table_rows: List[html.Tr] = []
    for r in filtered_rows:
        soh, res, avl, inc = int(r["soh"]), int(r["res"]), int(r["avl"]), int(r["inc"])
        min_st, max_st = int(r["min_stock"]), max(1, int(r["max_stock"]))
        fill_pct = min(100, round((soh / max_st) * 100))

        if soh > max_st:
            badge = html.Span(t("m1.table.badge_overstock", norm_lang), className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200/70 whitespace-nowrap")
            bar_cls = "h-1.5 rounded-full bg-rose-500"
            evidence_txt = t("m1.table.evidence_overstock", norm_lang, soh=soh, max_st=max_st, excess=soh - max_st)
            cta_btn = html.Button(
                t("m1.table.cta_clearance", norm_lang),
                id={"type": "m1-goto-action", "sku": r["product_code"], "target": "m3"},
                n_clicks=0,
                className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 cursor-pointer whitespace-nowrap",
            )
        elif inc > 0 and soh <= min_st:
            badge = html.Span(t("m1.table.badge_incoming", norm_lang, inc=inc), className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-blue-50 text-blue-700 border border-blue-200/70 whitespace-nowrap")
            bar_cls = "h-1.5 rounded-full bg-blue-500"
            evidence_txt = t("m1.table.evidence_incoming", norm_lang, inc=inc)
            cta_btn = html.Button(
                t("m1.table.cta_track_po", norm_lang),
                id={"type": "m1-goto-action", "sku": r["product_code"], "target": "m4"},
                n_clicks=0,
                className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 cursor-pointer whitespace-nowrap",
            )
        elif soh <= min_st or avl <= min_st:
            badge = html.Span(t("m1.table.badge_low", norm_lang), className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200/70 whitespace-nowrap")
            bar_cls = "h-1.5 rounded-full bg-amber-500"
            evidence_txt = t("m1.table.evidence_low", norm_lang, avl=avl, min_st=min_st)
            cta_btn = html.Button(
                t("m1.table.cta_reorder", norm_lang),
                id={"type": "m1-goto-action", "sku": r["product_code"], "target": "m4"},
                n_clicks=0,
                className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-slate-900 hover:bg-slate-800 text-white cursor-pointer whitespace-nowrap",
            )
        else:
            badge = html.Span(t("m1.table.badge_healthy", norm_lang), className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/70 whitespace-nowrap")
            bar_cls = "h-1.5 rounded-full bg-emerald-500"
            evidence_txt = t("m1.table.evidence_healthy", norm_lang, soh=soh, min_st=min_st, max_st=max_st)
            cta_btn = html.Button(
                t("m1.table.cta_detail", norm_lang),
                id={"type": "m1-open-drawer", "sku": r["product_code"], "slot": "cta"},
                n_clicks=0,
                className="px-2.5 py-1 rounded-lg text-[11px] font-medium bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer whitespace-nowrap",
            )

        cap_str = format_vnd_compact(r["capital_tied"], role, lang=norm_lang)
        avl_cls = "text-rose-600 font-bold" if avl <= 0 else ("text-amber-600 font-bold" if avl <= min_st else "text-emerald-700 font-bold")
        brand_cls = get_brand_badge_class(r.get("brand"))
        display_prod_name = t_product_name(r["product_code"], r["product_name"], lang=norm_lang)
        display_shelf = t_shelf(r["shelf_lbl"], lang=norm_lang)

        table_rows.append(
            html.Tr(
                className="hover:bg-slate-50/90 transition-colors group",
                children=[
                    html.Td(
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Span(r["product_code"], className="font-code text-xs font-bold text-slate-900 mr-2"),
                                        html.Span(r["brand"] or "", className=f"text-[10px] px-1.5 py-0.2 rounded font-semibold mr-1.5 {brand_cls}"),
                                        html.Span(display_shelf, className="text-[10px] text-slate-400 font-medium"),
                                    ],
                                    className="flex items-center flex-wrap gap-y-0.5",
                                ),
                                html.Div(display_prod_name, className="text-xs text-slate-700 font-medium mt-0.5"),
                            ]
                        ),
                        className="py-3 pl-5 pr-3",
                    ),
                    html.Td(f"{soh}", className="py-3 px-2.5 text-right font-code text-xs font-semibold text-slate-900 tabular-nums"),
                    html.Td(f"{res}", className="py-3 px-2.5 text-right font-code text-xs text-amber-700 font-medium tabular-nums"),
                    html.Td(f"{avl}", className=f"py-3 px-3 text-right font-code text-xs tabular-nums {avl_cls}"),
                    html.Td(f"+{inc}" if inc > 0 else "0", className="py-3 px-2.5 text-right font-code text-xs text-blue-700 font-semibold tabular-nums"),
                    html.Td(
                        html.Div(
                            [
                                badge,
                                html.Div(
                                    html.Div(style={"width": f"{fill_pct}%"}, className=bar_cls),
                                    className="w-36 h-1.5 bg-slate-100 rounded-full overflow-hidden mt-1.5",
                                ),
                                html.Div(evidence_txt, className="text-[11px] text-slate-500 mt-1"),
                            ]
                        ),
                        className="py-3 px-3.5",
                    ),
                    html.Td(cap_str, className="py-3 px-3.5 text-right font-code text-xs font-bold text-slate-900 tabular-nums whitespace-nowrap cost-val"),
                    html.Td(
                        html.Div(
                            [
                                html.Button(
                                    html.I(className="ph-bold ph-qr-code text-sm"),
                                    id={"type": "m1-open-drawer", "sku": r["product_code"], "slot": "qr"},
                                    n_clicks=0,
                                    title=t("m1.table.qr_btn_title", norm_lang),
                                    className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer",
                                ),
                                cta_btn,
                            ],
                            className="flex items-center justify-end gap-1.5",
                        ),
                        className="py-3 pl-3 pr-5 text-right",
                    ),
                ],
            )
        )

    if not table_rows:
        table_rows.append(
            html.Tr(html.Td(t("m1.table.empty_rows", norm_lang), colSpan=8, className="py-8 text-center text-xs text-slate-400"))
        )

    fig_sc = _build_m1_scatter_figure(merged, role=role, lang=norm_lang)

    # Reserved orders section rows (group by order_code for clean display)
    df_orders = ord_svc.get_orders_dataframe()
    held_df = df_orders[df_orders["order_status"].isin(["Chờ xử lý", "Đã xác nhận"])]
    if order_filter == "expired":
        held_df = held_df[held_df["is_expired"] == True]

    reserved_order_rows: List[html.Tr] = []
    if not held_df.empty:
        grouped_orders = held_df.groupby("order_code", sort=False)
        for order_code, grp in grouped_orders:
            first = grp.iloc[0]
            is_exp = bool(first["is_expired"])
            prod_summary = ", ".join(
                t_product_name(str(row.get("product_code", "")), str(row["product_name"]), lang=norm_lang)
                for _, row in grp.iterrows()
            )
            total_qty = int(grp["quantity"].sum())
            total_val = float(first["total_amount"] or 0)
            paid_val = float(first["amount_paid"] or 0)
            ord_status_lbl = t_status(str(first["order_status"]), lang=norm_lang)
            pay_type_lbl = t_status(str(first["payment_type"]), lang=norm_lang)
            status_badge = (
                html.Span(t("m1.orders.badge_expired", norm_lang), className="px-2 py-0.5 rounded bg-rose-100 text-rose-700 border border-rose-200 font-bold text-[11px] whitespace-nowrap")
                if is_exp
                else html.Span(f"{ord_status_lbl} · {pay_type_lbl}", className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-semibold text-[11px] whitespace-nowrap")
            )
            reserved_order_rows.append(
                html.Tr(
                    className="hover:bg-slate-50/80 transition",
                    children=[
                        html.Td(
                            [
                                html.Span(order_code, className="font-code font-bold text-slate-900 mr-2"),
                                html.Span(first["customer_name"], className="font-semibold text-slate-800"),
                                html.Div(
                                    t("m1.orders.placed_meta", norm_lang, time=str(first["order_time"])[:16], phone=first["customer_phone"]),
                                    className="text-[11px] text-slate-400 mt-0.5",
                                ),
                            ],
                            className="py-2.5 pl-5 pr-3",
                        ),
                        html.Td(prod_summary, className="py-2.5 px-3 text-slate-700 font-medium max-w-[260px]"),
                        html.Td(t("m1.orders.qty_units", norm_lang, qty=total_qty), className="py-2.5 px-3 text-right font-code font-semibold text-slate-900"),
                        html.Td(
                            [
                                html.Div(format_vnd_full(total_val, "ROLE_OWNER", lang=norm_lang), className="font-code font-bold text-slate-900"),
                                html.Div(
                                    t("m1.orders.paid_label", norm_lang, amount=format_vnd_compact(paid_val, "ROLE_OWNER", lang=norm_lang)),
                                    className="text-[11px] text-slate-500",
                                ),
                            ],
                            className="py-2.5 px-3 text-right",
                        ),
                        html.Td(status_badge, className="py-2.5 px-3"),
                        html.Td(
                            html.Button(
                                t("m1.orders.btn_process", norm_lang),
                                id={"type": "m1-open-order-modal", "order": order_code},
                                n_clicks=0,
                                className=(
                                    "px-3 py-1 rounded-lg text-[11px] font-bold bg-rose-600 hover:bg-rose-700 text-white cursor-pointer whitespace-nowrap"
                                    if is_exp
                                    else "px-3 py-1 rounded-lg text-[11px] font-semibold bg-slate-900 hover:bg-slate-800 text-white cursor-pointer whitespace-nowrap"
                                ),
                            ),
                            className="py-2.5 pl-3 pr-5 text-right",
                        ),
                    ],
                )
            )
    if not reserved_order_rows:
        reserved_order_rows.append(
            html.Tr(html.Td(t("m1.orders.empty_rows", norm_lang), colSpan=6, className="py-6 text-center text-slate-400"))
        )

    pill_classes = {k: (PILL_ACTIVE if k == filter_key else PILL_IDLE) for k in counts}
    footer_summary = html.Span(
        [
            t("m1.table.footer_showing", norm_lang),
            html.Strong(t("m1.table.footer_skus", norm_lang, shown=len(filtered_rows), total=counts["all"]), className="text-slate-800"),
            t("m1.table.footer_soh_prefix", norm_lang),
            html.Strong(t("m1.table.footer_soh_val", norm_lang, soh=inv_kpis["total_soh"]), className="text-slate-800"),
        ]
    )

    total_held_orders = len(df_orders[df_orders["order_status"].isin(["Chờ xử lý", "Đã xác nhận"])]["order_code"].unique())

    return {
        "kpi_cards": _build_m1_kpi_cards(inv_kpis, ord_kpis, matrix_rows, filter_key, role, lang=norm_lang),
        "table_rows": table_rows,
        "scatter_fig": fig_sc,
        "reserved_order_rows": reserved_order_rows,
        "orders_count_badge": t("m1.orders.count_badge", norm_lang, count=total_held_orders),
        "order_tab_all_cls": ORDER_TAB_ACTIVE if order_filter != "expired" else ORDER_TAB_IDLE,
        "order_tab_exp_cls": ORDER_TAB_ACTIVE if order_filter == "expired" else ORDER_TAB_IDLE,
        "counts": counts,
        "pill_classes": pill_classes,
        "footer_summary": footer_summary,
        "brand_options": brand_options,
    }


def build_m1_order_modal_body(
    order_code: str,
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Chuẩn bị thông tin chi tiết khách hàng, liên hệ & mặt hàng cho Modal xử lý đơn giữ chỗ."""
    norm_lang = normalize_lang(lang)
    det = services["order"].get_order_detail(order_code, role=role)
    if "error" in det:
        return {
            "order_code": order_code,
            "phone": "",
            "body": html.P(t("m1.service.order_not_found", norm_lang, order_code=order_code), className="text-rose-600 font-semibold"),
        }

    exp_banner = (
        html.Div(
            t("m1.orders.expired_banner", norm_lang),
            className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 font-medium",
        )
        if det["is_expired"]
        else html.Div(
            t(
                "m1.orders.status_banner",
                norm_lang,
                status=t_status(str(det["status"]), norm_lang),
                payment_type=t_status(str(det["payment_type"]), norm_lang),
            ),
            className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 font-medium",
        )
    )

    item_rows = [
        html.Tr(
            [
                html.Td(
                    [
                        html.Div(
                            t_product_name(str(it["product_code"]), str(it["product_name"]), lang=norm_lang),
                            className="font-semibold text-slate-900",
                        ),
                        html.Div(it["product_code"], className="font-code text-[11px] text-slate-500"),
                    ],
                    className="py-2 px-3",
                ),
                html.Td(t("m1.orders.qty_units", norm_lang, qty=int(it["quantity"])), className="py-2 px-3 text-right font-code"),
                html.Td(format_vnd_full(it["line_total"], "ROLE_OWNER", lang=norm_lang), className="py-2 px-3 text-right font-code font-bold text-slate-900"),
            ]
        )
        for it in det["items"]
    ]

    body = html.Div(
        [
            exp_banner,
            html.Div(
                [
                    html.Div([html.Span(t("m1.orders.lbl_customer", norm_lang), className="text-slate-500 block"), html.Strong(det["customer_name"], className="text-slate-900 text-sm")]),
                    html.Div([html.Span(t("m1.orders.lbl_phone", norm_lang), className="text-slate-500 block"), html.Strong(det["phone"], className="text-blue-700 font-code text-sm")]),
                    html.Div([html.Span(t("m1.orders.lbl_order_time", norm_lang), className="text-slate-500 block"), html.Strong(str(det["order_time"])[:16], className="text-slate-800")]),
                    html.Div([html.Span(t("m1.orders.lbl_address", norm_lang), className="text-slate-500 block"), html.Strong(det["address"] or t("m1.orders.address_instore", norm_lang), className="text-slate-800")]),
                ],
                className="grid grid-cols-2 gap-3 p-3.5 rounded-xl bg-slate-50 border border-slate-200",
            ),
            html.Table(
                [
                    html.Thead(
                        html.Tr(
                            [
                                html.Th(t("m1.orders.modal_th_item", norm_lang), className="py-2 px-3"),
                                html.Th(t("m1.orders.modal_th_qty", norm_lang), className="py-2 px-3 text-right"),
                                html.Th(t("m1.orders.modal_th_total", norm_lang), className="py-2 px-3 text-right"),
                            ],
                            className="bg-slate-100 text-[11px] text-slate-600 uppercase",
                        )
                    ),
                    html.Tbody(item_rows, className="divide-y divide-slate-100"),
                ],
                className="w-full border border-slate-200 rounded-xl overflow-hidden text-left",
            ),
            html.Div(
                [
                    html.Span(
                        t(
                            "m1.orders.summary_totals",
                            norm_lang,
                            total=format_vnd_full(det["total_amount"], "ROLE_OWNER", lang=norm_lang),
                            paid=format_vnd_full(det["amount_paid"], "ROLE_OWNER", lang=norm_lang),
                        )
                    ),
                    html.Strong(
                        t(
                            "m1.orders.summary_due",
                            norm_lang,
                            due=format_vnd_full(max(0.0, det["amount_due"] - det["amount_paid"]), "ROLE_OWNER", lang=norm_lang),
                        ),
                        className="text-rose-700",
                    ),
                ],
                className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs text-slate-600",
            ),
        ],
        className="space-y-3",
    )
    return {"order_code": det["order_code"], "phone": det["phone"], "customer_name": det["customer_name"], "body": body}


def build_m1_drawer_body(
    sku: str,
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Chuẩn bị dữ liệu cho Slide-over Serial Drawer (Detail Drawer)."""
    norm_lang = normalize_lang(lang)
    drill = services["inventory"].get_serial_drilldown(sku)
    if "error" in drill:
        return {
            "sku_badge": sku,
            "product_name": t("m1.drawer.rec_not_found", norm_lang),
            "total_capital_text": format_vnd_compact(None, "ROLE_SALES", lang=norm_lang),
            "unit_cost_text": t("m1.drawer.unit_cost_masked", norm_lang),
            "stock_ratio_text": t("m1.drawer.stock_ratio_val", norm_lang, avl=0, soh=0),
            "held_info_text": t("m1.drawer.held_info", norm_lang, res=0),
            "velocity_text": "N/A",
            "recommendation": t("m1.drawer.rec_not_found", norm_lang),
            "serial_rows": [],
            "target_tab": "m2",
            "cta_label": t("m1.drawer.cta_view_alerts", norm_lang),
            "action_tag": t("m1.drawer.tag_healthy", norm_lang),
        }

    df_flow = services["order"].get_inventory_flow_matrix()
    flow_row = df_flow[df_flow["product_code"] == sku].iloc[0].to_dict()
    df_prod = services["inventory"].get_products_dataframe(search=sku, role="ROLE_OWNER")
    prod_row = df_prod[df_prod["product_code"] == sku].iloc[0].to_dict()

    soh = int(flow_row["soh"])
    res = int(flow_row["res"])
    avl = int(flow_row["avl"])
    cost_price = float(prod_row["cost_price"])
    total_cap = soh * cost_price

    if soh > prod_row["max_stock"]:
        rec_text = t("m1.drawer.rec_overstock", norm_lang, soh=soh, max_st=int(prod_row["max_stock"]))
        target_tab = "m3"
        cta_label = t("m1.drawer.cta_clearance", norm_lang)
        action_tag = t("m1.drawer.tag_clearance", norm_lang)
    elif avl <= prod_row["min_stock"]:
        rec_text = t("m1.drawer.rec_low", norm_lang, avl=avl, min_st=int(prod_row["min_stock"]))
        target_tab = "m4"
        cta_label = t("m1.drawer.cta_reorder", norm_lang)
        action_tag = t("m1.drawer.tag_reorder", norm_lang)
    else:
        rec_text = t("m1.drawer.rec_healthy", norm_lang)
        target_tab = "m2"
        cta_label = t("m1.drawer.cta_alerts", norm_lang)
        action_tag = t("m1.drawer.tag_healthy", norm_lang)

    in_stock_label = t_status("IN_STOCK", lang=norm_lang)
    serial_rows = []
    for s in drill["serials"]:
        serial_rows.append(
            html.Tr(
                [
                    html.Td(s["serial_number"], className="py-2 px-3 font-code font-semibold text-slate-900"),
                    html.Td(s["branch_code"], className="py-2 px-3 text-slate-600"),
                    html.Td(str(s["import_date"])[:10], className="py-2 px-3 text-slate-500"),
                    html.Td(
                        html.Span(in_stock_label, className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold text-[10px]"),
                        className="py-2 px-3 text-right",
                    ),
                ]
            )
        )
    if not serial_rows:
        serial_rows.append(
            html.Tr(html.Td(t("m1.drawer.empty_serials", norm_lang), colSpan=4, className="py-4 text-center text-slate-400"))
        )

    return {
        "sku_badge": sku,
        "product_name": t_product_name(sku, drill["product_name"], lang=norm_lang),
        "total_capital_text": format_vnd_compact(total_cap, role, lang=norm_lang),
        "unit_cost_text": t("m1.drawer.unit_cost", norm_lang, cost=format_vnd_compact(cost_price, role, lang=norm_lang)),
        "stock_ratio_text": t("m1.drawer.stock_ratio_val", norm_lang, avl=avl, soh=soh),
        "held_info_text": t("m1.drawer.held_info", norm_lang, res=res),
        "velocity_text": f"Δ = {drill['delta']}",
        "recommendation": rec_text,
        "serial_rows": serial_rows,
        "target_tab": target_tab,
        "cta_label": cta_label,
        "action_tag": action_tag,
    }


def build_m1_static_i18n_updates(services: Dict[str, Any], lang: str = DEFAULT_LANG) -> Dict[str, Any]:
    """Dựng toàn bộ nhãn tĩnh, tiêu đề <thead> và options bộ lọc M1 theo ngôn ngữ phiên client."""
    norm_lang = normalize_lang(lang)
    df_flow = services["order"].get_inventory_flow_matrix()
    brand_options = sorted({str(b) for b in df_flow["brand"].dropna().unique().tolist()}) if not df_flow.empty else []
    opts = build_m1_filter_options(brand_options, lang=norm_lang)

    return {
        "pill_all": t("m1.filters.pill_all", norm_lang),
        "pill_stagnant": t("m1.filters.pill_stagnant", norm_lang),
        "pill_low": t("m1.filters.pill_low", norm_lang),
        "pill_held": t("m1.filters.pill_held", norm_lang),
        "pill_incoming": t("m1.filters.pill_incoming", norm_lang),
        "pill_healthy": t("m1.filters.pill_healthy", norm_lang),
        "search_placeholder": t("m1.filters.search_placeholder", norm_lang),
        "extra_btn": t("m1.filters.extra_btn", norm_lang),
        "extra_title": t("m1.filters.extra_title", norm_lang),
        "brand_options": opts["brand"],
        "category_options": opts["category"],
        "shelf_options": opts["shelf"],
        "reset_btn": t("m1.filters.reset_btn", norm_lang),
        "th_product": t("m1.table.th_product", norm_lang),
        "th_soh": t("m1.table.th_soh", norm_lang),
        "th_res": t("m1.table.th_res", norm_lang),
        "th_avl": t("m1.table.th_avl", norm_lang),
        "th_inc": t("m1.table.th_inc", norm_lang),
        "th_health": t("m1.table.th_health", norm_lang),
        "th_capital": t("m1.table.th_capital", norm_lang),
        "th_action": t("m1.table.th_action", norm_lang),
        "footer_hint": t("m1.table.footer_hint", norm_lang),
        "matrix_title": t("m1.charts.matrix_title", norm_lang),
        "matrix_subtitle": t("m1.charts.matrix_subtitle", norm_lang),
        "matrix_badge": t("m1.charts.matrix_badge", norm_lang),
        "orders_title": t("m1.orders.section_title", norm_lang),
        "orders_subtitle": t("m1.orders.section_subtitle", norm_lang),
        "orders_tab_all": t("m1.orders.tab_all", norm_lang),
        "orders_tab_expired": t("m1.orders.tab_expired", norm_lang),
        "ord_th_customer": t("m1.orders.th_customer", norm_lang),
        "ord_th_product": t("m1.orders.th_product", norm_lang),
        "ord_th_qty": t("m1.orders.th_qty", norm_lang),
        "ord_th_value": t("m1.orders.th_value", norm_lang),
        "ord_th_status": t("m1.orders.th_status", norm_lang),
        "ord_th_action": t("m1.orders.th_action", norm_lang),
        "drawer_shelf_badge": t("m1.drawer.shelf_badge", norm_lang),
        "drawer_lbl_capital": t("m1.drawer.lbl_capital", norm_lang),
        "drawer_lbl_stock_ratio": t("m1.drawer.lbl_stock_ratio", norm_lang),
        "drawer_lbl_integrity": t("m1.drawer.lbl_integrity", norm_lang),
        "drawer_integrity_meta": t("m1.drawer.integrity_meta", norm_lang),
        "drawer_status_title": t("m1.drawer.status_title", norm_lang),
        "drawer_serial_heading": t("m1.drawer.serial_heading", norm_lang),
        "drawer_serial_sub": t("m1.drawer.serial_sub", norm_lang),
        "drawer_th_serial": t("m1.drawer.th_serial", norm_lang),
        "drawer_th_warehouse": t("m1.drawer.th_warehouse", norm_lang),
        "drawer_th_import_date": t("m1.drawer.th_import_date", norm_lang),
        "drawer_th_status": t("m1.drawer.th_status", norm_lang),
        "btn_close": t("common.close", norm_lang),
        "order_modal_eyebrow": t("m1.orders.modal_eyebrow", norm_lang),
        "order_btn_contact": t("m1.orders.btn_contact", norm_lang),
        "order_btn_cancel": t("m1.orders.btn_cancel_order", norm_lang),
    }


def register_m1_callbacks(app: dash.Dash, services: Dict[str, Any]) -> None:
    """Đăng ký tập trung các Callbacks cho Module 01."""

    @app.callback(
        Output("m1-pill-label-all", "children"),
        Output("m1-pill-label-stagnant", "children"),
        Output("m1-pill-label-low", "children"),
        Output("m1-pill-label-held", "children"),
        Output("m1-pill-label-incoming", "children"),
        Output("m1-pill-label-healthy", "children"),
        Output("searchInput", "placeholder"),
        Output("m1ExtraFilterBtnLabel", "children"),
        Output("m1ExtraFilterTitle", "children"),
        Output("m1BrandSelect", "options"),
        Output("m1CategorySelect", "options"),
        Output("m1ShelfSelect", "options"),
        Output("btn-m1-reset-extra-filter", "children"),
        Output("m1ThProduct", "children"),
        Output("m1ThSoh", "children"),
        Output("m1ThRes", "children"),
        Output("m1ThAvl", "children"),
        Output("m1ThInc", "children"),
        Output("m1ThHealth", "children"),
        Output("m1ThCapital", "children"),
        Output("m1ThAction", "children"),
        Output("m1TableFooterHint", "children"),
        Output("m1MatrixTitle", "children"),
        Output("m1MatrixSubtitle", "children"),
        Output("m1MatrixBadge", "children"),
        Output("m1OrdersTitle", "children"),
        Output("m1OrdersSubtitle", "children"),
        Output("m1OrderTabAll", "children"),
        Output("m1OrderTabExpired", "children"),
        Output("m1OrdThCustomer", "children"),
        Output("m1OrdThProduct", "children"),
        Output("m1OrdThQty", "children"),
        Output("m1OrdThValue", "children"),
        Output("m1OrdThStatus", "children"),
        Output("m1OrdThAction", "children"),
        Output("drawerShelfBadge", "children"),
        Output("drawerLblCapital", "children"),
        Output("drawerLblStockRatio", "children"),
        Output("drawerLblIntegrity", "children"),
        Output("drawerIntegrityMeta", "children"),
        Output("drawerStatusTitleText", "children"),
        Output("drawerSerialHeading", "children"),
        Output("drawerSerialSub", "children"),
        Output("drawerThSerial", "children"),
        Output("drawerThWarehouse", "children"),
        Output("drawerThImportDate", "children"),
        Output("drawerThStatus", "children"),
        Output("btn-close-m1-drawer-footer", "children"),
        Output("m1OrderModalEyebrow", "children"),
        Output("btn-cancel-m1-order-modal", "children"),
        Output("btn-m1-contact-customer", "children"),
        Output("btn-m1-cancel-order", "children"),
        Input("store-lang", "data"),
    )
    def on_m1_lang_sync(lang):
        u = build_m1_static_i18n_updates(services, lang=lang or DEFAULT_LANG)
        return (
            u["pill_all"],
            u["pill_stagnant"],
            u["pill_low"],
            u["pill_held"],
            u["pill_incoming"],
            u["pill_healthy"],
            u["search_placeholder"],
            u["extra_btn"],
            u["extra_title"],
            u["brand_options"],
            u["category_options"],
            u["shelf_options"],
            u["reset_btn"],
            u["th_product"],
            u["th_soh"],
            u["th_res"],
            u["th_avl"],
            u["th_inc"],
            u["th_health"],
            u["th_capital"],
            u["th_action"],
            u["footer_hint"],
            u["matrix_title"],
            u["matrix_subtitle"],
            u["matrix_badge"],
            u["orders_title"],
            u["orders_subtitle"],
            u["orders_tab_all"],
            u["orders_tab_expired"],
            u["ord_th_customer"],
            u["ord_th_product"],
            u["ord_th_qty"],
            u["ord_th_value"],
            u["ord_th_status"],
            u["ord_th_action"],
            u["drawer_shelf_badge"],
            u["drawer_lbl_capital"],
            u["drawer_lbl_stock_ratio"],
            u["drawer_lbl_integrity"],
            u["drawer_integrity_meta"],
            u["drawer_status_title"],
            u["drawer_serial_heading"],
            u["drawer_serial_sub"],
            u["drawer_th_serial"],
            u["drawer_th_warehouse"],
            u["drawer_th_import_date"],
            u["drawer_th_status"],
            u["btn_close"],
            u["order_modal_eyebrow"],
            u["btn_close"],
            u["order_btn_contact"],
            u["order_btn_cancel"],
        )

    @app.callback(
        Output("store-m1-extra-open", "data"),
        Output("m1ExtraFilterPanel", "style"),
        Input("btn-m1-extra-filter", "n_clicks"),
        State("store-m1-extra-open", "data"),
        prevent_initial_call=True,
    )
    def on_toggle_extra_filter(_n, is_open):
        nxt = not bool(is_open)
        return nxt, ({"display": "flex"} if nxt else {"display": "none"})

    @app.callback(
        Output("m1BrandSelect", "value"),
        Output("m1CategorySelect", "value"),
        Output("m1ShelfSelect", "value"),
        Input("btn-m1-reset-extra-filter", "n_clicks"),
        prevent_initial_call=True,
    )
    def on_reset_extra_filter(_n):
        return "ALL", "ALL", "ALL"

    @app.callback(
        Output("store-m1-filter", "data"),
        Input("kpi-all", "n_clicks"),
        Input("kpi-stagnant", "n_clicks"),
        Input("kpi-held", "n_clicks"),
        Input("kpi-low", "n_clicks"),
        Input("m1-pill-all", "n_clicks"),
        Input("m1-pill-stagnant", "n_clicks"),
        Input("m1-pill-low", "n_clicks"),
        Input("m1-pill-held", "n_clicks"),
        Input("m1-pill-incoming", "n_clicks"),
        Input("m1-pill-healthy", "n_clicks"),
        prevent_initial_call=True,
    )
    def on_m1_filter_select(*_args):
        trig = dash.ctx.triggered_id or ""
        for k in ("all", "stagnant", "held", "low", "incoming", "healthy"):
            if trig.endswith(f"-{k}"):
                return k
        return "all"

    @app.callback(
        Output("store-m1-order-filter", "data"),
        Output("store-toast", "data", allow_duplicate=True),
        Input("m1OrderTabAll", "n_clicks"),
        Input("m1OrderTabExpired", "n_clicks"),
        Input("btn-kpi-held-goto-expired", "n_clicks"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_m1_order_tab_switch(_all, _exp, _kpi_exp, lang):
        trig = dash.ctx.triggered_id or ""
        norm_lang = normalize_lang(lang)
        if trig in ("m1OrderTabExpired", "btn-kpi-held-goto-expired"):
            toast_val = (
                {"open": True, "message": t("m1.toast.goto_expired", norm_lang), "kind": "success"}
                if trig == "btn-kpi-held-goto-expired"
                else dash.no_update
            )
            return "expired", toast_val
        return "all", dash.no_update

    @app.callback(
        Output("m1-kpi-section", "children"),
        Output("inventoryTableBody", "children"),
        Output("m1-scatter-chart", "figure"),
        Output("m1ReservedOrdersTableBody", "children"),
        Output("m1OrdersCountBadge", "children"),
        Output("m1OrderTabAll", "className"),
        Output("m1OrderTabExpired", "className"),
        Output("tableFooterSummary", "children"),
        Output("m1-pill-all", "className"),
        Output("m1-pill-stagnant", "className"),
        Output("m1-pill-low", "className"),
        Output("m1-pill-held", "className"),
        Output("m1-pill-incoming", "className"),
        Output("m1-pill-healthy", "className"),
        Input("store-m1-filter", "data"),
        Input("searchInput", "value"),
        Input("m1BrandSelect", "value"),
        Input("m1CategorySelect", "value"),
        Input("m1ShelfSelect", "value"),
        Input("store-m1-order-filter", "data"),
        Input("store-role", "data"),
        Input("store-refresh-tick", "data"),
        Input("store-lang", "data"),
        prevent_initial_call=False,
    )
    def on_m1_refresh(filter_key, search, brand_f, cat_f, shelf_f, order_f, role, _tick, lang):
        res = render_m1_kpis_and_table(
            services,
            filter_key=filter_key or "all",
            search=search or "",
            brand_filter=brand_f or "ALL",
            category_filter=cat_f or "ALL",
            shelf_filter=shelf_f or "ALL",
            order_filter=order_f or "all",
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )
        pc = res["pill_classes"]
        return (
            res["kpi_cards"],
            res["table_rows"],
            res["scatter_fig"],
            res["reserved_order_rows"],
            res["orders_count_badge"],
            res["order_tab_all_cls"],
            res["order_tab_exp_cls"],
            res["footer_summary"],
            pc["all"],
            pc["stagnant"],
            pc["low"],
            pc["held"],
            pc["incoming"],
            pc["healthy"],
        )

    @app.callback(
        Output("m1OrderDetailModal", "style"),
        Output("store-m1-active-order", "data"),
        Output("m1OrderModalTitle", "children"),
        Output("m1OrderModalBody", "children"),
        Output("store-refresh-tick", "data", allow_duplicate=True),
        Output("store-toast", "data", allow_duplicate=True),
        Input({"type": "m1-open-order-modal", "order": ALL}, "n_clicks"),
        Input("btn-close-m1-order-modal", "n_clicks"),
        Input("btn-cancel-m1-order-modal", "n_clicks"),
        Input("btn-m1-contact-customer", "n_clicks"),
        Input("btn-m1-cancel-order", "n_clicks"),
        State("store-m1-active-order", "data"),
        State("store-role", "data"),
        State("store-refresh-tick", "data"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_m1_order_modal_action(_open, _c1, _c2, _contact, _cancel, active_order, role, tick, lang):
        trig = dash.ctx.triggered_id
        norm_lang = normalize_lang(lang)
        if trig in ("btn-close-m1-order-modal", "btn-cancel-m1-order-modal"):
            return {"display": "none"}, None, dash.no_update, dash.no_update, dash.no_update, dash.no_update

        if isinstance(trig, dict) and trig.get("type") == "m1-open-order-modal":
            val = dash.ctx.triggered[0]["value"] if dash.ctx.triggered else 0
            if not val:
                return tuple([dash.no_update] * 6)
            ord_code = trig["order"]
            info = build_m1_order_modal_body(ord_code, services, role=role or "ROLE_OWNER", lang=norm_lang)
            return (
                {"display": "flex"},
                ord_code,
                t("m1.orders.modal_title", norm_lang, order_code=ord_code),
                info["body"],
                dash.no_update,
                dash.no_update,
            )

        if trig == "btn-m1-contact-customer" and active_order:
            det = services["order"].get_order_detail(active_order, role="ROLE_OWNER")
            phone = det.get("phone", "")
            cname = det.get("customer_name", "")
            return (
                dash.no_update,
                active_order,
                dash.no_update,
                dash.no_update,
                dash.no_update,
                {"open": True, "message": t("m1.toast.contact_logged", norm_lang, customer=cname, phone=phone), "kind": "success"},
            )

        if trig == "btn-m1-cancel-order" and active_order:
            res = services["order"].cancel_order(
                active_order,
                reason=t("m1.toast.cancel_reason_48h", norm_lang),
                lang=norm_lang,
            )
            if res.get("success"):
                return (
                    {"display": "none"},
                    None,
                    dash.no_update,
                    dash.no_update,
                    int(tick or 0) + 1,
                    {"open": True, "message": res["message"], "kind": "success"},
                )
            return (
                dash.no_update,
                active_order,
                dash.no_update,
                dash.no_update,
                dash.no_update,
                {"open": True, "message": res.get("error", t("m1.toast.cancel_error", norm_lang)), "kind": "error"},
            )

        return tuple([dash.no_update] * 6)

    @app.callback(
        Output("detailDrawer", "className"),
        Output("drawerBackdrop", "style"),
        Output("store-m1-drawer-sku", "data"),
        Output("store-m1-drawer-target-tab", "data"),
        Output("drawerSkuBadge", "children"),
        Output("drawerProductName", "children"),
        Output("drawerTotalCapital", "children"),
        Output("drawerUnitCost", "children"),
        Output("drawerStockRatio", "children"),
        Output("drawerHeldInfo", "children"),
        Output("drawerVelocity", "children"),
        Output("drawerRecommendationText", "children"),
        Output("drawerSerialList", "children"),
        Output("drawerPrimaryCtaLabel", "children"),
        Output("drawerActionTag", "children"),
        Input({"type": "m1-open-drawer", "sku": ALL, "slot": ALL}, "n_clicks"),
        Input("store-quick-action", "data"),
        Input("btn-close-m1-drawer", "n_clicks"),
        Input("btn-close-m1-drawer-footer", "n_clicks"),
        Input("drawerBackdrop", "n_clicks"),
        Input("store-role", "data"),
        Input("store-lang", "data"),
        State("store-m1-drawer-sku", "data"),
        prevent_initial_call=True,
    )
    def on_m1_drawer_toggle(_open_clicks, quick_action, _c1, _c2, _c3, role, lang, current_sku):
        trig = dash.ctx.triggered_id
        drawer_closed_cls = "fixed top-0 right-0 h-full w-full max-w-lg bg-white shadow-2xl border-l border-slate-200 z-50 translate-x-full transition-transform duration-300 flex flex-col"
        drawer_open_cls = "fixed top-0 right-0 h-full w-full max-w-lg bg-white shadow-2xl border-l border-slate-200 z-50 translate-x-0 transition-transform duration-300 flex flex-col"

        if trig in ("btn-close-m1-drawer", "btn-close-m1-drawer-footer", "drawerBackdrop"):
            return (drawer_closed_cls, {"display": "none"}, None, dash.no_update, *[dash.no_update] * 11)

        target_sku = None
        if isinstance(trig, dict) and trig.get("type") == "m1-open-drawer":
            triggered_val = dash.ctx.triggered[0]["value"] if dash.ctx.triggered else 0
            if not triggered_val:
                return tuple([dash.no_update] * 15)
            target_sku = trig["sku"]
        elif trig == "store-quick-action" and quick_action == "OPEN_M1_SERIAL_DRAWER":
            target_sku = "TV-LG-55C3"
        elif trig in ("store-role", "store-lang") and current_sku:
            target_sku = current_sku
        else:
            return tuple([dash.no_update] * 15)

        body = build_m1_drawer_body(target_sku, services, role=role or "ROLE_OWNER", lang=lang or DEFAULT_LANG)
        return (
            drawer_open_cls,
            {"display": "block"},
            target_sku,
            body["target_tab"],
            body["sku_badge"],
            body["product_name"],
            body["total_capital_text"],
            body["unit_cost_text"],
            body["stock_ratio_text"],
            body["held_info_text"],
            body["velocity_text"],
            body["recommendation"],
            body["serial_rows"],
            body["cta_label"],
            body["action_tag"],
        )

    @app.callback(
        Output("store-active-tab", "data", allow_duplicate=True),
        Output("store-selected-sku", "data", allow_duplicate=True),
        Input({"type": "m1-goto-action", "sku": ALL, "target": ALL}, "n_clicks"),
        Input("btn-m1-drawer-cta", "n_clicks"),
        State("store-m1-drawer-sku", "data"),
        State("store-m1-drawer-target-tab", "data"),
        prevent_initial_call=True,
    )
    def on_m1_cross_navigate(_row_clicks, _cta_click, drawer_sku, drawer_target):
        trig = dash.ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "m1-goto-action":
            if not (dash.ctx.triggered and dash.ctx.triggered[0]["value"]):
                return dash.no_update, dash.no_update
            return trig["target"], trig["sku"]
        if trig == "btn-m1-drawer-cta" and drawer_sku:
            return drawer_target or "m3", drawer_sku
        return dash.no_update, dash.no_update
