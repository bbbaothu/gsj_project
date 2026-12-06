"""
Phase 0 Verification Suite:
Core i18n engine, 100% VI/EN JSON parity, 16-SKU coverage & fallback,
EN VND compact formatting, bilingual quick search, URL precedence & tab preservation,
Dash singleton isolation, and VI | EN sidebar switcher callbacks.
"""
import json
import os
import sqlite3
import unittest

from src.app_dashboard import (
    app,
    resolve_streamlit_shell_state,
    resolve_url_sync,
    server,
)
from src.dash_app.callbacks.global_callbacks import (
    build_shell_i18n_updates,
    handle_lang_switch,
    handle_quick_search_query,
    handle_role_switch,
)
from src.dash_app.components.charts import empty_figure
from src.dash_app.components.layout_shell import (
    build_app_shell,
    format_vnd_compact,
    format_vnd_full,
    get_short_product_name,
)
from src.services.alert_service import AlertService
from src.services.clearance_service import ClearanceService
from src.services.crm_service import CrmService
from src.services.inventory_service import InventoryService
from src.services.order_service import OrderService
from src.services.performance_service import PerformanceService
from src.services.replenishment_service import ReplenishmentService
from utils.i18n import (
    get_locale_bundle,
    get_products_en_map,
    matches_product_search,
    merge_query_params,
    resolve_lang_precedence,
    t,
    t_category,
    t_competitor,
    t_product_name,
    t_shelf,
    t_status,
    t_uom,
    t_vendor,
)

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_PATH = os.path.join(PROJECT_ROOT, "data", "retail_dienmay.db")


def _build_services():
    return {
        "inventory": InventoryService(DB_PATH),
        "order": OrderService(DB_PATH),
        "alert": AlertService(DB_PATH),
        "clearance": ClearanceService(DB_PATH),
        "replenishment": ReplenishmentService(DB_PATH),
        "crm": CrmService(DB_PATH),
        "performance": PerformanceService(DB_PATH),
    }


def _collect_leaf_paths(obj, prefix=""):
    paths = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            full_k = f"{prefix}.{k}" if prefix else k
            paths.update(_collect_leaf_paths(v, full_k))
    else:
        paths[prefix] = obj
    return paths


def _collect_ids(component) -> set:
    ids = set()
    if component is None:
        return ids
    if hasattr(component, "id") and getattr(component, "id", None) is not None:
        ids.add(component.id)
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            ids.update(_collect_ids(c))
    elif children is not None and not isinstance(children, (str, int, float, bool)):
        ids.update(_collect_ids(children))
    return ids


class TestI18nCore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.services = _build_services()

    def test_locale_bundles_have_100_percent_key_parity_and_non_empty_values(self):
        vi_bundle = get_locale_bundle("vi")
        en_bundle = get_locale_bundle("en")
        vi_paths = _collect_leaf_paths(vi_bundle)
        en_paths = _collect_leaf_paths(en_bundle)

        self.assertEqual(set(vi_paths.keys()), set(en_paths.keys()))
        for key, val in vi_paths.items():
            self.assertIsInstance(val, str, f"VI key {key} must be str")
            self.assertTrue(val.strip(), f"VI key {key} must be non-empty")
        for key, val in en_paths.items():
            self.assertIsInstance(val, str, f"EN key {key} must be str")
            self.assertTrue(val.strip(), f"EN key {key} must be non-empty")

        # Keep existing plain Vietnamese constraint in shell strings
        vi_shell_str = json.dumps(vi_bundle.get("shell", {}), ensure_ascii=False)
        self.assertNotIn("Mã SKU", vi_shell_str)

    def test_all_16_db_skus_translated_and_short_within_21_chars(self):
        conn = sqlite3.connect(DB_PATH)
        db_skus = {
            row[0]: row[1]
            for row in conn.execute("SELECT product_code, product_name FROM DIM_PRODUCTS").fetchall()
        }
        conn.close()

        self.assertEqual(len(db_skus), 16)
        en_map = get_products_en_map()
        for sku, name_vi in db_skus.items():
            self.assertIn(sku, en_map, f"Missing English translation for {sku}")
            full_en = en_map[sku]["full"]
            short_en = en_map[sku]["short"]
            self.assertTrue(full_en.strip())
            self.assertTrue(short_en.strip())
            self.assertLessEqual(len(short_en), 21, f"Short EN name too long for {sku}: {short_en!r}")
            self.assertEqual(t_product_name(sku, name_vi, lang="en"), full_en)
            self.assertEqual(t_product_name(sku, name_vi, lang="en", short=True), short_en)
            self.assertEqual(t_product_name(sku, name_vi, lang="vi"), name_vi)
            self.assertEqual(get_short_product_name(name_vi, sku, lang="en"), short_en)

    def test_unknown_sku_and_domain_fallbacks(self):
        self.assertEqual(
            t_product_name("NEW-SKU-999", "Quạt điều hòa Sunhouse SHD7727", lang="en"),
            "Quạt điều hòa Sunhouse SHD7727",
        )
        self.assertEqual(
            t_product_name("NEW-SKU-999", "Quạt điều hòa Sunhouse SHD7727", lang="en", short=True),
            "Quạt điều hòa Sunhouse SHD7727",
        )
        self.assertEqual(t_category("Tivi", lang="en"), "Televisions (TVs)")
        self.assertEqual(t_category("Tivi", lang="en", short=True), "TVs")
        self.assertEqual(
            t_category("Điện tử > Tivi > Tivi LG", lang="en"),
            "Electronics > TVs > LG TVs",
        )
        self.assertEqual(t_shelf("Kệ A1", lang="en"), "Rack A1")
        self.assertEqual(t_shelf("Kệ Z9", lang="en"), "Rack Z9")
        self.assertEqual(t_uom("Cái", lang="en"), "Unit")
        self.assertEqual(t_status("URGENT", lang="en"), "Urgent")
        self.assertEqual(t_vendor("Công ty Cổ phần Casper Việt Nam", lang="en"), "Casper Vietnam JSC")
        self.assertEqual(t_competitor("Điện Máy Xanh (ĐMX)", lang="en"), "Dien May Xanh (DMX)")
        self.assertEqual(t("non.existent.key", lang="en", default="Fallback"), "Fallback")

    def test_currency_vnd_formatting_vi_and_en_with_rbac(self):
        # Default VI unchanged
        self.assertEqual(format_vnd_compact(1_270_000_000, role="ROLE_OWNER"), "1,27 tỷ")
        self.assertEqual(format_vnd_compact(15_500_000, role="ROLE_OWNER"), "15,5 tr")
        self.assertEqual(format_vnd_compact(450_000, role="ROLE_OWNER"), "450,000 đ")
        self.assertEqual(format_vnd_compact(1_270_000_000, role="ROLE_SALES"), "****** đ")
        self.assertEqual(format_vnd_full(18_500_000, role="ROLE_SALES"), "****** đ")

        # EN keeps VND and converts tỷ/tr -> B VND / M VND
        self.assertEqual(format_vnd_compact(1_270_000_000, role="ROLE_OWNER", lang="en"), "1.27B VND")
        self.assertEqual(format_vnd_compact(15_500_000, role="ROLE_OWNER", lang="en"), "15.5M VND")
        self.assertEqual(format_vnd_compact(450_000, role="ROLE_OWNER", lang="en"), "450,000 VND")
        self.assertEqual(format_vnd_full(18_500_000, role="ROLE_OWNER", lang="en"), "18,500,000 VND")
        self.assertEqual(format_vnd_compact(1_270_000_000, role="ROLE_SALES", lang="en"), "****** VND")
        self.assertEqual(format_vnd_full(18_500_000, role="ROLE_SALES", lang="en"), "****** VND")

    def test_bilingual_product_search_and_quick_search_modal(self):
        self.assertTrue(
            matches_product_search(
                "air conditioner",
                sku="ML-DK-FTKB25",
                name_vi="Điều hòa Daikin Inverter 1 HP FTKB25WAVMV",
                brand="Daikin",
            )
        )
        self.assertTrue(
            matches_product_search(
                "OLED TV",
                sku="TV-LG-55C3",
                name_vi="Smart Tivi OLED LG 4K 55 inch 55C3PSA",
                brand="LG",
            )
        )
        self.assertTrue(
            matches_product_search(
                "dieu hoa",
                sku="ML-CS-TC09",
                name_vi="Điều hòa Casper Inverter 1 HP TC-09IS35",
                brand="Casper",
            )
        )

        # Quick search with EN keywords renders EN product names & respects RBAC
        res_owner = handle_quick_search_query("OLED TV", self.services, role="ROLE_OWNER", lang="en")
        txt_owner = str(res_owner)
        self.assertIn("TV-LG-55C3", txt_owner)
        self.assertIn('LG 55" 4K OLED Smart TV 55C3PSA', txt_owner)
        self.assertIn("22,500,000 VND", txt_owner)
        self.assertIn("Cost:", txt_owner)

        res_sales = handle_quick_search_query("Washing Machine", self.services, role="ROLE_SALES", lang="en")
        txt_sales = str(res_sales)
        self.assertIn("MG-LG-FV1409", txt_sales)
        self.assertIn("LG AI DD Inverter Washer 9kg FV1409S4W", txt_sales)
        self.assertIn("****** VND", txt_sales)

    def test_url_precedence_and_tab_preservation(self):
        # URL query param > localStorage > default 'en' (first open)
        self.assertEqual(resolve_lang_precedence("?tab=m3&lang=vi", "en"), "vi")
        self.assertEqual(resolve_lang_precedence("?tab=m3&lang=en", "vi"), "en")
        self.assertEqual(resolve_lang_precedence("?tab=m3", "vi"), "vi")
        self.assertEqual(resolve_lang_precedence("", None), "en")
        self.assertEqual(resolve_lang_precedence("?lang=fr", None), "en")

        # Merging ?lang=en preserves existing ?tab=m3 and unknown params
        merged = merge_query_params("?tab=m3&foo=bar", lang="en")
        self.assertIn("tab=m3", merged)
        self.assertIn("lang=en", merged)
        self.assertIn("foo=bar", merged)

        tab, lang = resolve_url_sync("?tab=m5&lang=en", "vi")
        self.assertEqual((tab, lang), ("m5", "en"))

        # Streamlit shell state precedence & iframe src parity (defaults to 'en' on first open)
        sess1 = {}
        lang1, src1 = resolve_streamlit_shell_state({}, sess1)
        self.assertEqual(lang1, "en")
        self.assertEqual(src1, "./dash-app")
        self.assertEqual(sess1["lang"], "en")

        sess2 = {"lang": "vi"}
        lang2, src2 = resolve_streamlit_shell_state({"tab": "m4"}, sess2)
        self.assertEqual(lang2, "vi")
        self.assertIn("tab=m4", src2)
        self.assertIn("lang=vi", src2)

        # URL param overrides session_state
        sess3 = {"lang": "en"}
        lang3, src3 = resolve_streamlit_shell_state({"lang": "vi", "tab": "m2"}, sess3)
        self.assertEqual(lang3, "vi")
        self.assertEqual(sess3["lang"], "vi")
        self.assertIn("tab=m2", src3)
        self.assertIn("lang=vi", src3)

    def test_shell_en_rendering_empty_figure_and_singleton_isolation(self):
        shell_en = build_app_shell(self.services, active_tab="m1", role="ROLE_OWNER", lang="en")
        ids = _collect_ids(shell_en)
        self.assertIn("store-lang", ids)
        self.assertIn("store-url-sync-ack", ids)
        self.assertIn("btn-lang-vi", ids)
        self.assertIn("btn-lang-en", ids)

        shell_en_str = str(shell_en)
        self.assertIn("Inventory Overview", shell_en_str)
        self.assertIn("Action Required", shell_en_str)
        self.assertIn("Anh Tam Electronics", shell_en_str)
        self.assertIn("Store Owner (Full Cost)", shell_en_str)

        self.assertEqual(handle_lang_switch("btn-lang-en", "vi"), "en")
        self.assertEqual(handle_lang_switch("btn-lang-vi", "en"), "vi")
        _, _, _, sub_en = handle_role_switch("btn-role-sales", "ROLE_OWNER", lang="en")
        self.assertEqual(sub_en, "Sales Staff")

        fig_en = empty_figure(lang="en")
        self.assertEqual(fig_en.layout.annotations[0].text, "No data available to display")

        updates_en = build_shell_i18n_updates(self.services, role="ROLE_SALES", lang="en")
        self.assertEqual(updates_en["nav_labels"]["m1"], "Inventory Overview")
        self.assertEqual(updates_en["role_subtitle"], "Sales Staff")

        # Dash HTTP endpoints + singleton immutability check
        client = server.test_client()
        lang_out_key = next(
            k
            for k, meta in app.callback_map.items()
            if "store-lang.data" in k
            and any(inp.get("id") == "btn-lang-vi" for inp in meta.get("inputs", []))
        )
        payload = {
            "output": lang_out_key,
            "outputs": {"id": "store-lang", "property": "data"},
            "inputs": [
                {"id": "btn-lang-vi", "property": "n_clicks", "value": 0},
                {"id": "btn-lang-en", "property": "n_clicks", "value": 1},
            ],
            "changedPropIds": ["btn-lang-en.n_clicks"],
            "state": [{"id": "store-lang", "property": "data", "value": "vi"}],
        }
        resp = client.post("/_dash-update-component", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(resp.status_code, 200, resp.data.decode("utf-8"))
        self.assertEqual(resp.get_json()["response"]["store-lang"]["data"], "en")

        # URL hydration callback sync_url_to_stores handles ?tab=m3&lang=en without mutating singleton
        url_sync_key = next(
            k
            for k, meta in app.callback_map.items()
            if "store-lang.data" in k
            and any(inp.get("id") == "url" for inp in meta.get("inputs", []))
        )
        url_sync_outputs = [
            {"id": item.split(".")[0], "property": item.split(".")[1].split("@")[0]}
            for item in url_sync_key.strip(".").split("...")
        ]
        resp_url = client.post(
            "/_dash-update-component",
            data=json.dumps(
                {
                    "output": url_sync_key,
                    "outputs": url_sync_outputs,
                    "inputs": [{"id": "url", "property": "search", "value": "?tab=m3&lang=en"}],
                    "changedPropIds": ["url.search"],
                    "state": [{"id": "store-lang", "property": "data", "value": "vi"}],
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_url.status_code, 200, resp_url.data.decode("utf-8"))
        url_res = resp_url.get_json()["response"]
        self.assertEqual(url_res["store-active-tab"]["data"], "m3")
        self.assertEqual(url_res["store-lang"]["data"], "en")

        # Render shell callback responds with EN labels without mutating global singleton layout
        shell_render_key = next(k for k in app.callback_map if "nav-label-m1.children" in k)
        shell_outputs = [
            {"id": item.split(".")[0], "property": item.split(".")[1].split("@")[0]}
            for item in shell_render_key.strip(".").split("...")
        ]
        render_payload = {
            "output": shell_render_key,
            "outputs": shell_outputs,
            "inputs": [
                {"id": "store-lang", "property": "data", "value": "en"},
                {"id": "store-role", "property": "data", "value": "ROLE_OWNER"},
            ],
            "changedPropIds": ["store-lang.data"],
            "state": [],
        }
        resp_shell = client.post(
            "/_dash-update-component",
            data=json.dumps(render_payload),
            content_type="application/json",
        )
        self.assertEqual(resp_shell.status_code, 200, resp_shell.data.decode("utf-8"))
        shell_res = resp_shell.get_json()["response"]
        self.assertEqual(shell_res["nav-label-m1"]["children"], "Inventory Overview")
        self.assertEqual(shell_res["topbarStoreName"]["children"], "Anh Tam Electronics")

        # Global singleton layout default store-lang stays 'en'
        layout_json = client.get("/_dash-layout").get_json()
        layout_str = json.dumps(layout_json, ensure_ascii=False)
        self.assertIn('"id": "store-lang"', layout_str)
        self.assertIn('"data": "en"', layout_str)


if __name__ == "__main__":
    unittest.main()
