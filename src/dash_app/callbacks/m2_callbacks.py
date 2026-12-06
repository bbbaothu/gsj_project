"""
Callbacks Module 02 (Parity V2): Cần xử lý hôm nay —
Pie Chart Vốn kẹt dải Vàng-Cam-Đỏ-Nâu đỏ, Bảng 7 cột với .cell-hscroll, Bộ lọc Hãng/Ngành/Xếp,
Decision Drawer, Snooze & Hỗ trợ đa ngôn ngữ VI | EN.
"""
from typing import Any, Dict, List, Optional, Tuple
import dash
from dash import ALL, Input, Output, State, dcc, html
import plotly.graph_objects as go

from src.dash_app.components.charts import apply_stock_sense_layout, empty_figure
from src.dash_app.components.layout_shell import (
    format_vnd_compact,
    get_brand_badge_class,
    get_short_product_name,
)
from src.dash_app.pages.m2_alerts import build_m2_filter_options
from src.utils.i18n import (
    DEFAULT_LANG,
    matches_product_search,
    normalize_lang,
    t,
    t_category,
    t_product_name,
    t_shelf,
    t_uom,
)

M2_KPI_BASE = "kpi-card cursor-pointer bg-white rounded-xl p-4 shadow-2xs select-none transition flex flex-col justify-between min-w-0"
M2_KPI_ACT = f"{M2_KPI_BASE} border-2 border-slate-900"
M2_KPI_IDLE = f"{M2_KPI_BASE} border border-slate-200/90 hover:border-slate-300"

M2_PILL_ACT = "px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-slate-900 text-white transition flex items-center gap-1.5 cursor-pointer whitespace-nowrap"
M2_PILL_IDLE = "px-2.5 py-1 rounded-lg text-[11px] font-medium text-slate-600 hover:bg-slate-100 border border-slate-200/80 transition flex items-center gap-1.5 cursor-pointer whitespace-nowrap"

URGENT_PIE_COLORS = ["#7F1D1D", "#B91C1C", "#DC2626", "#EA580C", "#D97706", "#F59E0B"]

_SHELF_MAP = {
    "Tivi": "Kệ A1",
    "Điều hòa": "Kệ B1",
    "Tủ lạnh": "Sảnh C1",
    "Máy giặt": "Kho Tầng 2",
    "Máy sấy": "Kệ D1",
}


def _load_product_meta_map(alert_svc) -> Tuple[Dict[str, Dict[str, Any]], List[str], List[str]]:
    """Nạp nhanh vị trí kệ, đơn vị tính (uom), ngành hàng, giữ cọc và tốc độ bán từ SQLite."""
    conn = alert_svc._get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                v.product_code,
                p.uom,
                p.category_path,
                p.brand,
                v.soh,
                v.res,
                v.avl,
                v.inc,
                p.min_stock,
                p.max_stock,
                p.cost_price,
                p.sale_price,
                p.seasonality,
                p.lifecycle_status
            FROM VW_INVENTORY_FLOW_OVERVIEW v
            JOIN DIM_PRODUCTS p ON v.product_code = p.product_code
            WHERE p.has_serial = 1 AND p.is_active = 1;
            """
        ).fetchall()
    finally:
        conn.close()

    meta_map: Dict[str, Dict[str, Any]] = {}
    brands = set()
    categories = set()
    for r in rows:
        d = dict(r)
        parts = [seg.strip() for seg in (d.get("category_path") or "").split(">") if seg.strip()]
        cat_short = parts[-1] if parts else "Điện máy"
        d["category_short"] = cat_short
        d["unit"] = (d.get("uom") or "cái").lower()
        shelf = "Kho chính"
        for k, sh in _SHELF_MAP.items():
            if k.lower() in (d.get("category_path") or "").lower():
                shelf = sh
                break
        d["shelf_location"] = shelf
        meta_map[d["product_code"]] = d
        if d.get("brand"):
            brands.add(d["brand"])
        if cat_short:
            categories.add(cat_short)
    return meta_map, sorted(brands), sorted(categories)


def _format_money_compact(val: Optional[float], role: str, lang: str = DEFAULT_LANG) -> str:
    return format_vnd_compact(val, role, lang=lang)


def _translate_po_info(raw_po: Optional[str], lang: str = DEFAULT_LANG) -> str:
    txt = (raw_po or "").strip()
    norm_lang = normalize_lang(lang)
    if norm_lang == "vi" or not txt:
        return txt
    if txt == "Chưa có PO":
        return t("m2.service.no_open_po", norm_lang)
    return txt.replace("về ", "ETA ").replace("Đang về", "Inbound")


def _translate_service_badge(raw_val: Optional[str], lang: str = DEFAULT_LANG) -> str:
    txt = (raw_val or "").strip()
    norm_lang = normalize_lang(lang)
    if norm_lang == "vi" or not txt:
        return txt
    mapping = {
        "Đã hết hàng (OOS)": "m2.service.severity_oos",
        "Nguy cơ đứt hàng tức thì": "m2.service.severity_critical",
        "Cần lên kế hoạch nhập": "m2.service.severity_plan",
        "Đang trên đường về": "m2.service.severity_incoming",
        "Tồn chết / Vượt trần": "m2.service.risk_dead",
        "Hãng EOL": "m2.service.risk_eol",
        "Sắp hết mùa": "m2.service.risk_seasonal",
    }
    key = mapping.get(txt)
    if key:
        return t(key, norm_lang)
    if "Tồn chết" in txt or "Vượt trần" in txt:
        return t("m2.service.risk_dead", norm_lang)
    if "EOL" in txt or "ngừng" in txt.lower():
        return t("m2.service.risk_eol", norm_lang)
    if "mùa" in txt.lower():
        return t("m2.service.risk_seasonal", norm_lang)
    return txt


def render_m2_workspace(
    services: Dict[str, Any],
    filter_key: str = "all",
    search: str = "",
    brand_filter: str = "ALL",
    category_filter: str = "ALL",
    sort_by: str = "urgent",
    pareto_only: bool = False,
    lead_time_override: Optional[int] = None,
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Chuẩn bị KPI, Pie Chart Vốn kẹt 4-thông-tin Hover và Bảng 7 cột (.cell-hscroll) theo ngôn ngữ VI | EN."""
    norm_lang = normalize_lang(lang)
    alert_svc = services["alert"]
    kpis = alert_svc.get_alert_kpis(role=role)
    df_slow = alert_svc.get_slow_moving_alerts(role=role, include_snoozed=False)
    df_stockout = alert_svc.get_stockout_alerts()
    meta_map, brands_list, categories_list = _load_product_meta_map(alert_svc)

    slow_rows = df_slow.to_dict(orient="records") if not df_slow.empty else []
    stockout_rows_all = df_stockout.to_dict(orient="records") if not df_stockout.empty else []

    # Nối thông tin bổ sung từ DB cho từng dòng (giữ nguyên key gốc cho filter)
    for r in slow_rows:
        m = meta_map.get(r["product_code"], {})
        r.update(
            {
                "shelf_location": m.get("shelf_location") or "Kho chính",
                "unit": m.get("unit") or "máy",
                "category_short": m.get("category_short") or (r.get("category_path", "").split(" > ")[0] or "Điện máy"),
                "res": int(m.get("res") or 0),
                "avl": int(m.get("avl") or r["soh"]),
                "min_stock": int(m.get("min_stock") or 2),
                "lifecycle_status": m.get("lifecycle_status") or "",
                "seasonality": m.get("seasonality") or "",
            }
        )
    for r in stockout_rows_all:
        m = meta_map.get(r["product_code"], {})
        r.update(
            {
                "shelf_location": m.get("shelf_location") or "Kệ chính",
                "unit": m.get("unit") or "cái",
                "category_short": m.get("category_short") or "Điện máy",
                "category_path": m.get("category_path") or "",
                "soh": int(m.get("soh") or max(0, r["avl"])),
                "res": int(m.get("res") or 0),
                "max_stock": int(m.get("max_stock") or 10),
                "cost_price": float(m.get("cost_price") or 0.0),
                "sale_price": float(m.get("sale_price") or 0.0),
            }
        )

    urgent_stockout_rows = [r for r in stockout_rows_all if int(r.get("inc", 0)) == 0]
    incoming_rows = [r for r in stockout_rows_all if int(r.get("inc", 0)) > 0]

    counts = {
        "all": len(slow_rows) + len(stockout_rows_all),
        "stagnant": len(slow_rows),
        "dead": sum(1 for r in slow_rows if r["risk_group"] in ("Tồn chết / Vượt trần", "Hãng EOL")),
        "seasonal": sum(1 for r in slow_rows if r["risk_group"] == "Sắp hết mùa"),
        "stockout": len(urgent_stockout_rows),
        "incoming": len(incoming_rows),
    }

    dead_cap = (
        sum(float(r.get("stagnant_capital", 0)) for r in slow_rows if r["risk_group"] in ("Tồn chết / Vượt trần", "Hãng EOL"))
        if role != "ROLE_SALES"
        else None
    )
    seasonal_cap = (
        sum(float(r.get("stagnant_capital", 0)) for r in slow_rows if r["risk_group"] == "Sắp hết mùa")
        if role != "ROLE_SALES"
        else None
    )
    total_slow_capital = sum(float(r.get("stagnant_capital", 0)) for r in slow_rows) if role != "ROLE_SALES" else 0.0

    # Tính Pareto 80/20 trên 2 mã đầu bán chậm
    top2_slow = sorted(slow_rows, key=lambda x: float(x.get("stagnant_capital") or 0), reverse=True)[:2]
    top2_codes = {r["product_code"] for r in top2_slow}
    top2_cap = sum(float(r.get("stagnant_capital") or 0) for r in top2_slow)
    top2_pct = round((top2_cap / total_slow_capital) * 100, 1) if total_slow_capital > 0 else 0.0
    top2_brands = " & ".join(dict.fromkeys(r["brand"] for r in top2_slow)) if top2_slow else "Top 2"
    top2_cap_str = _format_money_compact(top2_cap, role, lang=norm_lang)

    # 4 Thẻ KPI xếp dọc chuẩn (Header flex-wrap -> Con số chính -> Pill/Sub -> Footer flex-wrap)
    kpi_cards = [
        html.Div(
            id="m2-kpi-stagnant",
            n_clicks=0,
            className=M2_KPI_ACT if filter_key == "stagnant" else M2_KPI_IDLE,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(
                                    [html.Span(className="w-2 h-2 rounded-full bg-amber-500 shrink-0"), t("m2.kpis.stagnant_title", norm_lang)],
                                    className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500",
                                ),
                                html.Span(
                                    t("m2.kpis.items_count", norm_lang, count=counts["stagnant"]),
                                    className="px-1.5 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200/60",
                                ),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(
                                    format_vnd_compact(kpis["stagnant_capital"], role, lang=norm_lang),
                                    className="text-2xl font-bold tracking-tight text-slate-900 tabular-nums cost-val font-mono leading-tight",
                                ),
                                html.Span(
                                    t("m2.kpis.units_count", norm_lang, units=sum(r["soh"] for r in slow_rows)),
                                    className="text-[11px] font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded-md",
                                ),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1 mb-2.5",
                        ),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [html.Span(t("m2.kpis.stagnant_footer_left", norm_lang)), html.Span(t("m2.kpis.stagnant_footer_cta", norm_lang), className="font-semibold text-slate-700")],
                    className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-xs pt-2 border-t border-slate-100 text-slate-500",
                ),
            ],
        ),
        html.Div(
            id="m2-kpi-dead",
            n_clicks=0,
            className=M2_KPI_ACT if filter_key == "dead" else M2_KPI_IDLE,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(
                                    [html.Span(className="w-2 h-2 rounded-full bg-slate-700 shrink-0"), t("m2.kpis.dead_title", norm_lang)],
                                    className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500",
                                ),
                                html.Span(
                                    t("m2.kpis.dead_badge", norm_lang),
                                    className="px-1.5 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-200",
                                ),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(
                                    format_vnd_compact(dead_cap, role, lang=norm_lang),
                                    className="text-2xl font-bold tracking-tight text-slate-900 tabular-nums cost-val font-mono leading-tight",
                                ),
                                html.Span(
                                    t("m2.kpis.items_count", norm_lang, count=counts["dead"]),
                                    className="text-[11px] font-medium text-slate-600 bg-slate-100 px-2 py-0.5 rounded-md",
                                ),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1 mb-2.5",
                        ),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [html.Span(t("m2.kpis.dead_footer_left", norm_lang)), html.Span(t("m2.kpis.dead_footer_cta", norm_lang), className="font-semibold text-slate-700")],
                    className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-xs pt-2 border-t border-slate-100 text-slate-500",
                ),
            ],
        ),
        html.Div(
            id="m2-kpi-seasonal",
            n_clicks=0,
            className=M2_KPI_ACT if filter_key == "seasonal" else M2_KPI_IDLE,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(
                                    [html.Span(className="w-2 h-2 rounded-full bg-amber-500 shrink-0"), t("m2.kpis.seasonal_title", norm_lang)],
                                    className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500",
                                ),
                                html.Span(
                                    t("m2.kpis.seasonal_badge", norm_lang),
                                    className="px-1.5 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200/60",
                                ),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(
                                    format_vnd_compact(seasonal_cap, role, lang=norm_lang),
                                    className="text-2xl font-bold tracking-tight text-amber-600 tabular-nums cost-val font-mono leading-tight",
                                ),
                                html.Span(
                                    t("m2.kpis.seasonal_count", norm_lang, count=counts["seasonal"]),
                                    className="text-[11px] font-medium text-amber-800 bg-amber-50 border border-amber-200/60 px-2 py-0.5 rounded-md",
                                ),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1 mb-2.5",
                        ),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [html.Span(t("m2.kpis.seasonal_footer_left", norm_lang)), html.Span(t("m2.kpis.seasonal_footer_cta", norm_lang), className="font-semibold text-amber-700")],
                    className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-xs pt-2 border-t border-slate-100 text-slate-500",
                ),
            ],
        ),
        html.Div(
            id="m2-kpi-stockout",
            n_clicks=0,
            className=M2_KPI_ACT if filter_key == "stockout" else M2_KPI_IDLE,
            children=[
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(
                                    [html.Span(className="w-2 h-2 rounded-full bg-rose-600 shrink-0"), t("m2.kpis.stockout_title", norm_lang)],
                                    className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500",
                                ),
                                html.Span(
                                    t("m2.kpis.stockout_badge", norm_lang, count=kpis["stockout_risk_skus"]),
                                    className="px-1.5 py-0.5 rounded text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200/60",
                                ),
                            ],
                            className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0 mb-2",
                        ),
                        html.Div(
                            [
                                html.Span(
                                    t("m2.kpis.daily_lost_rev", norm_lang, amount=format_vnd_compact(kpis["daily_lost_revenue"], "ROLE_OWNER", lang=norm_lang)),
                                    className="text-2xl font-bold tracking-tight text-rose-600 tabular-nums font-mono leading-tight",
                                ),
                                html.Span(
                                    t("m2.kpis.in_transit_trucks", norm_lang, count=kpis["in_transit_skus"]),
                                    className="text-[11px] font-semibold text-blue-700 bg-blue-50 border border-blue-200/60 px-2 py-0.5 rounded-md",
                                ),
                            ],
                            className="kpi-value-row flex flex-col items-start gap-1.5 min-w-0 my-1 mb-2.5",
                        ),
                    ],
                    className="min-w-0",
                ),
                html.Div(
                    [html.Span(t("m2.kpis.stockout_footer_left", norm_lang)), html.Span(t("m2.kpis.stockout_footer_cta", norm_lang), className="font-semibold text-rose-600")],
                    className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-xs pt-2 border-t border-slate-100 text-slate-500",
                ),
            ],
        ),
    ]

    # Hợp nhất danh sách để lọc theo Pills, Hãng, Ngành, Search song ngữ, Pareto & Sắp xếp
    kw = (search or "").strip()
    lt_default = int(lead_time_override or 4)
    merged_records: List[Dict[str, Any]] = []

    def _matches_common(item: Dict[str, Any]) -> bool:
        if brand_filter and brand_filter != "ALL" and item.get("brand") != brand_filter:
            return False
        if category_filter and category_filter != "ALL" and item.get("category_short") != category_filter:
            return False
        if kw and not matches_product_search(
            kw,
            sku=str(item.get("product_code", "")),
            name_vi=str(item.get("product_name", "")),
            brand=str(item.get("brand", "")),
            extra_texts=[
                str(item.get("category_path", "")),
                str(item.get("category_short", "")),
                str(item.get("shelf_location", "")),
            ],
        ):
            return False
        return True

    if filter_key in ("all", "stagnant", "dead", "seasonal") and not (pareto_only and filter_key not in ("all", "stagnant", "dead")):
        for r in slow_rows:
            if filter_key == "dead" and r["risk_group"] not in ("Tồn chết / Vượt trần", "Hãng EOL"):
                continue
            if filter_key == "seasonal" and r["risk_group"] != "Sắp hết mùa":
                continue
            if pareto_only and r["product_code"] not in top2_codes:
                continue
            if not _matches_common(r):
                continue

            cap_val = float(r.get("stagnant_capital") or 0)
            cap_share = round((cap_val / total_slow_capital) * 100, 1) if total_slow_capital > 0 else 0.0
            soh = int(r["soh"])
            max_stk = max(1, int(r["max_stock"]))
            ratio_ceil = round(soh / max_stk, 1)
            days_idle = int(r["days_since_last_sale"])
            dsi_days = float(r["dsi_days"])
            disp_shelf = t_shelf(r["shelf_location"], lang=norm_lang)
            disp_unit = t_uom(r["unit"], lang=norm_lang)

            if r["risk_group"] == "Hãng EOL":
                runway_left = t("m2.table.runway_frozen_days", norm_lang, days=days_idle)
                runway_right = t("m2.table.runway_frozen", norm_lang)
                bar_cls = "frozen-striped-bar h-full w-full"
                cause_badge = html.Div(
                    [
                        html.Span(t("m2.table.cause_dead_longest", norm_lang), className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200 font-semibold text-[11px]"),
                        html.Span(t("m2.table.cause_eol_tag", norm_lang), className="px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold text-[10px]"),
                    ],
                    className="inline-flex items-center gap-1.5 whitespace-nowrap",
                )
                cause_desc = t("m2.table.cause_eol_desc", norm_lang, shelf=disp_shelf)
                cta_label = t("m2.table.cta_recover", norm_lang)
                urgency_rank = 3
            elif r["risk_group"] == "Sắp hết mùa":
                runway_left = t("m2.table.runway_slow_days", norm_lang, days=days_idle)
                runway_right = t("m2.table.runway_seasonal_drop", norm_lang)
                bar_cls = "bg-amber-500 h-full w-4/5"
                cause_badge = html.Span(t("m2.table.cause_seasonal_badge", norm_lang, ratio=f"{ratio_ceil:.1f}"), className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-semibold text-[11px] whitespace-nowrap")
                cause_desc = t("m2.table.cause_seasonal_desc", norm_lang, shelf=disp_shelf)
                cta_label = t("m2.table.cta_seasonal", norm_lang)
                urgency_rank = 2
            else:
                runway_left = t("m2.table.runway_frozen_days", norm_lang, days=days_idle) if days_idle >= 30 else t("m2.table.runway_slow_days", norm_lang, days=days_idle)
                runway_right = t("m2.table.runway_frozen_approx", norm_lang, days=int(min(dsi_days, 180)))
                bar_cls = "frozen-striped-bar h-full w-full" if days_idle >= 30 else "bg-amber-500 h-full w-2/3"
                cause_badge = html.Span(t("m2.table.cause_capital_badge", norm_lang, share=f"{cap_share:.1f}"), className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200 font-semibold text-[11px] whitespace-nowrap")
                cause_desc = t("m2.table.cause_capital_desc", norm_lang)
                cta_label = t("m2.table.cta_combo", norm_lang) if r["brand"] == "LG" else t("m2.table.cta_installment", norm_lang)
                urgency_rank = 1

            merged_records.append(
                {
                    "kind": "slow",
                    "urgency_rank": urgency_rank,
                    "capital_val": cap_val,
                    "dos_val": float(r["dsi_days"]),
                    "row_data": r,
                    "disp_unit": disp_unit,
                    "ratio_badge": (t("m2.table.ratio_ceil", norm_lang, ratio=f"{ratio_ceil:.1f}") if ratio_ceil > 1 else t("m2.table.ratio_slow", norm_lang)),
                    "ratio_badge_cls": "bg-amber-50 text-amber-800 border-amber-200",
                    "stock_subline": t("m2.table.subline_slow", norm_lang, avl=r["avl"], res=r["res"], unit=disp_unit),
                    "runway_left": runway_left,
                    "runway_right": runway_right,
                    "bar_cls": bar_cls,
                    "risk_top": _format_money_compact(cap_val, role, lang=norm_lang),
                    "risk_top_cls": "text-slate-900 cost-val",
                    "risk_sub": t("m2.table.risk_unit_cost", norm_lang, cost=_format_money_compact(r.get("cost_price"), role, lang=norm_lang), unit=disp_unit),
                    "cause_badge": cause_badge,
                    "cause_desc": cause_desc,
                    "cta_label": cta_label,
                    "cta_cls": "px-2.5 py-1.5 rounded-lg bg-amber-50 text-amber-800 border border-amber-300 hover:bg-amber-100 font-semibold cursor-pointer whitespace-nowrap",
                    "hot_badge": False,
                }
            )

    if filter_key in ("all", "stockout", "incoming") and not pareto_only:
        for r in stockout_rows_all:
            inc = int(r.get("inc") or 0)
            if filter_key == "stockout" and inc > 0:
                continue
            if filter_key == "incoming" and inc == 0:
                continue
            if not _matches_common(r):
                continue

            avl = int(r["avl"])
            lt = max(lt_default, int(r["lead_time_days"]))
            dos = float(r["dos_days"])
            lost_daily = float(r["daily_lost_revenue"])
            po_qty = int(r["po_draft_qty"])
            disp_shelf = t_shelf(r["shelf_location"], lang=norm_lang)
            disp_unit = t_uom(r["unit"], lang=norm_lang)

            if inc > 0:
                ratio_badge = t("m2.table.ratio_incoming", norm_lang, inc=inc)
                ratio_badge_cls = "bg-blue-50 text-blue-700 border-blue-200"
                stock_subline = _translate_po_info(r.get("po_info"), lang=norm_lang) or t("m2.table.subline_incoming", norm_lang, avl=avl, inc=inc)
                runway_left = t("m2.table.runway_incoming_left", norm_lang)
                runway_right = t("m2.table.runway_incoming_right", norm_lang)
                bar_cls = "bg-blue-600 h-full w-3/4"
                risk_top = _format_money_compact(r["soh"] * r["cost_price"], role, lang=norm_lang)
                risk_top_cls = "text-slate-900 cost-val"
                risk_sub = t("m2.table.risk_unit_cost", norm_lang, cost=_format_money_compact(r["cost_price"], role, lang=norm_lang), unit=disp_unit)
                cause_badge = html.Span(t("m2.table.cause_incoming_badge", norm_lang), className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 font-semibold text-[11px] whitespace-nowrap")
                cause_desc = t("m2.table.cause_incoming_desc", norm_lang, shelf=disp_shelf, inc=inc, unit=disp_unit)
                cta_label = t("m2.table.cta_track_truck", norm_lang)
                cta_cls = "px-2.5 py-1.5 rounded-lg bg-blue-50 text-blue-700 border border-blue-200 hover:bg-blue-100 font-semibold cursor-pointer whitespace-nowrap"
                urgency_rank = 4
            elif avl <= 0:
                ratio_badge = t("m2.table.ratio_oos", norm_lang)
                ratio_badge_cls = "bg-rose-50 text-rose-700 border-rose-200"
                stock_subline = t("m2.table.subline_stockout", norm_lang, avl=avl, rr=f"{r['rr_7']:.1f}", unit=disp_unit)
                runway_left = t("m2.table.runway_oos", norm_lang)
                runway_right = t("m2.table.runway_lead_time", norm_lang, days=lt)
                bar_cls = "bg-rose-600 h-full w-1/12"
                risk_top = t("m2.table.risk_lost_daily", norm_lang, amount=format_vnd_compact(lost_daily, "ROLE_OWNER", lang=norm_lang))
                risk_top_cls = "text-rose-600"
                risk_sub = t("m2.table.risk_unit_cost_oos", norm_lang, cost=_format_money_compact(r["cost_price"], role, lang=norm_lang))
                cause_badge = html.Span(t("m2.table.cause_tier1_badge", norm_lang), className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold text-[11px] whitespace-nowrap")
                cause_desc = t("m2.table.cause_tier1_desc", norm_lang, rr=f"{r['rr_7']:.1f}", unit=disp_unit)
                cta_label = t("m2.table.cta_urgent_po", norm_lang, qty=po_qty, unit=disp_unit)
                cta_cls = "px-2.5 py-1.5 rounded-lg bg-rose-50 text-rose-700 border border-rose-300 hover:bg-rose-100 font-semibold cursor-pointer whitespace-nowrap"
                urgency_rank = 0
            else:
                ratio_badge = t("m2.table.ratio_below_min", norm_lang)
                ratio_badge_cls = "bg-rose-50 text-rose-700 border-rose-200"
                stock_subline = t("m2.table.subline_stockout", norm_lang, avl=avl, rr=f"{r['rr_7']:.1f}", unit=disp_unit)
                runway_left = t("m2.table.runway_enough", norm_lang, dos=f"{dos:.1f}")
                runway_right = t("m2.table.runway_lead_time", norm_lang, days=lt)
                pct_w = max(10, min(90, int((dos / max(1, lt)) * 45)))
                bar_cls = "bg-rose-600 h-full" if dos <= lt else "bg-amber-500 h-full"
                risk_top = t("m2.table.risk_lost_daily", norm_lang, amount=format_vnd_compact(lost_daily, "ROLE_OWNER", lang=norm_lang))
                risk_top_cls = "text-rose-600"
                risk_sub = t("m2.table.risk_unit_cost", norm_lang, cost=_format_money_compact(r["cost_price"], role, lang=norm_lang), unit=disp_unit)
                cause_badge = html.Span(
                    t("m2.table.cause_tier2_badge", norm_lang) if dos <= lt else t("m2.table.cause_tier3_badge", norm_lang),
                    className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold text-[11px] whitespace-nowrap",
                )
                gap_days = max(0.5, round(lt - dos, 1)) if dos <= lt else 0
                cause_desc = t("m2.table.cause_gap_desc", norm_lang, gap=f"{gap_days:.1f}") if gap_days > 0 else t("m2.table.cause_near_lt_desc", norm_lang)
                cta_label = t("m2.table.cta_restock_po", norm_lang, qty=po_qty, unit=disp_unit)
                cta_cls = "px-2.5 py-1.5 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100 font-semibold cursor-pointer whitespace-nowrap"
                urgency_rank = 1 if dos <= lt else 2

            merged_records.append(
                {
                    "kind": "stockout",
                    "urgency_rank": urgency_rank,
                    "capital_val": float(lost_daily),
                    "dos_val": dos,
                    "row_data": r,
                    "disp_unit": disp_unit,
                    "ratio_badge": ratio_badge,
                    "ratio_badge_cls": ratio_badge_cls,
                    "stock_subline": stock_subline,
                    "runway_left": runway_left,
                    "runway_right": runway_right,
                    "bar_cls": bar_cls,
                    "risk_top": risk_top,
                    "risk_top_cls": risk_top_cls,
                    "risk_sub": risk_sub,
                    "cause_badge": cause_badge,
                    "cause_desc": cause_desc,
                    "cta_label": cta_label,
                    "cta_cls": cta_cls,
                    "hot_badge": inc == 0,
                    "bar_pct": pct_w if inc == 0 and avl > 0 else None,
                }
            )

    if sort_by == "capital":
        merged_records.sort(key=lambda x: (-x["capital_val"], x["urgency_rank"]))
    elif sort_by == "runway":
        merged_records.sort(key=lambda x: (x["dos_val"], x["urgency_rank"]))
    else:
        merged_records.sort(key=lambda x: (x["urgency_rank"], -x["capital_val"]))

    table_rows: List[html.Tr] = []
    for rec in merged_records:
        r = rec["row_data"]
        row_kind = rec["kind"]
        code = r["product_code"]
        brand = r.get("brand") or ""
        brand_cls = get_brand_badge_class(brand)
        norm_val = r["max_stock"] if row_kind == "slow" else r["min_stock"]
        soh_display = r["soh"] if row_kind == "slow" else max(0, r["avl"])
        disp_prod = t_product_name(code, r["product_name"], lang=norm_lang)
        disp_cat = t_category(r.get("category_short") or "Điện máy", lang=norm_lang)
        disp_shelf = t_shelf(r.get("shelf_location") or "Kho chính", lang=norm_lang)
        disp_unit = rec["disp_unit"]

        bar_style = {"width": f"{rec['bar_pct']}%"} if rec.get("bar_pct") is not None else {}

        sub_children: List[Any] = [
            html.Span(code, className="font-code font-semibold text-slate-600"),
            html.Span(" · "),
            html.Span(disp_cat),
            html.Span(" · "),
            html.Span(disp_shelf),
        ]
        if brand:
            sub_children.append(html.Span(brand, className=f"ml-1.5 px-1.5 py-0.2 rounded text-[10px] font-semibold border {brand_cls}"))
        if rec["hot_badge"]:
            sub_children.append(html.Span(t("m2.table.hot_badge", norm_lang), className="ml-1 px-1.5 py-0.2 rounded text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200"))

        action_btn_id = (
            {"type": "m2-goto-m3", "sku": code, "kind": row_kind}
            if row_kind == "slow"
            else {"type": "m2-goto-m4", "sku": code, "kind": row_kind}
        )

        table_rows.append(
            html.Tr(
                className="hover:bg-slate-50/90 transition-colors",
                children=[
                    html.Td(
                        html.Span("", className="inline-block w-3.5 h-3.5 rounded border border-slate-300 bg-white align-middle"),
                        className="py-3 pl-3.5 pr-1.5 text-center align-middle",
                    ),
                    html.Td(
                        html.Div(
                            [
                                html.Button(
                                    disp_prod,
                                    id={"type": "m2-open-drawer", "sku": code, "kind": row_kind},
                                    n_clicks=0,
                                    className="font-semibold text-slate-900 hover:text-blue-700 text-left cursor-pointer",
                                ),
                                html.Div(sub_children, className="text-[11px] text-slate-500 mt-0.5 flex items-center"),
                            ],
                            className="cell-hscroll",
                        ),
                        className="py-3 px-2.5",
                    ),
                    html.Td(
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Span(f"{soh_display} / {norm_val} {disp_unit}", className="font-bold text-slate-900 font-code"),
                                        html.Span(rec["ratio_badge"], className=f"px-1.5 py-0.5 rounded border text-[10px] font-semibold whitespace-nowrap {rec['ratio_badge_cls']}"),
                                    ],
                                    className="flex items-center gap-1.5 whitespace-nowrap",
                                ),
                                html.Div(rec["stock_subline"], className="text-[11px] text-slate-500 mt-0.5 whitespace-nowrap"),
                            ],
                            className="cell-hscroll",
                        ),
                        className="py-3 px-2.5",
                    ),
                    html.Td(
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Span(rec["runway_left"], className="font-semibold text-slate-800 mr-3"),
                                        html.Span(rec["runway_right"], className="text-slate-500"),
                                    ],
                                    className="flex items-center justify-between text-[11px] mb-1.5",
                                ),
                                html.Div(
                                    html.Div(className=rec["bar_cls"], style=bar_style),
                                    className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden",
                                ),
                            ],
                            className="cell-hscroll",
                        ),
                        className="py-3 px-2.5",
                    ),
                    html.Td(
                        html.Div(
                            [
                                html.Div(rec["risk_top"], className=f"font-bold text-[12px] font-code whitespace-nowrap {rec['risk_top_cls']}"),
                                html.Div(rec["risk_sub"], className="text-[11px] text-slate-400 mt-0.5 cost-val whitespace-nowrap"),
                            ],
                            className="cell-hscroll",
                        ),
                        className="py-3 px-2.5",
                    ),
                    html.Td(
                        html.Div(
                            [
                                html.Div(rec["cause_badge"], className="mb-1"),
                                html.Div(rec["cause_desc"], className="text-[11px] text-slate-500"),
                            ],
                            className="cell-hscroll",
                        ),
                        className="py-3 px-2.5",
                    ),
                    html.Td(
                        html.Div(
                            [
                                html.Button(rec["cta_label"], id=action_btn_id, n_clicks=0, className=f"{rec['cta_cls']} text-[11px] px-2 py-1"),
                                html.Button(
                                    html.I(className="ph-bold ph-clock text-sm"),
                                    id={"type": "m2-row-snooze", "sku": code, "kind": row_kind},
                                    n_clicks=0,
                                    title=t("m2.table.btn_snooze_title", norm_lang),
                                    className="p-1.5 rounded-lg border border-slate-200 text-slate-500 hover:bg-slate-100 hover:text-slate-800 cursor-pointer shrink-0",
                                ),
                            ],
                            className="flex items-center justify-end gap-1",
                        ),
                        className="py-3 px-2.5 text-right whitespace-nowrap",
                    ),
                ],
            )
        )

    if not table_rows:
        table_rows.append(
            html.Tr(html.Td(t("m2.table.empty_rows", norm_lang), colSpan=7, className="py-8 text-center text-slate-400"))
        )

    # Biểu đồ Pie Chart Vốn kẹt dải màu Vàng - Cam - Đỏ - Nâu đỏ + Tooltip 4 thông tin
    if role == "ROLE_SALES":
        cap_fig = empty_figure(t("m2.charts.pie_masked", norm_lang), height=270, lang=norm_lang)
    elif not df_slow.empty:
        pie_rows = sorted(slow_rows, key=lambda x: float(x.get("stagnant_capital") or 0), reverse=True)[:6]
        labels = [get_short_product_name(r["product_name"], r["product_code"], lang=norm_lang) for r in pie_rows]
        values = [float(r["stagnant_capital"]) for r in pie_rows]
        customdata = [
            [
                t_product_name(r["product_code"], r["product_name"], lang=norm_lang),
                r["product_code"],
                format_vnd_compact(r["stagnant_capital"], "ROLE_OWNER", lang=norm_lang),
                f"{r['soh']} {t_uom(r['unit'], lang=norm_lang)}",
            ]
            for r in pie_rows
        ]
        slice_colors = URGENT_PIE_COLORS[: len(pie_rows)]
        cap_fig = go.Figure(
            go.Pie(
                labels=labels,
                values=values,
                customdata=customdata,
                hole=0.22,
                pull=[0.04 if idx == 0 else 0 for idx in range(len(pie_rows))],
                marker=dict(colors=slice_colors, line=dict(color="#FFFFFF", width=2)),
                textinfo="percent+label",
                textposition="inside",
                insidetextfont=dict(color="#FFFFFF", size=11),
                hovertemplate=t("m2.charts.pie_hover", norm_lang),
            )
        )
        cap_fig.update_layout(
            showlegend=True,
            legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02, font=dict(size=11)),
            margin=dict(l=12, r=135, t=12, b=12),
        )
        apply_stock_sense_layout(cap_fig, height=270)
    else:
        cap_fig = empty_figure(t("m2.charts.pie_empty", norm_lang), height=270, lang=norm_lang)

    pareto_summary = {
        "brands": top2_brands,
        "pct": top2_pct,
        "capital_str": top2_cap_str,
        "active": pareto_only,
    }
    pareto_card_children = [
        t("m2.charts.pareto_prefix", norm_lang, brands=top2_brands),
        html.Strong(f"{top2_pct:.1f}%", className="text-rose-700 font-code"),
        t("m2.charts.pareto_suffix", norm_lang, capital=top2_cap_str),
    ]
    pareto_card_btn_text = t("m2.charts.pareto_card_btn", norm_lang, pct=f"{top2_pct:.1f}")
    footer_pareto_text = t("m2.table.footer_pareto_text", norm_lang, brands=top2_brands, pct=f"{top2_pct:.1f}", capital=top2_cap_str)
    pareto_filter_btn_text = t("m2.table.footer_pareto_clear", norm_lang) if pareto_only else t("m2.table.footer_pareto_filter", norm_lang)

    pill_classes = {k: (M2_PILL_ACT if k == filter_key else M2_PILL_IDLE) for k in counts}

    return {
        "kpi_cards": kpi_cards,
        "table_rows": table_rows,
        "capital_fig": cap_fig,
        "counts": counts,
        "pill_classes": pill_classes,
        "brands_list": brands_list,
        "categories_list": categories_list,
        "pareto": pareto_summary,
        "header_alert_badge": t("m2.header.alert_count_badge", norm_lang, count=counts["all"]),
        "lead_time_display": t("m2.header.lead_time_days", norm_lang, days=lt_default),
        "pareto_card_children": pareto_card_children,
        "pareto_card_btn_text": pareto_card_btn_text,
        "footer_pareto_text": footer_pareto_text,
        "pareto_filter_btn_text": pareto_filter_btn_text,
    }


def build_m2_drawer_body(
    sku: str,
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Lấy chi tiết cảnh báo của 1 mặt hàng cho Slide-over Decision Drawer M2."""
    norm_lang = normalize_lang(lang)
    alert_svc = services["alert"]
    df_slow = alert_svc.get_slow_moving_alerts(role=role, include_snoozed=True)
    df_st = alert_svc.get_stockout_alerts()
    meta_map, _, _ = _load_product_meta_map(alert_svc)
    raw_unit = (meta_map.get(sku) or {}).get("unit") or "máy"
    disp_unit = t_uom(raw_unit, lang=norm_lang)

    if not df_slow.empty and sku in df_slow["product_code"].values:
        r = df_slow[df_slow["product_code"] == sku].iloc[0].to_dict()
        cap_txt = format_vnd_compact(r.get("stagnant_capital"), role, lang=norm_lang)
        return {
            "sku": sku,
            "badge": _translate_service_badge(r["risk_badge"], lang=norm_lang),
            "name": t_product_name(sku, r["product_name"], lang=norm_lang),
            "meta": t("m2.drawer.slow_meta", norm_lang, sku=sku, soh=r["soh"], unit=disp_unit, days=r["days_since_last_sale"]),
            "body": html.Div(
                [
                    html.Div([html.Strong(t("m2.drawer.lbl_locked_cap", norm_lang)), html.Span(cap_txt, className="cost-val font-bold text-rose-600")], className="p-3 rounded-lg bg-slate-50 border border-slate-200"),
                    html.Div([html.Strong(t("m2.drawer.lbl_est_days", norm_lang)), t("m2.drawer.est_days_val", norm_lang, days=f"{r['dsi_days']:.0f}")], className="p-3 rounded-lg bg-amber-50 border border-amber-200"),
                    html.Div([html.Strong(t("m2.drawer.lbl_action", norm_lang)), t("m2.drawer.slow_action_val", norm_lang, qty=r["suggested_clearance_qty"], unit=disp_unit)], className="p-3 rounded-lg bg-blue-50 border border-blue-200"),
                ],
                className="space-y-2.5",
            ),
            "target_module": "m3",
            "cta_label": t("m2.drawer.cta_clearance", norm_lang),
        }

    if not df_st.empty and sku in df_st["product_code"].values:
        r = df_st[df_st["product_code"] == sku].iloc[0].to_dict()
        return {
            "sku": sku,
            "badge": _translate_service_badge(r["severity"], lang=norm_lang),
            "name": t_product_name(sku, r["product_name"], lang=norm_lang),
            "meta": t("m2.drawer.stockout_meta", norm_lang, sku=sku, avl=r["avl"], inc=r["inc"], lt=r["lead_time_days"]),
            "body": html.Div(
                [
                    html.Div([html.Strong(t("m2.drawer.lbl_po_status", norm_lang)), _translate_po_info(r["po_info"], lang=norm_lang)], className="p-3 rounded-lg bg-blue-50 border border-blue-200"),
                    html.Div([html.Strong(t("m2.drawer.lbl_restock", norm_lang)), t("m2.drawer.restock_val", norm_lang, qty=r["po_draft_qty"], unit=disp_unit, rr=r["rr_7"])], className="p-3 rounded-lg bg-amber-50 border border-amber-200"),
                ],
                className="space-y-2.5",
            ),
            "target_module": "m4",
            "cta_label": t("m2.drawer.cta_replenish", norm_lang),
        }

    return {
        "sku": sku,
        "badge": t("m2.drawer.normal_badge", norm_lang),
        "name": sku,
        "meta": "",
        "body": html.P(t("m2.drawer.normal_empty", norm_lang)),
        "target_module": "m1",
        "cta_label": t("m2.drawer.cta_overview", norm_lang),
    }


def submit_m2_snooze(
    sku: str,
    snooze_days: int,
    reason: str,
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Gọi AlertService.snooze_alert kiểm tra ERR_ACT_003 và lưu DB."""
    return services["alert"].snooze_alert(
        product_code=sku,
        snooze_days=int(snooze_days or 14),
        reason=reason or "",
        role=role,
        lang=normalize_lang(lang),
    )


def build_m2_static_i18n_updates(services: Dict[str, Any], lang: str = DEFAULT_LANG) -> Dict[str, Any]:
    """Dựng toàn bộ nhãn tĩnh, tiêu đề bảng <thead>, dropdown options và modal M2 theo ngôn ngữ."""
    norm_lang = normalize_lang(lang)
    _, brands_list, categories_list = _load_product_meta_map(services["alert"])
    opts = build_m2_filter_options(brands_list, categories_list, lang=norm_lang)

    return {
        "header_title": t("m2.header.title", norm_lang),
        "ref_date_badge": t("m2.header.ref_date_badge", norm_lang),
        "lead_time_label": t("m2.header.lead_time_label", norm_lang),
        "export_csv": t("m2.header.btn_export_csv", norm_lang),
        "threshold_btn": t("m2.header.btn_threshold", norm_lang),
        "pie_title": t("m2.charts.pie_title", norm_lang),
        "pie_subtitle": t("m2.charts.pie_subtitle", norm_lang),
        "pie_badge": t("m2.charts.pie_badge", norm_lang),
        "pareto_eyebrow": t("m2.charts.pareto_eyebrow", norm_lang),
        "legend_title": t("m2.charts.legend_title", norm_lang),
        "legend_darkred": t("m2.charts.legend_darkred", norm_lang),
        "legend_orange": t("m2.charts.legend_orange", norm_lang),
        "legend_amber": t("m2.charts.legend_amber", norm_lang),
        "pill_all": t("m2.filters.pill_all", norm_lang),
        "pill_stagnant": t("m2.filters.pill_stagnant", norm_lang),
        "pill_dead": t("m2.filters.pill_dead", norm_lang),
        "pill_seasonal": t("m2.filters.pill_seasonal", norm_lang),
        "pill_stockout": t("m2.filters.pill_stockout", norm_lang),
        "pill_incoming": t("m2.filters.pill_incoming", norm_lang),
        "search_placeholder": t("m2.filters.search_placeholder", norm_lang),
        "brand_options": opts["brand"],
        "category_options": opts["category"],
        "sort_options": opts["sort"],
        "restore_snoozed": t("m2.filters.btn_restore_snoozed", norm_lang),
        "th_product": t("m2.table.th_product", norm_lang),
        "th_stock": t("m2.table.th_stock", norm_lang),
        "th_runway": t("m2.table.th_runway", norm_lang),
        "th_risk": t("m2.table.th_risk", norm_lang),
        "th_cause": t("m2.table.th_cause", norm_lang),
        "th_action": t("m2.table.th_action", norm_lang),
        "footer_runway_lbl": t("m2.table.footer_runway_lbl", norm_lang),
        "footer_oos": t("m2.table.footer_oos", norm_lang),
        "footer_frozen": t("m2.table.footer_frozen", norm_lang),
        "footer_slow": t("m2.table.footer_slow", norm_lang),
        "footer_incoming": t("m2.table.footer_incoming", norm_lang),
        "drawer_snooze_btn": t("m2.drawer.btn_snooze", norm_lang),
        "snooze_title": t("m2.modals.snooze_title", norm_lang),
        "snooze_days_label": t("m2.modals.snooze_days_label", norm_lang),
        "snooze_days_options": opts["snooze_days"],
        "snooze_reason_label": t("m2.modals.snooze_reason_label", norm_lang),
        "snooze_reason_placeholder": t("m2.modals.snooze_reason_placeholder", norm_lang),
        "btn_cancel_snooze": t("m2.modals.btn_cancel_snooze", norm_lang),
        "btn_confirm_snooze": t("m2.modals.btn_confirm_snooze", norm_lang),
        "threshold_title": t("m2.modals.threshold_title", norm_lang),
        "threshold_subtitle": t("m2.modals.threshold_subtitle", norm_lang),
        "threshold_lt_label": t("m2.modals.threshold_lt_label", norm_lang),
        "threshold_buffer_label": t("m2.modals.threshold_buffer_label", norm_lang),
        "threshold_buffer_val": t("m2.modals.threshold_buffer_val", norm_lang),
        "threshold_rule_title": t("m2.modals.threshold_new_rule_title", norm_lang),
        "threshold_rule_body": t("m2.modals.threshold_new_rule_body", norm_lang),
        "btn_close": t("common.close", norm_lang),
        "btn_save_threshold": t("m2.modals.btn_save_threshold", norm_lang),
    }


def register_m2_callbacks(app: dash.Dash, services: Dict[str, Any]) -> None:
    """Đăng ký các Callbacks cho Module 02."""

    @app.callback(
        Output("m2HeaderTitle", "children"),
        Output("m2RefDateBadge", "children"),
        Output("m2LeadTimeLabel", "children"),
        Output("m2ExportCsvLabel", "children"),
        Output("m2ThresholdBtnLabel", "children"),
        Output("m2PieTitle", "children"),
        Output("m2PieSubtitle", "children"),
        Output("m2PieBadge", "children"),
        Output("m2ParetoEyebrow", "children"),
        Output("m2LegendTitle", "children"),
        Output("m2LegendDarkRed", "children"),
        Output("m2LegendOrange", "children"),
        Output("m2LegendAmber", "children"),
        Output("m2-pill-label-all", "children"),
        Output("m2-pill-label-stagnant", "children"),
        Output("m2-pill-label-dead", "children"),
        Output("m2-pill-label-seasonal", "children"),
        Output("m2-pill-label-stockout", "children"),
        Output("m2-pill-label-incoming", "children"),
        Output("m2-search-input", "placeholder"),
        Output("m2BrandSelect", "options"),
        Output("m2CategorySelect", "options"),
        Output("m2SortSelect", "options"),
        Output("btn-m2-restore-snoozed", "children"),
        Output("m2ThProduct", "children"),
        Output("m2ThStock", "children"),
        Output("m2ThRunway", "children"),
        Output("m2ThRisk", "children"),
        Output("m2ThCause", "children"),
        Output("m2ThAction", "children"),
        Output("m2FooterRunwayLbl", "children"),
        Output("m2FooterOos", "children"),
        Output("m2FooterFrozen", "children"),
        Output("m2FooterSlow", "children"),
        Output("m2FooterIncoming", "children"),
        Output("btn-m2-drawer-snooze", "children"),
        Output("m2SnoozeTitle", "children"),
        Output("m2SnoozeDaysLabel", "children"),
        Output("m2-snooze-days", "options"),
        Output("m2SnoozeReasonLabel", "children"),
        Output("m2-snooze-reason", "placeholder"),
        Output("btn-cancel-snooze-modal", "children"),
        Output("btn-confirm-m2-snooze", "children"),
        Output("m2ThresholdTitle", "children"),
        Output("m2ThresholdSubtitle", "children"),
        Output("m2ThresholdLtLabel", "children"),
        Output("m2ThresholdBufferLabel", "children"),
        Output("m2ThresholdBufferVal", "children"),
        Output("m2ThresholdRuleTitle", "children"),
        Output("m2ThresholdRuleBody", "children"),
        Output("btn-cancel-m2-threshold", "children"),
        Output("btn-save-m2-threshold", "children"),
        Input("store-lang", "data"),
    )
    def on_m2_lang_sync(lang):
        u = build_m2_static_i18n_updates(services, lang=lang or DEFAULT_LANG)
        return (
            u["header_title"],
            u["ref_date_badge"],
            u["lead_time_label"],
            u["export_csv"],
            u["threshold_btn"],
            u["pie_title"],
            u["pie_subtitle"],
            u["pie_badge"],
            u["pareto_eyebrow"],
            u["legend_title"],
            u["legend_darkred"],
            u["legend_orange"],
            u["legend_amber"],
            u["pill_all"],
            u["pill_stagnant"],
            u["pill_dead"],
            u["pill_seasonal"],
            u["pill_stockout"],
            u["pill_incoming"],
            u["search_placeholder"],
            u["brand_options"],
            u["category_options"],
            u["sort_options"],
            u["restore_snoozed"],
            u["th_product"],
            u["th_stock"],
            u["th_runway"],
            u["th_risk"],
            u["th_cause"],
            u["th_action"],
            u["footer_runway_lbl"],
            u["footer_oos"],
            u["footer_frozen"],
            u["footer_slow"],
            u["footer_incoming"],
            u["drawer_snooze_btn"],
            u["snooze_title"],
            u["snooze_days_label"],
            u["snooze_days_options"],
            u["snooze_reason_label"],
            u["snooze_reason_placeholder"],
            u["btn_cancel_snooze"],
            u["btn_confirm_snooze"],
            u["threshold_title"],
            u["threshold_subtitle"],
            u["threshold_lt_label"],
            u["threshold_buffer_label"],
            u["threshold_buffer_val"],
            u["threshold_rule_title"],
            u["threshold_rule_body"],
            u["btn_close"],
            u["btn_save_threshold"],
        )

    @app.callback(
        Output("store-m2-filter", "data"),
        Input("m2-kpi-stagnant", "n_clicks"),
        Input("m2-kpi-dead", "n_clicks"),
        Input("m2-kpi-seasonal", "n_clicks"),
        Input("m2-kpi-stockout", "n_clicks"),
        Input("m2-pill-all", "n_clicks"),
        Input("m2-pill-stagnant", "n_clicks"),
        Input("m2-pill-dead", "n_clicks"),
        Input("m2-pill-seasonal", "n_clicks"),
        Input("m2-pill-stockout", "n_clicks"),
        Input("m2-pill-incoming", "n_clicks"),
        prevent_initial_call=True,
    )
    def on_m2_filter_select(*_args):
        trig = dash.ctx.triggered_id or ""
        for k in ("all", "stagnant", "dead", "seasonal", "stockout", "incoming"):
            if trig.endswith(f"-{k}"):
                return k
        return "all"

    @app.callback(
        Output("store-m2-pareto", "data"),
        Input("btn-m2-pareto-filter", "n_clicks"),
        Input("btn-m2-pareto-card", "n_clicks"),
        State("store-m2-pareto", "data"),
        prevent_initial_call=True,
    )
    def on_m2_pareto_toggle(_b1, _b2, current):
        return not bool(current)

    @app.callback(
        Output("m2-kpi-section", "children"),
        Output("m2-alerts-table-body", "children"),
        Output("m2-capital-chart", "figure"),
        Output("m2-pill-all", "className"),
        Output("m2-pill-stagnant", "className"),
        Output("m2-pill-dead", "className"),
        Output("m2-pill-seasonal", "className"),
        Output("m2-pill-stockout", "className"),
        Output("m2-pill-incoming", "className"),
        Output("m2HeaderAlertCountBadge", "children"),
        Output("btn-m2-pareto-filter", "children"),
        Output("m2LeadTimeDisplay", "children"),
        Output("m2ParetoCardText", "children"),
        Output("btn-m2-pareto-card", "children"),
        Output("m2FooterParetoText", "children"),
        Input("store-m2-filter", "data"),
        Input("m2-search-input", "value"),
        Input("m2BrandSelect", "value"),
        Input("m2CategorySelect", "value"),
        Input("m2SortSelect", "value"),
        Input("store-m2-pareto", "data"),
        Input("store-m2-lead-time", "data"),
        Input("store-role", "data"),
        Input("store-refresh-tick", "data"),
        Input("store-lang", "data"),
        prevent_initial_call=False,
    )
    def on_m2_refresh(filter_key, search, brand_val, cat_val, sort_val, pareto_only, lt_val, role, _tick, lang):
        ws = render_m2_workspace(
            services,
            filter_key=filter_key or "all",
            search=search or "",
            brand_filter=brand_val or "ALL",
            category_filter=cat_val or "ALL",
            sort_by=sort_val or "urgent",
            pareto_only=bool(pareto_only),
            lead_time_override=lt_val,
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )
        pc = ws["pill_classes"]
        return (
            ws["kpi_cards"],
            ws["table_rows"],
            ws["capital_fig"],
            pc["all"],
            pc["stagnant"],
            pc["dead"],
            pc["seasonal"],
            pc["stockout"],
            pc["incoming"],
            ws["header_alert_badge"],
            ws["pareto_filter_btn_text"],
            ws["lead_time_display"],
            ws["pareto_card_children"],
            ws["pareto_card_btn_text"],
            ws["footer_pareto_text"],
        )

    @app.callback(
        Output("m2DecisionDrawer", "className"),
        Output("m2DrawerBackdrop", "style"),
        Output("store-m2-drawer-sku", "data"),
        Output("store-m2-drawer-target", "data"),
        Output("m2DrawerTypeBadge", "children"),
        Output("m2DrawerProductName", "children"),
        Output("m2DrawerMeta", "children"),
        Output("m2DrawerBodyContent", "children"),
        Output("btn-m2-drawer-primary", "children"),
        Input({"type": "m2-open-drawer", "sku": ALL, "kind": ALL}, "n_clicks"),
        Input("btn-close-m2-drawer", "n_clicks"),
        Input("m2DrawerBackdrop", "n_clicks"),
        Input("store-role", "data"),
        Input("store-lang", "data"),
        State("store-m2-drawer-sku", "data"),
        prevent_initial_call=True,
    )
    def on_m2_drawer(_clicks, _close_btn, _backdrop, role, lang, current_sku):
        trig = dash.ctx.triggered_id
        closed_cls = "fixed top-0 right-0 h-full w-[460px] max-w-full bg-white shadow-2xl border-l border-slate-200 z-50 transform translate-x-full transition-transform duration-200 flex flex-col justify-between"
        open_cls = "fixed top-0 right-0 h-full w-[460px] max-w-full bg-white shadow-2xl border-l border-slate-200 z-50 transform translate-x-0 transition-transform duration-200 flex flex-col justify-between"

        if trig in ("btn-close-m2-drawer", "m2DrawerBackdrop"):
            return closed_cls, {"display": "none"}, None, dash.no_update, *[dash.no_update] * 5

        sku = None
        if isinstance(trig, dict) and trig.get("type") == "m2-open-drawer":
            if not (dash.ctx.triggered and dash.ctx.triggered[0]["value"]):
                return tuple([dash.no_update] * 9)
            sku = trig["sku"]
        elif trig in ("store-role", "store-lang") and current_sku:
            sku = current_sku
        else:
            return tuple([dash.no_update] * 9)

        info = build_m2_drawer_body(sku, services, role=role or "ROLE_OWNER", lang=lang or DEFAULT_LANG)
        return open_cls, {"display": "block"}, sku, info["target_module"], info["badge"], info["name"], info["meta"], info["body"], info["cta_label"]

    @app.callback(
        Output("snoozeModal", "style"),
        Output("store-m2-snooze-sku", "data"),
        Output("snoozeTargetTitle", "children"),
        Output("m2-snooze-error", "children"),
        Output("store-refresh-tick", "data", allow_duplicate=True),
        Output("store-toast", "data", allow_duplicate=True),
        Input("btn-m2-drawer-snooze", "n_clicks"),
        Input({"type": "m2-row-snooze", "sku": ALL, "kind": ALL}, "n_clicks"),
        Input("btn-close-snooze-modal", "n_clicks"),
        Input("btn-cancel-snooze-modal", "n_clicks"),
        Input("btn-confirm-m2-snooze", "n_clicks"),
        State("store-m2-drawer-sku", "data"),
        State("store-m2-snooze-sku", "data"),
        State("m2-snooze-days", "value"),
        State("m2-snooze-reason", "value"),
        State("store-role", "data"),
        State("store-refresh-tick", "data"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_m2_snooze_modal(_open, _row_clicks, _c1, _c2, _confirm, drawer_sku, snooze_sku, days, reason, role, tick, lang):
        trig = dash.ctx.triggered_id
        norm_lang = normalize_lang(lang)
        if trig == "btn-m2-drawer-snooze":
            target_sku = drawer_sku or "TV-LG-55C3"
            return {"display": "flex"}, target_sku, t("m2.modals.snooze_target_prefix", norm_lang, sku=target_sku), "", dash.no_update, dash.no_update
        if isinstance(trig, dict) and trig.get("type") == "m2-row-snooze":
            if not (dash.ctx.triggered and dash.ctx.triggered[0]["value"]):
                return tuple([dash.no_update] * 6)
            target_sku = trig["sku"]
            return {"display": "flex"}, target_sku, t("m2.modals.snooze_target_prefix", norm_lang, sku=target_sku), "", dash.no_update, dash.no_update
        if trig in ("btn-close-snooze-modal", "btn-cancel-snooze-modal"):
            return {"display": "none"}, None, dash.no_update, "", dash.no_update, dash.no_update
        if trig == "btn-confirm-m2-snooze":
            res = submit_m2_snooze(
                snooze_sku or drawer_sku or "TV-LG-55C3",
                days,
                reason,
                services,
                role=role or "ROLE_OWNER",
                lang=norm_lang,
            )
            if not res["success"]:
                return {"display": "flex"}, snooze_sku, dash.no_update, f"[{res.get('error_code')}] {res['error']}", dash.no_update, dash.no_update
            return (
                {"display": "none"},
                None,
                dash.no_update,
                "",
                int(tick or 0) + 1,
                {"open": True, "message": res["message"], "kind": "success"},
            )
        return tuple([dash.no_update] * 6)

    @app.callback(
        Output("m2ThresholdModal", "style"),
        Output("store-m2-lead-time", "data"),
        Input("btn-open-m2-threshold", "n_clicks"),
        Input("btn-close-m2-threshold", "n_clicks"),
        Input("btn-cancel-m2-threshold", "n_clicks"),
        Input("btn-save-m2-threshold", "n_clicks"),
        Input("store-quick-action", "data"),
        State("m2LeadTimeInput", "value"),
        prevent_initial_call=True,
    )
    def on_m2_threshold_modal(_open, _c1, _c2, _save, quick_action, lt_input):
        trig = dash.ctx.triggered_id
        if trig == "btn-open-m2-threshold" or (trig == "store-quick-action" and quick_action == "OPEN_M2_THRESHOLD_MODAL"):
            return {"display": "flex"}, dash.no_update
        if trig in ("btn-close-m2-threshold", "btn-cancel-m2-threshold"):
            return {"display": "none"}, dash.no_update
        if trig == "btn-save-m2-threshold":
            lt = max(1, int(lt_input or 4))
            return {"display": "none"}, lt
        return dash.no_update, dash.no_update

    @app.callback(
        Output("store-active-tab", "data", allow_duplicate=True),
        Output("store-selected-sku", "data", allow_duplicate=True),
        Input({"type": "m2-goto-m3", "sku": ALL, "kind": ALL}, "n_clicks"),
        Input({"type": "m2-goto-m4", "sku": ALL, "kind": ALL}, "n_clicks"),
        Input("btn-m2-drawer-primary", "n_clicks"),
        State("store-m2-drawer-sku", "data"),
        State("store-m2-drawer-target", "data"),
        prevent_initial_call=True,
    )
    def on_m2_cross_navigate(_m3, _m4, _drawer_cta, drawer_sku, drawer_target):
        trig = dash.ctx.triggered_id
        if isinstance(trig, dict):
            if not (dash.ctx.triggered and dash.ctx.triggered[0]["value"]):
                return dash.no_update, dash.no_update
            if trig.get("type") == "m2-goto-m3":
                return "m3", trig["sku"]
            if trig.get("type") == "m2-goto-m4":
                return "m4", trig["sku"]
        if trig == "btn-m2-drawer-primary" and drawer_sku:
            return drawer_target or "m3", drawer_sku
        return dash.no_update, dash.no_update

    @app.callback(
        Output("m2-download-csv", "data"),
        Input("btn-m2-export-csv", "n_clicks"),
        State("store-role", "data"),
        prevent_initial_call=True,
    )
    def on_m2_export_csv(_n, role):
        df = services["alert"].get_slow_moving_alerts(role=role or "ROLE_OWNER", include_snoozed=False)
        return dcc.send_data_frame(df.to_csv, "stock_sense_can_xu_ly_hom_nay.csv", index=False, encoding="utf-8-sig")

    @app.callback(
        Output("store-refresh-tick", "data", allow_duplicate=True),
        Output("store-toast", "data", allow_duplicate=True),
        Input("btn-m2-restore-snoozed", "n_clicks"),
        State("store-refresh-tick", "data"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_m2_restore_snoozed(_n, tick, lang):
        conn = services["alert"]._get_connection()
        conn.execute("UPDATE SYS_ALERT_SNOOZE_LOG SET is_active = 0;")
        conn.commit()
        conn.close()
        return int(tick or 0) + 1, {"open": True, "message": t("m2.toast.restored_snoozed", normalize_lang(lang)), "kind": "success"}
