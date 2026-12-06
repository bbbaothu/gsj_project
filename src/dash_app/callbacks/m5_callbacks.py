"""
Callbacks Module 05 (Parity V2): Hàng đợi Chăm sóc khách hàng 5 điểm chạm,
Pie Chart Doanh thu 5 Dịch vụ CSKH theo kỳ 14/30/90 ngày + Hover số đơn, Kịch bản tư vấn & Chốt lịch thợ.
"""
from typing import Any, Dict, List, Optional, Tuple
import dash
from dash import ALL, Input, Output, State, html, no_update
import plotly.graph_objects as go

from src.dash_app.components.charts import apply_stock_sense_layout, empty_figure
from src.dash_app.components.layout_shell import format_vnd_compact
from src.dash_app.pages.m5_crm import get_m5_slot_options
from src.utils.i18n import (
    DEFAULT_LANG,
    normalize_lang,
    t,
    t_employee_role,
    t_product_name,
)

OUTCOME_MAP = {
    "booked": "CONVERTED_BOOKING",
    "callback": "CALLBACK_SCHEDULED",
    "noanswer": "NO_ANSWER",
    "declined": "DECLINED",
}

M5_REV_PIE_COLORS = ["#2563EB", "#059669", "#F59E0B", "#7C3AED", "#0EA5E9"]


def _format_priority_badge(priority_tier: str, priority_score: float, lang: str) -> str:
    score_int = int(priority_score)
    if priority_tier == "Cao":
        return t("m5.queue.priority_high", lang, score=score_int)
    if priority_tier == "Vừa":
        return t("m5.queue.priority_mid", lang, score=score_int)
    return t("m5.queue.priority_std", lang, score=score_int)


def _translate_rev_group(group_vi: str, lang: str) -> str:
    key = f"m5.rev_groups.{group_vi}"
    val = t(key, lang)
    return group_vi if val == key else val


def build_m5_static_i18n_updates(lang: str = DEFAULT_LANG) -> Tuple[Any, ...]:
    """Trả về tuple giá trị i18n cho toàn bộ nhãn tĩnh của Module 05 & Cycle Modal."""
    norm_lang = normalize_lang(lang)
    return (
        # Header (4)
        t("m5.header.title", norm_lang),
        t("m5.header.cooldown_pill", norm_lang),
        t("m5.header.btn_scan", norm_lang),
        t("m5.header.btn_cycle", norm_lang),
        # 4 KPI Cards static labels (10)
        t("m5.kpis.pending_title", norm_lang),
        t("m5.kpis.pending_badge", norm_lang),
        t("m5.kpis.pending_sub", norm_lang),
        t("m5.kpis.maint_title", norm_lang),
        t("m5.kpis.maint_badge", norm_lang),
        t("m5.kpis.maint_foot", norm_lang),
        t("m5.kpis.cross_title", norm_lang),
        t("m5.kpis.cross_badge", norm_lang),
        t("m5.kpis.cross_foot", norm_lang),
        t("m5.kpis.done_title", norm_lang),
        # Queue table static labels (6)
        t("m5.queue.search_placeholder", norm_lang),
        t("m5.queue.col_customer", norm_lang),
        t("m5.queue.col_device", norm_lang),
        t("m5.queue.col_reason", norm_lang),
        t("m5.queue.col_action", norm_lang),
        t("m5.queue.footer_hint", norm_lang),
        # Pie chart card (5)
        t("m5.pie.title", norm_lang),
        t("m5.pie.subtitle", norm_lang),
        t("m5.pie.p14", norm_lang),
        t("m5.pie.p30", norm_lang),
        t("m5.pie.p90", norm_lang),
        # Call Ops Card (20)
        t("m5.ops.card_title", norm_lang),
        t("m5.ops.cd_banner_title", norm_lang),
        t("m5.ops.script_title", norm_lang),
        t("m5.ops.script_badge", norm_lang),
        t("m5.ops.outcome_section_title", norm_lang),
        t("m5.ops.outcome_booked", norm_lang),
        t("m5.ops.booked_fee_default", norm_lang),
        t("m5.ops.lbl_date", norm_lang),
        t("m5.ops.lbl_slot", norm_lang),
        get_m5_slot_options(norm_lang),
        t("m5.ops.lbl_tech", norm_lang),
        t("m5.ops.lbl_pkg", norm_lang),
        t("m5.ops.outcome_callback", norm_lang),
        t("m5.ops.outcome_callback_sub", norm_lang),
        t("m5.ops.outcome_noanswer", norm_lang),
        t("m5.ops.outcome_noanswer_sub", norm_lang),
        t("m5.ops.outcome_declined", norm_lang),
        t("m5.ops.outcome_declined_sub", norm_lang),
        t("m5.ops.btn_zalo", norm_lang),
        t("m5.ops.btn_save", norm_lang),
        # Cycle Settings Modal (12)
        t("m5.modal.cycle_title", norm_lang),
        t("m5.modal.cycle_subtitle", norm_lang),
        t("m5.modal.row_ac_lbl", norm_lang),
        t("m5.modal.row_ac_val", norm_lang),
        t("m5.modal.row_ro_lbl", norm_lang),
        t("m5.modal.row_ro_val", norm_lang),
        t("m5.modal.row_warr_lbl", norm_lang),
        t("m5.modal.row_warr_val", norm_lang),
        t("m5.modal.row_cd_lbl", norm_lang),
        t("m5.modal.row_cd_val", norm_lang),
        t("common.close", norm_lang),
        t("m5.modal.btn_save_cycle", norm_lang),
    )


def render_m5_workspace(
    services_or_svc: Any,
    trigger_filter: str = "Tất cả",
    search_text: str = "",
    include_cooldown: bool = False,
    selected_customer: Optional[str] = None,
    appointment_date: str = "2026-11-18",
    time_slot: str = "14:00 - 15:30",
    technician_code: Optional[str] = None,
    rev_period_days: int = 30,
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Dựng KPIs, Pie Doanh thu 5 dịch vụ theo kỳ, Bảng hàng đợi cuộn dọc và Panel Tác chiến."""
    norm_lang = normalize_lang(lang)
    crm_svc = services_or_svc["crm"] if isinstance(services_or_svc, dict) else services_or_svc
    kpis = crm_svc.get_crm_kpis()
    df_all = crm_svc.get_care_queue_dataframe(trigger_filter="Tất cả", include_cooldown=include_cooldown)
    df_filtered = crm_svc.get_care_queue_dataframe(
        trigger_filter=trigger_filter,
        search=search_text,
        include_cooldown=include_cooldown,
    )
    queue_records = df_filtered.to_dict("records") if not df_filtered.empty else []

    active_row = None
    if selected_customer:
        active_row = next((r for r in queue_records if r["customer_code"] == selected_customer), None)
    if active_row is None and queue_records:
        active_row = queue_records[0]

    if active_row:
        script = crm_svc.generate_personalized_script(
            active_row["customer_code"],
            active_row["product_code"],
            active_row["trigger_type"],
            lang=norm_lang,
        )
        cust_name = active_row["customer_name"]
        cust_phone = active_row["phone"]
        disp_prod = t_product_name(active_row["product_code"], active_row["product_name"], lang=norm_lang)
        default_city = "Hanoi" if norm_lang == "en" else "Hà Nội"
        addr_device = f"{active_row['address'] or default_city} · {disp_prod} ({active_row['serial_number'] or active_row['product_code']})"
        p_badge = _format_priority_badge(active_row["priority_tier"], active_row["priority_score"], norm_lang)
        score_suffix = "pts" if norm_lang == "en" else "đ"
        priority_badge = f"{p_badge} · {active_row['priority_score']}{score_suffix}"
        in_cd = bool(active_row["in_cooldown"])
        cd_until = str(active_row["cooldown_until"] or "")
        valid_badge = (
            t("m5.ops.valid_cd", norm_lang, until=cd_until)
            if in_cd
            else t("m5.ops.valid_ok", norm_lang)
        )
    else:
        script = {
            "call_script": t("m5.ops.no_customer_script", norm_lang),
            "zalo_zns": "",
            "default_service": t("m5.ops.default_service_fallback", norm_lang),
        }
        cust_name = t("m5.ops.no_customer", norm_lang)
        cust_phone = "—"
        addr_device = t("m5.ops.no_customer_addr", norm_lang)
        priority_badge = "—"
        in_cd = False
        cd_until = ""
        valid_badge = "—"

    # Trigger pills
    counts_by_trig = df_all["trigger_type"].value_counts().to_dict() if not df_all.empty else {}
    pills: List[Any] = [
        html.Button(
            t("m5.triggers.all", norm_lang, count=len(df_all)),
            id={"type": "m5-trigger-pill", "trig": "Tất cả"},
            n_clicks=0,
            className=(
                "px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white transition cursor-pointer"
                if trigger_filter == "Tất cả"
                else "px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-100 border border-slate-200/80 transition cursor-pointer"
            ),
        )
    ]
    for t_key in crm_svc.TRIGGER_LABELS:
        cnt = int(counts_by_trig.get(t_key, 0))
        is_sel = trigger_filter == t_key
        t_label = t(f"m5.triggers.{t_key}", norm_lang)
        pills.append(
            html.Button(
                f"{t_label} ({cnt})",
                id={"type": "m5-trigger-pill", "trig": t_key},
                n_clicks=0,
                className=(
                    "px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white transition cursor-pointer"
                    if is_sel
                    else "px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-100 border border-slate-200/80 transition cursor-pointer"
                ),
            )
        )

    # Customer Table rows
    table_rows: List[Any] = []
    score_unit = "pts" if norm_lang == "en" else "đ"
    for r in queue_records:
        is_sel = active_row and r["customer_code"] == active_row["customer_code"]
        row_cls = (
            "bg-blue-50/70 hover:bg-blue-50 cursor-pointer transition"
            if is_sel
            else "hover:bg-slate-50/80 cursor-pointer transition"
        )
        cd_tag = (
            html.Span(
                t("m5.queue.cd_tag", norm_lang),
                className="ml-1.5 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold",
            )
            if r["in_cooldown"]
            else None
        )
        row_p_badge = _format_priority_badge(r["priority_tier"], r["priority_score"], norm_lang)
        row_prod = t_product_name(r["product_code"], r["product_name"], lang=norm_lang)
        row_trig = t(f"m5.triggers.{r['trigger_type']}", norm_lang)
        table_rows.append(
            html.Tr(
                className=row_cls,
                children=[
                    html.Td(
                        className="pl-4 pr-2.5 py-3 align-top",
                        children=[
                            html.Div(
                                [
                                    html.Span(r["customer_name"], className="font-semibold text-slate-900"),
                                    cd_tag,
                                ],
                                className="flex flex-wrap items-center",
                            ),
                            html.Div(
                                [
                                    html.Span(r["phone"], className="font-code"),
                                    html.Span(f" · {row_p_badge} ({r['priority_score']}{score_unit})"),
                                ],
                                className="text-[11px] text-slate-500 mt-0.5 tabular-nums",
                            ),
                        ],
                    ),
                    html.Td(
                        className="px-2.5 py-3 align-top",
                        children=[
                            html.Div(row_prod, className="font-medium text-slate-800"),
                            html.Div(
                                t("m5.queue.bought_days_ago", norm_lang, days=r["days_since_buy"]),
                                className="text-[11px] text-slate-400 mt-0.5",
                            ),
                        ],
                    ),
                    html.Td(
                        className="px-2.5 py-3 align-top",
                        children=[
                            html.Span(row_trig, className="inline-block px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[11px] font-semibold"),
                        ],
                    ),
                    html.Td(
                        className="pl-2.5 pr-4 py-3 align-top text-right",
                        children=[
                            html.Button(
                                t("m5.queue.btn_selected", norm_lang)
                                if is_sel
                                else t("m5.queue.btn_action", norm_lang),
                                id={"type": "m5-select-customer", "cust": r["customer_code"]},
                                n_clicks=0,
                                className=(
                                    "px-2.5 py-1 rounded-md text-[11px] font-bold bg-blue-600 text-white cursor-pointer whitespace-nowrap"
                                    if is_sel
                                    else "px-2.5 py-1 rounded-md text-[11px] font-semibold bg-white border border-slate-300 text-slate-700 hover:bg-slate-100 cursor-pointer whitespace-nowrap"
                                ),
                            )
                        ],
                    ),
                ],
            )
        )

    if not table_rows:
        table_rows = [
            html.Tr(
                html.Td(
                    t("m5.queue.empty_rows", norm_lang),
                    colSpan=4,
                    className="py-8 text-center text-xs text-slate-400",
                )
            )
        ]

    # Technicians dropdown & conflict check
    techs = crm_svc.get_technicians()
    tech_options = [
        {
            "label": f"{tech['employee_name']} ({t_employee_role(tech['title'], lang=norm_lang)})",
            "value": tech["employee_code"],
        }
        for tech in techs
    ]
    active_tech = technician_code or (techs[0]["employee_code"] if techs else "NV0003")

    conflict_msg = ""
    appts_df = crm_svc.get_appointments_dataframe()
    if not appts_df.empty and active_tech and appointment_date and time_slot:
        tech_name = next((tech["employee_name"] for tech in techs if tech["employee_code"] == active_tech), active_tech)
        hit = appts_df[
            (appts_df["technician_name"] == tech_name)
            & (appts_df["appointment_date"] == appointment_date)
            & (appts_df["time_slot"] == time_slot)
            & (appts_df["status"] != "CANCELLED")
        ]
        if not hit.empty:
            conflict_msg = t(
                "m5.ops.conflict_msg",
                norm_lang,
                tech=tech_name,
                slot=time_slot,
                date=appointment_date,
            )

    # Pie Chart Doanh thu 5 Dịch vụ CSKH theo Kỳ (14d / 30d / 90d) + Hover Số lượng đơn
    period_int = int(rev_period_days or 30)
    rev_rows = crm_svc.get_service_revenue_breakdown(period_days=period_int)
    non_zero = [r for r in rev_rows if float(r["total_revenue"]) > 0]
    if not non_zero:
        fig_service_pie = empty_figure(t("m5.pie.empty", norm_lang, days=period_int), height=210, lang=norm_lang)
    else:
        labels = [_translate_rev_group(r["service_group"], norm_lang) for r in non_zero]
        values = [float(r["total_revenue"]) for r in non_zero]
        customdata = [
            [
                _translate_rev_group(r["service_group"], norm_lang),
                int(r["order_count"]),
                format_vnd_compact(r["total_revenue"], "ROLE_OWNER", lang=norm_lang),
                f"{r['share_pct']:.1f}%",
            ]
            for r in non_zero
        ]
        hover_rev_lbl = t("m5.pie.hover_rev", norm_lang)
        hover_ord_lbl = t("m5.pie.hover_orders", norm_lang)
        orders_unit = t("m5.pie.orders_unit", norm_lang)
        fig_service_pie = go.Figure(
            go.Pie(
                labels=labels,
                values=values,
                customdata=customdata,
                hole=0.32,
                marker=dict(colors=M5_REV_PIE_COLORS[: len(non_zero)], line=dict(color="#FFFFFF", width=2)),
                textinfo="percent",
                insidetextfont=dict(color="#FFFFFF", size=11),
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    f"{hover_rev_lbl}: <b>%{{customdata[2]}}</b> (%{{percent}})<br>"
                    f"{hover_ord_lbl}: <b>%{{customdata[1]}} {orders_unit}</b>"
                    "<extra></extra>"
                ),
            )
        )
        fig_service_pie.update_layout(
            showlegend=True,
            legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02, font=dict(size=10)),
            margin=dict(l=8, r=130, t=8, b=8),
        )
        apply_stock_sense_layout(fig_service_pie, height=210)

    rev_btn_act = "px-2 py-1 rounded text-[11px] font-bold bg-slate-900 text-white cursor-pointer"
    rev_btn_idle = "px-2 py-1 rounded text-[11px] font-medium text-slate-600 hover:bg-slate-100 border border-slate-200 cursor-pointer"

    return {
        "queue_records": queue_records,
        "active_customer_code": active_row["customer_code"] if active_row else None,
        "call_script": script["call_script"],
        "zalo_zns": script["zalo_zns"],
        "default_service": script["default_service"],
        "header_badge": t("m5.header.pending_badge", norm_lang, count=kpis["due_today_count"]),
        "kpi_pending_val": t("m5.kpis.pending_val", norm_lang, count=kpis["due_today_count"]),
        "kpi_pending_foot": t(
            "m5.kpis.pending_foot",
            norm_lang,
            blocked=kpis["cooldown_blocked_count"],
            logged=kpis["interactions_logged_count"],
        ),
        "kpi_maint_val": t("m5.kpis.maint_val", norm_lang, count=kpis["ac_maint_due_count"]),
        "kpi_cross_val": t("m5.kpis.cross_val", norm_lang, count=kpis["cross_or_warranty_count"]),
        "kpi_done_badge": t("m5.kpis.done_badge", norm_lang, count=kpis["booked_appointments_count"]),
        "kpi_rev_main": format_vnd_compact(kpis["expected_service_revenue"], "ROLE_OWNER", lang=norm_lang),
        "kpi_done_foot": t("m5.kpis.done_foot", norm_lang, count=kpis["booked_appointments_count"]),
        "toggle_cd_btn_text": (
            t("m5.queue.toggle_cd_hide", norm_lang)
            if include_cooldown
            else t("m5.queue.toggle_cd_show", norm_lang)
        ),
        "trigger_pills": pills,
        "table_rows": table_rows,
        "table_footer": t("m5.queue.footer_info", norm_lang, shown=len(queue_records), total=len(df_all)),
        "panel_valid_badge": valid_badge,
        "panel_cust_name": cust_name,
        "panel_priority_badge": priority_badge,
        "panel_phone": cust_phone,
        "panel_addr_device": addr_device,
        "in_cooldown": in_cd,
        "cd_desc": t("m5.ops.cd_banner_desc", norm_lang, until=cd_until) if in_cd else "",
        "tech_options": tech_options,
        "active_tech": active_tech,
        "conflict_msg": conflict_msg,
        "fig_service_pie": fig_service_pie,
        "rev_period_classes": {
            14: rev_btn_act if period_int == 14 else rev_btn_idle,
            30: rev_btn_act if period_int == 30 else rev_btn_idle,
            90: rev_btn_act if period_int == 90 else rev_btn_idle,
        },
    }


def submit_m5_outcome(
    crm_svc: Any,
    customer_code: str,
    product_code: str,
    serial_number: Optional[str],
    trigger_type: str,
    outcome_ui: str = "booked",
    appointment_date: Optional[str] = None,
    time_slot: Optional[str] = None,
    technician_code: Optional[str] = None,
    service_name: str = "Bảo dưỡng thiết bị tại nhà",
    expected_fee: float = 150_000.0,
    channel: str = "CALL",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Ghi nhận kết quả cuộc gọi & chốt lịch thợ qua CrmService."""
    outcome = OUTCOME_MAP.get(outcome_ui, outcome_ui)
    return crm_svc.record_interaction_and_book_service(
        customer_code=customer_code,
        product_code=product_code,
        serial_number=serial_number,
        trigger_type=trigger_type,
        outcome=outcome,
        appointment_date=appointment_date,
        time_slot=time_slot,
        technician_code=technician_code,
        service_name=service_name,
        expected_fee=expected_fee,
        channel=channel,
        lang=lang,
    )


def register_m5_callbacks(app: Any, services: Dict[str, Any]) -> None:
    """Đăng ký callbacks tương tác cho Module 05 (Parity V2)."""
    crm_svc = services["crm"]

    @app.callback(
        Output("m5HeaderTitle", "children"),
        Output("m5HeaderCooldownPill", "children"),
        Output("m5ScanTriggersBtn", "children"),
        Output("m5OpenCycleModalBtn", "children"),
        Output("m5Kpi1Title", "children"),
        Output("m5Kpi1Badge", "children"),
        Output("m5Kpi1Sub", "children"),
        Output("m5Kpi2Title", "children"),
        Output("m5Kpi2Badge", "children"),
        Output("m5Kpi2Foot", "children"),
        Output("m5Kpi3Title", "children"),
        Output("m5Kpi3Badge", "children"),
        Output("m5Kpi3Foot", "children"),
        Output("m5Kpi4Title", "children"),
        Output("m5SearchInput", "placeholder"),
        Output("m5ThCustomer", "children"),
        Output("m5ThDevice", "children"),
        Output("m5ThReason", "children"),
        Output("m5ThAction", "children"),
        Output("m5TableFooterHint", "children"),
        Output("m5PieTitle", "children"),
        Output("m5PieSubtitle", "children"),
        Output("m5RevPeriod14", "children"),
        Output("m5RevPeriod30", "children"),
        Output("m5RevPeriod90", "children"),
        Output("m5OpsCardTitle", "children"),
        Output("m5CdBannerTitle", "children"),
        Output("m5ScriptTitle", "children"),
        Output("m5ScriptBadge", "children"),
        Output("m5OutcomeSectionTitle", "children"),
        Output("m5OutcomeBookedLbl", "children"),
        Output("m5BookedFeePill", "children"),
        Output("m5LblDate", "children"),
        Output("m5LblSlot", "children"),
        Output("m5AppointmentSlot", "options"),
        Output("m5LblTech", "children"),
        Output("m5LblPkg", "children"),
        Output("m5OutcomeCallbackLbl", "children"),
        Output("m5OutcomeCallbackSub", "children"),
        Output("m5OutcomeNoAnswerLbl", "children"),
        Output("m5OutcomeNoAnswerSub", "children"),
        Output("m5OutcomeDeclinedLbl", "children"),
        Output("m5OutcomeDeclinedSub", "children"),
        Output("m5SecondaryActionBtn", "children"),
        Output("m5PrimarySaveBtn", "children"),
        Output("m5CycleModalTitle", "children"),
        Output("m5CycleModalSubtitle", "children"),
        Output("m5ModalRowAcLbl", "children"),
        Output("m5ModalRowAcVal", "children"),
        Output("m5ModalRowRoLbl", "children"),
        Output("m5ModalRowRoVal", "children"),
        Output("m5ModalRowWarrLbl", "children"),
        Output("m5ModalRowWarrVal", "children"),
        Output("m5ModalRowCdLbl", "children"),
        Output("m5ModalRowCdVal", "children"),
        Output("m5CancelCycleModalBtn", "children"),
        Output("m5SaveCycleModalBtn", "children"),
        Input("store-lang", "data"),
        prevent_initial_call=False,
    )
    def on_m5_lang_sync(lang):
        return build_m5_static_i18n_updates(lang or DEFAULT_LANG)

    @app.callback(
        Output("store-m5-rev-period", "data"),
        Input("m5RevPeriod14", "n_clicks"),
        Input("m5RevPeriod30", "n_clicks"),
        Input("m5RevPeriod90", "n_clicks"),
        prevent_initial_call=True,
    )
    def select_m5_rev_period(_14, _30, _90):
        tid = dash.ctx.triggered_id or ""
        if tid == "m5RevPeriod14":
            return 14
        if tid == "m5RevPeriod90":
            return 90
        return 30

    @app.callback(
        Output("store-m5-trigger", "data"),
        Input({"type": "m5-trigger-pill", "trig": ALL}, "n_clicks"),
        Input("m5Kpi-pending", "n_clicks"),
        Input("m5Kpi-maintenance", "n_clicks"),
        Input("m5Kpi-crosssell", "n_clicks"),
        prevent_initial_call=True,
    )
    def filter_m5_trigger(pill_clicks, k_pend, k_maint, k_cross):
        ctx = dash.callback_context
        if not ctx.triggered:
            return no_update
        tid = ctx.triggered_id
        if isinstance(tid, dict) and tid.get("type") == "m5-trigger-pill" and any(pill_clicks or []):
            return tid["trig"]
        prop = ctx.triggered[0]["prop_id"].split(".")[0]
        if prop == "m5Kpi-pending":
            return "Tất cả"
        if prop == "m5Kpi-maintenance":
            return "CARE_MAINT_AC"
        if prop == "m5Kpi-crosssell":
            return "CARE_ACCESSORY"
        return no_update

    @app.callback(
        Output("store-m5-include-cooldown", "data"),
        Input("m5ToggleCooldownBtn", "n_clicks"),
        State("store-m5-include-cooldown", "data"),
        prevent_initial_call=True,
    )
    def toggle_cooldown(n, cur):
        return not bool(cur)

    @app.callback(
        Output("store-m5-selected-customer", "data"),
        Input({"type": "m5-select-customer", "cust": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def select_customer(n_clicks):
        ctx = dash.callback_context
        if not ctx.triggered or not any(n_clicks or []):
            return no_update
        tid = ctx.triggered_id
        return tid["cust"] if isinstance(tid, dict) else no_update

    @app.callback(
        Output("store-m5-outcome", "data"),
        Output("m5OutcomeCard-booked", "className"),
        Output("m5OutcomeCard-callback", "className"),
        Output("m5OutcomeCard-noanswer", "className"),
        Output("m5OutcomeCard-declined", "className"),
        Input("m5OutcomeCard-booked", "n_clicks"),
        Input("m5OutcomeCard-callback", "n_clicks"),
        Input("m5OutcomeCard-noanswer", "n_clicks"),
        Input("m5OutcomeCard-declined", "n_clicks"),
        prevent_initial_call=True,
    )
    def select_outcome(n1, n2, n3, n4):
        ctx = dash.callback_context
        tid = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else ""
        chosen = tid.replace("m5OutcomeCard-", "") if tid.startswith("m5OutcomeCard-") else "booked"
        sel_booked = "rounded-xl border-2 border-blue-600 bg-blue-50/25 p-2.5 cursor-pointer transition"
        idle_booked = "rounded-xl border border-slate-200 bg-white p-2.5 cursor-pointer transition"
        sel_row = "rounded-xl border-2 border-blue-600 bg-blue-50/25 px-3 py-2 cursor-pointer transition flex items-center justify-between gap-2"
        idle_row = "rounded-xl border border-slate-200 hover:border-slate-300 bg-white px-3 py-2 cursor-pointer transition flex items-center justify-between gap-2"
        return (
            chosen,
            sel_booked if chosen == "booked" else idle_booked,
            sel_row if chosen == "callback" else idle_row,
            sel_row if chosen == "noanswer" else idle_row,
            sel_row if chosen == "declined" else idle_row,
        )

    @app.callback(
        Output("m5HeaderPendingBadge", "children"),
        Output("m5KpiPendingVal", "children"),
        Output("m5KpiPendingFoot", "children"),
        Output("m5KpiMaintVal", "children"),
        Output("m5KpiCrossVal", "children"),
        Output("m5KpiDoneBadge", "children"),
        Output("m5KpiRevenueMain", "children"),
        Output("m5KpiDoneFoot", "children"),
        Output("m5ToggleCooldownBtn", "children"),
        Output("m5TriggerPillsContainer", "children"),
        Output("m5CustomerTableBody", "children"),
        Output("m5TableFooterInfo", "children"),
        Output("m5PanelValidBadge", "children"),
        Output("m5PanelCustomerName", "children"),
        Output("m5PanelPriorityBadge", "children"),
        Output("m5PanelPhoneLink", "children"),
        Output("m5PanelAddressDevice", "children"),
        Output("m5CooldownWarningBanner", "className"),
        Output("m5CooldownWarningDesc", "children"),
        Output("m5PanelCallScript", "children"),
        Output("m5PanelZaloPreview", "children"),
        Output("m5TechnicianSelect", "options"),
        Output("m5TechnicianSelect", "value"),
        Output("m5ServicePackageInput", "value"),
        Output("m5TechConflictBanner", "className"),
        Output("m5TechConflictDesc", "children"),
        Output("m5ServiceRevenuePie", "figure"),
        Output("m5RevPeriod14", "className"),
        Output("m5RevPeriod30", "className"),
        Output("m5RevPeriod90", "className"),
        Input("store-m5-trigger", "data"),
        Input("store-m5-include-cooldown", "data"),
        Input("m5SearchInput", "value"),
        Input("store-m5-selected-customer", "data"),
        Input("m5AppointmentDate", "value"),
        Input("m5AppointmentSlot", "value"),
        Input("m5TechnicianSelect", "value"),
        Input("store-m5-rev-period", "data"),
        Input("store-m5-refresh", "data"),
        Input("m5ScanTriggersBtn", "n_clicks"),
        Input("store-role", "data"),
        Input("store-lang", "data"),
    )
    def sync_m5_workspace(
        trig, include_cd, search_txt, sel_cust, appt_date, appt_slot, tech_code, rev_days, _ref, _scan, role, lang
    ):
        res = render_m5_workspace(
            crm_svc,
            trigger_filter=trig or "Tất cả",
            search_text=search_txt or "",
            include_cooldown=bool(include_cd),
            selected_customer=sel_cust,
            appointment_date=appt_date or "2026-11-18",
            time_slot=appt_slot or "14:00 - 15:30",
            technician_code=tech_code,
            rev_period_days=int(rev_days or 30),
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )
        cd_cls = (
            "p-2.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-xs flex items-start gap-2"
            if res["in_cooldown"]
            else "hidden p-2.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-xs flex items-start gap-2"
        )
        conf_cls = (
            "p-2 rounded-lg bg-rose-50 border border-rose-300 text-rose-900 text-[11px] flex items-start gap-2"
            if res["conflict_msg"]
            else "hidden p-2 rounded-lg bg-rose-50 border border-rose-300 text-rose-900 text-[11px] flex items-start gap-2"
        )
        rc = res["rev_period_classes"]
        return (
            res["header_badge"],
            res["kpi_pending_val"],
            res["kpi_pending_foot"],
            res["kpi_maint_val"],
            res["kpi_cross_val"],
            res["kpi_done_badge"],
            res["kpi_rev_main"],
            res["kpi_done_foot"],
            res["toggle_cd_btn_text"],
            res["trigger_pills"],
            res["table_rows"],
            res["table_footer"],
            res["panel_valid_badge"],
            res["panel_cust_name"],
            res["panel_priority_badge"],
            res["panel_phone"],
            res["panel_addr_device"],
            cd_cls,
            res["cd_desc"],
            res["call_script"],
            res["zalo_zns"],
            res["tech_options"],
            res["active_tech"],
            res["default_service"],
            conf_cls,
            res["conflict_msg"],
            res["fig_service_pie"],
            rc[14],
            rc[30],
            rc[90],
        )

    @app.callback(
        Output("store-m5-refresh", "data"),
        Output("store-toast", "data", allow_duplicate=True),
        Input("m5PrimarySaveBtn", "n_clicks"),
        Input("m5SecondaryActionBtn", "n_clicks"),
        State("store-m5-trigger", "data"),
        State("store-m5-include-cooldown", "data"),
        State("m5SearchInput", "value"),
        State("store-m5-selected-customer", "data"),
        State("store-m5-outcome", "data"),
        State("m5AppointmentDate", "value"),
        State("m5AppointmentSlot", "value"),
        State("m5TechnicianSelect", "value"),
        State("m5ServicePackageInput", "value"),
        State("store-m5-refresh", "data"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def save_crm_action(
        n_save, n_zalo, trig, include_cd, search_txt, sel_cust, outcome_ui, appt_date, appt_slot, tech_code, svc_name, cur_ref, lang
    ):
        norm_lang = normalize_lang(lang or DEFAULT_LANG)
        ctx = dash.callback_context
        tid = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else ""
        ws = render_m5_workspace(
            crm_svc,
            trigger_filter=trig or "Tất cả",
            search_text=search_txt or "",
            include_cooldown=bool(include_cd),
            selected_customer=sel_cust,
            lang=norm_lang,
        )
        records = ws["queue_records"]
        active = next((r for r in records if r["customer_code"] == ws["active_customer_code"]), None)
        if not active:
            return no_update, {"open": True, "message": t("m5.service.toast_no_customer", norm_lang), "kind": "error"}

        if tid == "m5SecondaryActionBtn":
            res = submit_m5_outcome(
                crm_svc,
                customer_code=active["customer_code"],
                product_code=active["product_code"],
                serial_number=active["serial_number"],
                trigger_type=active["trigger_type"],
                outcome_ui="callback",
                channel="ZALO_ZNS",
                lang=norm_lang,
            )
            if res.get("success"):
                return (cur_ref or 0) + 1, {
                    "open": True,
                    "message": t(
                        "m5.service.toast_zalo_ok",
                        norm_lang,
                        customer=active["customer_name"],
                        phone=active["phone"],
                    ),
                    "kind": "success",
                }
            return no_update, {
                "open": True,
                "message": res.get("error", t("m5.service.toast_zalo_err", norm_lang)),
                "kind": "error",
            }

        res = submit_m5_outcome(
            crm_svc,
            customer_code=active["customer_code"],
            product_code=active["product_code"],
            serial_number=active["serial_number"],
            trigger_type=active["trigger_type"],
            outcome_ui=outcome_ui or "booked",
            appointment_date=appt_date,
            time_slot=appt_slot,
            technician_code=tech_code,
            service_name=svc_name or ws["default_service"],
            lang=norm_lang,
        )
        if res.get("success"):
            return (cur_ref or 0) + 1, {"open": True, "message": res["message"], "kind": "success"}
        return no_update, {
            "open": True,
            "message": res.get("error", t("m5.service.toast_save_err", norm_lang)),
            "kind": "error",
        }

    @app.callback(
        Output("m5CycleModal", "className"),
        Output("store-toast", "data", allow_duplicate=True),
        Input("m5OpenCycleModalBtn", "n_clicks"),
        Input("m5CloseCycleModalBtn", "n_clicks"),
        Input("m5CancelCycleModalBtn", "n_clicks"),
        Input("m5SaveCycleModalBtn", "n_clicks"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def toggle_cycle_modal(o1, c1, c2, s1, lang):
        norm_lang = normalize_lang(lang or DEFAULT_LANG)
        ctx = dash.callback_context
        tid = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else ""
        if tid == "m5OpenCycleModalBtn":
            return "fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4", no_update
        if tid == "m5SaveCycleModalBtn":
            return "fixed inset-0 bg-slate-900/40 z-50 hidden items-center justify-center p-4", {
                "open": True,
                "message": t("m5.service.toast_cycle_saved", norm_lang),
                "kind": "success",
            }
        return "fixed inset-0 bg-slate-900/40 z-50 hidden items-center justify-center p-4", no_update
