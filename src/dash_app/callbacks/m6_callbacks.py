"""
Callbacks Module 06 (Parity V2): Biểu đồ Thác nước Lợi nhuận, Tỷ lệ bán kèm 60%/70%,
Tùy chỉnh Chính sách Thưởng & Xếp hạng trực tiếp (#1-#3), Duyệt chi hoa hồng & Xuất CSV.
"""
from typing import Any, Dict, List, Tuple
import dash
from dash import ALL, Input, Output, State, dcc, html, no_update
import plotly.graph_objects as go

from src.dash_app.components.charts import apply_stock_sense_layout, empty_figure
from src.dash_app.components.layout_shell import format_vnd_compact, format_vnd_full
from src.dash_app.pages.m6_performance import get_m6_period_options, get_m6_sort_options
from src.utils.i18n import (
    DEFAULT_LANG,
    normalize_lang,
    t,
    t_category,
    t_employee_role,
)


def _rating_badge_for_rate(rate: float, lang: str) -> str:
    if rate >= 70.0:
        return t("m6.table.badge_excellent", lang)
    if rate >= 60.0:
        return t("m6.table.badge_good", lang)
    if rate >= 50.0:
        return t("m6.table.badge_push", lang)
    return t("m6.table.badge_low", lang)


def build_m6_static_i18n_updates(lang: str = DEFAULT_LANG) -> Tuple[Any, ...]:
    """Trả về tuple giá trị i18n cho toàn bộ nhãn tĩnh & dropdown options của Module 06."""
    norm_lang = normalize_lang(lang)
    return (
        # Header (4)
        t("m6.header.title", norm_lang),
        get_m6_period_options(norm_lang),
        t("m6.header.branch_badge", norm_lang),
        t("m6.header.btn_export_csv", norm_lang),
        # 4 KPI Cards static labels (8)
        t("m6.kpis.rev_title", norm_lang),
        t("m6.kpis.rev_badge", norm_lang),
        t("m6.kpis.profit_title", norm_lang),
        t("m6.kpis.profit_badge", norm_lang),
        t("m6.kpis.attach_title", norm_lang),
        t("m6.kpis.attach_badge", norm_lang),
        t("m6.kpis.rate_title", norm_lang),
        t("m6.kpis.rate_foot", norm_lang),
        # Charts & Category Table (11)
        t("m6.charts.waterfall_title", norm_lang),
        t("m6.charts.waterfall_sub", norm_lang),
        t("m6.charts.waterfall_unit", norm_lang),
        t("m6.charts.attach_title", norm_lang),
        t("m6.charts.attach_sub", norm_lang),
        t("m6.charts.attach_bench", norm_lang),
        t("m6.charts.attach_target", norm_lang),
        t("m6.table.col_cat", norm_lang),
        t("m6.table.col_rate", norm_lang),
        t("m6.table.col_sales", norm_lang),
        t("m6.table.col_rating", norm_lang),
        # Staff Policy Panel (12)
        t("m6.staff.section_title", norm_lang),
        t("m6.staff.btn_approve_all", norm_lang),
        t("m6.staff.policy_panel_title", norm_lang),
        t("m6.staff.policy_fund_lbl", norm_lang),
        t("m6.staff.lbl_acc_rate", norm_lang),
        t("m6.staff.lbl_srv_rate", norm_lang),
        t("m6.staff.lbl_hot_bonus", norm_lang),
        t("m6.staff.lbl_sort", norm_lang),
        get_m6_sort_options(norm_lang),
        t("m6.staff.btn_apply", norm_lang),
        t("m6.staff.btn_reset", norm_lang),
        t("m6.staff.sales_lock_note", norm_lang),
    )


def render_m6_workspace(
    services_or_svc: Any,
    period: str = "T10_11",
    acc_rate_pct: float = 15.0,
    srv_rate_pct: float = 20.0,
    hot_bonus_per_case: float = 50_000.0,
    sort_by: str = "commission",
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Dựng 4 KPI Cards, Waterfall Plotly, Tỷ lệ bán kèm, Chính sách thưởng động & Thẻ nhân sự."""
    norm_lang = normalize_lang(lang)
    masked_cur = t("common.masked_currency", norm_lang)
    perf_svc = services_or_svc["performance"] if isinstance(services_or_svc, dict) else services_or_svc
    kpis = perf_svc.get_performance_kpis(role=role)
    wf = perf_svc.get_profit_waterfall_data(role=role)
    df_cat = perf_svc.get_category_attach_rate_dataframe(role=role)

    # Trạng thái đã duyệt chi từ bảng sổ hoa hồng
    ledger_rows = perf_svc.get_staff_commission_list(role=role)
    status_by_emp = {r["employee_code"]: r["status"] for r in ledger_rows}

    dyn = perf_svc.calculate_dynamic_commission_ranking(
        acc_rate_pct=float(acc_rate_pct),
        srv_rate_pct=float(srv_rate_pct),
        hot_bonus_per_case=float(hot_bonus_per_case),
        sort_by=sort_by or "commission",
        role=role,
    )

    # 1. Waterfall Chart
    if role == "ROLE_SALES":
        fig_waterfall = empty_figure(t("m6.charts.waterfall_masked", norm_lang), height=280, lang=norm_lang)
    else:
        y_vals = [
            float(wf["core_profit"] or 0.0),
            float(wf["accessory_profit"] or 0.0),
            float(wf["service_profit"] or 0.0),
            -abs(float(wf["promo_discount_cost"] or 0.0)),
            float(wf["net_gross_profit"] or 0.0),
        ]
        unit_sfx = t("m6.charts.wf_suffix", norm_lang)
        fig_waterfall = go.Figure(
            go.Waterfall(
                name=t("m6.charts.waterfall_trace", norm_lang),
                orientation="v",
                measure=["relative", "relative", "relative", "relative", "total"],
                x=[
                    t("m6.charts.wf_core", norm_lang),
                    t("m6.charts.wf_acc", norm_lang),
                    t("m6.charts.wf_srv", norm_lang),
                    t("m6.charts.wf_promo", norm_lang),
                    t("m6.charts.wf_total", norm_lang),
                ],
                y=y_vals,
                text=[
                    f"+{y_vals[0]/1_000_000:.1f}{unit_sfx}",
                    f"+{y_vals[1]/1_000_000:.1f}{unit_sfx}",
                    f"+{y_vals[2]/1_000_000:.1f}{unit_sfx}",
                    f"{y_vals[3]/1_000_000:.1f}{unit_sfx}",
                    f"{y_vals[4]/1_000_000:.1f}{unit_sfx}",
                ],
                textposition="outside",
                increasing={"marker": {"color": "#059669"}},
                decreasing={"marker": {"color": "#E11D48"}},
                totals={"marker": {"color": "#0F172A"}},
                connector={"line": {"color": "#94A3B8", "dash": "dot", "width": 1.2}},
            )
        )
        fig_waterfall.update_yaxes(title_text=t("m6.charts.wf_yaxis", norm_lang))
        apply_stock_sense_layout(fig_waterfall, height=280, margin=dict(l=46, r=16, t=28, b=36))

    # 2. Biểu đồ ngang Tỷ lệ bán kèm theo ngành hàng (đường chuẩn 60% & mục tiêu 70%)
    if df_cat.empty:
        fig_attach = empty_figure(t("m6.charts.attach_empty", norm_lang), height=190, lang=norm_lang)
    else:
        cats = [t_category(c, lang=norm_lang, short=True) for c in df_cat["category"].tolist()]
        rates = [float(r) for r in df_cat["attach_rate_pct"].tolist()]
        colors = ["#2563EB" if r >= 70 else ("#F59E0B" if r >= 60 else "#E11D48") for r in rates]
        fig_attach = go.Figure()
        fig_attach.add_bar(
            y=cats,
            x=rates,
            orientation="h",
            marker_color=colors,
            text=[f"{r:.1f}%" for r in rates],
            textposition="outside",
        )
        fig_attach.add_vline(x=60, line_dash="dash", line_color="#E11D48", line_width=1.5)
        fig_attach.add_vline(x=70, line_dash="solid", line_color="#0F172A", line_width=1.5)
        fig_attach.update_xaxes(range=[0, 122], ticksuffix="%")
        fig_attach.update_yaxes(autorange="reversed")
        apply_stock_sense_layout(fig_attach, height=190, margin=dict(l=140, r=42, t=12, b=24))

    # 3. Category Attach Table Rows
    cat_rows: List[Any] = []
    for _, row in df_cat.iterrows():
        rate = float(row["attach_rate_pct"])
        bar_color = "bg-blue-600" if rate >= 70 else ("bg-amber-500" if rate >= 60 else "bg-rose-600")
        sales_txt = format_vnd_compact(row["attached_sales"], "ROLE_OWNER", lang=norm_lang)
        prof_txt = (
            masked_cur
            if role == "ROLE_SALES"
            else t("m6.table.profit_lbl", norm_lang, val=format_vnd_compact(row["attached_profit"], role, lang=norm_lang))
        )
        disp_cat = t_category(row["category"], lang=norm_lang, short=True)
        cat_rows.append(
            html.Tr(
                className="hover:bg-slate-50/80 transition",
                children=[
                    html.Td(
                        [
                            html.Div(disp_cat, className="font-semibold text-slate-900"),
                            html.Div(
                                t(
                                    "m6.table.orders_meta",
                                    norm_lang,
                                    att=int(row["attached_orders"]),
                                    core=int(row["core_orders"]),
                                ),
                                className="text-[11px] text-slate-400 mt-0.5",
                            ),
                        ],
                        className="py-2.5 pr-2",
                    ),
                    html.Td(
                        [
                            html.Div(
                                [
                                    html.Span(f"{rate:.1f}%", className="font-bold text-slate-800 font-code"),
                                    html.Span(
                                        t("m6.table.target_met", norm_lang)
                                        if rate >= 70
                                        else t("m6.table.target_below", norm_lang),
                                        className="text-[11px] text-slate-500",
                                    ),
                                ],
                                className="flex items-center justify-between text-[11px] mb-1",
                            ),
                            html.Div(
                                html.Div(className=f"h-full {bar_color} rounded-full", style={"width": f"{min(100.0, rate):.1f}%"}),
                                className="w-full h-2 bg-slate-100 rounded-full overflow-hidden",
                            ),
                        ],
                        className="py-2.5 px-2",
                    ),
                    html.Td(
                        [
                            html.Div(sales_txt, className="font-bold text-slate-900 font-code"),
                            html.Div(prof_txt, className="text-[11px] text-emerald-600 cost-val"),
                        ],
                        className="py-2.5 px-2 text-right",
                    ),
                    html.Td(
                        html.Span(
                            _rating_badge_for_rate(rate, norm_lang),
                            className="px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-200 whitespace-nowrap",
                        ),
                        className="py-2.5 pl-2 text-right",
                    ),
                ],
            )
        )

    # 4. Staff Commission Cards từ calculate_dynamic_commission_ranking
    is_sales = role == "ROLE_SALES"
    total_fund_val = float(dyn["total_fund"] or 0.0)
    staff_cards: List[Any] = []
    for idx, s in enumerate(dyn["staff"], start=1):
        emp_code = s["employee_code"]
        is_approved = status_by_emp.get(emp_code, s["status"]) == "APPROVED"
        comm_txt = masked_cur if is_sales else format_vnd_full(s["dynamic_commission"], role, lang=norm_lang)
        card_cls = (
            "p-4 rounded-xl border-2 border-amber-300/80 bg-amber-50/20 flex flex-col justify-between gap-3"
            if idx == 1
            else "p-4 rounded-xl border border-slate-200 bg-white flex flex-col justify-between gap-3"
        )
        staff_cards.append(
            html.Div(
                className=card_cls,
                children=[
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(f"#{idx}", className="px-2 py-0.5 rounded-full bg-slate-900 text-white text-[10px] font-bold mr-2 font-code"),
                                    html.Strong(s["employee_name"], className="text-sm text-slate-900"),
                                ],
                                className="flex items-center",
                            ),
                            html.Span(
                                t("m6.staff.status_approved", norm_lang)
                                if is_approved
                                else t("m6.staff.status_pending", norm_lang),
                                className=f"px-2 py-0.5 rounded text-[10px] font-bold {'bg-emerald-100 text-emerald-800' if is_approved else 'bg-amber-100 text-amber-800'}",
                            ),
                        ],
                        className="flex items-center justify-between gap-2",
                    ),
                    html.Div(
                        [
                            html.Div(t_employee_role(s["title"], lang=norm_lang), className="text-slate-500"),
                            html.Div(
                                t(
                                    "m6.staff.card_meta",
                                    norm_lang,
                                    acc=format_vnd_compact(s["accessory_sales"], "ROLE_OWNER", lang=norm_lang),
                                    srv=format_vnd_compact(s["service_sales"], "ROLE_OWNER", lang=norm_lang),
                                    cases=s["estimated_cases"],
                                ),
                                className="text-[11px] text-slate-600 mt-1 tabular-nums",
                            ),
                        ]
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(t("m6.staff.comm_lbl", norm_lang), className="text-slate-400 mr-1"),
                                    html.Strong(comm_txt, className="font-code text-sm text-emerald-700 cost-val"),
                                ]
                            ),
                            html.Button(
                                t("m6.staff.btn_paid", norm_lang)
                                if is_approved
                                else (
                                    t("m6.staff.btn_owner_only", norm_lang)
                                    if is_sales
                                    else t("m6.staff.btn_approve_one", norm_lang)
                                ),
                                id={"type": "m6-approve-emp", "emp": emp_code},
                                n_clicks=0,
                                disabled=is_approved or is_sales,
                                className=(
                                    "px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-slate-100 text-slate-400 cursor-not-allowed"
                                    if (is_approved or is_sales)
                                    else "px-2.5 py-1 rounded-lg text-[11px] font-bold bg-slate-900 hover:bg-slate-800 text-white cursor-pointer"
                                ),
                            ),
                        ],
                        className="pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2",
                    ),
                ],
            )
        )

    profit_str = masked_cur if is_sales else f"+{format_vnd_full(kpis['net_gross_profit'], role, lang=norm_lang)}"
    cap_str = masked_cur if is_sales else format_vnd_full(kpis["recovered_capital"], role, lang=norm_lang)
    margin_str = "**%" if is_sales else f"{kpis['gross_margin_pct']:.1f}%"
    share_str = "**%" if is_sales else f"{kpis['attached_profit_share_pct']:.1f}%"
    bonus_disp_str = masked_cur if is_sales else format_vnd_full(total_fund_val, role, lang=norm_lang)
    fund_badge_str = t("m6.staff.fund_badge", norm_lang, val=bonus_disp_str)
    policy_summary = t(
        "m6.staff.policy_summary",
        norm_lang,
        acc=f"{dyn['acc_rate_pct']:.0f}",
        srv=f"{dyn['srv_rate_pct']:.0f}",
        hot=int(dyn["hot_bonus_per_case"] // 1000),
    )

    total_core = int(df_cat["core_orders"].sum()) if not df_cat.empty else 0
    total_att = int(df_cat["attached_orders"].sum()) if not df_cat.empty else 0

    return {
        "header_badge": t("m6.header.invoice_badge", norm_lang, count=kpis["invoice_count"]),
        "kpi_rev": format_vnd_full(kpis["total_revenue"], "ROLE_OWNER", lang=norm_lang),
        "kpi_rev_sub": t("m6.kpis.rev_sub", norm_lang, cap=cap_str, count=kpis["invoice_count"]),
        "kpi_profit": profit_str,
        "kpi_profit_sub": t("m6.kpis.profit_sub", norm_lang, margin=margin_str),
        "kpi_attach_rev": format_vnd_full(kpis["attached_sales"], "ROLE_OWNER", lang=norm_lang),
        "kpi_attach_sub": t("m6.kpis.attach_sub", norm_lang, share=share_str),
        "kpi_attach_rate": f"{kpis['overall_attach_rate_pct']:.1f}%",
        "kpi_attach_orders": t("m6.kpis.rate_orders", norm_lang, att=total_att, core=total_core),
        "kpi_target_badge": (
            t("m6.kpis.rate_badge_above", norm_lang)
            if kpis["overall_attach_rate_pct"] >= 60
            else t("m6.kpis.rate_badge_below", norm_lang)
        ),
        "insight_text": t("m6.charts.insight_text", norm_lang, share=share_str),
        "fig_waterfall": fig_waterfall,
        "fig_attach": fig_attach,
        "category_rows": cat_rows,
        "staff_fund_badge": fund_badge_str,
        "total_fund_value": total_fund_val,
        "total_bonus_fund_display": bonus_disp_str,
        "policy_summary_text": policy_summary,
        "policy_controls_disabled": is_sales,
        "policy_lock_style": {"display": "block" if is_sales else "none"},
        "staff_cards": staff_cards,
        "approve_disabled": is_sales,
    }


def generate_m6_csv(perf_svc: Any) -> bytes:
    """Xuất CSV báo cáo tổng hợp Hiệu quả kinh doanh & Tỷ lệ bán kèm."""
    return perf_svc.export_financial_summary_csv()


def submit_m6_approve_commission(
    perf_svc: Any,
    employee_code: str,
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Phê duyệt chi hoa hồng nhân sự qua PerformanceService."""
    return perf_svc.approve_commission(employee_code=employee_code, role=role, lang=lang)


def register_m6_callbacks(app: Any, services: Dict[str, Any]) -> None:
    """Đăng ký callbacks tương tác cho Module 06 (Parity V2)."""
    perf_svc = services["performance"]

    @app.callback(
        Output("m6HeaderTitle", "children"),
        Output("m6PeriodSelect", "options"),
        Output("m6BranchBadge", "children"),
        Output("m6ExportCsvBtn", "children"),
        Output("m6Kpi1Title", "children"),
        Output("m6Kpi1Badge", "children"),
        Output("m6Kpi2Title", "children"),
        Output("m6Kpi2Badge", "children"),
        Output("m6Kpi3Title", "children"),
        Output("m6Kpi3Badge", "children"),
        Output("m6Kpi4Title", "children"),
        Output("m6Kpi4Foot", "children"),
        Output("m6WaterfallTitle", "children"),
        Output("m6WaterfallSub", "children"),
        Output("m6WaterfallUnit", "children"),
        Output("m6AttachTitle", "children"),
        Output("m6AttachSub", "children"),
        Output("m6AttachBenchBadge", "children"),
        Output("m6AttachTargetBadge", "children"),
        Output("m6ThCat", "children"),
        Output("m6ThRate", "children"),
        Output("m6ThSales", "children"),
        Output("m6ThRating", "children"),
        Output("m6StaffSectionTitle", "children"),
        Output("m6ApproveAllBonusBtn", "children"),
        Output("m6PolicyPanelTitle", "children"),
        Output("m6PolicyFundLbl", "children"),
        Output("m6LblAccRate", "children"),
        Output("m6LblSrvRate", "children"),
        Output("m6LblHotBonus", "children"),
        Output("m6LblSort", "children"),
        Output("m6PolicySortSelect", "options"),
        Output("btn-m6-apply-policy", "children"),
        Output("btn-m6-reset-policy", "children"),
        Output("m6PolicySalesLockNote", "children"),
        Input("store-lang", "data"),
        prevent_initial_call=False,
    )
    def on_m6_lang_sync(lang):
        return build_m6_static_i18n_updates(lang or DEFAULT_LANG)

    @app.callback(
        Output("store-m6-policy", "data"),
        Output("m6PolicyAccRateInput", "value"),
        Output("m6PolicySrvRateInput", "value"),
        Output("m6PolicyHotBonusInput", "value"),
        Output("m6PolicySortSelect", "value"),
        Input("btn-m6-apply-policy", "n_clicks"),
        Input("btn-m6-reset-policy", "n_clicks"),
        State("m6PolicyAccRateInput", "value"),
        State("m6PolicySrvRateInput", "value"),
        State("m6PolicyHotBonusInput", "value"),
        State("m6PolicySortSelect", "value"),
        State("store-role", "data"),
        prevent_initial_call=True,
    )
    def on_m6_policy_update(_apply, _reset, acc_val, srv_val, hot_val, sort_val, role):
        if (role or "ROLE_OWNER") == "ROLE_SALES":
            return no_update, no_update, no_update, no_update, no_update
        tid = dash.ctx.triggered_id
        if tid == "btn-m6-reset-policy":
            pol = {"acc_rate_pct": 15.0, "srv_rate_pct": 20.0, "hot_bonus_per_case": 50_000.0, "sort_by": "commission"}
            return pol, 15, 20, 50000, "commission"
        if tid == "btn-m6-apply-policy":
            acc = max(5.0, min(30.0, float(acc_val if acc_val is not None else 15.0)))
            srv = max(5.0, min(35.0, float(srv_val if srv_val is not None else 20.0)))
            hot = max(0.0, min(200_000.0, float(hot_val if hot_val is not None else 50_000.0)))
            sb = sort_val or "commission"
            pol = {"acc_rate_pct": acc, "srv_rate_pct": srv, "hot_bonus_per_case": hot, "sort_by": sb}
            return pol, acc, srv, hot, sb
        return no_update, no_update, no_update, no_update, no_update

    @app.callback(
        Output("m6HeaderInvoiceBadge", "children"),
        Output("m6KpiRev", "children"),
        Output("m6KpiRevSub", "children"),
        Output("m6KpiProfit", "children"),
        Output("m6KpiProfitSub", "children"),
        Output("m6KpiAttachRev", "children"),
        Output("m6KpiAttachSub", "children"),
        Output("m6KpiAttachRate", "children"),
        Output("m6KpiAttachOrders", "children"),
        Output("m6KpiTargetBadge", "children"),
        Output("m6InsightText", "children"),
        Output("m6WaterfallChart", "figure"),
        Output("m6AttachRateChart", "figure"),
        Output("m6CategoryTableBody", "children"),
        Output("m6StaffFundBadge", "children"),
        Output("m6TotalBonusFundDisplay", "children"),
        Output("m6PolicySummaryText", "children"),
        Output("m6StaffCommissionCards", "children"),
        Output("m6ApproveAllBonusBtn", "disabled"),
        Output("m6PolicyAccRateInput", "disabled"),
        Output("m6PolicySrvRateInput", "disabled"),
        Output("m6PolicyHotBonusInput", "disabled"),
        Output("m6PolicySortSelect", "disabled"),
        Output("btn-m6-apply-policy", "disabled"),
        Output("btn-m6-reset-policy", "disabled"),
        Output("m6PolicySalesLockNote", "style"),
        Input("m6PeriodSelect", "value"),
        Input("store-m6-policy", "data"),
        Input("store-m6-refresh", "data"),
        Input("store-role", "data"),
        Input("store-lang", "data"),
    )
    def sync_m6_workspace(period, policy_data, _ref, role, lang):
        pol = policy_data or {}
        res = render_m6_workspace(
            perf_svc,
            period=period or "T10_11",
            acc_rate_pct=float(pol.get("acc_rate_pct", 15.0)),
            srv_rate_pct=float(pol.get("srv_rate_pct", 20.0)),
            hot_bonus_per_case=float(pol.get("hot_bonus_per_case", 50_000.0)),
            sort_by=pol.get("sort_by", "commission"),
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )
        dis = res["policy_controls_disabled"]
        return (
            res["header_badge"],
            res["kpi_rev"],
            res["kpi_rev_sub"],
            res["kpi_profit"],
            res["kpi_profit_sub"],
            res["kpi_attach_rev"],
            res["kpi_attach_sub"],
            res["kpi_attach_rate"],
            res["kpi_attach_orders"],
            res["kpi_target_badge"],
            res["insight_text"],
            res["fig_waterfall"],
            res["fig_attach"],
            res["category_rows"],
            res["staff_fund_badge"],
            res["total_bonus_fund_display"],
            res["policy_summary_text"],
            res["staff_cards"],
            res["approve_disabled"],
            dis,
            dis,
            dis,
            dis,
            dis,
            dis,
            res["policy_lock_style"],
        )

    @app.callback(
        Output("store-m6-refresh", "data"),
        Output("store-toast", "data", allow_duplicate=True),
        Input({"type": "m6-approve-emp", "emp": ALL}, "n_clicks"),
        Input("m6ApproveAllBonusBtn", "n_clicks"),
        State("store-role", "data"),
        State("store-m6-refresh", "data"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def approve_commission_cb(emp_clicks, all_clicks, role, cur_ref, lang):
        norm_lang = normalize_lang(lang or DEFAULT_LANG)
        ctx = dash.callback_context
        if not ctx.triggered:
            return no_update, no_update
        tid = ctx.triggered_id
        prop = ctx.triggered[0]["prop_id"].split(".")[0]
        eff_role = role or "ROLE_OWNER"

        if prop == "m6ApproveAllBonusBtn":
            staff_list = perf_svc.get_staff_commission_list(role="ROLE_OWNER")
            pending = [s for s in staff_list if s["status"] != "APPROVED"]
            if not pending:
                return no_update, {
                    "open": True,
                    "message": t("m6.service.toast_all_approved", norm_lang),
                    "kind": "success",
                }
            for s in pending:
                res = submit_m6_approve_commission(perf_svc, s["employee_code"], role=eff_role, lang=norm_lang)
                if not res.get("success"):
                    return no_update, {
                        "open": True,
                        "message": res.get("error", t("m6.service.toast_no_perm", norm_lang)),
                        "kind": "error",
                    }
            return (cur_ref or 0) + 1, {
                "open": True,
                "message": t("m6.service.toast_batch_ok", norm_lang, count=len(pending)),
                "kind": "success",
            }

        if isinstance(tid, dict) and tid.get("type") == "m6-approve-emp" and any(emp_clicks or []):
            res = submit_m6_approve_commission(perf_svc, tid["emp"], role=eff_role, lang=norm_lang)
            if res.get("success"):
                return (cur_ref or 0) + 1, {"open": True, "message": res["message"], "kind": "success"}
            return no_update, {
                "open": True,
                "message": res.get("error", t("m6.service.toast_err", norm_lang)),
                "kind": "error",
            }
        return no_update, no_update

    @app.callback(
        Output("m6-download-csv", "data"),
        Input("m6ExportCsvBtn", "n_clicks"),
        prevent_initial_call=True,
    )
    def download_m6_csv(n_clicks):
        if not n_clicks:
            return no_update
        csv_bytes = generate_m6_csv(perf_svc)
        return dcc.send_bytes(csv_bytes, "stock_sense_performance_summary.csv")
