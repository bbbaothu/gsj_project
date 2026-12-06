"""
Callbacks toàn cục cho App Shell: Điều hướng 6 Modules, Sidebar thu gọn, RBAC Toggle, Quick Search Ctrl+K & Toast.
"""
from typing import Any, Dict, List, Optional, Tuple
import dash
from dash import Input, Output, State, html

from src.dash_app.components.layout_shell import (
    LANG_BTN_ACTIVE_CLASS,
    LANG_BTN_IDLE_CLASS,
    MODULE_KEYS,
    ROLE_BTN_ACTIVE_CLASS,
    ROLE_BTN_IDLE_CLASS,
    SIDEBAR_COLLAPSED_CLASS,
    SIDEBAR_EXPANDED_CLASS,
    SIDEBAR_NAV_ACTIVE_CLASS,
    SIDEBAR_NAV_IDLE_CLASS,
    _compute_sidebar_counts,
    format_vnd_full,
)
from src.utils.i18n import (
    DEFAULT_LANG,
    matches_product_search,
    normalize_lang,
    t,
    t_product_name,
    t_status,
)


def handle_role_switch(
    triggered_id: Optional[str],
    current_role: str,
    lang: str = DEFAULT_LANG,
) -> Tuple[str, str, str, str]:
    """Pure logic chuyển đổi vai trò RBAC OWNER <-> SALES."""
    new_role = current_role
    if triggered_id == "btn-role-sales":
        new_role = "ROLE_SALES"
    elif triggered_id == "btn-role-owner":
        new_role = "ROLE_OWNER"

    norm_lang = normalize_lang(lang)
    is_owner = new_role != "ROLE_SALES"
    owner_cls = ROLE_BTN_ACTIVE_CLASS if is_owner else ROLE_BTN_IDLE_CLASS
    sales_cls = ROLE_BTN_IDLE_CLASS if is_owner else ROLE_BTN_ACTIVE_CLASS
    subtitle = t("shell.topbar.owner_subtitle", norm_lang) if is_owner else t("shell.topbar.sales_subtitle", norm_lang)
    return new_role, owner_cls, sales_cls, subtitle


def handle_lang_switch(triggered_id: Optional[str], current_lang: Optional[str]) -> str:
    """Pure logic chuyển đổi ngôn ngữ VI <-> EN cho nút góc dưới trái Sidebar."""
    if triggered_id == "btn-lang-en":
        return "en"
    if triggered_id == "btn-lang-vi":
        return "vi"
    return normalize_lang(current_lang)


def build_shell_i18n_updates(
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Dựng toàn bộ chuỗi & thuộc tính đa ngôn ngữ cho App Shell theo từng phiên client."""
    norm_lang = normalize_lang(lang)
    is_owner = role != "ROLE_SALES"
    counts = _compute_sidebar_counts(services)
    return {
        "lang": norm_lang,
        "nav_labels": {k: t(f"shell.nav.{k}", norm_lang) for k in MODULE_KEYS},
        "nav_badges": {
            "m3": t("shell.badge.m3_suffix", norm_lang, count=counts["m3"]),
            "m4": t("shell.badge.m4_suffix", norm_lang, count=counts["m4"]),
        },
        "quick_labels": {
            "serial": t("shell.quick_actions.serial", norm_lang),
            "po": t("shell.quick_actions.po", norm_lang),
            "threshold": t("shell.quick_actions.threshold", norm_lang),
        },
        "brand_sub": t("shell.brand_sub", norm_lang),
        "collapse_title": t("shell.collapse_title", norm_lang),
        "group_ops": t("shell.nav_group_ops", norm_lang),
        "group_mgmt": t("shell.nav_group_mgmt", norm_lang),
        "sync_title": t("shell.sync.title", norm_lang),
        "sync_time": t("shell.sync.just_now", norm_lang),
        "sync_btn_title": t("shell.sync.btn_title", norm_lang),
        "lang_label": t("shell.lang_switcher.label", norm_lang),
        "lang_title": t("shell.lang_switcher.title", norm_lang),
        "lang_vi_cls": LANG_BTN_ACTIVE_CLASS if norm_lang == "vi" else LANG_BTN_IDLE_CLASS,
        "lang_en_cls": LANG_BTN_ACTIVE_CLASS if norm_lang == "en" else LANG_BTN_IDLE_CLASS,
        "store_name": t("shell.store_name", norm_lang),
        "branch_options": [{"label": t("shell.branch_cn01", norm_lang), "value": "CN01"}],
        "quick_search_btn": t("shell.topbar.quick_search_btn", norm_lang),
        "role_owner_btn": t("shell.topbar.role_owner_btn", norm_lang),
        "role_sales_btn": t("shell.topbar.role_sales_btn", norm_lang),
        "role_switcher_title": t("shell.topbar.role_switcher_title", norm_lang),
        "bell_title": t("shell.topbar.bell_title", norm_lang),
        "owner_name": t("shell.topbar.owner_name", norm_lang),
        "role_subtitle": t("shell.topbar.owner_subtitle", norm_lang) if is_owner else t("shell.topbar.sales_subtitle", norm_lang),
        "search_placeholder": t("shell.search_modal.placeholder", norm_lang),
    }


def handle_tab_navigation(
    triggered_id: Optional[str], current_tab: str
) -> Tuple[str, List[str], List[Dict[str, str]], Optional[str]]:
    """Pure logic điều hướng 6 Module, Chuông thông báo & Quick Actions bên Sidebar."""
    target_tab = current_tab if current_tab in MODULE_KEYS else "m1"
    quick_action: Optional[str] = None

    if triggered_id in ("btn-nav-m1", "btn-brand-home"):
        target_tab = "m1"
    elif triggered_id in ("btn-nav-m2", "btn-topbar-bell"):
        target_tab = "m2"
    elif triggered_id == "btn-nav-m3":
        target_tab = "m3"
    elif triggered_id == "btn-nav-m4":
        target_tab = "m4"
    elif triggered_id == "btn-nav-m5":
        target_tab = "m5"
    elif triggered_id == "btn-nav-m6":
        target_tab = "m6"
    elif triggered_id == "btn-quick-serial":
        target_tab = "m1"
        quick_action = "OPEN_M1_SERIAL_DRAWER"
    elif triggered_id == "btn-quick-po":
        target_tab = "m4"
        quick_action = "OPEN_M4_PO_MODAL"
    elif triggered_id == "btn-quick-threshold":
        target_tab = "m2"
        quick_action = "OPEN_M2_THRESHOLD_MODAL"

    nav_classes = [
        SIDEBAR_NAV_ACTIVE_CLASS if k == target_tab else SIDEBAR_NAV_IDLE_CLASS
        for k in MODULE_KEYS
    ]
    panel_styles = [
        {"display": "flex" if k == target_tab else "none"}
        for k in MODULE_KEYS
    ]
    return target_tab, nav_classes, panel_styles, quick_action


def handle_quick_search_query(
    query_text: Optional[str],
    services: Dict[str, Any],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
) -> List[Any]:
    """Tra cứu tức thời SKU, Serial/IMEI hoặc Đơn hàng trên DB thật (song ngữ VI/EN) và che giá vốn khi ROLE_SALES."""
    norm_lang = normalize_lang(lang)
    kw = (query_text or "").strip()
    df_prod_all = services["inventory"].get_products_dataframe(search="", role=role)
    if kw and not df_prod_all.empty:
        mask = df_prod_all.apply(
            lambda r: matches_product_search(
                kw,
                sku=str(r.get("product_code", "")),
                name_vi=str(r.get("product_name", "")),
                brand=str(r.get("brand", "")),
                extra_texts=[str(r.get("category_path", ""))],
            ),
            axis=1,
        )
        df_prod = df_prod_all[mask]
    else:
        df_prod = df_prod_all

    items: List[Any] = []

    if not df_prod.empty:
        for _, row in df_prod.head(6).iterrows():
            display_name = t_product_name(
                str(row["product_code"]),
                fallback_vi=str(row["product_name"]),
                lang=norm_lang,
            )
            sale_fmt = format_vnd_full(row["sale_price"], "ROLE_OWNER", lang=norm_lang)
            price_str = t("shell.search_modal.sale_price_label", norm_lang, price=sale_fmt)
            if role == "ROLE_SALES":
                cost_fmt = format_vnd_full(None, "ROLE_SALES", lang=norm_lang)
            else:
                cost_fmt = format_vnd_full(row["cost_price"], role, lang=norm_lang)
            cost_str = t("shell.search_modal.cost_price_label", norm_lang, price=cost_fmt)
            stock_str = t("shell.search_modal.stock_label", norm_lang, qty=int(row["stock_on_hand"]))

            items.append(
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(row["product_code"], className="font-mono font-bold text-slate-900 mr-2"),
                                html.Span(display_name, className="text-slate-700 font-medium"),
                            ],
                            className="truncate",
                        ),
                        html.Div(
                            [
                                html.Span(stock_str, className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold mr-2"),
                                html.Span(price_str, className="text-blue-700 font-semibold mr-2"),
                                html.Span(cost_str, className="text-slate-500"),
                            ],
                            className="text-[11px] shrink-0 whitespace-nowrap",
                        ),
                    ],
                    className="py-2 px-2 hover:bg-slate-50 rounded-lg flex items-center justify-between gap-2",
                )
            )

    if kw:
        df_ord_all = services["order"].get_orders_dataframe(search="")
        if not df_ord_all.empty:
            kw_low = kw.lower()
            ord_mask = df_ord_all.apply(
                lambda r: (
                    kw_low in str(r.get("order_code", "")).lower()
                    or kw_low in str(r.get("customer_name", "")).lower()
                    or kw_low in str(r.get("customer_phone", "")).lower()
                    or kw_low in str(r.get("note", "")).lower()
                    or matches_product_search(
                        kw,
                        sku=str(r.get("product_code", "")),
                        name_vi=str(r.get("product_name", "")),
                    )
                ),
                axis=1,
            )
            df_ord = df_ord_all[ord_mask]
        else:
            df_ord = df_ord_all

        for _, row in df_ord.head(3).iterrows():
            ord_prod_name = t_product_name(
                str(row.get("product_code", "")),
                fallback_vi=str(row["product_name"]),
                lang=norm_lang,
            )
            ord_status = t_status(str(row["order_status"]), lang=norm_lang)
            items.append(
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(row["order_code"], className="font-mono font-bold text-amber-700 mr-2"),
                                html.Span(f"{row['customer_name']} · {ord_prod_name}", className="text-slate-700"),
                            ],
                            className="truncate",
                        ),
                        html.Span(ord_status, className="px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 text-[11px] font-semibold shrink-0"),
                    ],
                    className="py-2 px-2 hover:bg-slate-50 rounded-lg flex items-center justify-between gap-2",
                )
            )

    if not items:
        return [html.Div(t("shell.search_modal.empty", norm_lang), className="py-6 text-center text-slate-400")]
    return items


def register_global_callbacks(app: dash.Dash, services: Dict[str, Any]) -> None:
    """Đăng ký tập trung các Global Callbacks cho App Shell."""

    @app.callback(
        Output("store-role", "data"),
        Output("btn-role-owner", "className"),
        Output("btn-role-sales", "className"),
        Output("userRoleSubtitle", "children"),
        Input("btn-role-owner", "n_clicks"),
        Input("btn-role-sales", "n_clicks"),
        State("store-role", "data"),
        prevent_initial_call=True,
    )
    def on_role_switch(_n_owner, _n_sales, current_role):
        return handle_role_switch(dash.ctx.triggered_id, current_role or "ROLE_OWNER")

    @app.callback(
        Output("store-lang", "data", allow_duplicate=True),
        Input("btn-lang-vi", "n_clicks"),
        Input("btn-lang-en", "n_clicks"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_lang_switch(_n_vi, _n_en, current_lang):
        return handle_lang_switch(dash.ctx.triggered_id, current_lang)

    @app.callback(
        Output("nav-label-m1", "children"),
        Output("nav-label-m2", "children"),
        Output("nav-label-m3", "children"),
        Output("nav-label-m4", "children"),
        Output("nav-label-m5", "children"),
        Output("nav-label-m6", "children"),
        Output("btn-nav-m1", "title"),
        Output("btn-nav-m2", "title"),
        Output("btn-nav-m3", "title"),
        Output("btn-nav-m4", "title"),
        Output("btn-nav-m5", "title"),
        Output("btn-nav-m6", "title"),
        Output("nav-badge-m3", "children"),
        Output("nav-badge-m4", "children"),
        Output("quick-label-serial", "children"),
        Output("quick-label-po", "children"),
        Output("quick-label-threshold", "children"),
        Output("btn-quick-serial", "title"),
        Output("btn-quick-po", "title"),
        Output("btn-quick-threshold", "title"),
        Output("sidebarBrandSub", "children"),
        Output("sidebarToggleBtn", "title"),
        Output("sidebarGroupOps", "children"),
        Output("sidebarGroupMgmt", "children"),
        Output("syncTitleText", "children"),
        Output("syncTimeText", "children", allow_duplicate=True),
        Output("btn-sync-kiotviet", "title"),
        Output("sidebarLangLabel", "children"),
        Output("sidebarLangSwitcher", "title"),
        Output("btn-lang-vi", "className"),
        Output("btn-lang-en", "className"),
        Output("topbarStoreName", "children"),
        Output("branchSelect", "options"),
        Output("topbarQuickSearchLabel", "children"),
        Output("btn-role-owner", "children"),
        Output("btn-role-sales", "children"),
        Output("topbarRoleSwitcher", "title"),
        Output("btn-topbar-bell", "title"),
        Output("topbarOwnerName", "children"),
        Output("userRoleSubtitle", "children", allow_duplicate=True),
        Output("quickSearchInput", "placeholder"),
        Input("store-lang", "data"),
        Input("store-role", "data"),
        prevent_initial_call="initial_duplicate",
    )
    def on_lang_render_shell(lang, role):
        u = build_shell_i18n_updates(services, role=role or "ROLE_OWNER", lang=lang or DEFAULT_LANG)
        return (
            u["nav_labels"]["m1"],
            u["nav_labels"]["m2"],
            u["nav_labels"]["m3"],
            u["nav_labels"]["m4"],
            u["nav_labels"]["m5"],
            u["nav_labels"]["m6"],
            u["nav_labels"]["m1"],
            u["nav_labels"]["m2"],
            u["nav_labels"]["m3"],
            u["nav_labels"]["m4"],
            u["nav_labels"]["m5"],
            u["nav_labels"]["m6"],
            u["nav_badges"]["m3"],
            u["nav_badges"]["m4"],
            u["quick_labels"]["serial"],
            u["quick_labels"]["po"],
            u["quick_labels"]["threshold"],
            u["quick_labels"]["serial"],
            u["quick_labels"]["po"],
            u["quick_labels"]["threshold"],
            u["brand_sub"],
            u["collapse_title"],
            u["group_ops"],
            u["group_mgmt"],
            u["sync_title"],
            u["sync_time"],
            u["sync_btn_title"],
            u["lang_label"],
            u["lang_title"],
            u["lang_vi_cls"],
            u["lang_en_cls"],
            u["store_name"],
            u["branch_options"],
            u["quick_search_btn"],
            u["role_owner_btn"],
            u["role_sales_btn"],
            u["role_switcher_title"],
            u["bell_title"],
            u["owner_name"],
            u["role_subtitle"],
            u["search_placeholder"],
        )

    @app.callback(
        Output("store-sidebar-collapsed", "data"),
        Output("appSidebar", "className"),
        Input("sidebarToggleBtn", "n_clicks"),
        State("store-sidebar-collapsed", "data"),
        prevent_initial_call=True,
    )
    def on_toggle_sidebar(_n, collapsed):
        new_state = not bool(collapsed)
        return new_state, (SIDEBAR_COLLAPSED_CLASS if new_state else SIDEBAR_EXPANDED_CLASS)

    @app.callback(
        Output("store-active-tab", "data", allow_duplicate=True),
        Output("btn-nav-m1", "className"),
        Output("btn-nav-m2", "className"),
        Output("btn-nav-m3", "className"),
        Output("btn-nav-m4", "className"),
        Output("btn-nav-m5", "className"),
        Output("btn-nav-m6", "className"),
        Output("panel-m1", "style"),
        Output("panel-m2", "style"),
        Output("panel-m3", "style"),
        Output("panel-m4", "style"),
        Output("panel-m5", "style"),
        Output("panel-m6", "style"),
        Output("store-quick-action", "data"),
        Input("btn-nav-m1", "n_clicks"),
        Input("btn-nav-m2", "n_clicks"),
        Input("btn-nav-m3", "n_clicks"),
        Input("btn-nav-m4", "n_clicks"),
        Input("btn-nav-m5", "n_clicks"),
        Input("btn-nav-m6", "n_clicks"),
        Input("btn-brand-home", "n_clicks"),
        Input("btn-topbar-bell", "n_clicks"),
        Input("btn-quick-serial", "n_clicks"),
        Input("btn-quick-po", "n_clicks"),
        Input("btn-quick-threshold", "n_clicks"),
        State("store-active-tab", "data"),
        prevent_initial_call=True,
    )
    def on_navigate(*args):
        current_tab = args[-1] or "m1"
        target_tab, nav_cls, p_styles, quick_act = handle_tab_navigation(dash.ctx.triggered_id, current_tab)
        return (target_tab, *nav_cls, *p_styles, quick_act)

    @app.callback(
        Output("btn-nav-m1", "className", allow_duplicate=True),
        Output("btn-nav-m2", "className", allow_duplicate=True),
        Output("btn-nav-m3", "className", allow_duplicate=True),
        Output("btn-nav-m4", "className", allow_duplicate=True),
        Output("btn-nav-m5", "className", allow_duplicate=True),
        Output("btn-nav-m6", "className", allow_duplicate=True),
        Output("panel-m1", "style", allow_duplicate=True),
        Output("panel-m2", "style", allow_duplicate=True),
        Output("panel-m3", "style", allow_duplicate=True),
        Output("panel-m4", "style", allow_duplicate=True),
        Output("panel-m5", "style", allow_duplicate=True),
        Output("panel-m6", "style", allow_duplicate=True),
        Input("store-active-tab", "data"),
        prevent_initial_call=True,
    )
    def on_store_tab_sync(active_tab):
        """Đồng bộ giao diện Sidebar & Panel khi store-active-tab thay đổi từ liên kết chéo M1/M2 -> M3/M4."""
        target = active_tab if active_tab in MODULE_KEYS else "m1"
        nav_cls = [SIDEBAR_NAV_ACTIVE_CLASS if k == target else SIDEBAR_NAV_IDLE_CLASS for k in MODULE_KEYS]
        p_styles = [{"display": "flex" if k == target else "none"} for k in MODULE_KEYS]
        return (*nav_cls, *p_styles)

    @app.callback(
        Output("quickSearchModal", "style"),
        Input("btn-open-quick-search", "n_clicks"),
        Input("btn-close-quick-search", "n_clicks"),
        prevent_initial_call=True,
    )
    def on_toggle_quick_search(_open, _close):
        if dash.ctx.triggered_id == "btn-open-quick-search":
            return {"display": "flex"}
        return {"display": "none"}

    @app.callback(
        Output("quickSearchResults", "children"),
        Input("quickSearchInput", "value"),
        Input("store-role", "data"),
        Input("store-lang", "data"),
    )
    def on_quick_search_input(query_text, role, lang):
        return handle_quick_search_query(
            query_text,
            services,
            role=role or "ROLE_OWNER",
            lang=lang or DEFAULT_LANG,
        )

    @app.callback(
        Output("toast", "style"),
        Output("toastMessage", "children"),
        Output("toastIcon", "className"),
        Input("store-toast", "data"),
        Input("btn-close-toast", "n_clicks"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_toast_change(toast_data, _close_clicks, lang):
        if dash.ctx.triggered_id == "btn-close-toast" or not toast_data or not toast_data.get("open"):
            return {"display": "none"}, dash.no_update, dash.no_update
        kind = toast_data.get("kind", "success")
        icon_cls = (
            "material-symbols-outlined text-rose-400 text-[18px]"
            if kind == "error"
            else "material-symbols-outlined text-emerald-400 text-[18px]"
        )
        default_msg = t("common.action_success", normalize_lang(lang))
        return {"display": "flex"}, toast_data.get("message", default_msg), icon_cls

    @app.callback(
        Output("store-toast", "data", allow_duplicate=True),
        Output("syncTimeText", "children"),
        Input("btn-sync-kiotviet", "n_clicks"),
        State("store-lang", "data"),
        prevent_initial_call=True,
    )
    def on_sync_kiotviet(_n, lang):
        norm_lang = normalize_lang(lang)
        return (
            {"open": True, "message": t("shell.sync.toast_success", norm_lang), "kind": "success"},
            t("shell.sync.synced_now", norm_lang),
        )

    app.clientside_callback(
        """
        function(langVal, tabVal) {
            var lang = (langVal === "vi") ? "vi" : "en";
            var tab = tabVal || "m1";
            try {
                if (document && document.documentElement) {
                    document.documentElement.lang = lang;
                }
                var params = new URLSearchParams(window.location.search || "");
                params.set("tab", tab);
                params.set("lang", lang);
                var nextUrl = window.location.pathname + "?" + params.toString() + (window.location.hash || "");
                if (window.history && window.history.replaceState) {
                    window.history.replaceState(null, "", nextUrl);
                }
                if (window.parent && window.parent !== window && window.parent.location) {
                    var parentParams = new URLSearchParams(window.parent.location.search || "");
                    parentParams.set("tab", tab);
                    parentParams.set("lang", lang);
                    var parentUrl = window.parent.location.pathname + "?" + parentParams.toString() + (window.parent.location.hash || "");
                    if (window.parent.history && window.parent.history.replaceState) {
                        window.parent.history.replaceState(null, "", parentUrl);
                    }
                }
            } catch (e) {}
            return lang + ":" + tab;
        }
        """,
        Output("store-url-sync-ack", "data"),
        Input("store-lang", "data"),
        Input("store-active-tab", "data"),
    )
