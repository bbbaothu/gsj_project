"""
TDD Kiểm thử Phân hệ 04 (Parity V2):
Bỏ 2 biểu đồ top (m4DemandChart, m4BudgetChart), dữ liệu đề xuất >= 4 mặt hàng nhiều hãng,
sọc pastel chéo .gap-pattern ở khoảng thiếu, badge màu riêng theo từng hãng & thuần Việt 100%.
"""
import sqlite3
import unittest
from pathlib import Path
from dash import html

from src.services.replenishment_service import ReplenishmentService

DB_PATH = str(Path(__file__).resolve().parent.parent / "data" / "retail_dienmay.db")


def _collect_ids(component, found=None):
    if found is None:
        found = set()
    if hasattr(component, "id") and component.id is not None:
        if isinstance(component.id, str):
            found.add(component.id)
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            _collect_ids(c, found)
    elif children is not None and hasattr(children, "to_plotly_json"):
        _collect_ids(children, found)
    return found


def _collect_text(component, chunks=None):
    if chunks is None:
        chunks = []
    if isinstance(component, str):
        chunks.append(component)
        return chunks
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            _collect_text(c, chunks)
    elif children is not None:
        _collect_text(children, chunks)
    return chunks


class TestDashM4Replenishment(unittest.TestCase):
    """Kiểm tra bố cục M4 V2, .gap-pattern, màu hãng riêng, cân đối ngân sách & RBAC."""

    def test_m4_landmark_ids_remove_top_charts_and_plain_vietnamese(self):
        """Kiểm tra đã bỏ m4DemandChart & m4BudgetChart, đủ ID chuẩn & sạch thuật ngữ SKU/MOQ/AVL/INC/PO."""
        from src.dash_app.pages.m4_replenishment import build_m4_panel

        panel = build_m4_panel(is_active=True)
        ids = _collect_ids(panel)
        for req_id in [
            "panel-m4",
            "m4HeaderOrderBadge",
            "m4Cycle14Btn",
            "m4Cycle30Btn",
            "m4HeaderBudgetText",
            "m4AutoBalanceBtn",
            "m4KpiSkuCount",
            "m4KpiTotalUnits",
            "m4KpiTotalCost",
            "m4KpiBudgetBar",
            "m4ReplenishTableBody",
            "m4SupplierCardsContainer",
            "m4SupplierDrawer",
            "m4ApproveModal",
            "m4PoLifecycleModal",
            "poPreviewModal",
        ]:
            self.assertIn(req_id, ids, f"Thiếu landmark ID M4: {req_id}")

        self.assertNotIn("m4DemandChart", ids, "Phải bỏ biểu đồ Nhu cầu an toàn m4DemandChart")
        self.assertNotIn("m4BudgetChart", ids, "Phải bỏ biểu đồ Phân bổ vốn m4BudgetChart")

        txt = " ".join(_collect_text(panel))
        for banned in ("SKU", "MOQ", "AVL", "INC", "PO đã", "đơn PO", "tất cả PO"):
            self.assertNotIn(banned, txt, f"Không để thuật ngữ viết tắt '{banned}' trên giao diện M4")

    def test_m4_gap_pattern_brand_colors_and_multi_sku_depth(self):
        """Kiểm tra bảng đề xuất >= 4 mặt hàng từ >= 3 hãng, có sọc .gap-pattern & màu hãng riêng."""
        from src.dash_app.callbacks.m4_callbacks import render_m4_workspace, compute_m4_items_state

        svc = ReplenishmentService(DB_PATH)
        state_14 = compute_m4_items_state(svc, cycle_days=14, budget_cap=250_000_000.0, role="ROLE_OWNER")
        suggested = [x for x in state_14["items"] if x["suggested_qty"] > 0]
        brands = {x["brand"] for x in suggested}
        self.assertGreaterEqual(len(suggested), 4, "Phải có tối thiểu 4 mặt hàng đề xuất nhập")
        self.assertGreaterEqual(len(brands), 3, "Các mặt hàng đề xuất phải phủ tối thiểu 3 hãng")

        ws = render_m4_workspace(svc, cycle_days=14, budget_cap=250_000_000.0, role="ROLE_OWNER")
        table_str = str(ws["table_rows"])
        self.assertIn("gap-pattern", table_str, "Thanh Khoảng thiếu trong M4 phải dùng sọc pastel .gap-pattern")
        self.assertNotIn("MOQ", table_str)
        self.assertNotIn("AVL:", table_str)
        self.assertNotIn("INC:", table_str)
        # Kiểm tra dùng bảng màu hãng riêng (khác xám chung bg-slate-100)
        self.assertTrue(
            any(c in table_str for c in ("bg-cyan-50", "bg-blue-50", "bg-sky-50", "bg-rose-50", "bg-indigo-50")),
            "Badge hãng trong bảng M4 phải có màu pastel riêng từng hãng",
        )

    def test_m4_cycle_switch_budget_balance_and_rbac_masking(self):
        """Kiểm tra chuyển chu kỳ 14d->30d, cân đối ngân sách <= B_cap, chỉnh SL & RBAC ROLE_SALES."""
        from src.dash_app.callbacks.m4_callbacks import (
            render_m4_workspace,
            compute_m4_items_state,
        )

        svc = ReplenishmentService(DB_PATH)
        state_14 = compute_m4_items_state(svc, cycle_days=14, budget_cap=200_000_000.0, role="ROLE_OWNER")
        state_30 = compute_m4_items_state(svc, cycle_days=30, budget_cap=200_000_000.0, role="ROLE_OWNER")
        self.assertGreaterEqual(state_30["total_units"], state_14["total_units"])
        self.assertGreater(len(state_14["items"]), 0)

        tight_cap = 80_000_000.0
        balanced = compute_m4_items_state(
            svc,
            cycle_days=14,
            budget_cap=tight_cap,
            auto_balance=True,
            role="ROLE_OWNER",
        )
        self.assertLessEqual(balanced["total_cost"], tight_cap)

        first_code = state_14["items"][0]["product_code"]
        custom = render_m4_workspace(
            svc,
            cycle_days=14,
            budget_cap=250_000_000.0,
            qty_overrides={first_code: 9},
            role="ROLE_OWNER",
        )
        text_owner = " ".join(_collect_text(html.Div(custom["approve_modal_body"])))
        self.assertIn("Đơn nhập", text_owner)

        sales_view = render_m4_workspace(
            svc,
            cycle_days=14,
            budget_cap=250_000_000.0,
            role="ROLE_SALES",
        )
        sales_text = " ".join(_collect_text(html.Div(sales_view["kpi_total_cost"])))
        self.assertIn("******", sales_text)
        self.assertTrue(sales_view["approve_disabled"])

    def test_m4_create_po_rbac_and_csv_export(self):
        """Kiểm tra chặn ROLE_SALES tạo đơn nhập, xuất CSV UTF-8 BOM và ghi/rollback PO_ITEMS cho ROLE_OWNER."""
        from src.dash_app.callbacks.m4_callbacks import (
            compute_m4_items_state,
            submit_m4_purchase_orders,
            generate_m4_po_csv,
        )

        svc = ReplenishmentService(DB_PATH)
        state = compute_m4_items_state(svc, cycle_days=14, budget_cap=250_000_000.0, role="ROLE_OWNER")
        items = state["items"]

        csv_bytes = generate_m4_po_csv(svc, items)
        csv_str = csv_bytes.decode("utf-8-sig")
        self.assertIn("Ma_SKU", csv_str)
        self.assertIn("Nha_Cung_Cap", csv_str)

        res_sales = submit_m4_purchase_orders(svc, items, role="ROLE_SALES")
        self.assertFalse(res_sales["success"])
        self.assertEqual(res_sales["error_code"], "ERR_UNAUTHORIZED")

        res_owner = submit_m4_purchase_orders(svc, items, role="ROLE_OWNER")
        self.assertTrue(res_owner["success"])
        created_codes = res_owner["created_po_codes"]
        self.assertGreater(len(created_codes), 0)

        conn = sqlite3.connect(DB_PATH)
        try:
            for code in created_codes:
                row = conn.execute(
                    "SELECT purchase_code FROM PURCHASE_ORDERS WHERE purchase_code = ?",
                    (code,),
                ).fetchone()
                self.assertIsNotNone(row)
                conn.execute("DELETE FROM PO_ITEMS WHERE purchase_code = ?", (code,))
                conn.execute("DELETE FROM PURCHASE_ORDERS WHERE purchase_code = ?", (code,))
            conn.commit()
        finally:
            conn.close()

    def test_m4_i18n_en_panel_vertical_kpi_and_bilingual_search(self):
        """Phase 4 i18n: EN panel labels, vertical KPI stack classes, and EN product/supplier search."""
        from src.dash_app.pages.m4_replenishment import build_m4_panel
        from src.dash_app.callbacks.m4_callbacks import compute_m4_items_state, render_m4_workspace

        panel_en = build_m4_panel(is_active=True, lang="en")
        txt_en = " ".join(_collect_text(panel_en))
        for expected in (
            "Replenishment & PO Budget Balancing",
            "Next 14 Days",
            "Next 30 Days",
            "Budget Cap:",
            "SKUs TO REPLENISH",
            "SUGGESTED ORDER QTY",
            "EST. PROCUREMENT BUDGET",
            "SUPPLIER PERKS & SAVINGS",
            "SKU Replenishment Quantity Planner",
            "PRODUCT & SUPPLIER",
            "Grouped POs by Supplier",
            "Confirm Approval & Issue Purchase Orders",
            "Purchase Order Progress Tracker",
        ):
            self.assertIn(expected, txt_en, f"Missing EN label '{expected}' in M4 panel")

        panel_repr = str(panel_en)
        self.assertIn("kpi-header-row", panel_repr)
        self.assertIn("kpi-value-row", panel_repr)
        self.assertIn("flex-col items-start", panel_repr)

        svc = ReplenishmentService(DB_PATH)
        # Bilingual search with EN keywords ("Air Conditioner", "Casper Vietnam JSC")
        res_ac = compute_m4_items_state(svc, cycle_days=14, show_adequate=True, search_text="Air Conditioner")
        self.assertGreater(len(res_ac["visible_items"]), 0)
        res_vendor = compute_m4_items_state(svc, cycle_days=14, show_adequate=True, search_text="Casper Vietnam JSC")
        self.assertGreater(len(res_vendor["visible_items"]), 0)
        self.assertTrue(all(it["brand"] == "Casper" for it in res_vendor["visible_items"]))

        # EN workspace rendering + ROLE_SALES masking in EN
        ws_en = render_m4_workspace(svc, cycle_days=14, budget_cap=250_000_000.0, role="ROLE_OWNER", lang="en")
        self.assertIn("SUGGESTED POs", ws_en["header_order_badge"])
        self.assertIn("VND", ws_en["kpi_total_cost"])
        self.assertIn("Reorder Suggested", str(ws_en["table_rows"]))
        self.assertIn("View Supplier PO Sheet", str(ws_en["supplier_cards"]))
        self.assertIn("TOTAL ESTIMATE", str(ws_en["approve_modal_body"]))

        ws_sales_en = render_m4_workspace(svc, cycle_days=14, budget_cap=250_000_000.0, role="ROLE_SALES", lang="en")
        self.assertEqual(ws_sales_en["kpi_total_cost"], "****** VND")
        self.assertEqual(ws_sales_en["kpi_budget_badge"], "Restricted")
        self.assertIn("Owner Required", ws_sales_en["approve_btn_text"])

    def test_m4_i18n_en_service_messages_and_live_lang_sync_callback(self):
        """Phase 4 i18n: EN error/success PO messages and live Dash callback on_m4_lang_sync."""
        from src.dash_app.callbacks.m4_callbacks import (
            build_m4_static_i18n_updates,
            compute_m4_items_state,
            submit_m4_purchase_orders,
        )
        from src.app_dashboard import create_dash_app

        svc = ReplenishmentService(DB_PATH)
        state = compute_m4_items_state(svc, cycle_days=14, budget_cap=250_000_000.0, role="ROLE_OWNER")

        res_sales_en = submit_m4_purchase_orders(svc, state["items"], role="ROLE_SALES", lang="en")
        self.assertFalse(res_sales_en["success"])
        self.assertEqual(res_sales_en["error_code"], "ERR_UNAUTHORIZED")
        self.assertIn("Sales staff are not authorized", res_sales_en["error"])

        res_empty_en = submit_m4_purchase_orders(svc, [], role="ROLE_OWNER", lang="en")
        self.assertFalse(res_empty_en["success"])
        self.assertEqual(res_empty_en["error_code"], "ERR_EMPTY_PO")
        self.assertIn("No SKUs", res_empty_en["error"])

        updates_en = build_m4_static_i18n_updates("en")
        self.assertEqual(updates_en[0], "Replenishment & PO Budget Balancing")

        dash_app = create_dash_app()
        target_key = None
        target_meta = None
        for cb_key, meta in dash_app.callback_map.items():
            if "m4HeaderTitle.children" in cb_key:
                target_key = cb_key
                target_meta = meta
                break
        self.assertIsNotNone(target_key, "Callback updating m4HeaderTitle.children must be registered")

        payload = {
            "output": target_key,
            "outputs": [
                {"id": o.component_id, "property": o.component_property.split("@")[0]}
                for o in target_meta["output"]
            ],
            "inputs": [{"id": "store-lang", "property": "data", "value": "en"}],
            "changedPropIds": ["store-lang.data"],
        }
        client = dash_app.server.test_client()
        resp = client.post("/_dash-update-component", json=payload)
        self.assertEqual(resp.status_code, 200)
        resp_map = resp.get_json().get("response", {})
        self.assertEqual(resp_map["m4HeaderTitle"]["children"], "Replenishment & PO Budget Balancing")
        self.assertEqual(resp_map["m4ThProduct"]["children"], "PRODUCT & SUPPLIER")
        self.assertEqual(resp_map["m4SearchInput"]["placeholder"], "Search product name, SKU...")


if __name__ == "__main__":
    unittest.main()
