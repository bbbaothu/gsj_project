"""
Entry point chính của ứng dụng Stock Sense Retail Analytics trên Plotly Dash (6 Modules).
Tích hợp 1:1 thiết kế Prototype HTML + Tailwind + Services Layer SQLite Retail Dien May.
"""
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import dash
from dash import Dash, Input, Output, State, dcc, no_update

from src.dash_app.components.layout_shell import MODULE_KEYS, build_app_shell
from src.utils.i18n import (
    APP_DEFAULT_LANG,
    DEFAULT_LANG,
    SUPPORTED_LANGS,
    merge_query_params,
    resolve_lang_precedence,
    t,
)
from src.dash_app.callbacks.global_callbacks import register_global_callbacks
from src.dash_app.callbacks.m1_callbacks import register_m1_callbacks
from src.dash_app.callbacks.m2_callbacks import register_m2_callbacks
from src.dash_app.callbacks.m3_callbacks import register_m3_callbacks
from src.dash_app.callbacks.m4_callbacks import register_m4_callbacks
from src.dash_app.callbacks.m5_callbacks import register_m5_callbacks
from src.dash_app.callbacks.m6_callbacks import register_m6_callbacks
from src.dash_app.pages.m1_overview import build_m1_detail_drawer, build_m1_panel
from src.dash_app.pages.m2_alerts import build_m2_modals_and_drawer, build_m2_panel
from src.dash_app.pages.m3_clearance import build_m3_modals, build_m3_panel
from src.dash_app.pages.m4_replenishment import build_m4_panel
from src.dash_app.pages.m5_crm import build_m5_panel
from src.dash_app.pages.m6_performance import build_m6_panel
from src.services.alert_service import AlertService
from src.services.clearance_service import ClearanceService
from src.services.crm_service import CrmService
from src.services.inventory_service import InventoryService
from src.services.order_service import OrderService
from src.services.performance_service import PerformanceService
from src.services.replenishment_service import ReplenishmentService

DB_PATH = str(PROJECT_ROOT / "data" / "retail_dienmay.db")

PROTOTYPE_INDEX_STRING = """<!DOCTYPE html>
<html class="h-full bg-[#F1F5F9]" lang="en">
<head>
  {%metas%}
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{%title%}</title>
  {%favicon%}
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin=""/>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500;600;700&amp;display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&amp;display=swap" rel="stylesheet"/>
  <script src="https://unpkg.com/@phosphor-icons/web"></script>
  <script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
  <script id="tailwind-config">
  tailwind.config = {
    darkMode: "class",
    theme: {
      extend: {
        colors: {
          "background": "#f8f9ff",
          "on-secondary-container": "#fefcff",
          "primary-fixed": "#dae2fd",
          "tertiary-fixed-dim": "#68dba9",
          "on-background": "#0b1c30",
          "outline-variant": "#c6c6cd",
          "primary-container": "#131b2e",
          "secondary-fixed-dim": "#b4c5ff",
          "on-tertiary-fixed-variant": "#005137",
          "on-tertiary": "#ffffff",
          "on-error": "#ffffff",
          "tertiary-fixed": "#85f8c4",
          "primary-fixed-dim": "#bec6e0",
          "secondary": "#0051d5",
          "on-secondary-fixed-variant": "#003ea8",
          "surface-container-highest": "#d3e4fe",
          "on-primary-container": "#7c839b",
          "on-error-container": "#93000a",
          "inverse-surface": "#213145",
          "surface": "#f8f9ff",
          "surface-container-low": "#eff4ff",
          "on-primary-fixed-variant": "#3f465c",
          "error-container": "#ffdad6",
          "on-surface": "#0b1c30",
          "inverse-on-surface": "#eaf1ff",
          "on-primary-fixed": "#131b2e",
          "secondary-fixed": "#dbe1ff",
          "surface-tint": "#565e74",
          "surface-container-lowest": "#ffffff",
          "surface-container": "#e5eeff",
          "surface-dim": "#cbdbf5",
          "surface-bright": "#f8f9ff",
          "outline": "#76777d",
          "surface-variant": "#d3e4fe",
          "inverse-primary": "#bec6e0",
          "primary": "#000000",
          "on-tertiary-container": "#069669",
          "tertiary": "#000000",
          "surface-container-high": "#dce9ff",
          "on-surface-variant": "#45464d",
          "on-secondary-fixed": "#00174b",
          "secondary-container": "#316bf3",
          "on-primary": "#ffffff",
          "error": "#ba1a1a",
          "tertiary-container": "#002114",
          "on-tertiary-fixed": "#002114",
          "on-secondary": "#ffffff"
        },
        fontFamily: {
          "label-sm": ["JetBrains Mono"],
          "headline-xl": ["Inter"],
          "body-lg": ["Inter"],
          "headline-md": ["Inter"],
          "headline-lg": ["Inter"],
          "body-md": ["Inter"],
          "label-md": ["JetBrains Mono"],
          "body-sm": ["Inter"],
          "label-lg": ["JetBrains Mono"]
        }
      }
    }
  };
  </script>
  {%css%}
</head>
<body class="h-full overflow-hidden bg-slate-50 text-slate-900 antialiased">
  {%app_entry%}
  <footer>
    {%config%}
    {%scripts%}
    {%renderer%}
  </footer>
</body>
</html>"""


def init_services(db_path: str = DB_PATH) -> Dict[str, Any]:
    """Khởi tạo 7 Service Layers dùng chung cho 6 Modules."""
    return {
        "inventory": InventoryService(db_path=db_path),
        "order": OrderService(db_path=db_path),
        "alert": AlertService(db_path=db_path),
        "clearance": ClearanceService(db_path=db_path),
        "replenishment": ReplenishmentService(db_path=db_path),
        "crm": CrmService(db_path=db_path),
        "performance": PerformanceService(db_path=db_path),
    }


class StockSenseDash(Dash):
    """Subclass Dash hỗ trợ chuyển đổi đường dẫn tài nguyên tương đối (./) cho proxy /~/+/ trên Streamlit Cloud."""

    def interpolate_index(
        self,
        metas: str = "",
        title: str = "",
        css: str = "",
        config: str = "",
        scripts: str = "",
        app_entry: str = "",
        favicon: str = "",
        renderer: str = "",
    ) -> str:
        rel_css = css.replace('href="/assets/', 'href="./assets/').replace(
            'href="/_dash-', 'href="./_dash-'
        )
        rel_favicon = favicon.replace('href="/_favicon.ico', 'href="./_favicon.ico').replace(
            'href="/assets/', 'href="./assets/'
        )
        rel_scripts = scripts.replace(
            'src="/_dash-component-suites/', 'src="./_dash-component-suites/'
        ).replace('src="/assets/', 'src="./assets/')

        prefix_sync_script = """<script id="_stock-sense-prefix-sync">
(function() {
  var prefix = window.location.pathname.replace(/\\/dash-app\\/?$/, '/');
  if (!prefix.endsWith('/')) prefix += '/';
  var cfgEl = document.getElementById('_dash-config');
  if (cfgEl) {
    try {
      var cfg = JSON.parse(cfgEl.textContent);
      cfg.requests_pathname_prefix = prefix;
      cfg.routes_pathname_prefix = prefix;
      cfgEl.textContent = JSON.stringify(cfg);
    } catch (e) {}
  }
  if (prefix !== '/' && window.fetch) {
    var origFetch = window.fetch;
    window.fetch = function(input, init) {
      if (typeof input === 'string' && /^\\/(_dash-|_reload-hash|_favicon\\.ico|assets\\/)/.test(input)) {
        input = prefix + input.slice(1);
      }
      return origFetch.call(this, input, init);
    };
  }
})();
</script>"""

        return super().interpolate_index(
            metas=metas,
            title=title,
            css=rel_css,
            config=f"{config}\n    {prefix_sync_script}",
            scripts=rel_scripts,
            app_entry=app_entry,
            favicon=rel_favicon,
            renderer=renderer,
        )


def resolve_url_sync(search: Optional[str], stored_lang: Optional[str] = None) -> Tuple[str, str]:
    """
    Giải quyết đồng bộ tab và ngôn ngữ từ URL + store theo thứ tự ưu tiên:
    URL (?lang=) > localStorage (store-lang) > mặc định 'vi', đồng thời bảo toàn tab m1..m6.
    """
    tab_val = "m1"
    if search:
        qs = parse_qs(search.lstrip("?"))
        candidate = (qs.get("tab") or [None])[0]
        if candidate in MODULE_KEYS:
            tab_val = candidate
    lang_val = resolve_lang_precedence(search, stored_lang)
    return tab_val, lang_val


def _extract_qp_value(query_params: Any, key: str) -> Optional[str]:
    if query_params is None:
        return None
    raw = None
    try:
        raw = query_params.get(key)
    except Exception:
        try:
            raw = query_params[key]
        except Exception:
            raw = None
    if isinstance(raw, (list, tuple)):
        raw = raw[0] if raw else None
    return str(raw).strip() if raw is not None else None


def resolve_streamlit_shell_state(query_params: Any, session_state: Any) -> Tuple[str, str]:
    """
    Đồng bộ st.query_params + st.session_state['lang'] cho từng phiên Streamlit
    (không đụng vào Dash singleton) và dựng iframe src bảo toàn cả tab lẫn lang.
    Ưu tiên: st.query_params['lang'] > st.session_state['lang'] > mặc định 'vi'.
    """
    qp_lang_raw = _extract_qp_value(query_params, "lang")
    has_explicit_qp_lang = bool(qp_lang_raw and qp_lang_raw.lower() in SUPPORTED_LANGS)

    sess_lang_raw = None
    if session_state is not None:
        try:
            sess_lang_raw = session_state.get("lang")
        except Exception:
            sess_lang_raw = None

    if has_explicit_qp_lang:
        resolved_lang = qp_lang_raw.lower()  # type: ignore[union-attr]
    elif isinstance(sess_lang_raw, str) and sess_lang_raw.strip().lower() in SUPPORTED_LANGS:
        resolved_lang = sess_lang_raw.strip().lower()
    else:
        resolved_lang = APP_DEFAULT_LANG

    if session_state is not None:
        try:
            session_state["lang"] = resolved_lang
        except Exception:
            pass

    qp_tab = _extract_qp_value(query_params, "tab")
    valid_tab = qp_tab if qp_tab in MODULE_KEYS else None

    if valid_tab is None and resolved_lang == APP_DEFAULT_LANG and not has_explicit_qp_lang:
        return resolved_lang, "./dash-app"

    qs = merge_query_params(
        "",
        tab=valid_tab,
        lang=resolved_lang if (resolved_lang != APP_DEFAULT_LANG or has_explicit_qp_lang) else None,
    )
    return resolved_lang, f"./dash-app{qs}"


def create_dash_app(db_path: str = DB_PATH) -> Dash:
    """Khởi tạo và lắp ghép hoàn chỉnh Plotly Dash Application 6 Modules."""
    services = init_services(db_path)
    assets_dir = str(Path(__file__).resolve().parent / "assets")
    init_lang = APP_DEFAULT_LANG

    dash_app = StockSenseDash(
        __name__,
        suppress_callback_exceptions=True,
        assets_folder=assets_dir,
        title=t("meta.page_title", init_lang),
    )
    dash_app.index_string = PROTOTYPE_INDEX_STRING

    page_panels = {
        "m1": build_m1_panel(services, active=True, role="ROLE_OWNER", lang=init_lang),
        "m2": build_m2_panel(services, active=False, role="ROLE_OWNER", lang=init_lang),
        "m3": build_m3_panel(services, active=False, role="ROLE_OWNER", lang=init_lang),
        "m4": build_m4_panel(is_active=False, lang=init_lang),
        "m5": build_m5_panel(is_active=False, lang=init_lang),
        "m6": build_m6_panel(is_active=False, lang=init_lang),
    }
    extra_overlays = [
        dcc.Location(id="url", refresh=False),
        build_m1_detail_drawer(lang=init_lang),
        build_m2_modals_and_drawer(lang=init_lang),
        build_m3_modals(lang=init_lang),
    ]

    dash_app.layout = build_app_shell(
        services,
        active_tab="m1",
        role="ROLE_OWNER",
        page_panels=page_panels,
        extra_overlays=extra_overlays,
        lang=init_lang,
    )

    # Đăng ký callbacks toàn cục + 6 Modules
    register_global_callbacks(dash_app, services)
    register_m1_callbacks(dash_app, services)
    register_m2_callbacks(dash_app, services)
    register_m3_callbacks(dash_app, services)
    register_m4_callbacks(dash_app, services)
    register_m5_callbacks(dash_app, services)
    register_m6_callbacks(dash_app, services)

    @dash_app.callback(
        Output("store-active-tab", "data"),
        Output("store-lang", "data"),
        Input("url", "search"),
        State("store-lang", "data"),
    )
    def sync_url_to_stores(search, stored_lang):
        return resolve_url_sync(search, stored_lang)

    return dash_app


_DASH_SINGLETON_KEY = "_stock_sense_dash_app_singleton"
if _DASH_SINGLETON_KEY not in sys.modules:
    sys.modules[_DASH_SINGLETON_KEY] = create_dash_app()  # type: ignore[assignment]

app: Dash = sys.modules[_DASH_SINGLETON_KEY]  # type: ignore[assignment]
server = app.server


def mount_dash_on_tornado_app(tornado_app: Any = None) -> bool:
    """
    Gắn trực tiếp WSGI server của Plotly Dash (Flask) vào Tornado Application của Streamlit
    trên cùng một cổng (port 8501 trên Streamlit Community Cloud).
    """
    import gc
    import re
    import tornado.web
    import tornado.wsgi
    from tornado.routing import PathMatches, Rule

    if tornado_app is None:
        for obj in gc.get_objects():
            try:
                if isinstance(obj, tornado.web.Application):
                    tornado_app = obj
                    break
            except ReferenceError:
                continue

    if tornado_app is None:
        return False

    if getattr(tornado_app, "_stock_sense_dash_mounted", False):
        return True

    wsgi_container = tornado.wsgi.WSGIContainer(server)
    dash_subpath_re = re.compile(r"^.*?(/(_dash-.*|_reload-hash|_favicon\.ico|assets/.*))$")

    class DashWSGIHandler(tornado.web.RequestHandler):
        def check_xsrf_cookie(self) -> None:
            # Cho phép POST /_dash-update-component từ Dash React client không bị chặn bởi cookie _xsrf của Streamlit
            pass

        def prepare(self) -> None:
            raw_path = self.request.path or "/"
            if raw_path.rstrip("/").endswith("/dash-app"):
                self.request.path = "/"
            else:
                m = dash_subpath_re.match(raw_path)
                if m:
                    self.request.path = m.group(1)

            query_part = f"?{self.request.query}" if self.request.query else ""
            self.request.uri = f"{self.request.path}{query_part}"
            wsgi_container(self.request)
            self._finished = True
            self.on_finish()

    rule = Rule(
        PathMatches(r".*/(dash-app|_dash-.*|_reload-hash|_favicon\.ico|assets/.*)"),
        DashWSGIHandler,
    )
    tornado_app.wildcard_router.rules.insert(0, rule)
    setattr(tornado_app, "_stock_sense_dash_mounted", True)
    return True


def _is_running_in_streamlit() -> bool:
    """Kiểm tra xem file đang được thực thi bởi `streamlit run` / `AppTest` hay không."""
    if "streamlit" not in sys.modules:
        return False
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import (
            get_script_run_ctx,
        )

        return get_script_run_ctx() is not None
    except Exception:
        return True


def render_streamlit_cloud_shell() -> None:
    """Render toàn màn hình giao diện Plotly Dash 6-Module bên trong Streamlit Community Cloud."""
    import streamlit as st

    mount_dash_on_tornado_app()
    lang, iframe_src = resolve_streamlit_shell_state(st.query_params, st.session_state)

    st.set_page_config(
        page_title=t("meta.page_title", lang),
        page_icon="📦",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        f"""
        <style>
            #MainMenu, header, footer,
            [data-testid="stHeader"],
            [data-testid="stToolbar"],
            [data-testid="stDecoration"],
            [data-testid="stStatusWidget"] {{
                display: none !important;
            }}
            .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .block-container {{
                padding: 0 !important;
                margin: 0 !important;
                max-width: 100vw !important;
                overflow: hidden !important;
            }}
            #stock-sense-dash-frame {{
                position: fixed;
                inset: 0;
                width: 100vw;
                height: 100vh;
                border: none;
                margin: 0;
                padding: 0;
                z-index: 999999;
                background: #F8FAFC;
            }}
        </style>
        <iframe id="stock-sense-dash-frame" src="{iframe_src}" allow="clipboard-read; clipboard-write"></iframe>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    if _is_running_in_streamlit():
        render_streamlit_cloud_shell()
    else:
        port = int(os.environ.get("PORT", 8050))
        app.run(debug=False, host="127.0.0.1", port=port)
