"""
TDD Test Suite cho Giai đoạn 2: Module 01 Tổng quan kho & Serial Drill-down trên Plotly Dash.
"""
import os
import unittest

from src.services.inventory_service import InventoryService
from src.services.order_service import OrderService
from src.dash_app.pages.m1_overview import build_m1_panel, build_m1_detail_drawer
from src.dash_app.callbacks.m1_callbacks import (
    build_m1_drawer_body,
    render_m1_kpis_and_table,
)

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "retail_dienmay.db"))


def _build_m1_services():
    return {
        "inventory": InventoryService(DB_PATH),
        "order": OrderService(DB_PATH),
    }


def _collect_ids(component) -> set:
    ids = set()
    if component is None:
        return ids
    if hasattr(component, "id") and getattr(component, "id", None) is not None:
        ids.add(str(component.id))
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            ids.update(_collect_ids(c))
    elif children is not None and not isinstance(children, (str, int, float, bool)):
        ids.update(_collect_ids(children))
    return ids


class TestDashM1Overview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.services = _build_m1_services()

    def test_m1_panel_and_drawer_landmark_ids(self):
        """Kiểm tra Panel M1 và Detail Drawer chứa đủ ID chuẩn Prototype."""
        panel = build_m1_panel(self.services, active=True)
        drawer = build_m1_detail_drawer()
        ids = _collect_ids(panel) | _collect_ids(drawer)
        for req_id in (
            "panel-m1",
            "kpi-all",
            "kpi-stagnant",
            "kpi-held",
            "kpi-low",
            "m1-pill-all",
            "m1-pill-stagnant",
            "m1-pill-low",
            "m1-pill-held",
            "m1-pill-incoming",
            "m1-pill-healthy",
            "searchInput",
            "btn-m1-extra-filter",
            "m1ExtraFilterPanel",
            "m1BrandSelect",
            "m1CategorySelect",
            "m1ShelfSelect",
            "inventoryTableBody",
            "m1-scatter-chart",
            "m1ReservedOrdersSection",
            "m1OrderTabAll",
            "m1OrderTabExpired",
            "m1ReservedOrdersTableBody",
            "m1OrderDetailModal",
            "btn-m1-contact-customer",
            "btn-m1-cancel-order",
            "detailDrawer",
            "drawerSerialList",
        ):
            self.assertIn(req_id, ids, f"Thiếu ID '{req_id}' trong Module 1 Dash")
        self.assertNotIn("m1-orders-preview", ids, "Phải bỏ ô Đơn giữ nhỏ cũ cạnh Ma trận")

    def test_m1_kpis_and_table_rbac_masking_and_filtering(self):
        """Kiểm tra che giấu giá vốn cho ROLE_SALES và lọc chính xác theo Pill / Search."""
        res_owner = render_m1_kpis_and_table(self.services, filter_key="all", search="", role="ROLE_OWNER")
        owner_kpis_txt = str(res_owner["kpi_cards"])
        self.assertIn("1,27 tỷ", owner_kpis_txt)
        self.assertIn("941,4 tr", owner_kpis_txt)
        self.assertIn("Kẹt ", owner_kpis_txt)
        self.assertNotIn("Quá 48h giữ chỗ", owner_kpis_txt)

        res_sales = render_m1_kpis_and_table(self.services, filter_key="all", search="", role="ROLE_SALES")
        sales_txt = str(res_sales["kpi_cards"]) + str(res_sales["table_rows"])
        self.assertNotIn("1,27 tỷ", sales_txt)
        self.assertNotIn("941,4 tr", sales_txt)
        self.assertIn("****** đ", sales_txt)

        # Kiểm tra căn cứ sức khỏe tồn kho & màu riêng từng hãng
        owner_table_txt = str(res_owner["table_rows"])
        self.assertIn("trần", owner_table_txt)
        self.assertIn("tối thiểu", owner_table_txt)

        # Kiểm tra Scatter full-width dùng tên sản phẩm ngắn & Hover 4 thông tin
        sc_trace = res_owner["scatter_fig"].data[0]
        self.assertNotIn("TV-LG-55C3", list(sc_trace.text))
        self.assertIsNotNone(sc_trace.customdata)
        self.assertIn("Mã sản phẩm", sc_trace.hovertemplate)

        # Lọc theo nhóm đọng vốn vượt trần
        res_stag = render_m1_kpis_and_table(self.services, filter_key="stagnant", search="", role="ROLE_OWNER")
        stag_txt = str(res_stag["table_rows"])
        self.assertIn("TV-LG-55C3", stag_txt)
        self.assertNotIn("ML-DK-FTKB25", stag_txt)

        # Tìm kiếm theo từ khóa Sony + lọc nâng cao theo hãng
        res_sony = render_m1_kpis_and_table(self.services, filter_key="all", search="Sony", role="ROLE_OWNER")
        sony_txt = str(res_sony["table_rows"])
        self.assertIn("TV-SN-55X80K", sony_txt)
        self.assertNotIn("TV-LG-55C3", sony_txt)

        res_brand = render_m1_kpis_and_table(self.services, brand_filter="Daikin", role="ROLE_OWNER")
        self.assertIn("ML-DK-FTKB25", str(res_brand["table_rows"]))
        self.assertNotIn("TV-LG-55C3", str(res_brand["table_rows"]))

    def test_m1_reserved_orders_manager_and_modal(self):
        """Kiểm tra khối Quản lý đơn giữ chỗ, lọc quá hạn 48h & Modal xử lý khách hàng."""
        from src.dash_app.callbacks.m1_callbacks import build_m1_order_modal_body

        res_exp = render_m1_kpis_and_table(self.services, order_filter="expired", role="ROLE_OWNER")
        exp_txt = str(res_exp["reserved_order_rows"])
        self.assertIn("DH00030", exp_txt)
        self.assertNotIn("DH00001", exp_txt)

        modal_info = build_m1_order_modal_body("DH00030", self.services, role="ROLE_OWNER")
        self.assertEqual(modal_info["order_code"], "DH00030")
        self.assertTrue(modal_info["phone"])
        self.assertIn("MG-TB-85K", str(modal_info["body"]))

    def test_m1_serial_drawer_loads_real_serials_and_masks_cost(self):
        """Kiểm tra Slide-over Detail Drawer tra cứu Serial thực tế và bảo mật giá vốn."""
        drawer_owner = build_m1_drawer_body("TV-SN-55X80K", self.services, role="ROLE_OWNER")
        self.assertEqual(drawer_owner["sku_badge"], "TV-SN-55X80K")
        self.assertIn("13,2 tr", drawer_owner["unit_cost_text"])
        self.assertEqual(len(drawer_owner["serial_rows"]), 5)

        drawer_sales = build_m1_drawer_body("TV-SN-55X80K", self.services, role="ROLE_SALES")
        self.assertEqual(drawer_sales["total_capital_text"], "****** đ")
        self.assertIn("****** đ", drawer_sales["unit_cost_text"])

    def test_m1_i18n_en_panel_headers_filters_kpis_scatter_and_rbac(self):
        """Kiểm tra Module 1 chế độ EN: tiêu đề bảng, dropdown value gốc, KPI VND, Scatter EN và RBAC."""
        from src.dash_app.pages.m1_overview import build_m1_filter_options

        panel_en = build_m1_panel(self.services, active=True, role="ROLE_OWNER", lang="en")
        drawer_en = build_m1_detail_drawer(lang="en")
        panel_str = str(panel_en)
        drawer_str = str(drawer_en)

        for text in (
            "PRODUCT & RACK LOCATION",
            "ON HAND",
            "RESERVED",
            "AVAILABLE",
            "IN TRANSIT",
            "STOCK HEALTH",
            "STOCK VALUE",
            "Inventory Health & Retail Value Matrix",
            "Reserved Orders Management",
            "ORDER ID & CUSTOMER",
        ):
            self.assertIn(text, panel_str)

        for text in (
            "Serial / IMEI",
            "Import Date",
            "Owner Action Recommendation",
            "RESERVED ORDER DETAILS",
        ):
            self.assertIn(text, drawer_str)

        # Dropdown options translate labels while keeping canonical filter values
        opts = build_m1_filter_options(["LG", "Daikin"], lang="en")
        cat_map = {o["value"]: o["label"] for o in opts["category"]}
        self.assertEqual(cat_map["Tivi"], "Televisions (TVs)")
        self.assertEqual(cat_map["Điều hòa"], "Air Conditioners")
        shelf_map = {o["value"]: o["label"] for o in opts["shelf"]}
        self.assertEqual(shelf_map["Kệ A1"], "Rack A1 (TV Zone)")

        # EN KPIs & table preserve VND with B/M compact format
        res_owner_en = render_m1_kpis_and_table(self.services, role="ROLE_OWNER", lang="en")
        kpis_en_txt = str(res_owner_en["kpi_cards"])
        self.assertIn("1.27B VND", kpis_en_txt)
        self.assertIn("941.4M VND", kpis_en_txt)
        self.assertIn("Locked ", kpis_en_txt)
        self.assertNotIn("tỷ", kpis_en_txt)

        table_en_txt = str(res_owner_en["table_rows"])
        self.assertIn('LG 55" 4K OLED Smart TV 55C3PSA', table_en_txt)
        self.assertIn("Rack A1", table_en_txt)

        # EN Scatter chart labels, axes & hover
        sc_fig = res_owner_en["scatter_fig"]
        all_scatter_texts = [t_val for trace in sc_fig.data for t_val in list(trace.text)]
        self.assertIn('LG 55" OLED TV', all_scatter_texts)
        self.assertEqual(sc_fig.layout.xaxis.title.text, "Physical Stock on Hand (units)")
        self.assertEqual(sc_fig.layout.yaxis.title.text, "Retail Selling Price (VND)")
        self.assertIn("SKU:", sc_fig.data[0].hovertemplate)

        # ROLE_SALES masking in EN uses ****** VND
        res_sales_en = render_m1_kpis_and_table(self.services, role="ROLE_SALES", lang="en")
        sales_en_txt = str(res_sales_en["kpi_cards"]) + str(res_sales_en["table_rows"])
        self.assertNotIn("1.27B VND", sales_en_txt)
        self.assertNotIn("941.4M VND", sales_en_txt)
        self.assertIn("****** VND", sales_en_txt)

    def test_m1_i18n_en_bilingual_search_and_canonical_filters(self):
        """Kiểm tra gõ từ khóa tiếng Anh trong searchInput và lọc theo value gốc Category/Shelf."""
        res_ac = render_m1_kpis_and_table(self.services, search="Air Conditioner", role="ROLE_OWNER", lang="en")
        ac_txt = str(res_ac["table_rows"])
        self.assertIn("ML-DK-FTKB25", ac_txt)
        self.assertIn("Daikin Inverter AC 1 HP FTKB25WAVMV", ac_txt)
        self.assertNotIn("TV-LG-55C3", ac_txt)

        res_oled = render_m1_kpis_and_table(self.services, search="OLED TV", role="ROLE_OWNER", lang="en")
        self.assertIn("TV-LG-55C3", str(res_oled["table_rows"]))

        res_cat = render_m1_kpis_and_table(
            self.services, category_filter="Điều hòa", shelf_filter="Kệ B1", role="ROLE_OWNER", lang="en"
        )
        cat_txt = str(res_cat["table_rows"])
        self.assertIn("ML-PN-XPU12", cat_txt)
        self.assertNotIn("TV-LG-55C3", cat_txt)

    def test_m1_i18n_en_drawer_order_modal_and_dash_callbacks(self):
        """Kiểm tra Drawer, Order Modal tiếng Anh và Dash callbacks on_m1_lang_sync / on_m1_refresh."""
        import json
        from src.app_dashboard import app, server
        from src.dash_app.callbacks.m1_callbacks import (
            build_m1_order_modal_body,
            build_m1_static_i18n_updates,
        )

        drawer_en = build_m1_drawer_body("TV-SN-55X80K", self.services, role="ROLE_OWNER", lang="en")
        self.assertEqual(drawer_en["product_name"], 'Sony 55" 4K Smart TV KD-55X80K')
        self.assertIn("13.2M VND", drawer_en["unit_cost_text"])
        self.assertIn("In Stock", str(drawer_en["serial_rows"]))

        drawer_sales_en = build_m1_drawer_body("TV-SN-55X80K", self.services, role="ROLE_SALES", lang="en")
        self.assertEqual(drawer_sales_en["total_capital_text"], "****** VND")
        self.assertIn("****** VND", drawer_sales_en["unit_cost_text"])

        modal_en = build_m1_order_modal_body("DH00030", self.services, role="ROLE_OWNER", lang="en")
        modal_txt = str(modal_en["body"])
        self.assertIn("Toshiba Top-Load Washer 8.5kg AW-K905DV", modal_txt)
        self.assertIn("Customer:", modal_txt)
        self.assertIn("Balance Due:", modal_txt)

        static_en = build_m1_static_i18n_updates(self.services, lang="en")
        self.assertEqual(static_en["th_product"], "PRODUCT & RACK LOCATION")

        # Verify live Dash callback on_m1_lang_sync responds HTTP 200 with EN headers
        client = server.test_client()
        m1_lang_key = next(k for k in app.callback_map if "m1ThProduct.children" in k)
        m1_lang_outputs = [
            {"id": item.split(".")[0], "property": item.split(".")[1].split("@")[0]}
            for item in m1_lang_key.strip(".").split("...")
        ]
        resp = client.post(
            "/_dash-update-component",
            data=json.dumps(
                {
                    "output": m1_lang_key,
                    "outputs": m1_lang_outputs,
                    "inputs": [{"id": "store-lang", "property": "data", "value": "en"}],
                    "changedPropIds": ["store-lang.data"],
                    "state": [],
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.data.decode("utf-8"))
        res_json = resp.get_json()["response"]
        self.assertEqual(res_json["m1ThProduct"]["children"], "PRODUCT & RACK LOCATION")
        self.assertEqual(res_json["m1MatrixTitle"]["children"], "Inventory Health & Retail Value Matrix")


if __name__ == "__main__":
    unittest.main()
