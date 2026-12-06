"""
Giao diện Dash cho Phân hệ 06 (Parity V2): Hiệu quả kinh doanh, Thác nước Lợi nhuận,
Tỷ lệ bán kèm & Tùy chỉnh Chính sách Thưởng nhân viên trực tiếp.
"""
from dash import dcc, html

from src.utils.i18n import DEFAULT_LANG, format_currency_vnd, normalize_lang, t


def get_m6_period_options(lang: str = DEFAULT_LANG):
    norm_lang = normalize_lang(lang)
    return [
        {"label": t("m6.header.period_t10_11", norm_lang), "value": "T10_11"},
        {"label": t("m6.header.period_t09", norm_lang), "value": "T09"},
    ]


def get_m6_sort_options(lang: str = DEFAULT_LANG):
    norm_lang = normalize_lang(lang)
    return [
        {"label": t("m6.staff.sort_comm", norm_lang), "value": "commission"},
        {"label": t("m6.staff.sort_sales", norm_lang), "value": "attached_sales"},
        {"label": t("m6.staff.sort_profit", norm_lang), "value": "attached_profit"},
    ]


def build_m6_panel(is_active: bool = False, lang: str = DEFAULT_LANG) -> html.Main:
    """Xây dựng Panel M6 V2 (Header, 4 KPI Cards, Waterfall 6:6, Bảng ngành & Chính sách thưởng)."""
    norm_lang = normalize_lang(lang)
    init_zero = format_currency_vnd(0, "ROLE_OWNER", lang=norm_lang, compact=False)
    return html.Main(
        id="panel-m6",
        style={"display": "flex" if is_active else "none"},
        className="tab-panel flex-1 min-w-0 bg-[#F8FAFC] overflow-y-auto custom-scrollbar px-5 py-4 flex-col gap-4",
        children=[
            dcc.Store(
                id="store-m6-policy",
                data={"acc_rate_pct": 15.0, "srv_rate_pct": 20.0, "hot_bonus_per_case": 50_000.0, "sort_by": "commission"},
            ),
            dcc.Store(id="store-m6-refresh", data=0),
            dcc.Download(id="m6-download-csv"),
            # 1. HEADER BAR
            html.Header(
                className="flex flex-wrap items-center justify-between gap-3",
                children=[
                    html.Div(
                        className="flex flex-wrap items-center gap-2.5",
                        children=[
                            html.Span(className="w-2.5 h-2.5 rounded-full bg-emerald-600 shrink-0"),
                            html.H1(
                                t("m6.header.title", norm_lang),
                                id="m6HeaderTitle",
                                className="text-lg xl:text-xl font-bold tracking-tight text-slate-900",
                            ),
                            html.Span(
                                t("m6.header.invoice_badge", norm_lang, count=0),
                                id="m6HeaderInvoiceBadge",
                                className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-200/80 text-slate-700 font-code",
                            ),
                        ],
                    ),
                    html.Div(
                        className="flex flex-wrap items-center gap-2",
                        children=[
                            html.Div(
                                dcc.Dropdown(
                                    id="m6PeriodSelect",
                                    clearable=False,
                                    value="T10_11",
                                    options=get_m6_period_options(norm_lang),
                                    className="w-60 text-xs font-semibold",
                                )
                            ),
                            html.Span(
                                t("m6.header.branch_badge", norm_lang),
                                id="m6BranchBadge",
                                className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200/80",
                            ),
                            html.Button(
                                t("m6.header.btn_export_csv", norm_lang),
                                id="m6ExportCsvBtn",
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
                        className="kpi-card bg-white rounded-xl p-4 min-h-[138px] border border-slate-200/90 shadow-2xs flex flex-col justify-between min-w-0 gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-slate-700 shrink-0"), html.Span(t("m6.kpis.rev_title", norm_lang), id="m6Kpi1Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m6.kpis.rev_badge", norm_lang), id="m6Kpi1Badge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-200"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [html.Span(init_zero, id="m6KpiRev", className="text-2xl font-bold tracking-tight text-slate-900 font-code")],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div("...", id="m6KpiRevSub", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100 leading-snug tabular-nums"),
                        ],
                    ),
                    html.Div(
                        className="kpi-card bg-white rounded-xl p-4 min-h-[138px] border border-slate-200/90 shadow-2xs flex flex-col justify-between min-w-0 gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-emerald-600 shrink-0"), html.Span(t("m6.kpis.profit_title", norm_lang), id="m6Kpi2Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m6.kpis.profit_badge", norm_lang), id="m6Kpi2Badge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/70"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [html.Span(init_zero, id="m6KpiProfit", className="text-2xl font-bold tracking-tight text-emerald-600 font-code cost-val")],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div("...", id="m6KpiProfitSub", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100 leading-snug tabular-nums"),
                        ],
                    ),
                    html.Div(
                        className="kpi-card bg-white rounded-xl p-4 min-h-[138px] border border-slate-200/90 shadow-2xs flex flex-col justify-between min-w-0 gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-amber-500 shrink-0"), html.Span(t("m6.kpis.attach_title", norm_lang), id="m6Kpi3Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m6.kpis.attach_badge", norm_lang), id="m6Kpi3Badge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200/70"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [html.Span(init_zero, id="m6KpiAttachRev", className="text-2xl font-bold tracking-tight text-slate-900 font-code")],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div("...", id="m6KpiAttachSub", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100 leading-snug tabular-nums"),
                        ],
                    ),
                    html.Div(
                        className="kpi-card bg-white rounded-xl p-4 min-h-[138px] border border-slate-200/90 shadow-2xs flex flex-col justify-between min-w-0 gap-1.5",
                        children=[
                            html.Div(
                                [
                                    html.Span([html.Span(className="w-2 h-2 rounded-full bg-blue-600 shrink-0"), html.Span(t("m6.kpis.rate_title", norm_lang), id="m6Kpi4Title")], className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500 min-w-0"),
                                    html.Span(t("m6.kpis.rate_badge_above", norm_lang), id="m6KpiTargetBadge", className="shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-blue-700 border border-blue-200/70"),
                                ],
                                className="kpi-header-row flex flex-wrap items-center justify-between gap-1 min-w-0",
                            ),
                            html.Div(
                                [
                                    html.Span("0%", id="m6KpiAttachRate", className="text-2xl font-bold tracking-tight text-blue-600 font-code"),
                                    html.Span(t("m6.kpis.rate_orders", norm_lang, att=0, core=0), id="m6KpiAttachOrders", className="text-xs text-slate-400"),
                                ],
                                className="kpi-value-row flex flex-col items-start gap-1 my-0.5 min-w-0",
                            ),
                            html.Div(t("m6.kpis.rate_foot", norm_lang), id="m6Kpi4Foot", className="text-xs text-slate-500 pt-2 mt-1 border-t border-slate-100 leading-snug"),
                        ],
                    ),
                ],
            ),
            # 3. TẦNG GIỮA (6 : 6): WATERFALL LỢI NHUẬN + TỶ LỆ BÁN KÈM & CHI TIẾT NGÀNH HÀNG
            html.Section(
                className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-stretch",
                children=[
                    # LEFT 6: WATERFALL
                    html.Div(
                        className="xl:col-span-6 bg-white rounded-xl border border-slate-200/90 shadow-2xs p-5 flex flex-col justify-between",
                        children=[
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.H2(t("m6.charts.waterfall_title", norm_lang), id="m6WaterfallTitle", className="text-sm font-bold text-slate-900"),
                                                    html.P(t("m6.charts.waterfall_sub", norm_lang), id="m6WaterfallSub", className="text-xs text-slate-500 mt-0.5"),
                                                ]
                                            ),
                                            html.Span(t("m6.charts.waterfall_unit", norm_lang), id="m6WaterfallUnit", className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-blue-50 text-blue-700 border border-blue-200/70 shrink-0"),
                                        ],
                                        className="flex flex-wrap items-start justify-between gap-2 mb-3",
                                    ),
                                    dcc.Graph(id="m6WaterfallChart", config={"displayModeBar": False}, style={"height": "280px"}),
                                ]
                            ),
                            html.Div(
                                id="m6WaterfallInsight",
                                className="mt-4 p-3.5 rounded-xl bg-emerald-50/80 border border-emerald-200/80 flex items-start gap-2.5 text-xs text-emerald-950",
                                children=[
                                    html.Span("💡", className="text-base leading-none mt-0.5"),
                                    html.P("...", id="m6InsightText", className="leading-relaxed"),
                                ],
                            ),
                        ],
                    ),
                    # RIGHT 6: TỶ LỆ BÁN KÈM THEO NGÀNH HÀNG
                    html.Div(
                        className="xl:col-span-6 bg-white rounded-xl border border-slate-200/90 shadow-2xs p-5 flex flex-col justify-between",
                        children=[
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.H2(t("m6.charts.attach_title", norm_lang), id="m6AttachTitle", className="text-sm font-bold text-slate-900"),
                                                    html.P(t("m6.charts.attach_sub", norm_lang), id="m6AttachSub", className="text-xs text-slate-500 mt-0.5"),
                                                ]
                                            ),
                                            html.Div(
                                                [
                                                    html.Span(t("m6.charts.attach_bench", norm_lang), id="m6AttachBenchBadge", className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 font-semibold"),
                                                    html.Span(t("m6.charts.attach_target", norm_lang), id="m6AttachTargetBadge", className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 font-semibold"),
                                                ],
                                                className="flex items-center gap-2 text-[11px] shrink-0",
                                            ),
                                        ],
                                        className="flex flex-wrap items-start justify-between gap-2 mb-3",
                                    ),
                                    dcc.Graph(id="m6AttachRateChart", config={"displayModeBar": False}, style={"height": "190px"}),
                                    html.Div(
                                        className="overflow-x-auto mt-3",
                                        children=[
                                            html.Table(
                                                className="w-full border-collapse text-left text-xs",
                                                children=[
                                                    html.Thead(
                                                        html.Tr(
                                                            [
                                                                html.Th(t("m6.table.col_cat", norm_lang), id="m6ThCat", className="py-2 pr-2"),
                                                                html.Th(t("m6.table.col_rate", norm_lang), id="m6ThRate", className="py-2 px-2"),
                                                                html.Th(t("m6.table.col_sales", norm_lang), id="m6ThSales", className="py-2 px-2 text-right"),
                                                                html.Th(t("m6.table.col_rating", norm_lang), id="m6ThRating", className="py-2 pl-2 text-right"),
                                                            ],
                                                            className="border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-400",
                                                        )
                                                    ),
                                                    html.Tbody(id="m6CategoryTableBody", className="divide-y divide-slate-100 tabular-nums"),
                                                ],
                                            )
                                        ],
                                    ),
                                ]
                            ),
                        ],
                    ),
                ],
            ),
            # 4. TẦNG DƯỚI: TÙY CHỈNH CHÍNH SÁCH THƯỞNG & XẾP HẠNG HIỆU SUẤT NHÂN VIÊN
            html.Section(
                className="bg-white rounded-xl border border-slate-200/90 shadow-2xs p-5 space-y-4",
                children=[
                    html.Div(
                        className="flex flex-wrap items-center justify-between gap-3",
                        children=[
                            html.Div(
                                [
                                    html.H2(t("m6.staff.section_title", norm_lang), id="m6StaffSectionTitle", className="text-sm font-bold text-slate-900"),
                                    html.P(
                                        t("m6.staff.policy_summary", norm_lang, acc=15, srv=20, hot=50),
                                        id="m6PolicySummaryText",
                                        className="text-xs text-slate-500 mt-0.5",
                                    ),
                                ]
                            ),
                            html.Div(
                                className="flex flex-wrap items-center gap-2.5",
                                children=[
                                    html.Span(t("m6.staff.fund_badge", norm_lang, val=init_zero), id="m6StaffFundBadge", className="px-3 py-1.5 rounded-lg text-xs font-bold bg-blue-50 text-blue-700 border border-blue-200/80 font-code"),
                                    html.Button(
                                        t("m6.staff.btn_approve_all", norm_lang),
                                        id="m6ApproveAllBonusBtn",
                                        n_clicks=0,
                                        className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white shadow-2xs transition cursor-pointer",
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # Panel Điều chỉnh Chính sách Thưởng & Tiêu chí Xếp hạng trực tiếp
                    html.Div(
                        id="m6PolicyConfigPanel",
                        className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-3",
                        children=[
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.I(className="ph-bold ph-sliders-horizontal text-blue-600"),
                                            html.Span(t("m6.staff.policy_panel_title", norm_lang), id="m6PolicyPanelTitle", className="text-[11px] font-bold uppercase tracking-wider text-slate-700"),
                                        ],
                                        className="flex items-center gap-1.5",
                                    ),
                                    html.Div(
                                        [
                                            html.Span(t("m6.staff.policy_fund_lbl", norm_lang), id="m6PolicyFundLbl", className="text-xs text-slate-500"),
                                            html.Strong(init_zero, id="m6TotalBonusFundDisplay", className="text-sm font-extrabold text-blue-700 font-code cost-val"),
                                        ],
                                        className="flex items-center gap-1.5",
                                    ),
                                ],
                                className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-200/80",
                            ),
                            html.Div(
                                className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-6 gap-2.5 items-end text-xs",
                                children=[
                                    html.Div(
                                        [
                                            html.Label(t("m6.staff.lbl_acc_rate", norm_lang), id="m6LblAccRate", className="block text-[11px] font-semibold text-slate-600 mb-1"),
                                            dcc.Input(
                                                id="m6PolicyAccRateInput",
                                                type="number",
                                                min=5,
                                                max=30,
                                                step=1,
                                                value=15,
                                                className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white font-bold font-code text-slate-900",
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        [
                                            html.Label(t("m6.staff.lbl_srv_rate", norm_lang), id="m6LblSrvRate", className="block text-[11px] font-semibold text-slate-600 mb-1"),
                                            dcc.Input(
                                                id="m6PolicySrvRateInput",
                                                type="number",
                                                min=5,
                                                max=35,
                                                step=1,
                                                value=20,
                                                className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white font-bold font-code text-slate-900",
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        [
                                            html.Label(t("m6.staff.lbl_hot_bonus", norm_lang), id="m6LblHotBonus", className="block text-[11px] font-semibold text-slate-600 mb-1"),
                                            dcc.Input(
                                                id="m6PolicyHotBonusInput",
                                                type="number",
                                                min=0,
                                                max=200000,
                                                step=10000,
                                                value=50000,
                                                className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white font-bold font-code text-slate-900",
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        className="xl:col-span-2",
                                        children=[
                                            html.Label(t("m6.staff.lbl_sort", norm_lang), id="m6LblSort", className="block text-[11px] font-semibold text-slate-600 mb-1"),
                                            dcc.Dropdown(
                                                id="m6PolicySortSelect",
                                                clearable=False,
                                                value="commission",
                                                options=get_m6_sort_options(norm_lang),
                                                className="text-xs font-semibold",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="flex items-center gap-1.5",
                                        children=[
                                            html.Button(
                                                t("m6.staff.btn_apply", norm_lang),
                                                id="btn-m6-apply-policy",
                                                n_clicks=0,
                                                className="flex-1 py-1.5 px-3 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold cursor-pointer whitespace-nowrap",
                                            ),
                                            html.Button(
                                                t("m6.staff.btn_reset", norm_lang),
                                                id="btn-m6-reset-policy",
                                                n_clicks=0,
                                                className="py-1.5 px-2.5 rounded-lg bg-white hover:bg-slate-100 border border-slate-300 text-slate-700 text-xs font-semibold cursor-pointer whitespace-nowrap",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Div(
                                t("m6.staff.sales_lock_note", norm_lang),
                                id="m6PolicySalesLockNote",
                                style={"display": "none"},
                                className="text-[11px] font-semibold text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-1.5",
                            ),
                        ],
                    ),
                    html.Div(id="m6StaffCommissionCards", className="grid grid-cols-1 lg:grid-cols-3 gap-4 text-xs"),
                ],
            ),
        ],
    )
