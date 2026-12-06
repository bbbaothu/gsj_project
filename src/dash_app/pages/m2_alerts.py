"""
Giao diện Module 02 (Parity V2): Cần xử lý hôm nay —
Pie Chart Vốn kẹt dải Vàng-Cam-Đỏ-Nâu đỏ, Bảng 7 cột với .cell-hscroll và hỗ trợ đa ngôn ngữ VI | EN.
"""
from typing import Any, Dict, List
from dash import dcc, html

from src.dash_app.components.charts import empty_figure
from src.utils.i18n import DEFAULT_LANG, normalize_lang, t, t_category


def build_m2_filter_options(
    brands_list: List[str],
    categories_list: List[str],
    lang: str = DEFAULT_LANG,
) -> Dict[str, List[Dict[str, Any]]]:
    """Dựng options cho các bộ lọc M2 (chỉ dịch label hiển thị, giữ nguyên value gốc)."""
    norm_lang = normalize_lang(lang)
    return {
        "brand": [{"label": t("m2.filters.brand_all", norm_lang), "value": "ALL"}]
        + [{"label": b, "value": b} for b in brands_list],
        "category": [{"label": t("m2.filters.category_all", norm_lang), "value": "ALL"}]
        + [{"label": t_category(c, norm_lang), "value": c} for c in categories_list],
        "sort": [
            {"label": t("m2.filters.sort_urgent", norm_lang), "value": "urgent"},
            {"label": t("m2.filters.sort_capital", norm_lang), "value": "capital"},
            {"label": t("m2.filters.sort_runway", norm_lang), "value": "runway"},
        ],
        "snooze_days": [
            {"label": t("m2.modals.snooze_7d", norm_lang), "value": 7},
            {"label": t("m2.modals.snooze_14d", norm_lang), "value": 14},
            {"label": t("m2.modals.snooze_30d", norm_lang), "value": 30},
        ],
    }


def build_m2_modals_and_drawer(lang: str = DEFAULT_LANG) -> html.Div:
    """Dựng Slide-over Decision Drawer, Snooze Modal và Threshold Modal của Module 02."""
    norm_lang = normalize_lang(lang)
    snooze_opts = build_m2_filter_options([], [], lang=norm_lang)["snooze_days"]
    return html.Div(
        [
            dcc.Store(id="store-m2-drawer-sku", data=None),
            dcc.Store(id="store-m2-drawer-target", data="m3"),
            dcc.Store(id="store-m2-snooze-sku", data=None),
            # Slide-over Decision Drawer
            html.Div(
                id="m2DrawerBackdrop",
                n_clicks=0,
                style={"display": "none"},
                className="fixed inset-0 bg-slate-900/30 backdrop-blur-[1px] z-40",
            ),
            html.Aside(
                id="m2DecisionDrawer",
                className=(
                    "fixed top-0 right-0 h-full w-[460px] max-w-full bg-white shadow-2xl border-l border-slate-200 "
                    "z-50 transform translate-x-full transition-transform duration-200 flex flex-col justify-between"
                ),
                children=[
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.Span("", id="m2DrawerTypeBadge", className="inline-block px-2 py-0.5 rounded text-[11px] font-bold mb-1"),
                                            html.H3("", id="m2DrawerProductName", className="text-base font-bold text-slate-900"),
                                            html.P("", id="m2DrawerMeta", className="text-xs text-slate-500 mt-0.5 font-code"),
                                        ]
                                    ),
                                    html.Button("✕", id="btn-close-m2-drawer", n_clicks=0, className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 cursor-pointer"),
                                ],
                                className="flex items-start justify-between gap-3 pb-3 border-b border-slate-100",
                            ),
                            html.Div(id="m2DrawerBodyContent", className="space-y-4 text-xs mt-4"),
                        ],
                        className="p-5 overflow-y-auto flex-1",
                    ),
                    html.Div(
                        [
                            html.Button(
                                t("m2.drawer.btn_snooze", norm_lang),
                                id="btn-m2-drawer-snooze",
                                n_clicks=0,
                                className="px-3 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-white border border-slate-200 hover:bg-slate-100 cursor-pointer",
                            ),
                            html.Button(
                                t("m2.drawer.btn_primary_default", norm_lang),
                                id="btn-m2-drawer-primary",
                                n_clicks=0,
                                className="px-4 py-2 rounded-lg text-xs font-bold text-white bg-slate-900 hover:bg-slate-800 shadow-sm transition cursor-pointer",
                            ),
                        ],
                        className="p-4 border-t border-slate-200 bg-slate-50 flex items-center justify-between gap-2",
                    ),
                ],
            ),
            # Snooze Modal
            html.Div(
                id="snoozeModal",
                style={"display": "none"},
                className="fixed inset-0 bg-slate-900/60 z-50 items-center justify-center p-4 flex",
                children=html.Div(
                    className="bg-white rounded-2xl max-w-md w-full p-5 shadow-2xl border border-slate-200 space-y-4",
                    children=[
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.H3(t("m2.modals.snooze_title", norm_lang), id="m2SnoozeTitle", className="text-sm font-bold text-slate-900"),
                                        html.P("TV-LG-55C3", id="snoozeTargetTitle", className="text-xs font-semibold text-blue-700 mt-0.5 font-code"),
                                    ]
                                ),
                                html.Button("✕", id="btn-close-snooze-modal", n_clicks=0, className="text-slate-400 hover:text-slate-700 cursor-pointer"),
                            ],
                            className="flex items-start justify-between border-b border-slate-100 pb-3",
                        ),
                        html.Div(
                            [
                                html.Label(t("m2.modals.snooze_days_label", norm_lang), id="m2SnoozeDaysLabel", className="block text-xs font-semibold text-slate-700 mb-1.5"),
                                dcc.RadioItems(
                                    id="m2-snooze-days",
                                    options=snooze_opts,
                                    value=14,
                                    inline=True,
                                    className="flex gap-4 text-xs text-slate-800",
                                ),
                                html.Label(t("m2.modals.snooze_reason_label", norm_lang), id="m2SnoozeReasonLabel", className="block text-xs font-semibold text-slate-700 mt-3 mb-1.5"),
                                dcc.Textarea(
                                    id="m2-snooze-reason",
                                    placeholder=t("m2.modals.snooze_reason_placeholder", norm_lang),
                                    value="",
                                    className="w-full h-20 p-2.5 text-xs rounded-xl border border-slate-300 focus:outline-none focus:border-slate-900",
                                ),
                                html.Div(id="m2-snooze-error", className="text-xs font-semibold text-rose-600 mt-1"),
                            ]
                        ),
                        html.Div(
                            [
                                html.Button(t("m2.modals.btn_cancel_snooze", norm_lang), id="btn-cancel-snooze-modal", n_clicks=0, className="px-3.5 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-slate-600 hover:bg-slate-50 cursor-pointer"),
                                html.Button(t("m2.modals.btn_confirm_snooze", norm_lang), id="btn-confirm-m2-snooze", n_clicks=0, className="px-4 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"),
                            ],
                            className="flex justify-end gap-2 pt-2 border-t border-slate-100",
                        ),
                    ],
                ),
            ),
            # Threshold Modal
            html.Div(
                id="m2ThresholdModal",
                style={"display": "none"},
                className="fixed inset-0 bg-slate-900/40 z-50 items-center justify-center p-4 flex",
                children=html.Div(
                    className="bg-white rounded-2xl max-w-md w-full p-5 shadow-xl border border-slate-200 space-y-4",
                    children=[
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.H3(t("m2.modals.threshold_title", norm_lang), id="m2ThresholdTitle", className="text-sm font-bold text-slate-900"),
                                        html.P(t("m2.modals.threshold_subtitle", norm_lang), id="m2ThresholdSubtitle", className="text-xs text-slate-500"),
                                    ]
                                ),
                                html.Button("✕", id="btn-close-m2-threshold", n_clicks=0, className="text-slate-400 hover:text-slate-600 cursor-pointer"),
                            ],
                            className="flex items-center justify-between border-b border-slate-100 pb-3",
                        ),
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Span(t("m2.modals.threshold_lt_label", norm_lang), id="m2ThresholdLtLabel", className="font-medium text-slate-700"),
                                        dcc.Input(
                                            id="m2LeadTimeInput",
                                            type="number",
                                            value=4,
                                            min=1,
                                            max=15,
                                            className="w-20 px-2.5 py-1 rounded border border-slate-300 text-right font-semibold font-code",
                                        ),
                                    ],
                                    className="flex items-center justify-between py-1.5",
                                ),
                                html.Div(
                                    [
                                        html.Span(t("m2.modals.threshold_buffer_label", norm_lang), id="m2ThresholdBufferLabel", className="font-medium text-slate-700"),
                                        html.Span(t("m2.modals.threshold_buffer_val", norm_lang), id="m2ThresholdBufferVal", className="px-2.5 py-1 rounded bg-slate-100 font-semibold text-slate-800"),
                                    ],
                                    className="flex items-center justify-between py-1.5",
                                ),
                                html.Div(
                                    [
                                        html.Strong(t("m2.modals.threshold_new_rule_title", norm_lang), id="m2ThresholdRuleTitle"),
                                        html.Span(t("m2.modals.threshold_new_rule_body", norm_lang), id="m2ThresholdRuleBody"),
                                    ],
                                    className="p-3 rounded-lg bg-blue-50 text-blue-900 border border-blue-200/80 leading-relaxed",
                                ),
                            ],
                            className="space-y-3 text-xs",
                        ),
                        html.Div(
                            [
                                html.Button(t("common.close", norm_lang), id="btn-cancel-m2-threshold", n_clicks=0, className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-100 cursor-pointer"),
                                html.Button(t("m2.modals.btn_save_threshold", norm_lang), id="btn-save-m2-threshold", n_clicks=0, className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800 cursor-pointer"),
                            ],
                            className="flex justify-end gap-2 pt-2 border-t border-slate-100",
                        ),
                    ],
                ),
            ),
        ]
    )


def build_m2_panel(
    services: Dict[str, Any],
    active: bool = False,
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> html.Main:
    """Dựng màn hình chính Module 02 (Parity V2)."""
    from src.dash_app.callbacks.m2_callbacks import render_m2_workspace

    norm_lang = normalize_lang(lang)
    init_ws = render_m2_workspace(services, filter_key="all", search="", role=role, lang=norm_lang)

    pills_spec = [
        ("all", t("m2.filters.pill_all", norm_lang), None, init_ws["counts"]["all"]),
        ("stagnant", t("m2.filters.pill_stagnant", norm_lang), "bg-amber-500", init_ws["counts"]["stagnant"]),
        ("dead", t("m2.filters.pill_dead", norm_lang), "bg-slate-600", init_ws["counts"]["dead"]),
        ("seasonal", t("m2.filters.pill_seasonal", norm_lang), "bg-amber-500", init_ws["counts"]["seasonal"]),
        ("stockout", t("m2.filters.pill_stockout", norm_lang), "bg-rose-600", init_ws["counts"]["stockout"]),
        ("incoming", t("m2.filters.pill_incoming", norm_lang), "bg-blue-600", init_ws["counts"]["incoming"]),
    ]

    pill_btns: List[Any] = []
    for k, lbl, dot, cnt in pills_spec:
        ch: List[Any] = []
        if dot:
            ch.append(html.Span(className=f"w-1.5 h-1.5 rounded-full {dot}"))
        ch.extend([
            html.Span(lbl, id=f"m2-pill-label-{k}"),
            html.Span(str(cnt), id=f"m2-pill-cnt-{k}", className="px-1 rounded bg-slate-200 text-slate-700 font-semibold text-[10px] tabular-nums ml-0.5 font-code"),
        ])
        pill_btns.append(html.Button(ch, id=f"m2-pill-{k}", n_clicks=0, className=init_ws["pill_classes"][k]))

    filter_opts = build_m2_filter_options(init_ws["brands_list"], init_ws["categories_list"], lang=norm_lang)

    return html.Main(
        id="panel-m2",
        style={"display": "flex" if active else "none"},
        className="tab-panel flex-1 min-w-0 bg-[#F8FAFC] overflow-y-auto custom-scrollbar px-5 py-4 flex-col gap-4",
        children=[
            dcc.Store(id="store-m2-filter", data="all"),
            dcc.Store(id="store-m2-lead-time", data=4),
            dcc.Store(id="store-m2-pareto", data=False),
            dcc.Download(id="m2-download-csv"),
            # 1. Header
            html.Header(
                [
                    html.Div(
                        [
                            html.Span(className="w-2.5 h-2.5 rounded-full bg-rose-600 pulse-red-dot shrink-0"),
                            html.H1(t("m2.header.title", norm_lang), id="m2HeaderTitle", className="text-xl font-bold tracking-tight text-slate-900"),
                            html.Span(init_ws["header_alert_badge"], id="m2HeaderAlertCountBadge", className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-600 text-white tracking-wide"),
                            html.Span(t("m2.header.ref_date_badge", norm_lang), id="m2RefDateBadge", className="px-2.5 py-1 rounded-md text-xs font-medium bg-slate-100 text-slate-600 border border-slate-200/80"),
                            html.Span(
                                [
                                    html.Span(t("m2.header.lead_time_label", norm_lang), id="m2LeadTimeLabel"),
                                    html.Strong(init_ws["lead_time_display"], id="m2LeadTimeDisplay", className="font-semibold text-slate-900"),
                                ],
                                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200/80",
                            ),
                        ],
                        className="flex flex-wrap items-center gap-2.5",
                    ),
                    html.Div(
                        [
                            html.Button(
                                [html.I(className="ph-bold ph-download-simple text-slate-500"), html.Span(t("m2.header.btn_export_csv", norm_lang), id="m2ExportCsvLabel")],
                                id="btn-m2-export-csv",
                                n_clicks=0,
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 shadow-2xs transition cursor-pointer",
                            ),
                            html.Button(
                                [html.I(className="ph-bold ph-sliders text-slate-500"), html.Span(t("m2.header.btn_threshold", norm_lang), id="m2ThresholdBtnLabel")],
                                id="btn-open-m2-threshold",
                                n_clicks=0,
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 shadow-2xs transition cursor-pointer",
                            ),
                        ],
                        className="flex items-center gap-2",
                    ),
                ],
                className="flex flex-wrap items-center justify-between gap-3 shrink-0",
            ),
            # 2. 4 Thẻ KPI
            html.Section(init_ws["kpi_cards"], id="m2-kpi-section", className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3.5 shrink-0"),
            # 3. Pie Chart Phân bổ Vốn kẹt + Khối Tóm tắt Pareto 80/20
            html.Section(
                [
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.H2(t("m2.charts.pie_title", norm_lang), id="m2PieTitle", className="text-xs font-bold uppercase tracking-wider text-slate-700"),
                                            html.P(t("m2.charts.pie_subtitle", norm_lang), id="m2PieSubtitle", className="text-[11px] text-slate-500 mt-0.5"),
                                        ]
                                    ),
                                    html.Span(t("m2.charts.pie_badge", norm_lang), id="m2PieBadge", className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 text-[10px] font-bold whitespace-nowrap"),
                                ],
                                className="flex flex-wrap items-start justify-between gap-2 px-4 pt-3.5 pb-1",
                            ),
                            dcc.Graph(id="m2-capital-chart", figure=init_ws.get("capital_fig", empty_figure(lang=norm_lang)), config={"displayModeBar": False}, className="px-2 pb-2"),
                        ],
                        className="xl:col-span-8 bg-white rounded-xl border border-slate-200/90 shadow-2xs overflow-hidden",
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(t("m2.charts.pareto_eyebrow", norm_lang), id="m2ParetoEyebrow", className="text-[11px] font-bold uppercase tracking-wider text-amber-800"),
                                    html.P(
                                        init_ws["pareto_card_children"],
                                        id="m2ParetoCardText",
                                        className="text-xs text-slate-700 mt-1.5 leading-relaxed",
                                    ),
                                ],
                                className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200/80",
                            ),
                            html.Div(
                                [
                                    html.Div(t("m2.charts.legend_title", norm_lang), id="m2LegendTitle", className="text-[11px] font-bold text-slate-700 mb-2"),
                                    html.Div([html.Span(className="w-2.5 h-2.5 rounded-sm bg-[#7F1D1D] shrink-0"), html.Span(t("m2.charts.legend_darkred", norm_lang), id="m2LegendDarkRed")], className="flex items-center gap-2 text-[11px] text-slate-600 mb-1"),
                                    html.Div([html.Span(className="w-2.5 h-2.5 rounded-sm bg-[#EA580C] shrink-0"), html.Span(t("m2.charts.legend_orange", norm_lang), id="m2LegendOrange")], className="flex items-center gap-2 text-[11px] text-slate-600 mb-1"),
                                    html.Div([html.Span(className="w-2.5 h-2.5 rounded-sm bg-[#F59E0B] shrink-0"), html.Span(t("m2.charts.legend_amber", norm_lang), id="m2LegendAmber")], className="flex items-center gap-2 text-[11px] text-slate-600"),
                                ],
                                className="p-3 rounded-xl bg-slate-50 border border-slate-200/70",
                            ),
                            html.Button(
                                init_ws["pareto_card_btn_text"],
                                id="btn-m2-pareto-card",
                                n_clicks=0,
                                className="w-full py-2 px-3 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition cursor-pointer",
                            ),
                        ],
                        className="xl:col-span-4 bg-white rounded-xl border border-slate-200/90 shadow-2xs p-4 flex flex-col justify-between gap-3",
                    ),
                ],
                className="grid grid-cols-1 xl:grid-cols-12 gap-4 shrink-0",
            ),
            # 4. Thanh Bộ lọc + Bảng 7 cột (.cell-hscroll)
            html.Section(
                [
                    html.Div(
                        [
                            html.Div(pill_btns, className="flex items-center gap-1.5 flex-wrap"),
                            html.Div(
                                [
                                    dcc.Input(
                                        id="m2-search-input",
                                        type="text",
                                        debounce=True,
                                        value="",
                                        placeholder=t("m2.filters.search_placeholder", norm_lang),
                                        className="px-3 py-1 rounded-lg border border-slate-200 bg-slate-50 text-xs w-40 focus:outline-none focus:bg-white",
                                    ),
                                    dcc.Dropdown(
                                        id="m2BrandSelect",
                                        options=filter_opts["brand"],
                                        value="ALL",
                                        clearable=False,
                                        searchable=False,
                                        className="text-xs w-32",
                                    ),
                                    dcc.Dropdown(
                                        id="m2CategorySelect",
                                        options=filter_opts["category"],
                                        value="ALL",
                                        clearable=False,
                                        searchable=False,
                                        className="text-xs w-36",
                                    ),
                                    dcc.Dropdown(
                                        id="m2SortSelect",
                                        options=filter_opts["sort"],
                                        value="urgent",
                                        clearable=False,
                                        searchable=False,
                                        className="text-xs w-40",
                                    ),
                                    html.Button(
                                        t("m2.filters.btn_restore_snoozed", norm_lang),
                                        id="btn-m2-restore-snoozed",
                                        n_clicks=0,
                                        className="px-2.5 py-1 rounded-lg border border-slate-200 text-[11px] font-medium text-slate-600 hover:bg-slate-100 cursor-pointer whitespace-nowrap",
                                    ),
                                ],
                                className="flex items-center gap-2 flex-wrap shrink-0",
                            ),
                        ],
                        className="border-b border-slate-200/80 px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2",
                    ),
                    html.Div(
                        html.Table(
                            [
                                html.Thead(
                                    html.Tr(
                                        [
                                            html.Th("☐", className="py-2.5 pl-3 pr-1 text-center text-slate-400 w-[32px]"),
                                            html.Th(t("m2.table.th_product", norm_lang), id="m2ThProduct", className="py-2.5 px-2.5 w-[20%]"),
                                            html.Th(t("m2.table.th_stock", norm_lang), id="m2ThStock", className="py-2.5 px-2.5 w-[15%]"),
                                            html.Th(t("m2.table.th_runway", norm_lang), id="m2ThRunway", className="py-2.5 px-2.5 w-[17%]"),
                                            html.Th(t("m2.table.th_risk", norm_lang), id="m2ThRisk", className="py-2.5 px-2.5 w-[12%]"),
                                            html.Th(t("m2.table.th_cause", norm_lang), id="m2ThCause", className="py-2.5 px-2.5 w-[18%]"),
                                            html.Th(t("m2.table.th_action", norm_lang), id="m2ThAction", className="py-2.5 px-2.5 text-right w-[15%]"),
                                        ],
                                        className="bg-slate-50/80 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500",
                                    )
                                ),
                                html.Tbody(init_ws["table_rows"], id="m2-alerts-table-body", className="divide-y divide-slate-200/60 text-xs"),
                            ],
                            className="w-full table-fixed text-left border-collapse",
                        ),
                        className="overflow-x-auto",
                    ),
                    # Footer legend & 80/20 pill
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(t("m2.table.footer_runway_lbl", norm_lang), id="m2FooterRunwayLbl", className="font-semibold text-slate-600"),
                                    html.Span([html.Span(className="w-2 h-2 rounded-xs bg-rose-600 inline-block mr-1"), html.Span(t("m2.table.footer_oos", norm_lang), id="m2FooterOos")], className="inline-flex items-center"),
                                    html.Span([html.Span(className="w-2 h-2 rounded-xs bg-slate-700 inline-block mr-1"), html.Span(t("m2.table.footer_frozen", norm_lang), id="m2FooterFrozen")], className="inline-flex items-center"),
                                    html.Span([html.Span(className="w-2 h-2 rounded-xs bg-amber-500 inline-block mr-1"), html.Span(t("m2.table.footer_slow", norm_lang), id="m2FooterSlow")], className="inline-flex items-center"),
                                    html.Span([html.Span(className="w-2 h-2 rounded-xs bg-blue-600 inline-block mr-1"), html.Span(t("m2.table.footer_incoming", norm_lang), id="m2FooterIncoming")], className="inline-flex items-center"),
                                ],
                                className="flex items-center flex-wrap gap-3.5 text-[11px] text-slate-500",
                            ),
                            html.Div(
                                [
                                    html.Span(init_ws["footer_pareto_text"], id="m2FooterParetoText", className="text-[11px] font-medium text-amber-900"),
                                    html.Span(" — "),
                                    html.Button(init_ws["pareto_filter_btn_text"], id="btn-m2-pareto-filter", n_clicks=0, className="text-[11px] font-bold text-amber-900 underline hover:text-amber-700 cursor-pointer"),
                                ],
                                className="px-3 py-1 rounded-full bg-amber-50 border border-amber-200/80",
                            ),
                        ],
                        className="px-4 py-2.5 bg-slate-50/70 border-t border-slate-200/60 flex flex-wrap items-center justify-between gap-2",
                    ),
                ],
                className="bg-white border border-slate-200/90 rounded-xl shadow-2xs overflow-hidden shrink-0 flex flex-col",
            ),
        ],
    )
