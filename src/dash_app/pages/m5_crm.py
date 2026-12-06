"""
Giao diện Dash cho Phân hệ 05 (Parity V2): Chăm sóc khách hàng thông minh —
Bỏ biểu đồ Donut ưu tiên & chart top ngang; đặt Pie Chart % Doanh thu 5 dịch vụ CSKH (14/30/90 ngày)
lên trên Hồ sơ tác chiến bên cột phải 5 phần; Cột trái 7 phần Header + Bộ lọc cố định + Bảng trượt dọc cân đối chiều cao.
"""
from dash import dcc, html

from src.utils.i18n import DEFAULT_LANG, format_currency_vnd, normalize_lang, t


def get_m5_slot_options(lang: str = DEFAULT_LANG):
    norm_lang = normalize_lang(lang)
    return [
        {"label": t("m5.ops.slot_0900", norm_lang), "value": "09:00 - 10:30"},
        {"label": t("m5.ops.slot_1400", norm_lang), "value": "14:00 - 15:30"},
        {"label": t("m5.ops.slot_1530", norm_lang), "value": "15:30 - 17:00"},
        {"label": t("m5.ops.slot_1830", norm_lang), "value": "18:30 - 20:00"},
    ]


def build_m5_panel(is_active: bool = False, lang: str = DEFAULT_LANG) -> html.Main:
    """Xây dựng Panel M5 V2 với Master-Detail 7:5 cân đối & Pie Doanh thu 5 dịch vụ."""
    norm_lang = normalize_lang(lang)
    init_zero = format_currency_vnd(0, "ROLE_OWNER", lang=norm_lang, compact=False)
    return html.Main(
        id="panel-m5",
        style={"display": "flex" if is_active else "none"},
        className="tab-panel flex-1 min-w-0 bg-[#F8FAFC] overflow-y-auto custom-scrollbar px-5 py-4 flex-col gap-4",
        children=[
            dcc.Store(id="store-m5-trigger", data="Tất cả"),
            dcc.Store(id="store-m5-include-cooldown", data=False),
            dcc.Store(id="store-m5-selected-customer", data=None),
            dcc.Store(id="store-m5-outcome", data="booked"),
            dcc.Store(id="store-m5-rev-period", data=30),
            dcc.Store(id="store-m5-refresh", data=0),
            # 1. HEADER BAR
            html.Header(
                className="flex flex-wrap items-center justify-between gap-3",
                children=[
                    html.Div(
                        className="flex flex-wrap items-center gap-2.5",
                        children=[
                            html.Span(className="w-2.5 h-2.5 rounded-full bg-rose-600 animate-pulse shrink-0"),
                            html.H1(
                                t("m5.header.title", norm_lang),
                                id="m5HeaderTitle",
                                className="text-lg xl:text-xl font-bold tracking-tight text-slate-900",
                            ),
                            html.Span(
                                t("m5.header.pending_badge", norm_lang, count=0),
                                id="m5HeaderPendingBadge",
                                className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-600 text-white tracking-wide font-code",
                            ),
                            html.Span(
                                t("m5.header.cooldown_pill", norm_lang),
                                id="m5HeaderCooldownPill",
                                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200/80",
                            ),
                        ],
                    ),
                    html.Div(
                        className="flex flex-wrap items-center gap-2",
                        children=[
                            html.Button(
                                t("m5.header.btn_scan", norm_lang),
                                id="m5ScanTriggersBtn",
                                n_clicks=0,
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 shadow-2xs transition cursor-pointer",
                            ),
                            html.Button(
                                t("m5.header.btn_cycle", norm_lang),
                                id="m5OpenCycleModalBtn",
                                n_clicks=0,
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 shadow-2xs transition cursor-pointer",
                            ),
                        ],
                    ),
                ],
            ),
            # 2. 4 KPI CARDS (vertical value stack + wrapping header)
            html.Section(
                className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3.5",
                children=[
                    html.Div(
                        id="m5Kpi-pending",
                        n_clicks=0,
                        className="kpi-card cursor-pointer bg-white rounded-xl p-4 min-h-[132px] border border-slate-200/90 shadow-2xs flex flex-col justify-between select-none gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-rose-600 shrink-0"), html.Span(t("m5.kpis.pending_title", norm_lang), id="m5Kpi1Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m5.kpis.pending_badge", norm_lang), id="m5Kpi1Badge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200/70"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [
                                    html.Span(t("m5.kpis.pending_val", norm_lang, count=0), id="m5KpiPendingVal", className="text-2xl font-bold tracking-tight text-slate-900 font-code"),
                                    html.Span(t("m5.kpis.pending_sub", norm_lang), id="m5Kpi1Sub", className="text-xs text-slate-400"),
                                ],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div(id="m5KpiPendingFoot", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100 tabular-nums"),
                        ],
                    ),
                    html.Div(
                        id="m5Kpi-maintenance",
                        n_clicks=0,
                        className="kpi-card cursor-pointer bg-white rounded-xl p-4 min-h-[132px] border border-slate-200/90 shadow-2xs flex flex-col justify-between select-none gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-blue-600 shrink-0"), html.Span(t("m5.kpis.maint_title", norm_lang), id="m5Kpi2Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m5.kpis.maint_badge", norm_lang), id="m5Kpi2Badge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-blue-700 border border-blue-200/70"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [html.Span(t("m5.kpis.maint_val", norm_lang, count=0), id="m5KpiMaintVal", className="text-2xl font-bold tracking-tight text-blue-600 font-code")],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div(t("m5.kpis.maint_foot", norm_lang), id="m5Kpi2Foot", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100"),
                        ],
                    ),
                    html.Div(
                        id="m5Kpi-crosssell",
                        n_clicks=0,
                        className="kpi-card cursor-pointer bg-white rounded-xl p-4 min-h-[132px] border border-slate-200/90 shadow-2xs flex flex-col justify-between select-none gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-amber-500 shrink-0"), html.Span(t("m5.kpis.cross_title", norm_lang), id="m5Kpi3Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m5.kpis.cross_badge", norm_lang), id="m5Kpi3Badge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200/70"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [html.Span(t("m5.kpis.cross_val", norm_lang, count=0), id="m5KpiCrossVal", className="text-2xl font-bold tracking-tight text-amber-600 font-code")],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div(t("m5.kpis.cross_foot", norm_lang), id="m5Kpi3Foot", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100"),
                        ],
                    ),
                    html.Div(
                        id="m5Kpi-done",
                        n_clicks=0,
                        className="kpi-card cursor-pointer bg-white rounded-xl p-4 min-h-[132px] border border-slate-200/90 shadow-2xs flex flex-col justify-between select-none gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-emerald-600 shrink-0"), html.Span(t("m5.kpis.done_title", norm_lang), id="m5Kpi4Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m5.kpis.done_badge_init", norm_lang), id="m5KpiDoneBadge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/70 tabular-nums"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [html.Span(init_zero, id="m5KpiRevenueMain", className="text-2xl font-bold tracking-tight text-slate-900 font-code")],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div(id="m5KpiDoneFoot", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100 tabular-nums"),
                        ],
                    ),
                ],
            ),
            # 3. BỐ CỤC MASTER-DETAIL 7 : 5 CÂN ĐỐI CHIỀU CAO
            html.Div(
                className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-stretch",
                children=[
                    # LEFT 7 COLS: BẢNG KHÁCH HÀNG CÓ HEADER + BỘ LỌC CỐ ĐỊNH VÀ VÙNG TRƯỢT DỌC CÂN CỘT PHẢI
                    html.Section(
                        className="xl:col-span-7 bg-white rounded-xl border border-slate-200/90 shadow-2xs flex flex-col overflow-hidden xl:h-[920px]",
                        children=[
                            # Sticky Header & Trigger Filter Strip
                            html.Div(
                                className="px-4 py-3 border-b border-slate-200/80 flex flex-wrap items-center justify-between gap-2.5 bg-slate-50/70 shrink-0",
                                children=[
                                    html.Div(id="m5TriggerPillsContainer", className="flex flex-wrap items-center gap-1.5"),
                                    html.Div(
                                        className="flex flex-wrap items-center gap-2",
                                        children=[
                                            html.Button(
                                                t("m5.queue.toggle_cd_show", norm_lang),
                                                id="m5ToggleCooldownBtn",
                                                n_clicks=0,
                                                className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-white border border-slate-200 text-slate-600 hover:bg-slate-100 cursor-pointer",
                                            ),
                                            dcc.Input(
                                                id="m5SearchInput",
                                                type="text",
                                                value="",
                                                debounce=True,
                                                placeholder=t("m5.queue.search_placeholder", norm_lang),
                                                className="px-3 py-1.5 w-44 rounded-lg text-xs bg-white border border-slate-200 focus:outline-none",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            # Scrollable Table Body Container với sticky thead
                            html.Div(
                                id="m5QueueScrollBox",
                                className="flex-1 min-h-0 overflow-y-auto overflow-x-auto custom-scrollbar",
                                children=[
                                    html.Table(
                                        className="w-full border-collapse text-left",
                                        children=[
                                            html.Thead(
                                                html.Tr(
                                                    [
                                                        html.Th(t("m5.queue.col_customer", norm_lang), id="m5ThCustomer", className="w-[33%] pl-4 pr-2.5 py-3"),
                                                        html.Th(t("m5.queue.col_device", norm_lang), id="m5ThDevice", className="w-[26%] px-2.5 py-3"),
                                                        html.Th(t("m5.queue.col_reason", norm_lang), id="m5ThReason", className="w-[25%] px-2.5 py-3"),
                                                        html.Th(t("m5.queue.col_action", norm_lang), id="m5ThAction", className="w-[16%] pl-2.5 pr-4 py-3 text-right"),
                                                    ],
                                                    className="sticky top-0 z-10 bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-400 shadow-2xs",
                                                )
                                            ),
                                            html.Tbody(id="m5CustomerTableBody", className="divide-y divide-slate-100 text-xs"),
                                        ],
                                    )
                                ],
                            ),
                            html.Div(
                                [
                                    html.Span(t("m5.queue.footer_info", norm_lang, shown=0, total=0), id="m5TableFooterInfo"),
                                    html.Span(t("m5.queue.footer_hint", norm_lang), id="m5TableFooterHint", className="text-slate-400"),
                                ],
                                className="px-4 py-3 bg-slate-50/80 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 shrink-0",
                            ),
                        ],
                    ),
                    # RIGHT 5 COLS: TRÊN = PIE CHART DOANH THU 5 DỊCH VỤ | DƯỚI = HỒ SƠ TÁC CHIẾN CUỘC GỌI
                    html.Div(
                        className="xl:col-span-5 flex flex-col gap-4 xl:h-[920px]",
                        children=[
                            # Card 1 (Trên): Pie Chart Doanh thu 5 Dịch vụ CSKH theo Kỳ (14d / 30d / 3m)
                            html.Div(
                                id="m5ServiceRevenueCard",
                                className="bg-white border border-slate-200/90 rounded-xl p-3.5 shadow-2xs shrink-0",
                                children=[
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.H2(t("m5.pie.title", norm_lang), id="m5PieTitle", className="text-xs font-bold uppercase tracking-wider text-slate-700"),
                                                    html.P(t("m5.pie.subtitle", norm_lang), id="m5PieSubtitle", className="text-[11px] text-slate-400"),
                                                ]
                                            ),
                                            html.Div(
                                                [
                                                    html.Button(t("m5.pie.p14", norm_lang), id="m5RevPeriod14", n_clicks=0, className="px-2 py-1 rounded text-[11px] font-medium text-slate-600 hover:bg-slate-100 border border-slate-200 cursor-pointer"),
                                                    html.Button(t("m5.pie.p30", norm_lang), id="m5RevPeriod30", n_clicks=0, className="px-2 py-1 rounded text-[11px] font-bold bg-slate-900 text-white cursor-pointer"),
                                                    html.Button(t("m5.pie.p90", norm_lang), id="m5RevPeriod90", n_clicks=0, className="px-2 py-1 rounded text-[11px] font-medium text-slate-600 hover:bg-slate-100 border border-slate-200 cursor-pointer"),
                                                ],
                                                className="inline-flex items-center gap-1 shrink-0",
                                            ),
                                        ],
                                        className="flex flex-wrap items-start justify-between gap-2 mb-1",
                                    ),
                                    dcc.Graph(id="m5ServiceRevenuePie", config={"displayModeBar": False}, style={"height": "210px"}),
                                ],
                            ),
                            # Card 2 (Dưới): Hồ sơ tác chiến cuộc gọi
                            html.Aside(
                                id="m5CallOpsCard",
                                className="bg-white rounded-xl border border-slate-200/90 shadow-2xs flex-1 min-h-0 flex flex-col justify-between overflow-hidden",
                                children=[
                                    html.Div(
                                        className="p-4 space-y-3 overflow-y-auto custom-scrollbar flex-1",
                                        children=[
                                            html.Div(
                                                className="pb-2.5 border-b border-slate-100",
                                                children=[
                                                    html.Div(
                                                        [
                                                            html.Span(t("m5.ops.card_title", norm_lang), id="m5OpsCardTitle", className="text-[11px] font-bold uppercase tracking-wider text-slate-400"),
                                                            html.Span(t("m5.ops.valid_ok", norm_lang), id="m5PanelValidBadge", className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/80"),
                                                        ],
                                                        className="flex flex-wrap items-center justify-between gap-2 mb-1",
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.H2(t("m5.ops.no_customer", norm_lang), id="m5PanelCustomerName", className="text-base font-bold text-slate-900"),
                                                                    html.Span("—", id="m5PanelPriorityBadge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200/80 tabular-nums"),
                                                                ],
                                                                className="flex flex-wrap items-center gap-1.5 min-w-0",
                                                            ),
                                                            html.Span("09xx", id="m5PanelPhoneLink", className="text-sm font-bold text-blue-600 font-code shrink-0"),
                                                        ],
                                                        className="flex items-baseline justify-between gap-2",
                                                    ),
                                                    html.Div("", id="m5PanelAddressDevice", className="text-xs text-slate-500 mt-0.5 leading-snug"),
                                                ],
                                            ),
                                            html.Div(
                                                id="m5CooldownWarningBanner",
                                                className="hidden p-2.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-xs flex items-start gap-2",
                                                children=[
                                                    html.Span("🛡️", className="text-base leading-none shrink-0 mt-0.5"),
                                                    html.Div(
                                                        [
                                                            html.Div(t("m5.ops.cd_banner_title", norm_lang), id="m5CdBannerTitle", className="font-bold"),
                                                            html.P("", id="m5CooldownWarningDesc", className="text-[11px] text-amber-800 mt-0.5"),
                                                        ],
                                                        className="flex-1 leading-snug",
                                                    ),
                                                ],
                                            ),
                                            html.Div(
                                                className="p-3 rounded-xl bg-amber-50/75 border border-amber-200/80 space-y-1.5",
                                                children=[
                                                    html.Div(
                                                        [
                                                            html.Span([html.Span("💬 "), html.Span(t("m5.ops.script_title", norm_lang), id="m5ScriptTitle")], className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-950"),
                                                            html.Span(t("m5.ops.script_badge", norm_lang), id="m5ScriptBadge", className="px-1.5 py-0.5 rounded bg-amber-200/60 text-amber-900 text-[10px] font-semibold"),
                                                        ],
                                                        className="flex flex-wrap items-center justify-between gap-2",
                                                    ),
                                                    html.P("", id="m5PanelCallScript", className="text-xs text-slate-800 leading-relaxed italic"),
                                                    html.Div(id="m5PanelZaloPreview", className="text-[11px] text-blue-900 bg-blue-50/70 border border-blue-200/60 rounded-lg p-2"),
                                                ],
                                            ),
                                            html.Div(
                                                className="space-y-1.5",
                                                children=[
                                                    html.Div(t("m5.ops.outcome_section_title", norm_lang), id="m5OutcomeSectionTitle", className="text-[11px] font-bold uppercase tracking-wider text-slate-400"),
                                                    html.Div(
                                                        id="m5OutcomeCard-booked",
                                                        n_clicks=0,
                                                        className="rounded-xl border-2 border-blue-600 bg-blue-50/25 p-2.5 cursor-pointer transition",
                                                        children=[
                                                            html.Div(
                                                                [
                                                                    html.Span(t("m5.ops.outcome_booked", norm_lang), id="m5OutcomeBookedLbl", className="text-xs font-bold text-slate-900"),
                                                                    html.Span(t("m5.ops.booked_fee_default", norm_lang), id="m5BookedFeePill", className="text-xs font-bold text-blue-600 font-code shrink-0"),
                                                                ],
                                                                className="flex items-center justify-between gap-2",
                                                            ),
                                                            html.Div(
                                                                className="mt-2.5 pt-2.5 border-t border-blue-200/60 space-y-2",
                                                                children=[
                                                                    html.Div(
                                                                        className="grid grid-cols-2 gap-2",
                                                                        children=[
                                                                            html.Div(
                                                                                [
                                                                                    html.Label(t("m5.ops.lbl_date", norm_lang), id="m5LblDate", className="block text-[11px] font-medium text-slate-500 mb-1"),
                                                                                    dcc.Input(
                                                                                        id="m5AppointmentDate",
                                                                                        type="text",
                                                                                        value="2026-11-18",
                                                                                        className="w-full px-2.5 py-1 rounded-lg text-xs font-semibold bg-white border border-slate-200 text-slate-800 font-code",
                                                                                    ),
                                                                                ]
                                                                            ),
                                                                            html.Div(
                                                                                [
                                                                                    html.Label(t("m5.ops.lbl_slot", norm_lang), id="m5LblSlot", className="block text-[11px] font-medium text-slate-500 mb-1"),
                                                                                    dcc.Dropdown(
                                                                                        id="m5AppointmentSlot",
                                                                                        clearable=False,
                                                                                        value="14:00 - 15:30",
                                                                                        options=get_m5_slot_options(norm_lang),
                                                                                        className="text-xs font-semibold",
                                                                                    ),
                                                                                ]
                                                                            ),
                                                                        ],
                                                                    ),
                                                                    html.Div(
                                                                        className="grid grid-cols-12 gap-2 items-end",
                                                                        children=[
                                                                            html.Div(
                                                                                [
                                                                                    html.Label(t("m5.ops.lbl_tech", norm_lang), id="m5LblTech", className="block text-[11px] font-medium text-slate-500 mb-1"),
                                                                                    dcc.Dropdown(id="m5TechnicianSelect", clearable=False, className="text-xs font-semibold"),
                                                                                ],
                                                                                className="col-span-7",
                                                                            ),
                                                                            html.Div(
                                                                                [
                                                                                    html.Label(t("m5.ops.lbl_pkg", norm_lang), id="m5LblPkg", className="block text-[11px] font-medium text-slate-500 mb-1"),
                                                                                    dcc.Input(
                                                                                        id="m5ServicePackageInput",
                                                                                        type="text",
                                                                                        value=t("m5.ops.default_service_fallback", norm_lang),
                                                                                        className="w-full px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-100/80 border border-slate-200 text-slate-700",
                                                                                    ),
                                                                                ],
                                                                                className="col-span-5",
                                                                            ),
                                                                        ],
                                                                    ),
                                                                    html.Div(
                                                                        id="m5TechConflictBanner",
                                                                        className="hidden p-2 rounded-lg bg-rose-50 border border-rose-300 text-rose-900 text-[11px] flex items-start gap-2",
                                                                        children=[
                                                                            html.Span("⚠️", className="text-sm leading-none shrink-0 mt-0.5"),
                                                                            html.Div("", id="m5TechConflictDesc", className="leading-snug font-medium"),
                                                                        ],
                                                                    ),
                                                                ],
                                                            ),
                                                        ],
                                                    ),
                                                    html.Div(
                                                        id="m5OutcomeCard-callback",
                                                        n_clicks=0,
                                                        className="rounded-xl border border-slate-200 hover:border-slate-300 bg-white px-3 py-2 cursor-pointer transition flex items-center justify-between gap-2",
                                                        children=[
                                                            html.Span(t("m5.ops.outcome_callback", norm_lang), id="m5OutcomeCallbackLbl", className="text-xs font-medium text-slate-700"),
                                                            html.Span(t("m5.ops.outcome_callback_sub", norm_lang), id="m5OutcomeCallbackSub", className="text-[11px] text-slate-400"),
                                                        ],
                                                    ),
                                                    html.Div(
                                                        id="m5OutcomeCard-noanswer",
                                                        n_clicks=0,
                                                        className="rounded-xl border border-slate-200 hover:border-slate-300 bg-white px-3 py-2 cursor-pointer transition flex items-center justify-between gap-2",
                                                        children=[
                                                            html.Span(t("m5.ops.outcome_noanswer", norm_lang), id="m5OutcomeNoAnswerLbl", className="text-xs font-medium text-slate-700"),
                                                            html.Span(t("m5.ops.outcome_noanswer_sub", norm_lang), id="m5OutcomeNoAnswerSub", className="text-[11px] text-slate-400"),
                                                        ],
                                                    ),
                                                    html.Div(
                                                        id="m5OutcomeCard-declined",
                                                        n_clicks=0,
                                                        className="rounded-xl border border-slate-200 hover:border-slate-300 bg-white px-3 py-2 cursor-pointer transition flex items-center justify-between gap-2",
                                                        children=[
                                                            html.Span(t("m5.ops.outcome_declined", norm_lang), id="m5OutcomeDeclinedLbl", className="text-xs font-medium text-slate-700"),
                                                            html.Span(t("m5.ops.outcome_declined_sub", norm_lang), id="m5OutcomeDeclinedSub", className="text-[11px] text-slate-400"),
                                                        ],
                                                    ),
                                                ],
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="p-3.5 bg-slate-50 border-t border-slate-200/90 grid grid-cols-12 gap-2.5 shrink-0",
                                        children=[
                                            html.Button(
                                                t("m5.ops.btn_zalo", norm_lang),
                                                id="m5SecondaryActionBtn",
                                                n_clicks=0,
                                                className="col-span-5 py-2 px-3 rounded-xl text-xs font-semibold bg-white hover:bg-slate-100 text-slate-700 border border-slate-300 transition cursor-pointer flex items-center justify-center gap-1.5",
                                            ),
                                            html.Button(
                                                t("m5.ops.btn_save", norm_lang),
                                                id="m5PrimarySaveBtn",
                                                n_clicks=0,
                                                className="col-span-7 py-2 px-4 rounded-xl text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-2xs transition cursor-pointer flex items-center justify-center gap-1.5",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # CYCLE SETTINGS MODAL (m5CycleModal)
            html.Div(
                id="m5CycleModal",
                className="fixed inset-0 bg-slate-900/40 z-50 hidden items-center justify-center p-4",
                children=[
                    html.Div(
                        className="bg-white rounded-2xl max-w-md w-full p-5 shadow-xl border border-slate-200 space-y-4",
                        children=[
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.H3(t("m5.modal.cycle_title", norm_lang), id="m5CycleModalTitle", className="text-sm font-bold text-slate-900"),
                                            html.P(t("m5.modal.cycle_subtitle", norm_lang), id="m5CycleModalSubtitle", className="text-xs text-slate-500 mt-0.5"),
                                        ]
                                    ),
                                    html.Button("✕", id="m5CloseCycleModalBtn", n_clicks=0, className="text-slate-400 hover:text-slate-600 cursor-pointer"),
                                ],
                                className="flex items-center justify-between border-b border-slate-100 pb-3",
                            ),
                            html.Div(
                                className="space-y-3 text-xs",
                                children=[
                                    html.Div([html.Span(t("m5.modal.row_ac_lbl", norm_lang), id="m5ModalRowAcLbl", className="font-medium text-slate-700"), html.Span(t("m5.modal.row_ac_val", norm_lang), id="m5ModalRowAcVal", className="px-2.5 py-1 rounded bg-blue-50 text-blue-700 font-semibold")], className="flex items-center justify-between py-1 gap-2"),
                                    html.Div([html.Span(t("m5.modal.row_ro_lbl", norm_lang), id="m5ModalRowRoLbl", className="font-medium text-slate-700"), html.Span(t("m5.modal.row_ro_val", norm_lang), id="m5ModalRowRoVal", className="px-2.5 py-1 rounded bg-blue-50 text-blue-700 font-semibold")], className="flex items-center justify-between py-1 gap-2"),
                                    html.Div([html.Span(t("m5.modal.row_warr_lbl", norm_lang), id="m5ModalRowWarrLbl", className="font-medium text-slate-700"), html.Span(t("m5.modal.row_warr_val", norm_lang), id="m5ModalRowWarrVal", className="px-2.5 py-1 rounded bg-amber-50 text-amber-800 font-semibold")], className="flex items-center justify-between py-1 gap-2"),
                                    html.Div([html.Span(t("m5.modal.row_cd_lbl", norm_lang), id="m5ModalRowCdLbl", className="font-medium text-slate-700"), html.Span(t("m5.modal.row_cd_val", norm_lang), id="m5ModalRowCdVal", className="px-2.5 py-1 rounded bg-emerald-50 text-emerald-700 font-semibold")], className="flex items-center justify-between py-1 gap-2"),
                                ],
                            ),
                            html.Div(
                                [
                                    html.Button(t("common.close", norm_lang), id="m5CancelCycleModalBtn", n_clicks=0, className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-100 cursor-pointer"),
                                    html.Button(t("m5.modal.btn_save_cycle", norm_lang), id="m5SaveCycleModalBtn", n_clicks=0, className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800 cursor-pointer"),
                                ],
                                className="flex justify-end gap-2 pt-3 border-t border-slate-100",
                            ),
                        ],
                    )
                ],
            ),
        ],
    )
