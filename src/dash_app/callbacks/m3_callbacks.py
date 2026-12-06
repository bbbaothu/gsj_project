"""
Callbacks Module 03 (Parity V2): Khớp 100% Ảnh 2 —
Inline Cashflow Bar trên PA1-PA4 (bỏ m3-tactic-chart), Simulator Presets, Price Ruler,
Radar Giả lập mất mạng (ERR_CLR_003), Sync Giá Gợi ý & Nhận định chiến lược từ Hệ thống.
"""
from typing import Any, Dict, List, Optional, Tuple
import dash
from dash import ALL, Input, Output, State, html

from src.dash_app.components.layout_shell import (
    format_vnd_compact,
    get_brand_badge_class,
    get_short_product_name,
)
from src.utils.i18n import (
    DEFAULT_LANG,
    format_currency_vnd,
    normalize_lang,
    t,
    t_category,
    t_competitor,
    t_product_name,
    t_promo,
    t_status,
)


def _format_tr(
    val: Optional[float],
    role: str = "ROLE_OWNER",
    signed: bool = False,
    lang: str = DEFAULT_LANG,
) -> str:
    norm_lang = normalize_lang(lang)
    if role == "ROLE_SALES" or val is None:
        return t("common.masked_currency", norm_lang)
    n = float(val)
    prefix = "+" if (signed and n > 0) else ("-" if n < 0 else "")
    if norm_lang == "en":
        return f"{prefix}{abs(n) / 1e6:,.2f}M VND"
    return f"{prefix}{abs(n) / 1e6:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " tr"


def _localize_tactic(tac: Dict[str, Any], category_group: str, lang: str) -> Tuple[str, str]:
    code = tac.get("tactic_code", "")
    cat_low = (category_group or "").lower()
    if code == "PA1":
        return t("m3.tactics.pa1_title", lang), t("m3.tactics.pa1_note", lang)
    if code == "PA2":
        if "tivi" in cat_low:
            note_key = "m3.tactics.pa2_note_tv"
        elif "điều hòa" in cat_low:
            note_key = "m3.tactics.pa2_note_ac"
        else:
            note_key = "m3.tactics.pa2_note_other"
        return t("m3.tactics.pa2_title", lang), t(note_key, lang)
    if code == "PA3":
        return t("m3.tactics.pa3_title", lang), t("m3.tactics.pa3_note", lang)
    if code == "PA4":
        return t("m3.tactics.pa4_title", lang), t("m3.tactics.pa4_note", lang)
    return str(tac.get("title", "")), str(tac.get("note", ""))


def _build_tag_promo_note(category_group: str, lang: str) -> str:
    cat_low = (category_group or "").lower()
    if "tivi" in cat_low:
        return t("m3.modals.tag_promo_tv", lang)
    if "điều hòa" in cat_low:
        return t("m3.modals.tag_promo_ac", lang)
    return t("m3.modals.tag_promo_other", lang)


def _build_strategic_insight(
    cand: Dict[str, Any],
    best_tactic: Dict[str, Any],
    role: str,
    lang: str = DEFAULT_LANG,
) -> html.Div:
    """Sinh nhận định chiến lược từ hệ thống theo đặc thù từng ngành hàng và mặt hàng."""
    norm_lang = normalize_lang(lang)
    cat = (cand.get("category_group") or "").lower()
    p_name = get_short_product_name(cand["product_name"], cand["product_code"], lang=norm_lang)
    roi = 0.0
    if role != "ROLE_SALES" and cand.get("cost_price") and best_tactic.get("clearance_price"):
        rev = float(best_tactic["clearance_price"])
        prof = float(best_tactic["unit_profit"])
        roi = round((prof / rev) * 100, 1) if rev > 0 else 0.0
    if role == "ROLE_SALES":
        prof_txt = t("m3.insight.prof_masked", norm_lang)
    else:
        prof_txt = t(
            "m3.insight.prof_owner",
            norm_lang,
            roi=f"{roi:.1f}",
            total=format_vnd_compact(best_tactic["total_profit"], role, lang=norm_lang),
        )

    if "tivi" in cat:
        prefix_key, strong_key, suffix_key = "m3.insight.tv_prefix", "m3.insight.tv_strong", "m3.insight.tv_suffix"
    elif "điều hòa" in cat:
        prefix_key, strong_key, suffix_key = "m3.insight.ac_prefix", "m3.insight.ac_strong", "m3.insight.ac_suffix"
    elif "tủ lạnh" in cat:
        prefix_key, strong_key, suffix_key = "m3.insight.fridge_prefix", "m3.insight.fridge_strong", "m3.insight.fridge_suffix"
    else:
        prefix_key, strong_key, suffix_key = "m3.insight.other_prefix", "m3.insight.other_strong", "m3.insight.other_suffix"

    insight_body = [
        t(prefix_key, norm_lang, name=p_name),
        html.Strong(t(strong_key, norm_lang), className="text-slate-900"),
        t(suffix_key, norm_lang, prof=prof_txt),
    ]

    return html.Div(
        [
            html.Div(
                html.I(className="ph-fill ph-lightbulb text-indigo-600 text-base"),
                className="w-8 h-8 rounded-lg bg-indigo-50 border border-indigo-100 flex items-center justify-center shrink-0",
            ),
            html.Div(
                [
                    html.Div(t("m3.insight.title", norm_lang), className="text-xs font-bold text-slate-900"),
                    html.P(insight_body, className="text-xs text-slate-600 leading-relaxed mt-1"),
                ],
                className="min-w-0",
            ),
        ],
        className="flex items-start gap-3",
    )


def build_m3_static_i18n_updates(lang: str = DEFAULT_LANG) -> Tuple[Any, ...]:
    """Trả về tuple giá trị i18n cho toàn bộ nhãn tĩnh của Module 03 & 2 Modals."""
    norm_lang = normalize_lang(lang)
    return (
        # Header (6)
        t("m3.header.title", norm_lang),
        t("m3.header.candidates_badge", norm_lang),
        t("m3.header.region_prefix", norm_lang),
        t("m3.header.region_value", norm_lang),
        t("m3.header.btn_refresh_radar", norm_lang),
        t("m3.header.btn_open_tag", norm_lang),
        # 4 KPI Cards (17)
        t("m3.kpis.recovery_title", norm_lang),
        t("m3.kpis.recovery_badge", norm_lang),
        t("m3.kpis.recovery_footer_1", norm_lang),
        t("m3.kpis.recovery_footer_2", norm_lang),
        t("m3.kpis.profit_title", norm_lang),
        t("m3.kpis.profit_sub", norm_lang),
        t("m3.kpis.profit_footer_1", norm_lang),
        t("m3.kpis.profit_footer_2", norm_lang),
        t("m3.kpis.edge_title", norm_lang),
        t("m3.kpis.edge_badge", norm_lang),
        t("m3.kpis.pai_sub", norm_lang),
        t("m3.kpis.edge_footer_1", norm_lang),
        t("m3.kpis.edge_footer_2", norm_lang),
        t("m3.kpis.camp_title", norm_lang),
        t("m3.kpis.camp_badge", norm_lang),
        t("m3.kpis.camp_footer_1", norm_lang),
        t("m3.kpis.camp_footer_2", norm_lang),
        # Selector (2)
        t("m3.selector.title", norm_lang),
        t("m3.selector.hint", norm_lang),
        # Tactics & Banners (5)
        t("m3.tactics.section_title", norm_lang),
        t("m3.tactics.legend_recovery", norm_lang),
        t("m3.tactics.legend_profit", norm_lang),
        t("m3.banners.sales_lock", norm_lang),
        t("m3.banners.cap_protect", norm_lang),
        # Simulator (15)
        t("m3.simulator.title", norm_lang),
        t("m3.simulator.preset_default", norm_lang),
        t("m3.simulator.preset_match", norm_lang),
        t("m3.simulator.preset_cutloss", norm_lang),
        t("m3.simulator.unit_price_lbl", norm_lang),
        t("m3.simulator.marker_cutloss", norm_lang),
        t("m3.simulator.marker_cost", norm_lang),
        t("m3.simulator.marker_floor", norm_lang),
        t("m3.simulator.marker_ny", norm_lang),
        t("m3.simulator.qty_lbl", norm_lang),
        t("m3.simulator.box_rev_title", norm_lang),
        t("m3.simulator.box_cap_title", norm_lang),
        t("m3.simulator.box_promo_title", norm_lang),
        t("m3.simulator.box_profit_title", norm_lang),
        t("m3.simulator.btn_approve", norm_lang),
        # Radar (9)
        t("m3.radar.title", norm_lang),
        t("m3.radar.subtitle", norm_lang),
        t("m3.radar.btn_offline", norm_lang),
        t("m3.radar.time_badge", norm_lang),
        t("m3.banners.err003_offline", norm_lang),
        t("m3.radar.suggested_title", norm_lang),
        t("m3.radar.vs_dmx_lbl", norm_lang),
        t("m3.radar.vs_online_lbl", norm_lang),
        t("m3.radar.btn_tag", norm_lang),
        # Modals (12)
        t("m3.modals.tag_modal_title", norm_lang),
        t("m3.modals.tag_banner", norm_lang),
        t("m3.modals.tag_old_price_lbl", norm_lang),
        t("m3.modals.tag_new_price_lbl", norm_lang),
        t("m3.modals.tag_store_footer", norm_lang),
        t("m3.modals.tag_scan_qr", norm_lang),
        t("m3.modals.tag_print_qty", norm_lang),
        t("common.close", norm_lang),
        t("m3.modals.tag_btn_print", norm_lang),
        t("m3.modals.camp_modal_title", norm_lang),
        t("m3.modals.camp_modal_footer", norm_lang),
        t("common.close", norm_lang),
    )


def render_m3_workspace(
    services: Dict[str, Any],
    sku: str = "TV-LG-55C3",
    tactic_code: str = "PA2",
    target_qty: int = 10,
    extra_disc: float = 0.0,
    price_override: Optional[float] = None,
    offline_mode: bool = False,
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Chuẩn bị toàn bộ trạng thái 4 SKU cards, 4 Kịch bản kèm inline bar, Simulator, Radar & Price Ruler."""
    norm_lang = normalize_lang(lang)
    clr_svc = services["clearance"]
    kpis = clr_svc.get_clearance_kpis(role=role)
    candidates = clr_svc.get_clearance_candidates(role="ROLE_OWNER")[:4]
    cand_skus = [c["product_code"] for c in candidates]
    active_sku = sku if sku in cand_skus else (cand_skus[0] if cand_skus else "TV-LG-55C3")
    active_cand = next((c for c in candidates if c["product_code"] == active_sku), candidates[0])

    # Lấy max_stock & cost_price thực tế cho ruler/header
    conn = clr_svc._get_connection()
    prod_row = conn.execute(
        "SELECT max_stock, map_price, sale_price, cost_price, stock_on_hand FROM DIM_PRODUCTS WHERE product_code = ?;",
        (active_sku,),
    ).fetchone()
    conn.close()
    max_stock = int(prod_row["max_stock"]) if prod_row else max(1, active_cand["soh"] - active_cand["target_qty"])
    map_price = float(prod_row["map_price"] or 0.0) if prod_row else 0.0
    sale_price = float(active_cand["sale_price"])
    cost_price = float(active_cand["cost_price"])

    effective_qty = max(1, min(int(target_qty or active_cand["target_qty"]), active_cand["soh"]))
    keep_qty = max(0, active_cand["soh"] - effective_qty)
    tactics = clr_svc.generate_4_tactics(active_sku, target_qty=effective_qty)
    chosen_tactic = next((tac for tac in tactics if tac["tactic_code"] == tactic_code), tactics[1])

    if price_override is not None:
        eff_price = float(price_override)
        promo_unit = float(chosen_tactic["promo_cost_per_unit"])
        exp_rev = float(eff_price * effective_qty)
        rec_cap = float(cost_price * effective_qty)
        tot_promo = float(promo_unit * effective_qty)
        net_prof = exp_rev - rec_cap - tot_promo
        roi_pct = round((net_prof / rec_cap) * 100, 1) if rec_cap > 0 else 0.0
        sim = {
            "product_code": active_sku,
            "tactic_code": chosen_tactic["tactic_code"],
            "target_qty": effective_qty,
            "effective_unit_price": eff_price,
            "expected_revenue": exp_rev,
            "recovered_capital": None if role == "ROLE_SALES" else rec_cap,
            "total_promo_cost": None if role == "ROLE_SALES" else tot_promo,
            "net_gross_profit": None if role == "ROLE_SALES" else net_prof,
            "roi_pct": None if role == "ROLE_SALES" else roi_pct,
            "is_loss": net_prof < 0,
        }
    else:
        sim = clr_svc.simulate_financials(
            active_sku,
            tactic_code,
            target_qty=effective_qty,
            extra_discount_pct=float(extra_disc or 0.0),
            role=role,
        )

    radar = clr_svc.get_market_price_radar(active_sku, role=role)
    if offline_mode:
        radar["competitors"] = [
            {
                "competitor_name": "Siêu thị Điện máy chuẩn (Tham chiếu nội bộ)",
                "competitor_price": sale_price,
                "promo_note": t("m3.radar.offline_promo", norm_lang),
                "crawled_at": "Offline",
            }
        ]
        radar["online_min_price"] = sale_price
        radar["avg_market_price"] = sale_price

    # 1. 4 Thẻ sản phẩm ứng viên
    sku_cards: List[Any] = []
    for c in candidates:
        is_sel = c["product_code"] == active_sku
        b_cls = get_brand_badge_class(c.get("brand"))
        cls = (
            "p-3 rounded-xl border-2 border-slate-900 bg-indigo-50/30 shadow-sm cursor-pointer transition-all text-left w-full"
            if is_sel
            else "p-3 rounded-xl border border-slate-200 bg-white hover:border-slate-300 cursor-pointer transition-all text-left w-full"
        )
        disp_cat = t_category(c["category_group"], lang=norm_lang, short=True)
        disp_name = t_product_name(c["product_code"], c["product_name"], lang=norm_lang)
        sku_cards.append(
            html.Button(
                id={"type": "m3-select-sku", "sku": c["product_code"]},
                n_clicks=0,
                className=cls,
                children=[
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(disp_cat, className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-bold text-[10px]"),
                                    html.Span(c.get("brand") or "", className=f"px-1.5 py-0.5 rounded border font-semibold text-[10px] {b_cls}"),
                                ],
                                className="flex items-center gap-1",
                            ),
                            html.Span(
                                t("m3.selector.selected_badge", norm_lang)
                                if is_sel
                                else t("m3.selector.soh_badge", norm_lang, soh=c["soh"]),
                                className=f"text-[10px] font-bold {'text-indigo-700' if is_sel else 'text-slate-400'}",
                            ),
                        ],
                        className="flex items-center justify-between mb-1.5 gap-1",
                    ),
                    html.Div(c["product_code"], className="font-code text-[11px] text-slate-500"),
                    html.Div(disp_name, className="text-xs font-bold text-slate-900 truncate mt-0.5"),
                    html.Div(
                        [
                            html.Span(
                                t("m3.selector.target_clear", norm_lang, qty=c["target_qty"]),
                                className="text-rose-600 font-semibold",
                            ),
                            html.Span(
                                t(
                                    "m3.selector.cost_label",
                                    norm_lang,
                                    cost=format_vnd_compact(c["cost_price"], role, lang=norm_lang),
                                ),
                                className="text-slate-600 cost-val font-code",
                            ),
                        ],
                        className="flex items-center justify-between text-[11px] mt-2 pt-2 border-t border-slate-100 gap-1",
                    ),
                ],
            )
        )

    # 2. 4 Thẻ Phương án PA1-PA4 tích hợp Thanh so sánh dòng tiền (Bỏ graph riêng)
    is_sales = role == "ROLE_SALES"
    tactic_cards: List[Any] = []
    for tac in tactics:
        is_t_sel = tac["tactic_code"] == chosen_tactic["tactic_code"]
        border_cls = "border-2 border-slate-900 bg-white shadow-xs" if is_t_sel else "border border-slate-200 bg-white hover:border-slate-300"

        badges: List[Any] = []
        if tac["is_recommended"]:
            badges.append(
                html.Span(
                    t("m3.tactics.badge_optimal", norm_lang),
                    className="px-2 py-0.5 rounded bg-emerald-600 text-white text-[10px] font-bold tracking-wide",
                )
            )
        if tac["map_violation"]:
            badges.append(
                html.Span(
                    t("m3.tactics.badge_map_violation", norm_lang),
                    className="px-1.5 py-0.5 rounded bg-rose-100 text-rose-700 text-[10px] font-bold",
                )
            )

        unit_prof = float(tac["unit_profit"])
        tot_prof = float(tac["total_profit"])
        tot_rev = max(1.0, float(tac["total_revenue"]))
        tot_cap = float(cost_price * effective_qty)
        margin_pct = round((tot_prof / tot_rev) * 100, 1)

        if is_sales:
            cap_w = 82.0
            prof_w = 18.0
            unit_prof_str = "******"
            tot_prof_str = "******"
            prof_cls = "text-slate-500"
        else:
            denom = max(tot_rev, tot_cap + max(0.0, tot_prof))
            cap_w = round(min(94.0, (tot_cap / denom) * 100.0), 1)
            prof_w = round(max(4.0, min(100.0 - cap_w, (max(0.0, tot_prof) / denom) * 100.0)), 1)
            unit_prof_str = t(
                "m3.tactics.unit_profit_val",
                norm_lang,
                val=_format_tr(unit_prof, role, signed=True, lang=norm_lang),
            )
            tot_prof_str = f"{_format_tr(tot_prof, role, signed=True, lang=norm_lang)} ({margin_pct:.1f}%)"
            prof_cls = "text-emerald-700" if tot_prof >= 0 else "text-rose-600"

        km_str = (
            t("m3.tactics.promo_zero", norm_lang)
            if tac["promo_cost_per_unit"] == 0
            else t("m3.tactics.promo_k", norm_lang, k=int(tac["promo_cost_per_unit"] / 1000))
        )
        bar_prof_cls = "bg-emerald-500 h-full" if tot_prof >= 0 else "bg-rose-500 h-full"
        t_title, t_note = _localize_tactic(tac, active_cand.get("category_group", ""), norm_lang)

        radio_dot = html.Span(
            html.Span(className="w-2 h-2 rounded-full bg-slate-900") if is_t_sel else None,
            className=(
                "w-4 h-4 rounded-full border-2 border-slate-900 flex items-center justify-center shrink-0 mt-0.5"
                if is_t_sel
                else "w-4 h-4 rounded-full border-2 border-slate-300 flex items-center justify-center shrink-0 mt-0.5"
            ),
        )

        tactic_cards.append(
            html.Button(
                id={"type": "m3-select-tactic", "code": tac["tactic_code"]},
                n_clicks=0,
                className=f"w-full text-left px-3.5 py-2.5 rounded-xl transition-all cursor-pointer flex items-center justify-between gap-3 {border_cls}",
                children=[
                    # Trái: Radio + Tiêu đề + Mô tả
                    html.Div(
                        [
                            radio_dot,
                            html.Div(
                                [
                                    html.Div([html.Span(t_title, className="text-xs font-bold text-slate-900 mr-1.5"), *badges], className="flex items-center flex-wrap gap-1"),
                                    html.Div(t_note, className="text-[11px] text-slate-500 mt-0.5 leading-snug"),
                                ],
                                className="min-w-0",
                            ),
                        ],
                        className="flex items-start gap-2.5 flex-1 min-w-0",
                    ),
                    # Giữa-phải: Giá xả + Chi phí KM
                    html.Div(
                        [
                            html.Div(
                                t("m3.tactics.price_prefix", norm_lang, price=_format_tr(tac["clearance_price"], "ROLE_OWNER", lang=norm_lang)),
                                className="font-code text-xs font-bold text-slate-900 whitespace-nowrap",
                            ),
                            html.Div(
                                [t("m3.tactics.promo_prefix", norm_lang), html.Span(km_str, className="text-rose-600 font-semibold")],
                                className="text-[11px] text-slate-500 mt-0.5 whitespace-nowrap",
                            ),
                        ],
                        className="text-right shrink-0",
                    ),
                    # Phải: Lãi 1 máy + Tổng lãi + Inline Bar Vốn thu hồi vs Lãi gộp ròng
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(t("m3.tactics.unit_profit_lbl", norm_lang), className="text-[10px] text-slate-500"),
                                    html.Span(unit_prof_str, className=f"text-[11px] font-bold font-code cost-val {prof_cls}"),
                                ],
                                className="flex items-center justify-between gap-2 whitespace-nowrap",
                            ),
                            html.Div(
                                [
                                    html.Span(t("m3.tactics.total_profit_lbl", norm_lang), className="text-[10px] text-slate-500"),
                                    html.Span(tot_prof_str, className=f"text-[11px] font-bold font-code cost-val {prof_cls}"),
                                ],
                                className="flex items-center justify-between gap-2 whitespace-nowrap mb-1",
                            ),
                            html.Div(
                                [
                                    html.Div(className="bg-slate-800 h-full", style={"width": f"{cap_w}%"}),
                                    html.Div(className=bar_prof_cls, style={"width": f"{prof_w}%"}),
                                ],
                                className="w-full h-1.5 rounded-full bg-slate-100 overflow-hidden flex",
                            ),
                        ],
                        className="w-44 sm:w-52 shrink-0 pl-2 border-l border-slate-100",
                    ),
                ],
            )
        )

    # 3. Các dòng Đối thủ Radar + Thang định vị giá & Sàn vốn + Giá gợi ý Hero
    dot_colors = ["bg-blue-600", "bg-rose-600", "bg-amber-500"]
    comp_rows: List[Any] = []
    sug_price = float(radar["suggested_price"])
    for idx, c in enumerate(radar["competitors"]):
        diff = float(c["competitor_price"]) - sug_price
        dot_cls = dot_colors[idx % len(dot_colors)]
        if diff >= 0:
            diff_label = t(
                "m3.radar.diff_higher",
                norm_lang,
                amount=format_vnd_compact(diff, "ROLE_OWNER", lang=norm_lang),
            )
            diff_cls = "text-[11px] font-semibold text-emerald-700"
        else:
            diff_label = t(
                "m3.radar.diff_lower",
                norm_lang,
                amount=format_vnd_compact(abs(diff), "ROLE_OWNER", lang=norm_lang),
            )
            diff_cls = "text-[11px] font-semibold text-rose-600"

        comp_name = t_competitor(c["competitor_name"], lang=norm_lang)
        promo_note = (
            t_promo(c["promo_note"], lang=norm_lang)
            if c.get("promo_note")
            else t("m3.radar.default_promo", norm_lang)
        )
        comp_price_str = format_currency_vnd(c["competitor_price"], "ROLE_OWNER", lang=norm_lang, compact=False)
        comp_rows.append(
            html.Div(
                [
                    html.Div(
                        [
                            html.Span(className=f"w-2 h-2 rounded-full shrink-0 mt-1.5 {dot_cls}"),
                            html.Div(
                                [
                                    html.Div(comp_name, className="text-xs font-bold text-slate-900"),
                                    html.Div(promo_note, className="text-[11px] text-slate-500"),
                                ]
                            ),
                        ],
                        className="flex items-start gap-2.5",
                    ),
                    html.Div(
                        [
                            html.Div(comp_price_str, className="font-code text-xs font-bold text-slate-900"),
                            html.Div(diff_label, className=diff_cls),
                        ],
                        className="text-right shrink-0",
                    ),
                ],
                className="p-2.5 rounded-xl bg-slate-50/70 border border-slate-200/80 flex items-center justify-between gap-2",
            )
        )

    online_min = float(radar["online_min_price"])
    top_comp = max([float(c["competitor_price"]) for c in radar["competitors"]] + [sale_price])
    unit_headroom = round(sug_price - cost_price, 0)
    unit_margin_pct = round((unit_headroom / sug_price) * 100, 1) if sug_price > 0 else 0.0
    min_axis = min(cost_price * 0.94, sug_price * 0.95)
    max_axis = max(top_comp, sug_price * 1.05, cost_price + 1)
    sug_marker_pct = round(max(12.0, min(82.0, ((sug_price - min_axis) / (max_axis - min_axis)) * 100.0)), 1)

    ruler_widget = [
        html.Div(
            [
                html.Span(t("m3.radar.ruler_title", norm_lang), className="text-xs font-semibold text-slate-700"),
                html.Span(
                    t("m3.radar.ruler_masked", norm_lang)
                    if is_sales
                    else t(
                        "m3.radar.ruler_headroom",
                        norm_lang,
                        amount=_format_tr(unit_headroom, role, lang=norm_lang),
                    ),
                    className="text-xs font-bold text-emerald-700 cost-val font-code",
                ),
            ],
            className="flex items-center justify-between mb-2 gap-2 flex-wrap",
        ),
        html.Div(
            [
                html.Div(className="bg-rose-200 h-full", style={"width": "32%"}),
                html.Div(className="bg-emerald-200 h-full", style={"width": "43%"}),
                html.Div(className="bg-slate-200 h-full", style={"width": "25%"}),
                html.Div(
                    className="absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-emerald-600 border-2 border-white shadow",
                    style={"left": f"{sug_marker_pct}%"},
                ),
            ],
            className="relative w-full h-2 rounded-full overflow-hidden flex bg-slate-100 mb-2",
        ),
        html.Div(
            [
                html.Span(
                    t("m3.radar.ruler_cost", norm_lang, val=_format_tr(cost_price, role, lang=norm_lang)),
                    className="text-[10px] font-bold text-rose-700 cost-val font-code",
                ),
                html.Span(
                    t("m3.radar.ruler_suggested", norm_lang, val=_format_tr(sug_price, "ROLE_OWNER", lang=norm_lang)),
                    className="text-[10px] font-bold text-emerald-700 font-code",
                ),
                html.Span(
                    t("m3.radar.ruler_online", norm_lang, val=_format_tr(online_min, "ROLE_OWNER", lang=norm_lang)),
                    className="text-[10px] font-medium text-slate-500 font-code",
                ),
                html.Span(
                    t("m3.radar.ruler_dmx", norm_lang, val=_format_tr(top_comp, "ROLE_OWNER", lang=norm_lang)),
                    className="text-[10px] font-medium text-slate-500 font-code",
                ),
            ],
            className="grid grid-cols-2 sm:grid-cols-4 gap-1 text-center",
        ),
    ]

    tail_tag = t("m3.radar.tail_50", norm_lang) if int(round(sug_price)) % 100_000 == 50_000 else t("m3.radar.tail_90", norm_lang)
    dmx_diff = max(0.0, top_comp - sug_price)
    online_diff = max(0.0, online_min - sug_price)

    # Simulator metrics
    eff_unit = float(sim["effective_unit_price"])
    disc_pct_vs_ny = round(((sale_price - eff_unit) / sale_price) * 100.0, 1) if sale_price > 0 else 0.0
    cut_loss_5_price = round(cost_price * 0.95, -4)
    floor_price = map_price if map_price > 0 else round(cost_price * 1.08, -4)
    sim_net_prof = sim["net_gross_profit"]
    sim_margin_pct = round((float(sim_net_prof) / float(sim["expected_revenue"])) * 100, 1) if (not is_sales and sim["expected_revenue"] > 0) else 0.0

    best_rec_tactic = next((tac for tac in tactics if tac["is_recommended"]), tactics[0])
    strategic_insight = _build_strategic_insight(active_cand, best_rec_tactic, role, lang=norm_lang)

    tactic_header_sub = t(
        "m3.tactics.header_sub",
        norm_lang,
        soh=active_cand["soh"],
        qty=effective_qty,
        max_stock=max_stock,
    )
    pa_num = chosen_tactic["tactic_code"].replace("PA", "")
    tactic_label_num = t("m3.tactics.pa_prefix", norm_lang, num=pa_num)

    return {
        "active_sku": active_sku,
        "active_soh": active_cand["soh"],
        "active_target_qty": effective_qty,
        "sku_cards": sku_cards,
        "tactic_cards": tactic_cards,
        "tactic_header_sub": tactic_header_sub,
        "sim_tactic_badge": tactic_label_num,
        "legend_label": t("m3.tactics.legend_combined", norm_lang),
        "competitor_rows": comp_rows,
        "price_ruler": ruler_widget,
        "tail_badge": tail_tag,
        "radar_pai_badge": t("m3.radar.pai_badge", norm_lang, pct=radar["pai_pct"]),
        "radar_dmx_diff": t(
            "m3.radar.cheaper_than",
            norm_lang,
            amount=format_vnd_compact(dmx_diff, "ROLE_OWNER", lang=norm_lang),
        ),
        "radar_online_diff": t(
            "m3.radar.cheaper_than",
            norm_lang,
            amount=format_currency_vnd(online_diff, "ROLE_OWNER", lang=norm_lang, compact=False),
        ),
        "sync_btn_label": t(
            "m3.radar.btn_sync",
            norm_lang,
            price=_format_tr(sug_price, "ROLE_OWNER", lang=norm_lang),
        ),
        "strategic_insight": strategic_insight,
        "kpi_recovery": format_vnd_compact(kpis["expected_recovery_capital"], role, lang=norm_lang),
        "kpi_qty_sub": t(
            "m3.kpis.qty_sub",
            norm_lang,
            qty=kpis["total_target_qty"],
            skus=kpis["candidate_skus_count"],
        ),
        "kpi_profit": format_vnd_compact(kpis["expected_gross_profit"], role, lang=norm_lang),
        "kpi_roi_badge": (
            t("m3.kpis.roi_masked", norm_lang)
            if is_sales
            else t("m3.kpis.roi_badge", norm_lang, roi=kpis["roi_pct"])
        ),
        "kpi_pai_text": t("m3.kpis.pai_hero", norm_lang, pct=radar["pai_pct"]),
        "kpi_active_camp": t("m3.kpis.camp_active", norm_lang, count=kpis["active_campaigns_count"]),
        "kpi_pending_camp": t("m3.kpis.camp_pending", norm_lang, count=kpis["pending_campaigns_count"]),
        "sim_unit_price_str": t(
            "m3.simulator.unit_price_val",
            norm_lang,
            price=_format_tr(eff_price if price_override is not None else eff_unit, "ROLE_OWNER", lang=norm_lang),
        ),
        "sim_disc_badge": t("m3.simulator.disc_badge", norm_lang, pct=f"{max(0.0, disc_pct_vs_ny):.1f}"),
        "sim_markers_cutloss": _format_tr(cut_loss_5_price, role, lang=norm_lang),
        "sim_markers_cost": _format_tr(cost_price, role, lang=norm_lang),
        "sim_markers_floor": _format_tr(floor_price, "ROLE_OWNER", lang=norm_lang),
        "sim_markers_ny": _format_tr(sale_price, "ROLE_OWNER", lang=norm_lang),
        "sim_qty_ratio": t("m3.simulator.qty_ratio", norm_lang, qty=effective_qty, soh=active_cand["soh"]),
        "sim_qty_clear_lbl": t("m3.simulator.qty_clear", norm_lang, qty=effective_qty),
        "sim_qty_keep_lbl": t("m3.simulator.qty_keep", norm_lang, keep=keep_qty),
        "sim_revenue": _format_tr(sim["expected_revenue"], "ROLE_OWNER", lang=norm_lang),
        "sim_rev_sub": t(
            "m3.simulator.box_rev_sub",
            norm_lang,
            qty=effective_qty,
            price=_format_tr(eff_unit, "ROLE_OWNER", lang=norm_lang),
        ),
        "sim_capital": _format_tr(sim["recovered_capital"], role, lang=norm_lang),
        "sim_cap_sub": (
            t("m3.simulator.masked_sub", norm_lang)
            if is_sales
            else t(
                "m3.simulator.box_cap_sub",
                norm_lang,
                qty=effective_qty,
                cost=_format_tr(cost_price, role, lang=norm_lang),
            )
        ),
        "sim_promo_cost": _format_tr(sim["total_promo_cost"], role, lang=norm_lang),
        "sim_promo_sub": (
            t("m3.tactics.promo_zero", norm_lang)
            if is_sales or chosen_tactic["promo_cost_per_unit"] == 0
            else t("m3.tactics.promo_k", norm_lang, k=int(chosen_tactic["promo_cost_per_unit"] / 1000))
        ),
        "sim_net_profit": (
            t("common.masked_currency", norm_lang)
            if is_sales
            else _format_tr(sim_net_prof, role, signed=True, lang=norm_lang)
        ),
        "sim_profit_sub": (
            t("m3.simulator.masked_sub", norm_lang)
            if is_sales
            else t(
                "m3.simulator.box_profit_sub",
                norm_lang,
                margin=f"{sim_margin_pct:.1f}",
                roi=f"{sim['roi_pct']:+.1f}",
            )
        ),
        "sim_autostop_label": t("m3.simulator.autostop", norm_lang, qty=effective_qty),
        "effective_price": eff_unit,
        "suggested_price_text": format_currency_vnd(sug_price, "ROLE_OWNER", lang=norm_lang, compact=False),
        "pai_summary_text": (
            t("m3.radar.unit_profit_masked", norm_lang)
            if is_sales
            else t(
                "m3.radar.unit_profit_val",
                norm_lang,
                amount=_format_tr(unit_headroom, role, lang=norm_lang),
                margin=f"{unit_margin_pct:.1f}",
            )
        ),
        "sales_lock_style": {"display": "flex" if is_sales else "none"},
        "cap_protect_style": {"display": "flex" if (bool(sim["is_loss"]) and not is_sales) else "none"},
        "err003_style": {"display": "flex" if offline_mode else "none"},
        "offline_btn_cls": (
            "px-2.5 py-1 rounded-lg border border-rose-300 bg-rose-50 text-rose-700 text-[11px] font-semibold cursor-pointer"
            if offline_mode
            else "px-2.5 py-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 text-[11px] font-medium cursor-pointer"
        ),
        "tag_product_name": t_product_name(active_sku, active_cand["product_name"], lang=norm_lang),
        "tag_old_price": format_currency_vnd(sale_price, "ROLE_OWNER", lang=norm_lang, compact=False),
        "tag_new_price": format_currency_vnd(eff_unit, "ROLE_OWNER", lang=norm_lang, compact=False),
        "tag_promo_note": _build_tag_promo_note(active_cand.get("category_group", ""), norm_lang),
    }


def submit_m3_approve_campaign(
    sku: str,
    tactic_code: str,
    target_qty: int,
    effective_price: float,
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Lưu chiến dịch xả hàng thông qua ClearanceService."""
    return services["clearance"].approve_clearance_campaign(
        product_code=sku,
        tactic_code=tactic_code,
        target_qty=int(target_qty or 1),
        clearance_price=float(effective_price),
        role=role,
        lang=lang,
    )


def register_m3_callbacks(app: dash.Dash, services: Dict[str, Any]) -> None:
    """Đăng ký tập trung các Callbacks cho Module 03 (Parity V2)."""

    @app.callback(
        Output("m3HeaderTitle", "children"),
        Output("m3HeaderCandidatesBadge", "children"),
        Output("m3HeaderRegionPrefix", "children"),
        Output("m3HeaderRegionValue", "children"),
        Output("m3BtnRefreshRadarLabel", "children"),
        Output("m3BtnOpenTagLabel", "children"),
        Output("m3Kpi1Title", "children"),
        Output("m3Kpi1Badge", "children"),
        Output("m3Kpi1Footer1", "children"),
        Output("m3Kpi1Footer2", "children"),
        Output("m3Kpi2Title", "children"),
        Output("m3Kpi2Sub", "children"),
        Output("m3Kpi2Footer1", "children"),
        Output("m3Kpi2Footer2", "children"),
        Output("m3Kpi3Title", "children"),
        Output("m3Kpi3BadgeLabel", "children"),
        Output("m3Kpi3Sub", "children"),
        Output("m3Kpi3Footer1", "children"),
        Output("m3Kpi3Footer2", "children"),
        Output("m3Kpi4Title", "children"),
        Output("m3Kpi4Badge", "children"),
        Output("m3Kpi4Footer1", "children"),
        Output("m3Kpi4Footer2Label", "children"),
        Output("m3SelectorTitle", "children"),
        Output("m3SelectorHint", "children"),
        Output("m3TacticsSectionTitle", "children"),
        Output("m3LegendRecoveryLabel", "children"),
        Output("m3LegendProfitLabel", "children"),
        Output("m3SalesLockText", "children"),
        Output("m3CapProtectText", "children"),
        Output("m3SimTitle", "children"),
        Output("btn-m3-preset-default", "children"),
        Output("btn-m3-preset-match-comp", "children"),
        Output("btn-m3-preset-cut-loss", "children"),
        Output("m3SimUnitPriceLbl", "children"),
        Output("m3SimMarkerCutLossLbl", "children"),
        Output("m3SimMarkerCostLbl", "children"),
        Output("m3SimMarkerFloorLbl", "children"),
        Output("m3SimMarkerNyLbl", "children"),
        Output("m3SimQtyLbl", "children"),
        Output("m3SimBoxRevTitle", "children"),
        Output("m3SimBoxCapTitle", "children"),
        Output("m3SimBoxPromoTitle", "children"),
        Output("m3SimBoxProfitTitle", "children"),
        Output("m3BtnApproveLabel", "children"),
        Output("m3RadarTitle", "children"),
        Output("m3RadarSubtitle", "children"),
        Output("btn-m3-toggle-offline", "children"),
        Output("m3RadarTimeBadgeLabel", "children"),
        Output("m3Err003Text", "children"),
        Output("m3SuggestedTitle", "children"),
        Output("m3RadarVsDmxLbl", "children"),
        Output("m3RadarVsOnlineLbl", "children"),
        Output("m3BtnPriceTagLabel", "children"),
        Output("m3TagModalTitle", "children"),
        Output("m3TagBannerLabel", "children"),
        Output("m3TagOldPriceLabel", "children"),
        Output("m3TagNewPriceLabel", "children"),
        Output("m3TagStoreFooter", "children"),
        Output("m3TagScanQrLabel", "children"),
        Output("m3TagPrintQtyLabel", "children"),
        Output("btn-cancel-m3-tag-modal", "children"),
        Output("m3TagBtnPrintLabel", "children"),
        Output("m3CampModalTitle", "children"),
        Output("m3CampModalFooter", "children"),
        Output("btn-cancel-m3-campaign-modal", "children"),
        Input("store-lang", "data"),
        prevent_initial_call=False,
    )
    def on_m3_lang_sync(lang):
        return build_m3_static_i18n_updates(lang or DEFAULT_LANG)

    @app.callback(
        Output("store-m3-sku", "data"),
        Input({"type": "m3-select-sku", "sku": ALL}, "n_clicks"),
        Input("store-selected-sku", "data"),
        prevent_initial_call=True,
    )
    def on_m3_select_sku(_card_clicks, global_sku):
        trig = dash.ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "m3-select-sku":
            if not (dash.ctx.triggered and dash.ctx.triggered[0]["value"]):
                return dash.no_update
            return trig["sku"]
        if trig == "store-selected-sku" and global_sku:
            return global_sku
        return dash.no_update

    @app.callback(
        Output("store-m3-tactic", "data"),
        Input({"type": "m3-select-tactic", "code": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def on_m3_select_tactic(_clicks):
        trig = dash.ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "m3-select-tactic":
            if not (dash.ctx.triggered and dash.ctx.triggered[0]["value"]):
                return dash.no_update
            return trig["code"]
        return dash.no_update

    @app.callback(
        Output("store-m3-price-override", "data"),
        Input("btn-m3-preset-default", "n_clicks"),
        Input("btn-m3-preset-match-comp", "n_clicks"),
        Input("btn-m3-preset-cut-loss", "n_clicks"),
        Input("m3SyncRadarPriceBtn", "n_clicks"),
        Input("m3-discount-slider", "value"),
        Input("store-m3-sku", "data"),
        Input("store-m3-tactic", "data"),
        State("store-m3-sku", "data"),
        prevent_initial_call=True,
    )
    def on_m3_price_control(_def, _match, _cut, _sync, _slider, _sku_in, _tac_in, active_sku):
        trig = dash.ctx.triggered_id
        sku = active_sku or "TV-LG-55C3"
        if trig in ("btn-m3-preset-default", "store-m3-sku", "store-m3-tactic", "m3-discount-slider"):
            return None
        clr_svc = services["clearance"]
        if trig in ("btn-m3-preset-match-comp", "m3SyncRadarPriceBtn"):
            radar = clr_svc.get_market_price_radar(sku, role="ROLE_OWNER")
            return float(radar["suggested_price"])
        if trig == "btn-m3-preset-cut-loss":
            cands = clr_svc.get_clearance_candidates(role="ROLE_OWNER")
            cand = next((c for c in cands if c["product_code"] == sku), cands[0])
            return float(round(float(cand["cost_price"]) * 0.95, -4))
        return dash.no_update

    @app.callback(
        Output("m3-qty-input", "value"),
        Output("m3-qty-input", "max"),
        Input("btn-m3-qty-dec", "n_clicks"),
        Input("btn-m3-qty-inc", "n_clicks"),
        Input("store-m3-sku", "data"),
        State("m3-qty-input", "value"),
        State("store-m3-sku", "data"),
        prevent_initial_call=True,
    )
    def on_m3_qty_step(_dec, _inc, sku_in, cur_qty, active_sku):
        trig = dash.ctx.triggered_id
        sku = sku_in if trig == "store-m3-sku" else (active_sku or "TV-LG-55C3")
        cands = services["clearance"].get_clearance_candidates(role="ROLE_OWNER")
        cand = next((c for c in cands if c["product_code"] == sku), cands[0])
        max_soh = max(2, int(cand["soh"]))
        if trig == "store-m3-sku":
            return int(cand["target_qty"]), max_soh
        cur = int(cur_qty or cand["target_qty"])
        if trig == "btn-m3-qty-dec":
            return max(1, cur - 1), dash.no_update
        if trig == "btn-m3-qty-inc":
            return min(max_soh, cur + 1), dash.no_update
        return dash.no_update, dash.no_update

    @app.callback(
        Output("store-m3-offline", "data"),
        Input("btn-m3-toggle-offline", "n_clicks"),
        Input("btn-m3-refresh-radar", "n_clicks"),
        State("store-m3-offline", "data"),
        prevent_initial_call=True,
    )
    def on_m3_toggle_offline(_tog, _ref, current_off):
        if dash.ctx.triggered_id == "btn-m3-refresh-radar":
            return False
        return not bool(current_off)

    @app.callback(
        Output("m3SkuSelectorGrid", "children"),
        Output("m3TacticsContainer", "children"),
        Output("m3TacticHeaderSub", "children"),
        Output("m3SimTacticBadge", "children"),
        Output("m3CompetitorListContainer", "children"),
        Output("m3PricePositionRuler", "children"),
        Output("m3StrategicInsightBox", "children"),
        Output("m3Err003Banner", "style"),
        Output("btn-m3-toggle-offline", "className"),
        Output("m3KpiTotalRecovery", "children"),
        Output("m3KpiQtySub", "children"),
        Output("m3KpiTotalProfit", "children"),
        Output("m3KpiMarginPill", "children"),
        Output("m3KpiPaiHero", "children"),
        Output("m3KpiActiveCampaigns", "children"),
        Output("m3KpiPendingCampaigns", "children"),
        Output("m3SelectedSkuHeaderBadge", "children"),
        Output("m3SimUnitPriceDisplay", "children"),
        Output("m3SimDiscountBadge", "children"),
        Output("m3SimMarkerCutLoss", "children"),
        Output("m3SimMarkerCost", "children"),
        Output("m3SimMarkerFloor", "children"),
        Output("m3SimMarkerNy", "children"),
        Output("m3SimQtyRatioBadge", "children"),
        Output("m3SimQtyClearLabel", "children"),
        Output("m3SimQtyKeepLabel", "children"),
        Output("m3SimBoxRevenue", "children"),
        Output("m3SimBoxRevSub", "children"),
        Output("m3SimBoxCapital", "children"),
        Output("m3SimBoxCapSub", "children"),
        Output("m3SimBoxPromoCost", "children"),
        Output("m3SimBoxPromoSub", "children"),
        Output("m3SimBoxNetProfit", "children"),
        Output("m3SimBoxProfitSub", "children"),
        Output("m3SuggestedTailBadge", "children"),
        Output("m3SuggestedPriceHero", "children"),
        Output("m3RadarPaiBadge", "children"),
        Output("m3SuggestedUnitProfitText", "children"),
        Output("m3RadarDmxDiff", "children"),
        Output("m3RadarOnlineDiff", "children"),
        Output("m3SyncRadarPriceBtn", "children"),
        Output("m3AutoStopLabel", "children"),
        Output("m3SalesLockBanner", "style"),
        Output("m3CapitalProtectionBanner", "style"),
        Output("store-m3-effective-price", "data"),
        Output("m3TagSkuCode", "children"),
        Output("m3TagProductName", "children"),
        Output("m3TagOldPrice", "children"),
        Output("m3TagNewPrice", "children"),
        Output("m3TagPromoNote", "children"),
        Input("store-m3-sku", "data"),
        Input("store-m3-tactic", "data"),
        Input("m3-discount-slider", "value"),
        Input("m3-qty-input", "value"),
        Input("store-m3-price-override", "data"),
        Input("store-m3-offline", "data"),
        Input("store-role", "data"),
        Input("store-refresh-tick", "data"),
        Input("store-lang", "data"),
        prevent_initial_call=False,
    )
    def on_m3_refresh(sku, tactic, disc, qty, price_ovr, off_mode, role, _tick, lang):
        ws = render_m3_workspace(
            services,
            sku=sku or "TV-LG-55C3",
            tactic_code=tactic or "PA2",
            target_qty=int(qty or 10),
            extra_disc=float(disc or 0.0),
            price_override=price_ovr,
            offline_mode=bool(off_mode),
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )
        return (
            ws["sku_cards"],
            ws["tactic_cards"],
            ws["tactic_header_sub"],
            ws["sim_tactic_badge"],
            ws["competitor_rows"],
            ws["price_ruler"],
            ws["strategic_insight"],
            ws["err003_style"],
            ws["offline_btn_cls"],
            ws["kpi_recovery"],
            ws["kpi_qty_sub"],
            ws["kpi_profit"],
            ws["kpi_roi_badge"],
            ws["kpi_pai_text"],
            ws["kpi_active_camp"],
            ws["kpi_pending_camp"],
            ws["active_sku"],
            ws["sim_unit_price_str"],
            ws["sim_disc_badge"],
            ws["sim_markers_cutloss"],
            ws["sim_markers_cost"],
            ws["sim_markers_floor"],
            ws["sim_markers_ny"],
            ws["sim_qty_ratio"],
            ws["sim_qty_clear_lbl"],
            ws["sim_qty_keep_lbl"],
            ws["sim_revenue"],
            ws["sim_rev_sub"],
            ws["sim_capital"],
            ws["sim_cap_sub"],
            ws["sim_promo_cost"],
            ws["sim_promo_sub"],
            ws["sim_net_profit"],
            ws["sim_profit_sub"],
            ws["tail_badge"],
            ws["suggested_price_text"],
            ws["radar_pai_badge"],
            ws["pai_summary_text"],
            ws["radar_dmx_diff"],
            ws["radar_online_diff"],
            ws["sync_btn_label"],
            ws["sim_autostop_label"],
            ws["sales_lock_style"],
            ws["cap_protect_style"],
            ws["effective_price"],
            ws["active_sku"],
            ws["tag_product_name"],
            ws["tag_old_price"],
            ws["tag_new_price"],
            ws["tag_promo_note"],
        )

    @app.callback(
        Output("store-toast", "data", allow_duplicate=True),
        Output("store-refresh-tick", "data", allow_duplicate=True),
        Input("btn-m3-approve-pos", "n_clicks"),
        State("store-m3-sku", "data"),
        State("store-m3-tactic", "data"),
        State("m3-qty-input", "value"),
        State("store-m3-effective-price", "data"),
        State("store-role", "data"),
        State("store-refresh-tick", "data"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_m3_approve(_n, sku, tactic, qty, price, role, tick, lang):
        res = submit_m3_approve_campaign(
            sku,
            tactic,
            qty,
            price,
            services,
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )
        if res["success"]:
            return {"open": True, "message": res["message"], "kind": "success"}, int(tick or 0) + 1
        return {"open": True, "message": f"[{res.get('error_code')}] {res['error']}", "kind": "error"}, dash.no_update

    @app.callback(
        Output("m3SaleTagModal", "style"),
        Input("btn-m3-open-tag-modal", "n_clicks"),
        Input("btn-m3-open-price-tag", "n_clicks"),
        Input("btn-close-m3-tag-modal", "n_clicks"),
        Input("btn-cancel-m3-tag-modal", "n_clicks"),
        Input("btn-confirm-m3-print-tag", "n_clicks"),
        prevent_initial_call=True,
    )
    def on_m3_tag_modal(*_args):
        if dash.ctx.triggered_id in ("btn-m3-open-tag-modal", "btn-m3-open-price-tag"):
            return {"display": "flex"}
        return {"display": "none"}

    @app.callback(
        Output("m3CampaignModal", "style"),
        Output("m3CampaignModalBody", "children"),
        Input("btn-m3-open-campaign-modal", "n_clicks"),
        Input("btn-close-m3-campaign-modal", "n_clicks"),
        Input("btn-cancel-m3-campaign-modal", "n_clicks"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_m3_campaign_modal(_open, _c1, _c2, lang):
        if dash.ctx.triggered_id != "btn-m3-open-campaign-modal":
            return {"display": "none"}, dash.no_update
        norm_lang = normalize_lang(lang or DEFAULT_LANG)
        conn = services["clearance"]._get_connection()
        rows = conn.execute(
            "SELECT product_code, tactic_code, target_qty, clearance_price, expected_profit, status FROM FACT_CLEARANCE_CAMPAIGNS ORDER BY campaign_id DESC;"
        ).fetchall()
        conn.close()
        cards = [
            html.Div(
                [
                    html.Div([html.Span(r["product_code"], className="font-code font-bold mr-2"), html.Span(r["tactic_code"], className="px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 font-semibold")]),
                    html.Div(
                        [
                            html.Span(
                                t(
                                    "m3.modals.camp_row_meta",
                                    norm_lang,
                                    qty=r["target_qty"],
                                    price=format_currency_vnd(
                                        r["clearance_price"],
                                        "ROLE_OWNER",
                                        lang=norm_lang,
                                        compact=False,
                                    ),
                                )
                            ),
                            html.Strong(t_status(r["status"], norm_lang), className="text-emerald-700"),
                        ]
                    ),
                ],
                className="p-2.5 rounded-lg border border-slate-200 flex items-center justify-between gap-2",
            )
            for r in rows
        ]
        return {"display": "flex"}, cards
