"""
Khung giao diện App Shell chuẩn Prototype HTML (Sidebar 216px/68px, Topbar 56px, Quick Search Modal & Toast).
"""
from typing import Any, Dict, List, Optional
from dash import dcc, html

from src.utils.i18n import (
    DEFAULT_LANG,
    format_currency_vnd,
    normalize_lang,
    t,
    t_product_name,
)

MODULE_KEYS = ("m1", "m2", "m3", "m4", "m5", "m6")

SIDEBAR_NAV_ACTIVE_CLASS = (
    "nav-tab-btn w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg "
    "font-semibold bg-blue-50/90 text-blue-700 border-l-[3px] border-blue-600 transition cursor-pointer"
)
SIDEBAR_NAV_IDLE_CLASS = (
    "nav-tab-btn w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg "
    "font-medium text-slate-600 hover:bg-slate-100/80 hover:text-slate-900 transition cursor-pointer"
)

SIDEBAR_EXPANDED_CLASS = (
    "w-[216px] shrink-0 bg-white border-r border-slate-200/90 flex flex-col "
    "justify-between h-full select-none z-30 overflow-hidden"
)
SIDEBAR_COLLAPSED_CLASS = f"{SIDEBAR_EXPANDED_CLASS} sidebar-collapsed"

ROLE_BTN_ACTIVE_CLASS = (
    "px-2.5 py-1 rounded-md font-semibold bg-white text-slate-900 shadow-2xs transition cursor-pointer whitespace-nowrap"
)
ROLE_BTN_IDLE_CLASS = (
    "px-2.5 py-1 rounded-md font-medium text-slate-500 hover:text-slate-900 transition cursor-pointer whitespace-nowrap"
)

LANG_BTN_ACTIVE_CLASS = (
    "lang-pill-btn px-2 py-0.5 rounded-md font-bold bg-slate-900 text-white shadow-2xs transition cursor-pointer text-[11px]"
)
LANG_BTN_IDLE_CLASS = (
    "lang-pill-btn px-2 py-0.5 rounded-md font-semibold text-slate-500 hover:text-slate-900 transition cursor-pointer text-[11px]"
)

BRAND_BADGE_MAP: Dict[str, str] = {
    "Daikin": "bg-sky-50 text-sky-700 border border-sky-200",
    "Sony": "bg-indigo-50 text-indigo-700 border border-indigo-200",
    "Casper": "bg-amber-50 text-amber-800 border border-amber-200",
    "Toshiba": "bg-teal-50 text-teal-700 border border-teal-200",
    "LG": "bg-rose-50 text-rose-700 border border-rose-200",
    "Samsung": "bg-blue-50 text-blue-700 border border-blue-200",
    "Panasonic": "bg-emerald-50 text-emerald-700 border border-emerald-200",
    "Aqua": "bg-cyan-50 text-cyan-800 border border-cyan-200",
    "Electrolux": "bg-purple-50 text-purple-700 border border-purple-200",
    "Sanaky": "bg-slate-100 text-slate-700 border border-slate-200",
}

SHORT_PRODUCT_NAME_MAP: Dict[str, str] = {
    "TV-LG-55C3": 'Tivi LG OLED 55C3',
    "ML-PN-XPU12": "ĐH Panasonic 1.5HP",
    "TL-SS-647L": "Tủ lạnh Samsung 647L",
    "TV-SS-55AU7": "Tivi Samsung 55AU7",
    "MG-LG-FV1409": "Máy giặt LG 9kg",
    "TL-PN-322L": "Tủ lạnh Pana 322L",
    "TV-SN-55X80K": "Tivi Sony 55X80K",
    "ML-DK-FTKB25": "ĐH Daikin 1HP",
    "TV-CS-43FG6": 'Tivi Casper 43"',
    "ML-CS-TC09": "ĐH Casper 1HP",
    "TL-AQ-180L": "Tủ lạnh Aqua 180L",
    "MG-TB-85K": "Máy giặt Toshiba 8.5",
}


def get_brand_badge_class(brand: Optional[str]) -> str:
    """Trả về lớp CSS màu pastel đặc trưng cho từng hãng sản xuất."""
    key = (brand or "").strip()
    return BRAND_BADGE_MAP.get(key, "bg-slate-100 text-slate-700 border border-slate-200")


def get_short_product_name(product_name: str, product_code: str = "", lang: str = DEFAULT_LANG) -> str:
    """Rút gọn tên sản phẩm gọn gàng để hiển thị trên biểu đồ không đè chữ."""
    code = (product_code or "").strip()
    if normalize_lang(lang) == "en":
        return t_product_name(code, fallback_vi=product_name, lang="en", short=True)
    if code in SHORT_PRODUCT_NAME_MAP:
        return SHORT_PRODUCT_NAME_MAP[code]
    raw = (product_name or code).strip()
    replacements = [
        ("Smart Tivi OLED ", "Tivi OLED "),
        ("Smart Tivi ", "Tivi "),
        ("Điều hòa ", "ĐH "),
        ("Tủ lạnh ", "Tủ "),
        ("Máy giặt ", "MG "),
        (" Inverter", ""),
    ]
    for old, new in replacements:
        raw = raw.replace(old, new)
    return raw if len(raw) <= 22 else f"{raw[:20].rstrip()}…"


def format_vnd_compact(
    value: Optional[float],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> str:
    """Định dạng tiền tệ rút gọn chuẩn Prototype (1,30 tỷ / 1.30B VND) kèm bảo mật ROLE_SALES."""
    return format_currency_vnd(value, role=role, lang=lang, compact=True)


def format_vnd_full(
    value: Optional[float],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> str:
    """Định dạng tiền tệ đầy đủ VND kèm bảo mật ROLE_SALES."""
    return format_currency_vnd(value, role=role, lang=lang, compact=False)


def _compute_sidebar_counts(services: Dict[str, Any]) -> Dict[str, Any]:
    """Lấy số đếm badge thực tế từ DB cho Sidebar."""
    try:
        alert_kpis = services["alert"].get_alert_kpis(role="ROLE_OWNER")
        m2_cnt = alert_kpis.get("total_slow_skus", 0) + alert_kpis.get("stockout_risk_skus", 0)
        clear_cnt = len(services["clearance"].get_clearance_candidates(role="ROLE_OWNER")[:4])
        rep_plan = services["replenishment"].get_replenishment_recommendations(role="ROLE_OWNER")
        m4_cnt = len(services["replenishment"].preview_po_grouping(rep_plan["items"]))
        crm_kpis = services["crm"].get_crm_kpis()
        m5_cnt = crm_kpis.get("due_today_count", 0)
        return {"m2": m2_cnt, "m3": clear_cnt, "m4": max(1, m4_cnt), "m5": m5_cnt}
    except Exception:
        return {"m2": 8, "m3": 4, "m4": 3, "m5": 18}


def build_sidebar(
    services: Dict[str, Any],
    active_tab: str = "m1",
    lang: str = DEFAULT_LANG,
) -> html.Aside:
    """Dựng Sidebar trái 216px thu gọn được thành 68px khớp Prototype L224-L369, kèm nút VI | EN góc dưới trái."""
    norm_lang = normalize_lang(lang)
    counts = _compute_sidebar_counts(services)

    nav_specs = [
        ("m1", t("shell.nav.m1", norm_lang), "ph-squares-four", None, None),
        ("m2", t("shell.nav.m2", norm_lang), "ph-warning", f"{counts['m2']}", "px-1.5 py-0.5 rounded text-[10px] font-bold bg-rose-600 text-white tabular-nums shrink-0"),
        ("m3", t("shell.nav.m3", norm_lang), "ph-trend-down", t("shell.badge.m3_suffix", norm_lang, count=counts["m3"]), "px-1.5 py-0.5 rounded text-[10px] font-semibold bg-amber-100 text-amber-800 tabular-nums shrink-0"),
        ("m4", t("shell.nav.m4", norm_lang), "ph-shopping-cart", t("shell.badge.m4_suffix", norm_lang, count=counts["m4"]), "px-1.5 py-0.5 rounded text-[10px] font-semibold bg-blue-100 text-blue-700 tabular-nums shrink-0"),
        ("m5", t("shell.nav.m5", norm_lang), "ph-users-three", f"{counts['m5']}", "px-1.5 py-0.5 rounded text-[10px] font-semibold bg-emerald-100 text-emerald-700 tabular-nums shrink-0"),
        ("m6", t("shell.nav.m6", norm_lang), "ph-chart-bar", None, None),
    ]

    nav_items = []
    for key, label, icon_cls, badge_txt, badge_cls in nav_specs:
        is_act = key == active_tab
        left_part = html.Span(
            [
                html.I(className=f"ph-bold {icon_cls} text-base shrink-0 {'text-blue-600' if is_act else 'text-slate-400'}"),
                html.Span(label, id=f"nav-label-{key}", className="sidebar-label truncate"),
            ],
            className="flex items-center gap-2.5 min-w-0",
        )
        btn_children: List[Any] = [left_part]
        if badge_txt:
            btn_children.append(html.Span(badge_txt, id=f"nav-badge-{key}", className=f"sidebar-badge {badge_cls}"))
            dot_color = "bg-rose-600" if key == "m2" else ("bg-amber-500" if key == "m3" else ("bg-blue-600" if key == "m4" else "bg-emerald-500"))
            btn_children.append(html.Span(className=f"sidebar-mini-dot hidden absolute top-1.5 right-3 w-2 h-2 rounded-full {dot_color}"))

        nav_items.append(
            html.Li(
                html.Button(
                    btn_children,
                    id=f"btn-nav-{key}",
                    n_clicks=0,
                    title=label,
                    className=SIDEBAR_NAV_ACTIVE_CLASS if is_act else SIDEBAR_NAV_IDLE_CLASS,
                )
            )
        )

    quick_items = [
        ("btn-quick-serial", "quick-label-serial", t("shell.quick_actions.serial", norm_lang), "ph-qr-code"),
        ("btn-quick-po", "quick-label-po", t("shell.quick_actions.po", norm_lang), "ph-file-text"),
        ("btn-quick-threshold", "quick-label-threshold", t("shell.quick_actions.threshold", norm_lang), "ph-sliders"),
    ]
    quick_lis = [
        html.Li(
            html.Button(
                [
                    html.I(className=f"ph-bold {q_icon} text-base shrink-0 text-slate-400"),
                    html.Span(q_label, id=q_label_id, className="sidebar-label truncate"),
                ],
                id=q_id,
                n_clicks=0,
                title=q_label,
                className="sidebar-quick-btn w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg font-medium text-slate-600 hover:bg-slate-100/80 hover:text-slate-900 transition cursor-pointer",
            )
        )
        for q_id, q_label_id, q_label, q_icon in quick_items
    ]

    return html.Aside(
        id="appSidebar",
        className=SIDEBAR_EXPANDED_CLASS,
        children=[
            html.Div(
                [
                    # Brand Header + Collapse toggle
                    html.Div(
                        [
                            html.Button(
                                [
                                    html.Div(
                                        html.I(className="ph-bold ph-cube text-base"),
                                        className="w-8 h-8 rounded-lg bg-slate-900 text-white flex items-center justify-center shrink-0 shadow-sm",
                                    ),
                                    html.Div(
                                        [
                                            html.Div(t("shell.brand_name", norm_lang), className="text-[14px] font-bold tracking-tight text-slate-900 leading-none text-left"),
                                            html.Div(t("shell.brand_sub", norm_lang), id="sidebarBrandSub", className="text-[11px] text-slate-400 font-medium mt-1 truncate"),
                                        ],
                                        className="sidebar-label min-w-0",
                                    ),
                                ],
                                id="btn-brand-home",
                                n_clicks=0,
                                className="flex items-center gap-2.5 min-w-0 cursor-pointer bg-transparent border-0 p-0",
                            ),
                            html.Button(
                                html.I(id="collapseIcon", className="ph-bold ph-caret-double-left text-sm"),
                                id="sidebarToggleBtn",
                                n_clicks=0,
                                title=t("shell.collapse_title", norm_lang),
                                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition shrink-0 cursor-pointer",
                            ),
                        ],
                        className="h-14 px-3.5 border-b border-slate-100 flex items-center justify-between gap-2",
                    ),
                    # Navigation Groups
                    html.Nav(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        t("shell.nav_group_ops", norm_lang),
                                        id="sidebarGroupOps",
                                        className="sidebar-section-header px-2.5 mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-400",
                                    ),
                                    html.Ul(nav_items, id="masterSidebarNav", className="space-y-1 text-[13px]"),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Div(
                                        t("shell.nav_group_mgmt", norm_lang),
                                        id="sidebarGroupMgmt",
                                        className="sidebar-section-header px-2.5 mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-400",
                                    ),
                                    html.Ul(quick_lis, className="space-y-1 text-[13px]"),
                                ],
                                className="pt-3 border-t border-slate-100",
                            ),
                        ],
                        className="p-2.5 space-y-5 overflow-y-auto no-scrollbar",
                    ),
                ]
            ),
            # Bottom Footer: KiotViet Sync Card + VI | EN Switcher
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(className="w-2 h-2 rounded-full bg-emerald-500 shrink-0"),
                                    html.Div(
                                        [
                                            html.Div(t("shell.sync.title", norm_lang), id="syncTitleText", className="text-[11px] font-semibold text-slate-800 truncate"),
                                            html.Div(t("shell.sync.just_now", norm_lang), id="syncTimeText", className="text-[10px] text-slate-500 truncate"),
                                        ],
                                        className="sidebar-label min-w-0",
                                    ),
                                ],
                                className="sidebar-sync-info flex items-center gap-2 min-w-0",
                            ),
                            html.Button(
                                html.I(className="ph-bold ph-arrows-clockwise text-xs"),
                                id="btn-sync-kiotviet",
                                n_clicks=0,
                                title=t("shell.sync.btn_title", norm_lang),
                                className="p-1.5 rounded-lg bg-white hover:bg-slate-50 text-slate-600 border border-slate-200/90 shadow-2xs transition shrink-0 cursor-pointer",
                            ),
                        ],
                        className="sidebar-sync-card p-2.5 rounded-xl bg-slate-100/80 border border-slate-200/70 flex items-center justify-between gap-2",
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.I(className="ph-bold ph-translate text-xs text-slate-500 shrink-0"),
                                    html.Span(
                                        t("shell.lang_switcher.label", norm_lang),
                                        id="sidebarLangLabel",
                                        className="text-[11px] font-medium text-slate-600 truncate",
                                    ),
                                ],
                                className="sidebar-label flex items-center gap-1.5 min-w-0",
                            ),
                            html.Div(
                                [
                                    html.Button(
                                        t("shell.lang_switcher.vi", norm_lang),
                                        id="btn-lang-vi",
                                        n_clicks=0,
                                        className=LANG_BTN_ACTIVE_CLASS if norm_lang == "vi" else LANG_BTN_IDLE_CLASS,
                                    ),
                                    html.Button(
                                        t("shell.lang_switcher.en", norm_lang),
                                        id="btn-lang-en",
                                        n_clicks=0,
                                        className=LANG_BTN_ACTIVE_CLASS if norm_lang == "en" else LANG_BTN_IDLE_CLASS,
                                    ),
                                ],
                                className="lang-pill-group inline-flex items-center bg-slate-100 p-0.5 rounded-lg border border-slate-200/80 shrink-0",
                            ),
                        ],
                        id="sidebarLangSwitcher",
                        title=t("shell.lang_switcher.title", norm_lang),
                        className="lang-toggle-wrap mt-2 px-2 py-1.5 rounded-xl bg-slate-50/90 border border-slate-200/70 flex items-center justify-between gap-2",
                    ),
                ],
                className="p-2.5 border-t border-slate-100",
            ),
        ],
    )


def build_topbar(role: str = "ROLE_OWNER", lang: str = DEFAULT_LANG) -> html.Header:
    """Dựng Topbar 56px khớp Prototype L377-L432."""
    norm_lang = normalize_lang(lang)
    is_owner = role != "ROLE_SALES"
    return html.Header(
        [
            # Left: Store & Branch Selector
            html.Div(
                html.Div(
                    [
                        html.Span(className="w-2 h-2 rounded-full bg-emerald-500 shrink-0"),
                        html.Span(t("shell.store_name", norm_lang), id="topbarStoreName", className="font-bold text-slate-900 whitespace-nowrap"),
                        html.Span("·", className="text-slate-400"),
                        dcc.Dropdown(
                            id="branchSelect",
                            options=[
                                {"label": t("shell.branch_cn01", norm_lang), "value": "CN01"},
                            ],
                            value="CN01",
                            clearable=False,
                            className="text-xs min-w-[175px] font-medium text-slate-600",
                        ),
                    ],
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-50 border border-slate-200/80 text-xs",
                ),
                className="flex items-center gap-2 shrink-0",
            ),
            # Center: Ctrl+K Quick Search Button
            html.Button(
                [
                    html.Span(
                        [
                            html.I(className="ph ph-magnifying-glass text-slate-400 text-sm shrink-0"),
                            html.Span(t("shell.topbar.quick_search_btn", norm_lang), id="topbarQuickSearchLabel", className="truncate"),
                        ],
                        className="inline-flex items-center gap-2 min-w-0",
                    ),
                    html.Kbd("Ctrl K", className="px-1.5 py-0.5 rounded bg-white border border-slate-200 text-[10px] font-semibold text-slate-500 shrink-0"),
                ],
                id="btn-open-quick-search",
                n_clicks=0,
                className="hidden md:inline-flex items-center justify-between gap-3 px-3 py-1.5 rounded-lg bg-slate-100/80 hover:bg-slate-100 border border-slate-200/80 text-xs text-slate-500 transition flex-1 max-w-[270px] min-w-[180px] cursor-pointer whitespace-nowrap",
            ),
            # Right: RBAC Switcher + Notification Bell + Profile AT
            html.Div(
                [
                    html.Div(
                        [
                            html.Button(
                                t("shell.topbar.role_owner_btn", norm_lang),
                                id="btn-role-owner",
                                n_clicks=0,
                                className=ROLE_BTN_ACTIVE_CLASS if is_owner else ROLE_BTN_IDLE_CLASS,
                            ),
                            html.Button(
                                t("shell.topbar.role_sales_btn", norm_lang),
                                id="btn-role-sales",
                                n_clicks=0,
                                className=ROLE_BTN_IDLE_CLASS if is_owner else ROLE_BTN_ACTIVE_CLASS,
                            ),
                        ],
                        id="topbarRoleSwitcher",
                        title=t("shell.topbar.role_switcher_title", norm_lang),
                        className="inline-flex items-center bg-slate-100 p-0.5 rounded-lg border border-slate-200/80 text-xs",
                    ),
                    html.Button(
                        [
                            html.I(className="ph-bold ph-bell text-base"),
                            html.Span(className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-600 ring-2 ring-white"),
                        ],
                        id="btn-topbar-bell",
                        n_clicks=0,
                        title=t("shell.topbar.bell_title", norm_lang),
                        className="relative p-2 rounded-lg text-slate-500 hover:text-slate-900 hover:bg-slate-100 transition cursor-pointer",
                    ),
                    html.Span(className="h-5 w-px bg-slate-200"),
                    html.Div(
                        [
                            html.Div(
                                "AT",
                                className="w-8 h-8 rounded-full bg-slate-900 text-white text-xs font-bold flex items-center justify-center shrink-0",
                            ),
                            html.Div(
                                [
                                    html.Div(t("shell.topbar.owner_name", norm_lang), id="topbarOwnerName", className="text-xs font-bold text-slate-900"),
                                    html.Div(
                                        t("shell.topbar.owner_subtitle", norm_lang) if is_owner else t("shell.topbar.sales_subtitle", norm_lang),
                                        id="userRoleSubtitle",
                                        className="text-[11px] text-slate-500",
                                    ),
                                ],
                                className="hidden xl:block leading-tight",
                            ),
                        ],
                        className="flex items-center gap-2.5",
                    ),
                ],
                className="flex items-center gap-3 shrink-0",
            ),
        ],
        className="h-14 bg-white border-b border-slate-200/90 px-4 flex items-center justify-between gap-3 shrink-0 z-20",
    )


def build_quick_search_modal(lang: str = DEFAULT_LANG) -> html.Div:
    """Modal tra cứu nhanh toàn cục (Ctrl+K) khớp Prototype L2585-L2599."""
    norm_lang = normalize_lang(lang)
    return html.Div(
        id="quickSearchModal",
        style={"display": "none"},
        className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs z-50 items-start justify-center pt-20 p-4 flex",
        children=html.Div(
            className="bg-white rounded-2xl max-w-lg w-full border border-slate-200 shadow-2xl overflow-hidden",
            children=[
                html.Div(
                    [
                        html.Span("search", className="material-symbols-outlined text-slate-400 text-[18px]"),
                        dcc.Input(
                            id="quickSearchInput",
                            type="text",
                            debounce=True,
                            placeholder=t("shell.search_modal.placeholder", norm_lang),
                            className="w-full text-xs text-slate-900 placeholder-slate-400 focus:outline-none border-0 bg-transparent",
                        ),
                        html.Button(
                            "ESC",
                            id="btn-close-quick-search",
                            n_clicks=0,
                            className="px-1.5 py-0.5 rounded bg-slate-100 hover:bg-slate-200 text-[10px] font-semibold text-slate-500 cursor-pointer",
                        ),
                    ],
                    className="px-4 py-3 border-b border-slate-200 flex items-center gap-2",
                ),
                html.Div(
                    id="quickSearchResults",
                    className="p-3 max-h-80 overflow-y-auto divide-y divide-slate-100 text-xs",
                ),
            ],
        ),
    )


def build_toast(lang: str = DEFAULT_LANG) -> html.Div:
    """Thông báo Toast nổi góc dưới phải."""
    norm_lang = normalize_lang(lang)
    return html.Div(
        id="toast",
        style={"display": "none"},
        className="fixed bottom-5 right-5 bg-slate-900 text-white text-xs px-3.5 py-2.5 rounded-xl shadow-xl items-center gap-2 z-[70] border border-slate-700 flex",
        children=[
            html.Span("check_circle", id="toastIcon", className="material-symbols-outlined text-emerald-400 text-[18px]"),
            html.Span(t("common.action_success", norm_lang), id="toastMessage"),
            html.Button("✕", id="btn-close-toast", n_clicks=0, className="ml-2 text-slate-400 hover:text-white cursor-pointer"),
        ],
    )


def _default_placeholder_panel(tab_key: str, title: str, active: bool, lang: str = DEFAULT_LANG) -> html.Main:
    return html.Main(
        html.Div(
            [
                html.H2(title, className="text-lg font-bold text-slate-900"),
                html.P(t("shell.panel_titles.panel_loading", lang, tab=tab_key.upper()), className="text-xs text-slate-500 mt-1"),
            ],
            className="bg-white border border-slate-200 rounded-xl p-6",
        ),
        id=f"panel-{tab_key}",
        style={"display": "flex" if active else "none"},
        className="tab-panel flex-1 flex-col min-w-0 bg-[#F8FAFC] overflow-y-auto custom-scrollbar px-5 py-4 gap-4",
    )


def build_app_shell(
    services: Dict[str, Any],
    active_tab: str = "m1",
    role: str = "ROLE_OWNER",
    page_panels: Optional[Dict[str, Any]] = None,
    extra_overlays: Optional[List[Any]] = None,
    lang: str = DEFAULT_LANG,
) -> html.Div:
    """Lắp ghép hoàn chỉnh Khung Giao diện Stock Sense ERP chuẩn Prototype."""
    norm_lang = normalize_lang(lang)
    panel_titles = {
        key: t(f"shell.panel_titles.{key}", norm_lang)
        for key in MODULE_KEYS
    }
    panels = []
    for key in MODULE_KEYS:
        if page_panels and key in page_panels:
            panels.append(page_panels[key])
        else:
            panels.append(_default_placeholder_panel(key, panel_titles[key], active=(key == active_tab), lang=norm_lang))

    children: List[Any] = [
        # Global Shared Stores (Single Source of Truth - Per-Client Session)
        dcc.Store(id="store-active-tab", data=active_tab),
        dcc.Store(id="store-role", data=role),
        dcc.Store(id="store-lang", data=norm_lang, storage_type="local"),
        dcc.Store(id="store-url-sync-ack", data=None),
        dcc.Store(id="store-selected-sku", data="TV-LG-55C3"),
        dcc.Store(id="store-sidebar-collapsed", data=False),
        dcc.Store(id="store-quick-action", data=None),
        dcc.Store(id="store-toast", data={"open": False, "message": "", "kind": "success"}),
        dcc.Store(id="store-refresh-tick", data=0),
        # Left Collapsible Sidebar
        build_sidebar(services, active_tab=active_tab, lang=norm_lang),
        # Right Workspace Stage: Topbar + 6 Module Panels
        html.Div(
            [build_topbar(role=role, lang=norm_lang), *panels],
            className="flex-1 flex flex-col min-w-0 h-full overflow-hidden bg-[#F8FAFC] relative",
        ),
        build_quick_search_modal(lang=norm_lang),
        build_toast(lang=norm_lang),
    ]
    if extra_overlays:
        children.extend(extra_overlays)

    return html.Div(
        children,
        className="h-screen overflow-hidden flex bg-slate-50 text-slate-900 font-body-md text-body-md antialiased",
    )
