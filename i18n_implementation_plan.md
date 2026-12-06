# Kế hoạch Triển khai Đa ngôn ngữ (i18n VI | EN) — Stock Sense / Điện Máy Anh Tâm

**Mục tiêu:** Bổ sung hoàn chỉnh giao diện tiếng Anh (`EN`) song song với bản tiếng Việt (`VI`) hiện có cho toàn bộ 6 module vận hành của hệ thống **Stock Sense**, phục vụ cả hồ sơ ứng tuyển đại học và nhu cầu sử dụng thực tế hằng ngày của chủ cửa hàng điện máy địa phương (*Điện Máy Anh Tâm*). Nút chuyển đổi **`VI | EN`** đặt tại góc dưới bên trái màn hình (trong sidebar điều hướng module), bảo toàn 100% tính năng, phân quyền RBAC, layout thiết kế, đơn vị tiền tệ VND và dữ liệu hiện tại.

**Kiến trúc & Công nghệ:**
- Không cài thêm bất kỳ thư viện bên ngoài nào (`requirements.txt` giữ nguyên: `streamlit>=1.42.0,<=1.50.0`, `dash>=2.17.0,<3.0.0`, `pandas>=2.0.0`, `numpy>=1.24.0`, `plotly>=5.18.0`).
- Chỉ dùng thư viện chuẩn Python (`json`, `pathlib`, `re`, `functools`, `urllib.parse`) với bộ từ điển `locales/vi.json`, `locales/en.json`, `locales/products_en.json` và helper `utils/i18n.py` (cùng bridge import chuẩn cho cả root và `src/`).
- Cơ sở dữ liệu giữ nguyên 19 bảng SQLite trong `data/retail_dienmay.db`, giữ nguyên 4 SQL views và schema `src/schema_dienmay_kiotviet.sql`.

**Tài liệu tham chiếu đã kiểm toán:**
- URD & SRS 6 module: `docs/URD_01..06_*.md`, `docs/SRS_01..06_*.md`, `docs/user-stories.md`
- Kế hoạch & Design System: `docs/IMPLEMENTATION_PLAN_01_TONG_QUAN_KHO.md`, `docs/IMPLEMENTATION_PLAN_STOCK_SENSE.md`, `docs/IMPLEMENTATION_PLAN_PLOTLY_DASH_STOCK_SENSE.md`, `docs/IMPLEMENTATION_PLAN_DASH_PARITY_V2.md`, `docs/DESIGN_SYSTEM_DIENMAY_KHOVAN.md`, `design-system/stock-sense/MASTER.md`
- Mã nguồn ứng dụng & Kiểm thử: `src/app_dashboard.py`, `src/dash_app/**`, `src/services/**`, `src/assets/**`, `tests/test_*.py` (baseline hiện tại: **73/73 unit & integration tests PASS** với `.venv/bin/python -m unittest discover tests -v`).

| Thông tin tài liệu | Chi tiết |
| :--- | :--- |
| **Phiên bản** | v1.1 — Implementation Plan (Đã cập nhật URL Precedence, Singleton Safety, VND Compact & Service Messages) |
| **Đối tượng sử dụng** | Chủ cửa hàng điện máy địa phương (`ROLE_OWNER`) & Nhân viên bán hàng / Kỹ thuật (`ROLE_SALES`) |
| **Phong cách ngôn ngữ** | Tiếng Anh chuẩn *Business & Operations Management* cho bán lẻ điện máy, súc tích, thực tế, không hàn lâm |
| **Trạng thái** | Đang triển khai trên nhánh `feature/i18n-en` — **Đã xong Phase 0, Phase 1 (M1), Phase 2 (M2) & Phase 3 (M3)**; chờ xác nhận sang Phase 4 |

---

## 1. Kết quả Kiểm toán Mã nguồn & Đối chiếu 7 Yêu cầu Kỹ thuật

> [!IMPORTANT]
> **Phát hiện kiến trúc quan trọng (Plotly Dash + Streamlit Tornado Bridge):**
> Toàn bộ 6 module vận hành (`m1` đến `m6`) trong mã nguồn hiện tại **không chạy trực tiếp bằng widget Streamlit thuần** (`st.dataframe`, `st.selectbox`, `st.sidebar`), mà đã được nâng cấp ở bản V2 sang **Plotly Dash** (`src/dash_app/`), còn `src/app_dashboard.py` vừa chạy độc lập trên Dash Server (port `8050`), vừa cung cấp hàm `mount_dash_on_tornado_app()` và `render_streamlit_cloud_shell()` nhúng `<iframe id="stock-sense-dash-frame" src="./dash-app">` khi chạy qua `streamlit run src/app_dashboard.py`.
> Vì vậy, toàn bộ 7 yêu cầu kỹ thuật của kế hoạch được ánh xạ chính xác 1:1 lên kiến trúc **Dash + Streamlit Shell** thực tế để tránh thiết kế sai tầng giao diện.

### Bảng đối chiếu 7 yêu cầu kỹ thuật qua kiểm toán mã nguồn thực tế

| # | Yêu cầu kỹ thuật | Thực trạng mã nguồn đã kiểm toán | Giải pháp kỹ thuật đề xuất trong Plan |
| :---: | :--- | :--- | :--- |
| **1** | **Không cài thêm thư viện; kiến trúc `locales/vi.json`, `locales/en.json`, `utils/i18n.py` với `t(key)`** | `requirements.txt` chỉ có `streamlit`, `dash`, `pandas`, `numpy`, `plotly`. Hiện có một phần label cứng tiếng Việt nằm rải rác trong `layout_shell.py`, `charts.py`, `pages/m1..m6`, `callbacks/*_callbacks.py`, `services/*_service.py`. | Tạo thư mục `locales/` tại root dự án (`vi.json`, `en.json`, `products_en.json`) và module `utils/i18n.py` (chỉ dùng stdlib Python). Cung cấp `t(key, lang="vi", **kwargs)` cùng các helper dịch domain (`t_category`, `t_product_name`, `t_status`, `t_uom`, `matches_product_search`). Đảm bảo `src/app_dashboard.py` và `tests/` đều import được `utils.i18n` không phụ thuộc CWD. |
| **2** | **Lưu ngôn ngữ bằng `st.session_state` + `st.query_params` khi reload** | `src/app_dashboard.py` hiện có `dcc.Location(id="url", refresh=False)` và `sync_tab_from_query_string(search)` (chỉ đọc `?tab=m1..m6`); ở chế độ Streamlit Cloud (`render_streamlit_cloud_shell`), chưa đọc `st.query_params` hay `st.session_state` cho `lang`, và iframe luôn trỏ `./dash-app`. | **Lưu trữ 2 tầng đồng bộ & bảo toàn tham số URL:**<br>1. **Thứ tự ưu tiên chốt cứng:** **`URL query param (?lang=)` > `localStorage (store-lang)` > mặc định `"vi"`**.<br>2. **Tầng Streamlit (`src/app_dashboard.py`):** đọc `st.query_params` (`lang` & `tab`), lưu vào `st.session_state["lang"]` theo từng phiên người dùng; dựng `iframe src` bảo toàn cả `tab=m1..m6` lẫn `lang=en` (ví dụ `./dash-app?tab=m3&lang=en`), và giữ nguyên `./dash-app` khi mặc định `lang="vi"` không có `tab`/`lang` param để pass `test_streamlit_cloud_tornado_wsgi_bridge`.<br>3. **Tầng Dash (`layout_shell.py` + `app_dashboard.py` + `global_callbacks.py`):** thêm `dcc.Store(id="store-lang", data="vi", storage_type="local")`; đồng bộ 2 chiều qua `merge_query_params()` để nối `?lang=en` **không làm mất `?tab=m1..m6`** (và đổi tab không làm mất `?lang=`), đồng thời clientside callback cập nhật `window.history.replaceState` + `window.parent.history.replaceState`. |
| **3** | **Kiểm tra thư mục `pages/` mặc định vs `st.navigation()` / sidebar navigation** | Kiểm tra toàn repo: **không tồn tại thư mục `pages/` mặc định của Streamlit** và có **0 lời gọi `st.navigation()`**. Toàn bộ điều hướng 6 module nằm trong `#appSidebar` ở `src/dash_app/components/layout_shell.py` (`build_sidebar()`, các nút `btn-nav-m1`..`btn-nav-m6`, `btn-quick-serial`, `btn-quick-po`, `btn-quick-threshold`, `store-active-tab`). | **Giữ nguyên kiến trúc `#appSidebar` hiện có** (không chuyển sang `st.navigation()` vì app render trong Dash). Refactor `build_sidebar(lang=...)` và callback `Input("store-lang", "data")` để dịch động tiêu đề nhóm nav, tên 6 module, badge đếm số và 3 nút thao tác nhanh. Đặt cụm nút chuyển đổi **`VI \| EN`** tại **góc dưới bên trái `#appSidebar`** ngay dưới Card đồng bộ KiotViet, hỗ trợ cả trạng thái thu gọn `68px` (`.sidebar-collapsed`). |
| **4** | **Giữ nguyên tên cột gốc Pandas DataFrame; chỉ dịch tiêu đề hiển thị (`column_config`)** | Các service (`src/services/*.py`) trả về DataFrame với cột kỹ thuật (`product_code`, `product_name`, `category_path`, `brand`, `stock_qty`, `days_of_supply`, `gross_profit`, `stock_value`, `aging_bucket`...). Tầng Dash render bảng bằng HTML `html.Table` (`<thead>`/`<tbody>`) kèm filter theo cột gốc. | **Tách biệt tầng Logic và tầng Presentation:** Giữ nguyên 100% tên cột DataFrame và giá trị khóa nội bộ (`URGENT`, `WARNING`, `NORMAL`, `ROLE_OWNER`, `ROLE_SALES`, `ALL`...) trong `src/services/` và state filter. Chỉ dịch chuỗi tiêu đề bảng `<thead>` (tương đương `column_config` trong Streamlit) và giá trị hiển thị ở ô cell trong `dash_app/callbacks/m*_callbacks.py`. Giữ nguyên đơn vị **VND** (`format_vnd_compact` EN đổi `tr`/`tỷ` sang `M VND` / `B VND`). |
| **5** | **Kiểm tra `@st.cache_data` trả về text/biểu đồ để thêm tham số `lang` & Singleton Safety** | Kết quả scan toàn `src/` và `tests/`: **0 hàm `@st.cache_data`** và **0 `@st.cache_resource`**. Tuy nhiên phát hiện **2 điểm tương đương cache/hydration trong Dash**:<br>1. `_DASH_SINGLETON_KEY = "_stock_sense_dash_app_singleton"` (`src/app_dashboard.py:273-278`) cache 1 instance Dash dùng chung toàn process trên Streamlit Cloud.<br>2. `on_m1_refresh` (`m1_callbacks.py:827`), `on_m2_refresh` (`m2_callbacks.py:834`), `on_m3_refresh` (`m3_callbacks.py:629`) đang đặt `prevent_initial_call=True`. | **An toàn Singleton (`_DASH_SINGLETON_KEY`):** **tuyệt đối không mutate `app.layout`, biến toàn cục Python hay object `services` dùng chung** bằng ngôn ngữ người dùng (tránh rò ngôn ngữ giữa các session trên Streamlit Cloud). Ngôn ngữ chỉ sống theo từng phiên client qua `store-lang` (`storage_type="local"`) và `st.session_state["lang"]`; `utils/i18n.py` chỉ cache JSON dict bất biến (read-only `@lru_cache`). Mọi hàm `build_*`, `render_m*`, `format_vnd_*`, `empty_figure`, chart đều nhận `lang: str = "vi"`, và `on_m1_refresh`/`on_m2_refresh`/`on_m3_refresh` bỏ rào cản `prevent_initial_call=True` để hydrate ngay khi tải `?lang=en`. |
| **6** | **Phạm vi dịch toàn diện (UI, biểu đồ, toast/lỗi, Category, Product Name, Search, Service Messages, giữ VND)** | Kiểm toán thực tế trong `data/retail_dienmay.db` và code:<br>- **16 SKU** trong `DIM_PRODUCTS` (`2 Dịch vụ`, `12 Hàng hóa chính`, `2 Phụ kiện/Vật tư`), kèm `SHORT_PRODUCT_NAME_MAP` (12 SKU) ở `layout_shell.py:44-57`.<br>- **5 bộ lọc Category/Shelf** và **5 ô Search** (`quickSearchInput`, `searchInput`, `m2-search-input`, `m4SearchInput`, `m5SearchInput`).<br>- Các câu cảnh báo, gợi ý chiến thuật và thông báo kết quả trả về từ `src/services/*_service.py` (`alert_service`, `clearance_service`, `order_service`, `replenishment_service`, `crm_service`, `performance_service`) hiện đang cứng tiếng Việt. | - **Category:** Mapping trong `locales/en.json` cho macro & leaf categories (`{"label": t_category(c, lang), "value": c}`).<br>- **Product Name:** Dùng **`locales/products_en.json`** map theo `product_code` (`full` & `short <= 21 chars`) + fallback về `product_name` VI nếu SKU mới chưa có bản dịch.<br>- **Search & Biểu đồ:** Dùng `matches_product_search()`; trục biểu đồ & bảng dùng `t_product_name(..., lang=lang)`.<br>- **Tiền tệ VND & Service Messages:** `format_vnd_compact` ở EN chuẩn hóa `tr`/`tỷ` → `M VND` / `B VND` (ẩn vốn `ROLE_SALES`: `****** VND`). Toàn bộ câu cảnh báo/gợi ý/message từ `services/*_service.py` đều có tham số `lang: str = "vi"` (ở các action methods) hoặc helper dịch ở tầng presentation/service qua `utils/i18n.py`. |
| **7** | **Chia lộ trình triển khai thành Phase 0 và Phase 1–6** | 6 module độc lập rõ ràng trong `pages/m1..m6` và `callbacks/m1..m6_callbacks.py`, tương ứng 7 bộ test `test_dash_shell.py`, `test_dash_m1..m6.py` và `test_dash_e2e_integration.py`. | Cấu trúc chi tiết **Phase 0** (Core i18n + Nút `VI \| EN` góc dưới trái sidebar + Navigation + Persistence) và **Phase 1 → Phase 6** cho từng module, kèm checklist kiểm thử TDD và lệnh verify `.venv/bin/python -m unittest` riêng cho mỗi phase. |

### Chi tiết Kiểm toán 5 Ô Tìm kiếm (Search Inputs) & Bộ lọc Category

| Vị trí | ID / Callback hiện tại | Nguồn lọc dữ liệu | Vấn đề khi chuyển sang `EN` & Phương án xử lý |
| :--- | :--- | :--- | :--- |
| **Topbar Quick Search** | `quickSearchInput` (`global_callbacks.py:78,112`) | `InventoryService.get_products_dataframe(search=...)` (SQL `LIKE` trên `product_code`, `product_name`, `brand`) + `OrderService.get_orders_dataframe` | Nếu user gõ `"Air Conditioner"` hoặc `"Washing Machine"`, SQL `LIKE` trên DB chỉ có tên tiếng Việt sẽ trả về rỗng. **Sửa:** lấy danh sách SKU khớp `matches_product_search()` từ `utils/i18n.py` rồi lọc lại hoặc truyền danh sách khớp; hiển thị kết quả modal bằng `t_product_name(..., lang=lang)`. |
| **M1 Product Search** | `searchInput` (`m1_callbacks.py:361-367`) | Lọc pandas trên bảng M1 (`product_code`, `product_name`, `brand`) | Mở rộng điều kiện lọc theo `matches_product_search(query, sku, name_vi, brand, extra_texts=[category_path, shelf])` để gõ từ khóa EN hay VI đều ra đúng sản phẩm. |
| **M2 Deadstock & Alert Search** | `m2-search-input` (`m2_callbacks.py:326`) | Lọc pandas trong workspace cảnh báo M2 | Áp dụng `matches_product_search()` cho cả hai tab (Cảnh báo tồn kho & Thanh lý/Deadstock) và lọc dropdown leaf category qua `value` gốc. |
| **M4 Replenishment Search** | `m4SearchInput` (`m4_callbacks.py:61`) | Lọc danh sách đề xuất nhập hàng M4 | Áp dụng `matches_product_search()` kết hợp tìm theo tên NCC tiếng Anh/tiếng Việt (`vendor_name`). |
| **M5 CRM Care Queue Search** | `m5SearchInput` (`m5_callbacks.py:41`) | Gọi `crm_svc.get_care_queue_dataframe(search=search_text)` (lọc trực tiếp ở service layer) | Nếu truyền chuỗi EN (như `"Panasonic"` hoặc `"Refrigerator"` hoặc tên dịch vụ lắp đặt) vào `crm_svc`, service sẽ miss các khớp tên EN. **Sửa:** tìm SKU khớp ở Python bằng `matches_product_search` hoặc tải full care queue rồi lọc song ngữ theo `customer_name`, `phone`, `sku`, `product_name_vi`, `product_name_en`, `service_type` ở tầng presentation mà không làm hỏng API service. |

### So sánh Phương án Dịch Tên Sản phẩm: `locales/products_en.json` vs. Thêm cột `name_en` vào SQLite

| Tiêu chí đánh giá | Phương án A (Khuyến nghị): `locales/products_en.json` theo SKU (`product_code`) | Phương án B: Thêm cột `name_en` vào bảng `DIM_PRODUCTS` trong SQLite |
| :--- | :--- | :--- |
| **An toàn Schema & 4 SQL Views** | Không sửa `schema_dienmay_kiotviet.sql`, không cần migration `data/retail_dienmay.db`, giữ nguyên 100% 4 SQL views & 7 services. | Phải `ALTER TABLE DIM_PRODUCTS`, sửa `generate_synthetic_data.py`, cập nhật nhiều câu `SELECT` trong `services/`. |
| **Độ sạch biểu đồ Scatter/Pie/Bar** | Hỗ trợ đồng thời cả tên đầy đủ (`full`) lẫn tên rút gọn cho biểu đồ (`short <= 21 chars`), thay thế hoàn toàn `SHORT_PRODUCT_NAME_MAP` (`layout_shell.py:44-57`) vốn mới chỉ cover 12/16 SKU. | Một cột DB khó lưu đồng thời cả tên dài cho bảng và tên ngắn cho trục biểu đồ. |
| **Cơ chế Fallback SKU mới** | Nếu KiotViet đồng bộ thêm SKU mới chưa có trong `products_en.json`, `t_product_name()` tự động fallback về `product_name` gốc tiếng Việt trong DB mà không bao giờ trả về `None`/`NaN`. | Cần logic fallback NULL ở SQL `COALESCE(name_en, product_name)` trên mọi câu query. |
| **Tập trung hóa i18n** | Toàn bộ từ điển UI + Category + Product nằm gọn trong `locales/`, dễ review học thuật cho hồ sơ đại học và dễ mở rộng thêm ngôn ngữ thứ 3. | Dữ liệu ngôn ngữ bị phân mảnh giữa file JSON và file `.db` nhị phân. |

**Kết luận:** Chọn **Phương án A (`locales/products_en.json`)** map theo `product_code`, có đủ 2 biến thể `full` và `short`, kèm fallback an toàn về `product_name` tiếng Việt trong SQLite.

---

## 2. Ràng buộc Toàn cục & Trọng tâm Kiểm thử

### 8 Ràng buộc Bất biến (Global Constraints)
1. **Bảo toàn Backward Compatibility mặc định `lang="vi"`:** Tất cả hàm hiện tại (`build_app_shell`, `build_sidebar`, `build_m*_page`, `render_m*`, `format_vnd_compact`, `format_vnd_full`, `empty_figure`, `handle_*` và các action methods trong `services/*_service.py`) bắt buộc nhận tham số mặc định `lang: str = "vi"`. Khi không truyền `lang`, kết quả chuỗi/UI tiếng Việt giữ nguyên từng ký tự (ví dụ `"1,27 tỷ"`, `"****** đ"`, `"Mã sản phẩm"`, `"Chủ cửa hàng"`) để toàn bộ 73 unit/integration test hiện có tiếp tục PASS 100%.
2. **Thứ tự ưu tiên ngôn ngữ & Bảo toàn tham số URL:** Chốt thứ tự ưu tiên tuyệt đối: **`URL query param (?lang=)` > `localStorage (store-lang)` > mặc định `"vi"`**. Khi nối hoặc chuyển `?lang=vi|en` trên URL (cả trực tiếp trên Dash lẫn qua Streamlit iframe `src`), **tuyệt đối không làm mất `?tab=m1..m6`** hay các query param khác đang mở (và ngược lại khi chuyển tab).
3. **Singleton Safety trên Streamlit Cloud (`_DASH_SINGLETON_KEY`):** Không bao giờ mutate `app.layout`, biến toàn cục module hay object `services` dùng chung bằng trạng thái ngôn ngữ của bất kỳ người dùng nào. Ngôn ngữ chỉ sống cô lập theo từng phiên client qua `dcc.Store(id="store-lang", storage_type="local")` và `st.session_state["lang"]`; `utils/i18n.py` chỉ cache dictionary JSON tĩnh bất biến (read-only `@lru_cache`).
4. **Bảo toàn DOM IDs & Filter Keys:** Không đổi bất kỳ `id` Dash nào hiện có (`btn-nav-m1..m6`, `searchInput`, `m1CategorySelect`, `store-active-tab`, `store-role`, v.v.); mọi `value` trong `dcc.Dropdown`, nút filter trạng thái, tham số gửi xuống `services/*_service.py` luôn giữ giá trị canonical nội bộ (`ROLE_OWNER`, `ROLE_SALES`, `URGENT`, ...).
5. **Không cài thư viện ngoài:** Cấm thêm package mới vào `requirements.txt`.
6. **Giữ nguyên tiền tệ VND ở cả VI và EN + Dịch Service Messages:** Không quy đổi sang USD; chuẩn hóa định dạng EN rút gọn `tr`/`tỷ` → `M VND` / `B VND` (ẩn giá vốn `ROLE_SALES`: `****** đ` ở `VI`, `****** VND` ở `EN`). Các câu cảnh báo, gợi ý chiến thuật và thông báo trả về từ `src/services/*_service.py` cũng phải được dịch đầy đủ khi `lang="en"`.
7. **Chính xác thuật ngữ & Súc tích giao diện:** Độ dài chuỗi tiếng Anh không làm vỡ layout nút bấm 1 dòng, card KPI, legend biểu đồ hay sidebar `216px` / `68px`.
8. **Không sửa code ứng dụng trong bước lập plan:** Tài liệu này là blueprint hoàn chỉnh trước khi checkout `feature/i18n-en` và triển khai Phase 0.

### 6 Trọng tâm Kiểm thử Đặc biệt (Edge-Case Review Focus)
1. **Reload trang trực tiếp với `?lang=en&tab=m3`:** Truy cập trực tiếp `/?lang=en&tab=m3` hoặc `/?tab=m3` rồi đổi sang `EN` phải giữ nguyên cả `tab=m3` lẫn `lang=en` khi F5/Reload (URL ưu tiên cao hơn `localStorage`), đồng thời M1/M2/M3 phải hiển thị tiếng Anh ngay lần render đầu (không kẹt `prevent_initial_call=True`).
2. **Cô lập Singleton nhiều user đồng thời:** Mở 2 session với `lang="vi"` và `lang="en"` dùng chung `_DASH_SINGLETON_KEY` — thao tác chuyển ngôn ngữ ở session này không làm đổi `app.layout` mặc định hay rò sang session khác.
3. **Tìm kiếm chéo ngôn ngữ & Phân biệt hoa thường:** Ở chế độ `EN`, gõ `"air conditioner"`, `"washing"`, `"LG OLED"`, `"wall mount"` hoặc mã SKU `"ML-DK-FTKB25"` vào 5 ô tìm kiếm đều trả đúng bản ghi.
4. **Fallback SKU chưa dịch & Service Messages EN:** Khi truyền SKU giả lập chưa có trong `locales/products_en.json` (ví dụ `"NEW-SKU-999"` với tên `"Quạt điều hòa Sunhouse SHD7727"`), giao diện EN fallback mượt sang tên VI; các toast/cảnh báo/gợi ý trả về từ `services/*_service.py` ở chế độ `EN` hiển thị hoàn toàn bằng tiếng Anh.
5. **RBAC Security Masking dưới cả 2 ngôn ngữ:** Chuyển sang vai trò `ROLE_SALES` khi đang ở `EN`, mọi giá vốn, lợi nhuận gộp, tồn kho theo giá trị, commission nhạy cảm đều bị che thành `"****** VND"` (không rò rỉ số thật).
6. **Streamlit Tornado WSGI Bridge Parity:** Test `test_streamlit_cloud_tornado_wsgi_bridge` và các test callback Dash vẫn PASS cả khi default `lang="vi"` lẫn khi test với `lang="en"`.

---

## 3. Chuẩn hóa Thuật ngữ Business & Operations Management & Bảng Mapping Dữ liệu

### 3.1. Bảng thuật ngữ chuyên ngành Business & Operations Management (VI → EN)

Phong cách: **Retail Inventory & Operations Management** thực tế cho cửa hàng điện máy địa phương (gần gũi với chủ cửa hàng, chuẩn xác trong hồ sơ học thuật).

| Thuật ngữ Tiếng Việt (hiện tại) | Thuật ngữ Tiếng Anh chuẩn (EN) | Ghi chú ngữ cảnh sử dụng |
| :--- | :--- | :--- |
| Vận hành kho & Dòng tiền | Inventory & Cash Flow Ops | Nhóm menu chính trong sidebar |
| Quản lý nghiệp vụ | Operations Management | Nhóm thao tác nhanh trong sidebar |
| Tổng quan Kho & Dòng tiền | Inventory & Cash Flow Overview | Tên Module 1 (`m1`) |
| Cảnh báo Tồn kho & Deadstock | Inventory & Deadstock Alerts | Tên Module 2 (`m2`) |
| Xả hàng & Khuyến mãi | Clearance & Promotions | Tên Module 3 (`m3`) |
| Dự báo & Đề xuất Nhập hàng | Demand Forecast & Replenishment | Tên Module 4 (`m4`) |
| Chăm sóc Khách hàng & Bảo hành | Customer Care & Warranty | Tên Module 5 (`m5`) |
| Hiệu suất & Hoa hồng Kỹ thuật | Technician Performance & Commission | Tên Module 6 (`m6`) |
| Tổng giá trị tồn kho | Total Inventory Value | KPI chính M1 (đo bằng VND theo giá vốn) |
| Hàng tồn kho chậm / Deadstock | Deadstock / Slow-Moving Stock | Tồn lâu ngày gây đọng vốn (Aging > 90–120 ngày) |
| Số ngày cung ứng / Sức chứa tồn kho (DOS) | Days of Supply (DOS) | Số ngày hàng đủ bán với tốc độ hiện tại |
| Giá vốn hàng bán / Giá nhập | Cost of Goods Sold (COGS) / Unit Cost | Giá vốn nhập kho (ẩn với `ROLE_SALES`) |
| Biên lợi nhuận gộp | Gross Profit Margin | `(Doanh thu - Giá vốn) / Doanh thu` |
| Dòng tiền bị chôn / Vốn đọng | Locked-up Working Capital / Capital Tied Up | Phần tiền nằm chết trong hàng tồn lâu |
| Điểm tái đặt hàng | Reorder Point (ROP) | Ngưỡng tồn kho kích hoạt nhập thêm |
| Tồn kho an toàn | Safety Stock | Phần dự phòng biến động nhu cầu & giao hàng |
| Thời gian giao hàng NCC | Supplier Lead Time | Số ngày từ lúc đặt PO đến khi hàng về kho |
| Đơn đặt hàng nhập (PO) | Purchase Order (PO) | Nghiệp vụ nhập hàng từ nhà phân phối |
| Giải phóng vốn tồn kho | Working Capital Recovery | Giá trị thu hồi sau chiến dịch xả hàng |
| Tuổi tồn kho (Aging) | Inventory Aging | Phân nhóm 0–30d, 31–60d, 61–90d, >90d |
| Mức độ ưu tiên / Cấp bách | Severity / Priority Tier | `URGENT` → `Urgent`, `WARNING` → `Warning`, `NORMAL` → `Normal` |
| Đối thủ / Tham chiếu thị trường | Market Benchmark / Competitor Price | So sánh giá bán với ĐMX, MediaMart, Online |
| Chênh lệch giá thị trường | Price Gap vs. Market | Tỷ lệ % cao/thấp hơn giá tham chiếu |
| Bảo hành chính hãng | Manufacturer Warranty | Phân biệt với lắp đặt cửa hàng |
| Lịch hẹn lắp đặt / Bảo trì | Installation & Service Schedule | Lịch kỹ thuật viên đi lắp tại nhà khách |
| Bảo dưỡng định kỳ (điều hòa) | Seasonal Maintenance Reminder | Nhắc vệ sinh máy lạnh theo chu kỳ |
| Tỷ lệ hoàn thành đúng hạn (SLA) | On-Time Completion Rate (SLA) | Chỉ số KPI kỹ thuật viên M6 |
| Hoa hồng lắp đặt & bán kèm | Installation & Upsell Commission | Hoa hồng thực nhận theo đơn hoàn tất |
| Chủ cửa hàng / Quản lý | Store Owner | Vai trò `ROLE_OWNER` (full quyền tài chính) |
| Nhân viên / Kỹ thuật viên | Staff / Sales (Restricted) | Vai trò `ROLE_SALES` (ẩn giá vốn, biên lợi nhuận) |
| Trạng thái đồng bộ POS (KiotViet) | POS Sync Status (KiotViet) | Nhãn trạng thái đồng bộ dưới sidebar |
| Mã định danh / Số Serial | Serial Number (S/N) | Tra cứu máy theo từng số sê-ri cụ thể |
| Giá bán niêm yết | Retail Price / Selling Price | Giá bán lẻ cho khách hàng |
| Chiết khấu xả hàng | Clearance Markdown (%) | Mức giảm % hoặc số tiền trong chiến dịch |

### 3.2. Quy ước hiển thị Tiền tệ VND (Giữ nguyên VND, không quy đổi ngoại tệ)

| Dạng hiển thị | Tiếng Việt (`lang="vi"`) | Tiếng Anh (`lang="en"`) | Ghi chú |
| :--- | :--- | :--- | :--- |
| Tiền tỷ (compact `>= 1e9`) | `1,27 tỷ` | `1.27B VND` | Dấu thập phân `.`, đổi hậu tố `tỷ` → `B VND` rõ ràng |
| Tiền triệu (compact `>= 1e6`) | `15,5 tr` | `15.5M VND` | Rút gọn `tr` → `M VND` cho KPI card & trục biểu đồ |
| Tiền nhỏ (`< 1e6`) | `450.000 đ` | `450,000 VND` | Chuẩn tách hàng nghìn `,` ở EN và `.` ở VI |
| Giá đầy đủ (`format_vnd_full`) | `18.500.000 đ` | `18,500,000 VND` | Dùng trong tooltip, bảng chi tiết, modal |
| Chế độ ẩn giá vốn (`ROLE_SALES`) | `****** đ` | `****** VND` | Bảo toàn hành vi gốc khi `lang="vi"` cho toàn bộ test RBAC |

### 3.3. Bảng dịch ĐẦY ĐỦ 16 SKU trong `DIM_PRODUCTS` (`locales/products_en.json`)

> Toàn bộ 16 mã SKU lấy nguyên trạng từ bảng `DIM_PRODUCTS` trong `data/retail_dienmay.db`. Biến thể `short` kiểm soát chặt **<= 21 ký tự** để không đè chữ trên biểu đồ Scatter/Pie/Bar của M1, M2, M3, M4.

| # | `product_code` | Tên tiếng Việt hiện tại (`product_name`) | Tên tiếng Anh đầy đủ (`full`) | Tên rút gọn cho Biểu đồ (`short` <= 21 chars) |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `DV-LAPDAT-ML` | Gói công thợ lắp đặt điều hòa tiêu chuẩn | Standard AC Installation Service | `Std AC Install` (14) |
| 2 | `DV-TREO-TV` | Gói công thợ lắp đặt giá treo Tivi tận nhà | On-Site TV Wall-Mount Installation | `TV Mount Service` (16) |
| 3 | `MG-LG-FV1409` | Máy giặt LG AI DD Inverter 9 kg FV1409S4W | LG AI DD Inverter Washer 9kg FV1409S4W | `LG Washer 9kg` (13) |
| 4 | `MG-TB-85K` | Máy giặt Toshiba 8.5 kg AW-K905DV(SG) | Toshiba Top-Load Washer 8.5kg AW-K905DV | `Toshiba Washer 8.5kg` (20) |
| 5 | `ML-CS-TC09` | Điều hòa Casper Inverter 1 HP TC-09IS35 | Casper Inverter AC 1 HP TC-09IS35 | `Casper AC 1HP` (13) |
| 6 | `ML-DK-FTKB25` | Điều hòa Daikin Inverter 1 HP FTKB25WAVMV | Daikin Inverter AC 1 HP FTKB25WAVMV | `Daikin AC 1HP` (13) |
| 7 | `ML-PN-XPU12` | Điều hòa Panasonic Inverter 1.5 HP CU/CS-XPU12XKH-8 | Panasonic Inverter AC 1.5 HP XPU12XKH-8 | `Panasonic AC 1.5HP` (18) |
| 8 | `PK-GIATREO-55` | Giá treo Tivi nghiêng cao cấp 43-65 inch | Heavy-Duty Tilting TV Wall Mount 43–65" | `TV Mount 43-65"` (15) |
| 9 | `PK-ONGDONG-M` | Ống đồng Thái Lan Toàn Phát bọc bảo ôn (mét) | Insulated Thai Copper AC Pipe (per meter) | `Copper Pipe (m)` (15) |
| 10 | `TL-AQ-180L` | Tủ lạnh Aqua 180 lít AQR-T220FA(FB) | Aqua Refrigerator 180L AQR-T220FA | `Aqua Fridge 180L` (16) |
| 11 | `TL-PN-322L` | Tủ lạnh Panasonic Inverter 322 lít NR-BC360QKVN | Panasonic Inverter Fridge 322L NR-BC360 | `Pana Fridge 322L` (16) |
| 12 | `TL-SS-647L` | Tủ lạnh Samsung Side by Side 647 lít RS62R5001M9 | Samsung Side-by-Side Fridge 647L RS62R | `Samsung Fridge 647L` (19) |
| 13 | `TV-CS-43FG6` | Smart Tivi Casper 43 inch Full HD 43FG610 | Casper 43" Full HD Smart TV 43FG610 | `Casper 43" FHD TV` (17) |
| 14 | `TV-LG-55C3` | Smart Tivi OLED LG 4K 55 inch 55C3PSA | LG 55" 4K OLED Smart TV 55C3PSA | `LG 55" OLED TV` (14) |
| 15 | `TV-SN-55X80K` | Smart Tivi Sony 4K 55 inch KD-55X80K | Sony 55" 4K Smart TV KD-55X80K | `Sony 55" 4K TV` (14) |
| 16 | `TV-SS-55AU7` | Smart Tivi Samsung 4K 55 inch 55AU7002 | Samsung 55" 4K Smart TV 55AU7002 | `Samsung 55" 4K TV` (17) |

### 3.4. Bảng Mapping Danh mục (Categories), Kệ kho (Shelves), ĐVT (UOM), Trạng thái, NCC & Đối thủ

1. **Macro Categories (`category_group`, M1/M3/M6):**
   - `Tivi` → `Televisions (TVs)` (hoặc ngắn gọn cho trục biểu đồ: `TVs`)
   - `Điều hòa` → `Air Conditioners` (trục biểu đồ: `Air Conditioners`)
   - `Tủ lạnh` → `Refrigerators` (trục biểu đồ: `Refrigerators`)
   - `Máy giặt` → `Washing Machines` (trục biểu đồ: `Washing Machines`)
   - `Dịch vụ` → `Services`, `Phụ kiện` → `Accessories`, `Vật tư` → `Supplies`

2. **Leaf Categories & `category_path` (`category_path` trong DB, M2 dropdown `m2CategorySelect`):**
   - `Tivi Casper` → `Casper TVs` | `Tivi LG` → `LG TVs` | `Tivi Samsung` → `Samsung TVs` | `Tivi Sony` → `Sony TVs`
   - `Điều hòa Casper` → `Casper ACs` | `Điều hòa Daikin` → `Daikin ACs` | `Điều hòa Panasonic` → `Panasonic ACs`
   - `Tủ lạnh Aqua` → `Aqua Refrigerators` | `Tủ lạnh Panasonic` → `Panasonic Refrigerators` | `Tủ lạnh Samsung` → `Samsung Refrigerators`
   - `Máy giặt LG` → `LG Washers` | `Máy giặt Toshiba` → `Toshiba Washers`
   - Đường dẫn đầy đủ `category_path`: tách theo `" > "` và dịch từng segment (ví dụ `"Điện tử > Tivi > Tivi LG"` → `"Electronics > TVs > LG TVs"`, `"Điện lạnh > Điều hòa > Điều hòa Daikin"` → `"Home Appliances > Air Conditioners > Daikin ACs"`, `"Dịch vụ > Lắp đặt > Lắp đặt điều hòa"` → `"Services > Installation > AC Installation"`, `"Phụ kiện > Giá treo > Giá treo Tivi"` → `"Accessories > Mounts > TV Mounts"`, `"Vật tư > Ống đồng > Ống đồng điều hòa"` → `"Supplies > Copper Pipes > AC Copper Pipes"`).

3. **Khu vực kệ kho (`shelf_location`, M1 `m1ShelfSelect`):**
   - `Kệ A1` → `Rack A1` | `Kệ B1` → `Rack B1` | `Sảnh C1` → `Showroom C1` | `Kho D1` → `Warehouse D1` (có fallback thay `"Kệ "` → `"Rack "`, `"Kho "` → `"Warehouse "`, `"Sảnh "` → `"Showroom "`).

4. **Đơn vị tính (`uom` trong DB):**
   - `Cái` → `Unit` | `Bộ` → `Set` | `Lần` → `Visit` | `Mét` → `Meter` (số nhiều hóa đơn giản hoặc giữ chuẩn đơn vị bảng `Unit`/`Set`/`Visit`/`m`).

5. **Đối thủ tham chiếu (`EXT_MARKET_PRICES`, M3):**
   - `Điện Máy Xanh (ĐMX)` → `Dien May Xanh (DMX)`
   - `MediaMart Hai Bà Trưng` → `MediaMart Hai Ba Trung`
   - `Đại lý Online Min (Shopee/Lazada)` → `Lowest Online Dealer (Shopee/Lazada)`
   - `Siêu thị Điện máy chuẩn (Tham chiếu)` / `Siêu thị Điện máy chuẩn (Tham chiếu nội bộ)` → `Benchmark Electronics Superstore (Internal Ref.)`
   - Các ghi chú khuyến mãi (`Kèm công lắp + BH hãng`, `Tặng voucher 500k`...) → map qua từ điển promo trong `locales/en.json` + fallback thay cụm phổ biến (`Kèm công lắp` → `Incl. Installation`, `BH hãng` → `OEM Warranty`, `Tặng voucher` → `Bonus Voucher`).

6. **Nhà cung cấp (Vendors từ `PURCHASE_ORDERS` & `ReplenishmentService.VENDOR_MAP`, M4):**
   - `Công ty Cổ phần Casper Việt Nam` → `Casper Vietnam JSC`
   - `Công ty TNHH Điện Máy Aqua Việt Nam` → `Aqua Appliances Vietnam Co., Ltd.`
   - `Toshiba Consumer Products Vietnam` → giữ nguyên
   - Đồng bộ toàn bộ 8 thương hiệu trong `ReplenishmentService.VENDOR_MAP` (`Casper`, `Daikin`, `Aqua`, `Toshiba`, `Sony`, `Panasonic`, `LG`, `Samsung`) cùng trạng thái PO (`Đang vận chuyển` → `In Transit`, `Đã nhập kho` → `Received`, `Chờ duyệt` → `Pending Approval`, `Đã hủy` → `Cancelled`).

7. **Nhân sự (`DIM_EMPLOYEES`, M6):**
   - Tên riêng giữ nguyên chuẩn tiếng Việt không dấu/có dấu nhất quán (`Nguyễn Anh Tâm` / `Nguyen Anh Tam`, `Trần Đình Khang` / `Tran Dinh Khang`, `Nguyễn Tuấn Long` / `Nguyen Tuan Long` — ưu tiên giữ tên riêng dễ nhận diện `Nguyen Anh Tam` hoặc giữ nguyên tên gốc), dịch chức danh & phòng ban:
     - `Chủ cửa hàng & Vận hành` → `Store Operations & Management`
     - `Kỹ thuật - Lắp đặt` → `Technical & Installation`
     - `Chủ hộ kinh doanh (Kiêm Bán hàng & Kỹ thuật)` → `Store Owner (Sales & Technical Lead)`
     - `Kỹ thuật trưởng` → `Lead Technician`
     - `Kỹ thuật viên` → `Technician`

---

## 4. Kiến trúc Tập tin, Namespace JSON & Đặc tả API `utils/i18n.py`

### 4.1. Cấu trúc thư mục bổ sung

```text
gsj_project/
├── locales/
│   ├── vi.json                 # Toàn bộ chuỗi UI, tooltip, chart, toast, category, status (VI)
│   ├── en.json                 # Toàn bộ chuỗi UI, tooltip, chart, toast, category, status (EN)
│   └── products_en.json        # Map 16 SKU theo product_code -> {"full": ..., "short": ...}
├── utils/
│   ├── __init__.py
│   └── i18n.py                 # Helper trung tâm: load JSON (lru_cache), t(), t_category(), t_product_name()...
├── src/
│   ├── utils/                  # Re-export mỏng từ utils.i18n (đảm bảo import không lỗi từ src/ hay root)
│   ├── app_dashboard.py        # Kết nối st.session_state + st.query_params + ?lang= cho Dash iframe & URL
│   ├── assets/
│   │   ├── stock_sense.css     # Styling nút chuyển đổi VI | EN (full 216px + collapsed 68px)
│   │   └── stock_sense_client.js # Sync URL ?lang= lên browser & parent Streamlit iframe khi chuyển ngôn ngữ
│   └── dash_app/
│       ├── components/         # layout_shell.py (nút VI | EN + Store), charts.py
│       ├── pages/m1..m6_*.py   # Nhận lang: str = "vi"
│       └── callbacks/*_callbacks.py # Input/State("store-lang", "data")
└── tests/
    └── test_i18n_core.py       # Unit & integration test i18n, parity key VI/EN, search song ngữ, fallback
```

> [!NOTE]
> **Chiến lược import an toàn giữa `utils/i18n.py` và `src/`:**
> Dự án cho phép chạy từ nhiều điểm vào (`python src/app_dashboard.py`, `streamlit run src/app_dashboard.py`, `.venv/bin/python -m unittest discover tests`). Do đó ta đặt module chuẩn tại `utils/i18n.py` ở root dự án (đúng tên yêu cầu) và thêm shim `src/utils/i18n.py` (tự bảo đảm `PROJECT_ROOT` nằm trong `sys.path` và re-export mọi hàm từ `utils.i18n`) để mọi lệnh gọi dù từ root hay trong `src/` đều hoạt động ổn định.

### 4.2. Thiết kế Namespace JSON (`locales/vi.json`, `locales/en.json`, `locales/products_en.json`)

```jsonc
// Cấu trúc phân cấp chuẩn cho locales/vi.json và locales/en.json (khóa đối xứng 100%)
{
  "meta": { "lang_code": "en", "lang_label": "English", "currency_code": "VND" },
  "common": {
    "all": "All", "search": "Search", "apply": "Apply", "reset": "Reset",
    "close": "Close", "save": "Save", "cancel": "Cancel", "export_csv": "Export CSV",
    "no_data": "No data available to display", "loading": "Loading...",
    "masked_currency": "****** VND", "unit_items": "items"
  },
  "shell": {
    "brand_name": "Stock Sense", "brand_sub": "Anh Tam Electronics",
    "nav_group_ops": "Inventory & Cash Flow Ops",
    "nav_group_mgmt": "Operations Management",
    "nav": { "m1": "...", "m2": "...", "m3": "...", "m4": "...", "m5": "...", "m6": "..." },
    "quick_actions": { "serial": "...", "po": "...", "threshold": "..." },
    "sync": { "title": "...", "synced_just_now": "...", "btn": "..." },
    "role": { "owner": "Store Owner", "staff": "Staff (Restricted)" },
    "search_modal": { "placeholder": "...", "empty": "...", "tabs": {} },
    "lang_switcher": { "label": "Language", "vi": "VI", "en": "EN" }
  },
  "domain": {
    "categories_macro": {},
    "categories_leaf": {},
    "category_segments": {},
    "shelves": {},
    "uom": {},
    "statuses": {},
    "vendors": {},
    "competitors": {},
    "promos": {},
    "employee_roles": {},
    "departments": {}
  },
  "m1": { "header": {}, "kpis": {}, "filters": {}, "charts": {}, "table": {}, "drawer": {}, "toast": {} },
  "m2": { "header": {}, "kpis": {}, "tabs": {}, "filters": {}, "charts": {}, "table": {}, "modals": {}, "toast": {} },
  "m3": { "header": {}, "kpis": {}, "filters": {}, "charts": {}, "campaigns": {}, "matrix": {}, "modals": {}, "toast": {} },
  "m4": { "header": {}, "kpis": {}, "filters": {}, "charts": {}, "table": {}, "po_modal": {}, "toast": {} },
  "m5": { "header": {}, "kpis": {}, "tabs": {}, "filters": {}, "table": {}, "modals": {}, "toast": {} },
  "m6": { "header": {}, "kpis": {}, "filters": {}, "charts": {}, "table": {}, "modals": {}, "toast": {} }
}
```

### 4.3. Đặc tả API đầy đủ trong `utils/i18n.py` (14 hàm chuẩn)

1. `normalize_lang(lang: Optional[str]) -> str`: Chuẩn hóa về `"vi"` hoặc `"en"` (bất kỳ giá trị lạ, `None`, chuỗi rỗng đều fallback về `"vi"`).
2. `get_locale_bundle(lang: str = "vi") -> Dict[str, Any]`: Dùng `@functools.lru_cache(maxsize=4)` nạp JSON read-only từ `locales/{vi|en}.json`.
3. `get_products_en_map() -> Dict[str, Dict[str, str]]`: Dùng `@functools.lru_cache(maxsize=1)` nạp read-only `locales/products_en.json`.
4. `t(key: str, lang: str = "vi", default: Optional[str] = None, **kwargs) -> str`: Tra cứu theo dấu chấm (ví dụ `t("m1.kpis.total_stock", lang)`). Nếu thiếu key ở `en.json`, fallback sang `vi.json`, rồi `default`, cuối cùng trả về `key` (hỗ trợ `.format(**kwargs)` an toàn).
5. `t_product_name(sku: Optional[str], fallback_vi: Optional[str] = None, lang: str = "vi", short: bool = False) -> str`:
   - Nếu `lang == "vi"`: trả `short_name` hoặc `fallback_vi` tiếng Việt.
   - Nếu `lang == "en"`: tra `products_en.json` theo `sku` (`short` hoặc `full`); **nếu SKU chưa có trong JSON -> tự động fallback về `fallback_vi` (hoặc `sku`)**.
6. `t_category(category: Optional[str], lang: str = "vi") -> str`: Dịch cả macro category, leaf category lẫn `category_path` có dấu `" > "`; fallback về nguyên bản nếu chưa khai báo.
7. `t_shelf(shelf: Optional[str], lang: str = "vi") -> str`: Dịch tên kệ/kho (`Kệ A1` → `Rack A1`...).
8. `t_uom(uom: Optional[str], lang: str = "vi") -> str`: Dịch đơn vị tính (`Cái` → `Unit`, `Bộ` → `Set`...).
9. `t_status(status: Optional[str], lang: str = "vi") -> str`: Dịch mã trạng thái (`URGENT`, `WARNING`, `NORMAL`, `ACTIVE`, `Đang vận chuyển`...).
10. `t_vendor(vendor_name: Optional[str], lang: str = "vi") -> str` & `t_competitor(comp_name: Optional[str], lang: str = "vi") -> str`: Dịch tên NCC, đối thủ và ghi chú khuyến mãi.
11. `format_currency_vnd(value: Optional[float], role: str = "ROLE_OWNER", lang: str = "vi", compact: bool = True) -> str`: Tập trung hóa định dạng VND cho cả `format_vnd_compact` & `format_vnd_full` trong `layout_shell.py` (EN compact dùng `M VND` / `B VND`; che `****** đ` ở VI và `****** VND` ở EN khi `role == "ROLE_SALES"`).
12. `matches_product_search(query: Optional[str], sku: str = "", name_vi: str = "", brand: str = "", extra_texts: Optional[List[str]] = None) -> bool`: Chuẩn hóa không phân biệt hoa thường, hỗ trợ bỏ dấu tiếng Việt + đối chiếu đồng thời `sku`, `name_vi`, `name_en (full + short)`, `brand`, `category_en/vi` và `extra_texts` (dùng chung cho toàn bộ 5 ô tìm kiếm).
13. `resolve_lang_precedence(url_search: Optional[str], stored_lang: Optional[str]) -> str`: Giải quyết thứ tự ưu tiên chốt cứng **`URL ?lang=` > `localStorage (store-lang)` > mặc định `"vi"`**.
14. `merge_query_params(current_search: Optional[str], tab: Optional[str] = None, lang: Optional[str] = None) -> str`: Nối/cập nhật `tab` và `lang` trong query string mà **không làm mất các tham số khác đang có** (ví dụ nối `?lang=en` vẫn giữ nguyên `?tab=m3`).

> [!TIP]
> **Quy tắc bảo toàn Component ID khi re-render Dash theo `store-lang`:**
> Trong `pages/m1..m6`, thay vì tái tạo lại toàn bộ cả thẻ `dcc.Input` / `dcc.Dropdown` có chứa giá trị đang nhập của người dùng (dễ làm mất state bộ lọc đang chọn khi bấm `VI | EN`), **tách rõ**:
> - Các thẻ tĩnh (tiêu đề, subtitle, badge, nút, nhãn bộ lọc, `<thead>`) được cập nhật thuộc tính `children` / `placeholder` / `options` (chỉ đổi `label`, giữ nguyên `value`).
> - Hoặc với container cần re-render cấu trúc, luôn bảo toàn `State` các bộ lọc (`m1CategorySelect`, `searchInput`...) rồi truyền vào output để trải nghiệm chuyển ngôn ngữ tức thì mượt mà, không mất màn hình/bộ lọc đang xem.

---

## 5. Kế hoạch Triển khai Chi tiết theo 7 Phases (Phase 0 – Phase 6)

### Phase 0: Core i18n Engine, Nút chuyển `VI | EN` góc dưới trái Sidebar & Persistence + Navigation — ✅ HOÀN THÀNH

- **Mục tiêu:** Xây dựng nền tảng đa ngôn ngữ chuẩn không thư viện ngoài; gắn nút `VI | EN` tại góc dưới bên trái `#appSidebar`; hoàn thiện lưu trạng thái 2 tầng (`st.session_state` + `st.query_params` + `store-lang` `storage_type="local"` + `url.search`) theo thứ tự ưu tiên **`URL ?lang=` > `localStorage` > `"vi"`**, nối `?lang=en` không làm mất `?tab=m1..m6`; bảo đảm **Singleton Safety** cho `_DASH_SINGLETON_KEY`; dịch toàn bộ App Shell (Sidebar navigation, Topbar, Quick Search Modal, RBAC switch, KiotViet sync bar, Toast) và kích hoạt hydrate ngôn ngữ ngay lần tải đầu tiên.
- **Files sẽ tạo mới / chỉnh sửa:**
  - *Tạo mới:* `utils/__init__.py`, `utils/i18n.py`, `src/utils/__init__.py`, `src/utils/i18n.py`, `locales/vi.json` (khởi tạo namespace `meta`, `common`, `shell`, `domain`), `locales/en.json`, `locales/products_en.json` (đủ 16 SKU), `tests/test_i18n_core.py`.
  - *Chỉnh sửa:*
    - `src/app_dashboard.py`: thay `sync_tab_from_query_string` bằng `sync_url_to_stores` + pure helpers `resolve_url_sync()` & `resolve_streamlit_shell_state()`, đọc `st.query_params` + `st.session_state["lang"]` (giữ `src="./dash-app"` khi mặc định `lang="vi"` không có param, nối `?tab=...&lang=en` bảo toàn tab đang mở); **không mutate `_DASH_SINGLETON_KEY` hay `app.layout`**.
    - `src/dash_app/components/layout_shell.py`: thêm `dcc.Store(id="store-lang", data="vi", storage_type="local")` và `dcc.Store(id="store-url-sync-ack", data=None)`; bổ sung `lang: str = "vi"` cho `build_sidebar()`, `build_topbar()`, `build_quick_search_modal()`, `build_toast()`, `build_app_shell()`, `get_short_product_name()`, `format_vnd_compact()` (`M VND`/`B VND` ở EN), `format_vnd_full()`; thêm segmented toggle **`btn-lang-vi` | `btn-lang-en`** dưới card đồng bộ KiotViet ở đáy `#appSidebar`.
    - `src/dash_app/components/charts.py`: thêm `lang: str = "vi"` vào `empty_figure(message=None, height=260, lang="vi")`.
    - `src/dash_app/callbacks/global_callbacks.py`: callback chuyển `btn-lang-vi`/`btn-lang-en` ↔ `store-lang`; clientside callback cập nhật `document.documentElement.lang`, đồng bộ `tab` + `lang` lên `window.history.replaceState` và `window.parent.history.replaceState` qua `URLSearchParams` (giữ nguyên mọi param khác); callback `on_lang_render_shell` cập nhật Sidebar + Topbar + Quick Search Modal theo `store-lang` (dùng `prevent_initial_call="initial_duplicate"` cho `allow_duplicate=True`); sửa `handle_quick_search_query` dùng `matches_product_search()` & hiển thị theo `lang`.
    - `src/assets/stock_sense.css`: CSS cho `.lang-toggle-wrap`, `.lang-pill-group`, và trạng thái `.sidebar-collapsed` (hiển thị gọn `VI`/`EN` xếp chồng trong `68px`).
- **Rủi ro kỹ thuật & cách tránh:**
  - *Rủi ro vòng lặp URL ↔ `store-lang` hoặc mất `?tab=`:* Tách rõ server `url.search -> (store-active-tab, store-lang)` với ưu tiên `URL ?lang= > localStorage > "vi"`, còn sync ngược ra URL dùng clientside `replaceState` giữ nguyên mọi param (`tab`, v.v.) mà không trigger vòng lặp Dash callback.
  - *Rủi ro Singleton trên Streamlit Cloud:* Mọi state `store-lang` và `st.session_state["lang"]` đều là per-session, không ghi vào global singleton `_DASH_SINGLETON_KEY` hay `app.layout`.
  - *Rủi ro test `test_streamlit_cloud_tornado_wsgi_bridge` & `test_dash_e2e_integration`:* Không thay đổi HTML `<iframe id="stock-sense-dash-frame" src="./dash-app" ...>` khi `lang` mặc định `"vi"` không có query param, và giữ nguyên chữ ký outputs/inputs của `on_role_switch` & `on_navigate`.
- **Chiến lược TDD & Lệnh kiểm thử Phase 0:**
  - Viết `tests/test_i18n_core.py` kiểm tra: (1) Parity 100% key giữa `vi.json` & `en.json`, (2) 16/16 SKU có trong `products_en.json` và `short <= 21 chars`, (3) fallback SKU lạ về tên VI, (4) `format_vnd_compact` EN (`M VND` / `B VND`) & `ROLE_SALES` (`****** VND`), (5) `matches_product_search` tìm được từ khóa EN lẫn VI, (6) thứ tự ưu tiên URL > localStorage > default `"vi"` và nối `?lang=en` giữ nguyên `?tab=m3`, (7) cô lập singleton & chuyển `btn-lang-en` qua Dash `POST /_dash-update-component`.
  - Lệnh verify:
    ```bash
    .venv/bin/python -m unittest tests/test_i18n_core.py tests/test_dash_shell.py tests/test_dash_e2e_integration.py -v
    ```

---

### Phase 1: Module 01 — Tổng quan Kho & Dòng tiền (`Inventory & Cash Flow Overview`) — ✅ HOÀN THÀNH

- **Mục tiêu:** Dịch toàn diện Module 01 từ trang layout tĩnh, 4 KPI cards, 2 bộ lọc (`m1CategorySelect`, `m1ShelfSelect`), ô tìm kiếm `searchInput`, 3 biểu đồ Plotly, bảng xếp hạng/chi tiết SKU, Drawer chi tiết SKU & Serial, nút Xuất CSV và thông báo toast; bỏ `prevent_initial_call=True` trên `on_m1_refresh` để đảm bảo reload `?lang=en` hiển thị đúng ngay tức thì.
- **Files sẽ chỉnh sửa:**
  - `locales/vi.json`, `locales/en.json` (namespace `m1`)
  - `src/dash_app/pages/m1_overview.py` (`build_m1_page(lang="vi")`)
  - `src/dash_app/callbacks/m1_callbacks.py` (toàn bộ chart builders, table renderer, SKU detail drawer, search filter, CSV export)
  - `tests/test_dash_m1.py` (giữ nguyên toàn bộ test cũ bằng `lang="vi"`, bổ sung test cho `lang="en"`)
- **Phạm vi dịch chi tiết M1:**
  - *UI & Filters:* Header & subtitle; 4 KPI cards (`Total Inventory Value`, `Deadstock / Slow-Moving (>120d)`, `Avg. Inventory Aging / Turnover`, `Locked Capital Share`); Dropdown `m1CategorySelect` dùng `{"label": t_category(c, lang), "value": c}` và `m1ShelfSelect` dùng `{"label": t_shelf(s, lang), "value": s}`; `searchInput` dùng `matches_product_search()`; nút lọc aging (`All`, `0–30d`, `31–60d`, `61–90d`, `>90d`).
  - *Biểu đồ Plotly (3 charts):* (1) Stacked Bar cơ cấu giá trị tồn kho theo ngành hàng & nhóm tuổi (legend, trục X/Y, tooltip VND, chú thích); (2) Donut / Horizontal Bar phân bổ vốn theo nhóm hàng; (3) Scatter/Bubble sức khỏe SKU (trục `Days of Supply (DOS)` vs `Inventory Value (VND)` hoặc biên lợi nhuận; gắn `t_product_name(..., short=True)` tránh trùng nhãn).
  - *Bảng chi tiết & Drawer SKU:* Tiêu đề cột `<thead>` (`SKU`, `Product Name`, `Category`, `Rack / Shelf`, `On Hand`, `Days of Supply`, `Stock Value (VND)`, `Aging Status`, `Action`); Drawer thông tin chi tiết SKU, danh sách Serial (`In Stock`, `Sold`, `Warranty Active`), giá vốn được che `****** VND` nếu `role == "ROLE_SALES"`; dịch lý do hủy đơn / message từ `order_service.py` khi xem/hủy đơn giữ chỗ.
  - *Hydration & Cache pitfall:* Sửa `on_m1_refresh` (`m1_callbacks.py:827`) hỗ trợ `Input("store-lang", "data")` với `prevent_initial_call=False` (hoặc callback cập nhật UI labels + trigger chart reload).
- **Lệnh kiểm thử Phase 1:**
  ```bash
  .venv/bin/python -m unittest tests/test_dash_m1.py tests/test_i18n_core.py -v
  ```

---

### Phase 2: Module 02 — Cảnh báo Tồn kho & Deadstock (`Inventory & Deadstock Alerts`) — ✅ HOÀN THÀNH

- **Mục tiêu:** Dịch toàn bộ Module 02 gồm 2 sub-tab (*Cảnh báo bổ sung / Tồn kho thấp* và *Phân tích Deadstock & Đọng vốn*), bộ lọc leaf category `m2CategorySelect`, ô tìm kiếm `m2-search-input`, các KPI cards, biểu đồ Plotly, bảng cảnh báo, modal Snooze/Ghi chú lý do và các toast cảnh báo; xử lý `prevent_initial_call=True` ở `on_m2_refresh`.
- **Files sẽ chỉnh sửa:**
  - `locales/vi.json`, `locales/en.json` (namespace `m2`)
  - `src/dash_app/pages/m2_alerts.py` (`build_m2_page(lang="vi")`)
  - `src/dash_app/callbacks/m2_callbacks.py`
  - `tests/test_dash_m2.py`
- **Phạm vi dịch chi tiết M2:**
  - *UI & Filters:* Sub-tabs (`Stockout & Reorder Alerts` | `Slow-Moving & Deadstock Risk`); nút lọc mức độ (`All`, `Urgent`, `Warning`, `Normal`); dropdown `m2CategorySelect` map leaf categories (`Tivi LG` → `LG TVs`, `Điều hòa Daikin` → `Daikin ACs`...) với `value` giữ nguyên; `m2-search-input` (`m2_callbacks.py:326`) áp dụng `matches_product_search()`.
  - *Biểu đồ Plotly & Bảng:* Biểu đồ phân bổ vốn kẹt theo aging & ngành hàng (`Over 120 Days`, `91–120 Days`, `61–90 Days`); Ranking Top SKU cần xử lý gấp dùng `t_product_name(..., short=True)` trên trục và `full` trong `hovertemplate`.
  - *Modals & Toast & Service Messages:* Modal `Snooze Alert` (7 days / 14 days / 30 days, lý do chọn sẵn và ghi chú tùy chọn), Modal `Create Quick Clearance` điều hướng sang M3, validation error, dịch message trả về từ `alert_service.py` (ví dụ thông báo snooze đến ngày...) và cảnh báo/khuyến nghị theo SKU; tôn trọng ẩn giá vốn với `ROLE_SALES`.
  - *Hydration & Cache pitfall:* Gỡ rào cản `prevent_initial_call=True` trên `on_m2_refresh` (`m2_callbacks.py:834`) khi `store-lang` là `"en"`.
- **Lệnh kiểm thử Phase 2:**
  ```bash
  .venv/bin/python -m unittest tests/test_dash_m2.py -v
  ```

---

### Phase 3: Module 03 — Xả hàng & Khuyến mãi (`Clearance & Promotions`) — ✅ HOÀN THÀNH

- **Mục tiêu:** Dịch Module 03 bao gồm KPI giải phóng vốn, bộ lọc nhóm ngành hàng, các thẻ chiến dịch xả hàng (`FACT_CLEARANCE_CAMPAIGNS`), ma trận so sánh giá với đối thủ thị trường (`EXT_MARKET_PRICES`), biểu đồ mô phỏng thu hồi vốn vs biên lợi nhuận, modal tạo/kích hoạt chiến dịch và modal xuất CSV/bảng giá khuyến mãi; xử lý `prevent_initial_call=True` ở `on_m3_refresh`.
- **Files sẽ chỉnh sửa:**
  - `locales/vi.json`, `locales/en.json` (namespace `m3`)
  - `src/dash_app/pages/m3_clearance.py` (`build_m3_page(lang="vi")`)
  - `src/dash_app/callbacks/m3_callbacks.py`
  - `tests/test_dash_m3.py`
- **Phạm vi dịch chi tiết M3:**
  - *Chiến dịch & Kịch bản:* Dịch tên/mô tả hiển thị các trạng thái chiến dịch (`Active`, `Draft`, `Ended`), loại chiến dịch (`Bundle Deal`, `Markdown Clearance`, `Seasonal Flash Sale`), badge `category_group` (`TVs`, `Air Conditioners`, `Refrigerators`, `Washing Machines`).
  - *Ma trận Giá Thị trường:* Dịch tên đối thủ chuẩn hóa qua `t_competitor()` (`Điện Máy Xanh (ĐMX)` → `Dien May Xanh (DMX)`, `MediaMart Hai Bà Trưng` → `MediaMart Hai Ba Trung`, `Đại lý Online Min (Shopee/Lazada)` → `Lowest Online Dealer (Shopee/Lazada)`...), các nhãn ghi chú khuyến mãi (`Incl. Installation + OEM Warranty`, `500K VND Voucher Included`...), cột chênh lệch `% Price Gap` và khuyến nghị điều chỉnh giá.
  - *Biểu đồ Mô phỏng, Service Messages & RBAC:* Biểu đồ cột/đường mô phỏng thu hồi vốn & lợi nhuận ròng dự kiến (ẩn đường/số liệu giá vốn và biên lợi nhuận khi `role == "ROLE_SALES"`, hiện nhãn `"Restricted for Staff"` + `"****** VND"`). Dịch toàn bộ mô tả chiến thuật khuyến mãi, ghi chú tặng phụ kiện/vật tư, lưu ý đối chiếu thị trường và câu thông báo phê duyệt chiến dịch trả về từ `clearance_service.py`.
  - *Hydration & Cache pitfall:* Cập nhật `on_m3_refresh` (`m3_callbacks.py:629`) để trang M3 tự động hydrate đúng ngôn ngữ `store-lang` ngay khi reload.
- **Lệnh kiểm thử Phase 3:**
  ```bash
  .venv/bin/python -m unittest tests/test_dash_m3.py -v
  ```

---

### Phase 4: Module 04 — Dự báo & Đề xuất Nhập hàng (`Demand Forecast & Replenishment`) — ✅ HOÀN THÀNH

- **Mục tiêu:** Dịch Module 04 gồm bảng điều khiển dự báo nhu cầu theo mùa vụ (`SUMMER` / `YEAR_ROUND`), KPI nhu cầu & ngân sách nhập dự kiến, bộ tìm kiếm `m4SearchInput`, biểu đồ đường dự báo nhu cầu & điểm tái đặt hàng (ROP / Safety Stock), bảng đề xuất nhập theo NCC, danh sách đơn `PURCHASE_ORDERS` đang vận chuyển và modal tạo đơn PO mới.
- **Files sẽ chỉnh sửa:**
  - `locales/vi.json`, `locales/en.json` (namespace `m4`)
  - `src/dash_app/pages/m4_replenishment.py` (`build_m4_page(lang="vi")`)
  - `src/dash_app/callbacks/m4_callbacks.py`
  - `tests/test_dash_m4.py`
- **Phạm vi dịch chi tiết M4:**
  - *UI & Search:* Header, 4 KPI cards (`SKUs Below ROP`, `Est. Procurement Budget`, `Avg. Supplier Lead Time`, `In-Transit POs`); `m4SearchInput` (`m4_callbacks.py:61`) tìm được cả tên sản phẩm EN/VI, SKU và tên NCC (`Casper Vietnam JSC`, `Aqua Appliances Vietnam`...).
  - *Biểu đồ Plotly Dự báo:* Nhãn đường `Actual Sales`, `7-Day Forecast`, `Reorder Point (ROP)`, `Safety Stock`, vùng mùa cao điểm mùa hè (`Peak Summer Demand — Air Conditioners`), tooltip số lượng (`Units`/`Sets`) & giá trị nhập dự kiến (che khi `ROLE_SALES`).
  - *Bảng Đề xuất, PO Workflow & Service Messages:* Cột bảng (`SKU`, `Product Name`, `Supplier`, `On Hand`, `In-Transit`, `7d Run Rate`, `Suggested Order Qty`, `Est. Cost (VND)`, `Priority`); Modal `Create Purchase Order` (chọn NCC, ngày giao dự kiến, số lượng đặt, validation lỗi số lượng `<= 0` hoặc thiếu quyền RBAC khi tạo PO nếu cần, dịch label/message tạo PO trả về từ `replenishment_service.py`).
- **Lệnh kiểm thử Phase 4:**
  ```bash
  .venv/bin/python -m unittest tests/test_dash_m4.py -v
  ```

---

### Phase 5: Module 05 — Chăm sóc Khách hàng & Bảo hành (`Customer Care & Warranty`) — ✅ HOÀN THÀNH

- **Mục tiêu:** Dịch Module 05 gồm 3 phân hệ/tab (*Hàng chờ CSKH & Bảo dưỡng định kỳ*, *Tra cứu Bảo hành theo Serial/Khách hàng*, *Lịch hẹn Lắp đặt & Kỹ thuật*), KPI cards, ô tìm kiếm `m5SearchInput`, modal ghi nhận tương tác CSKH (`SYS_CRM_INTERACTION_LOG`) và modal đặt/cập nhật lịch hẹn (`FACT_SERVICE_APPOINTMENTS`).
- **Files sẽ chỉnh sửa:**
  - `locales/vi.json`, `locales/en.json` (namespace `m5`)
  - `src/dash_app/pages/m5_crm.py` (`build_m5_page(lang="vi")`)
  - `src/dash_app/callbacks/m5_callbacks.py`
  - `tests/test_dash_m5.py`
- **Phạm vi dịch chi tiết M5:**
  - *UI & Tabs:* KPI cards (`Overdue Maintenance Care`, `Active Warranties`, `Today's Install Jobs`, `SLA Follow-Up Rate`); Tab điều hướng (`Care & Maintenance Queue` | `Warranty Lookup` | `Service Appointments`).
  - *Tìm kiếm `m5SearchInput` (`m5_callbacks.py:41`):* Xử lý triệt để trường hợp gõ tiếng Anh (ví dụ `"Panasonic AC"`, `"LG Washer"`, `"Wall Mount"`) để không bị trượt khi `crm_svc.get_care_queue_dataframe()` filter bằng tiếng Việt — chuyển bước lọc text sản phẩm sang `matches_product_search()` ở tầng callback/presentation sau khi lấy dữ liệu, vẫn giữ nguyên lọc tên/SĐT khách hàng và mã hợp đồng/Serial.
  - *Trạng thái & Loại dịch vụ:* Mapping đầy đủ trạng thái bảo hành (`Còn hạn` → `Active`, `Sắp hết hạn` → `Expiring Soon`, `Hết hạn` → `Expired`), trạng thái lịch hẹn (`Chờ phân công` → `Unassigned`, `Đã đặt lịch` → `Scheduled`, `Đang lắp đặt` → `In Progress`, `Hoàn thành` → `Completed`, `Đã hủy` → `Cancelled`), loại chăm sóc (`Nhắc vệ sinh định kỳ` → `Periodic Cleaning Reminder`, `Hỗ trợ kỹ thuật` → `Technical Support`, `Hỏi thăm sau lắp đặt` → `Post-Install Check-in`).
  - *Modals, Toast & Service Messages:* Modal log cuộc gọi/Zalo CSKH, Modal tạo lịch hẹn lắp đặt mới (`Gói công thợ lắp đặt điều hòa tiêu chuẩn` → `Standard AC Installation Service`...), dịch các câu gợi ý kịch bản chăm sóc / thông báo lưu từ `crm_service.py` theo `lang`.
- **Lệnh kiểm thử Phase 5:**
  ```bash
  .venv/bin/python -m unittest tests/test_dash_m5.py -v
  ```

---

### Phase 6: Module 06 — Hiệu suất & Hoa hồng Kỹ thuật (`Technician Performance & Commission`) — ✅ HOÀN THÀNH

- **Mục tiêu:** Dịch Module 06 gồm bộ lọc khoảng thời gian & nhân viên (`NV0001..NV0003`), KPI cards hiệu suất & hoa hồng, biểu đồ so sánh SLA & khối lượng lắp đặt theo kỹ thuật viên, biểu đồ phân bổ theo nhóm ngành hàng, bảng đối soát hoa hồng (`FACT_COMMISSION_LEDGER`), modal điều chỉnh/duyệt chi trả hoa hồng và kiểm soát hiển thị RBAC chặt chẽ.
- **Files sẽ chỉnh sửa:**
  - `locales/vi.json`, `locales/en.json` (namespace `m6`)
  - `src/dash_app/pages/m6_performance.py` (`build_m6_page(lang="vi")`)
  - `src/dash_app/callbacks/m6_callbacks.py`
  - `tests/test_dash_m6.py`
- **Phạm vi dịch chi tiết M6:**
  - *UI & RBAC:* Banner thông báo quyền riêng tư khi đăng nhập vai trò `ROLE_SALES` (chỉ xem hiệu suất & hoa hồng cá nhân hoặc che phần nhạy cảm tổng cửa hàng); 4 KPI cards (`Total Completed Jobs`, `On-Time SLA Rate`, `Approved Commission (VND)`, `Customer Satisfaction / Avg. Ticket`).
  - *Biểu đồ & Nhân sự:* Dịch chức vụ & phòng ban của `NV0001` (`Store Owner (Sales & Technical Lead)`), `NV0002` (`Technician`), `NV0003` (`Lead Technician`); dịch cột nhóm ngành hàng `df_cat["category"]` trên biểu đồ phân bổ công việc (`TVs`, `Air Conditioners`, `Refrigerators`, `Washing Machines`); tooltip hiển thị số ca, SLA %, và VND.
  - *Bảng đối soát, Toast & Service Messages:* Tiêu đề cột bảng hoa hồng (`Period / Invoice`, `Technician`, `Service / SKU`, `Job Type`, `On-Time SLA`, `Commission (VND)`, `Payout Status`), trạng thái duyệt chi (`Pending Approval`, `Approved`, `Paid`), modal phê duyệt / xuất bảng lương hoa hồng CSV và dịch thông báo duyệt chi hoa hồng trả về từ `performance_service.py`.
- **Lệnh kiểm thử Phase 6:**
  ```bash
  .venv/bin/python -m unittest tests/test_dash_m6.py -v
  ```

---

### Bước Kiểm thử Tích hợp E2E & Soát Lỗi Giao diện Cuối cùng (Sau Phase 6)

Sau khi hoàn thành cả 7 phases (0 → 6):
1. Chạy toàn bộ test suite tự động để xác nhận **không có regression** trên cả 73 test gốc lẫn toàn bộ test i18n mới:
   ```bash
   .venv/bin/python -m unittest discover tests -v
   ```
2. Kiểm tra **parity key 100%** giữa `locales/vi.json` và `locales/en.json` (không sót key dịch, không còn chuỗi placeholder rỗng) và kiểm tra mọi hàm `t()` được gọi trong mã nguồn đều trỏ tới key hợp lệ.
3. Kiểm tra giao diện thực tế (browser check trên cổng Dash `8050` và Streamlit bridge):
   - Chuyển `VI | EN` tại góc dưới bên trái sidebar ở trạng thái sidebar mở (`216px`) và thu gọn (`68px`) -> không tràn chữ, không vỡ layout.
   - Reload trang ở `?lang=en&tab=m1..m6` -> giữ nguyên ngôn ngữ và tab hiện tại.
   - Kiểm tra đủ 6 module với 2 vai trò `ROLE_OWNER` và `ROLE_SALES`, xác nhận 5 ô Search tìm được tên sản phẩm tiếng Anh, mọi biểu đồ/bảng/cảnh báo service hiển thị nhất quán ngôn ngữ `EN` với đơn vị tiền tệ `VND` (`M VND`/`B VND`).

---

## 6. Tiêu chí Nghiệm thu Tổng thể (Definition of Done) & Quản trị Rủi ro

### Tiêu chí Nghiệm thu (`DoD-I18N-01` → `DoD-I18N-10`)

| Mã | Tiêu chí bắt buộc đạt | Cách xác minh |
| :---: | :--- | :--- |
| `DoD-I18N-01` | Zero new dependencies; đủ bộ `locales/vi.json`, `locales/en.json`, `locales/products_en.json`, `utils/i18n.py` với `t()`. | Kiểm tra `git diff requirements.txt` trống; test import `utils.i18n` không lỗi. |
| `DoD-I18N-02` | Nút `VI \| EN` đặt tại góc dưới bên trái `#appSidebar`, đẹp trên cả mode `216px` và `68px`. | Kiểm tra DOM & ảnh chụp giao diện thực tế trên desktop/tablet. |
| `DoD-I18N-03` | Lưu & giữ nguyên ngôn ngữ khi F5/Reload qua `st.session_state` + `st.query_params` + `store-lang` + `url.search`; nối `?lang=en` không làm mất `?tab=m1..m6`; ưu tiên `URL ?lang= > localStorage > "vi"`. | Mở `/?lang=en&tab=m2`, reload trang và kiểm tra DOM trả ngay M2 bản EN không flash VI, tham số `tab=m2` còn nguyên. |
| `DoD-I18N-04` | Giữ nguyên 100% tên cột Pandas DataFrame & schema DB; chỉ dịch tiêu đề hiển thị, nhãn filter (`label`/`value`), tooltip & chart. | Kiểm tra `src/services/*` không đổi tên cột; schema SQLite nguyên vẹn. |
| `DoD-I18N-05` | 16/16 SKU có bản dịch `full` + `short <= 21 chars`; SKU mới chưa dịch tự fallback mượt về tiếng Việt. | Unit test trong `tests/test_i18n_core.py`. |
| `DoD-I18N-06` | Toàn bộ 5 ô Search (`global`, `m1`, `m2`, `m4`, `m5`) tìm được sản phẩm khi gõ tiếng Anh, và biểu đồ/bảng xếp hạng render tên tiếng Anh. | Test callback search từng module với từ khóa EN như `"Air Conditioner"`, `"LG OLED"`. |
| `DoD-I18N-07` | Giữ nguyên đơn vị **VND** (`format_vnd_compact` EN đổi `tr`/`tỷ` → `M VND` / `B VND`) và toàn bộ logic che giá vốn RBAC (`ROLE_SALES` thấy `****** VND` ở EN, `****** đ` ở VI). | Test RBAC cho cả `ROLE_OWNER` và `ROLE_SALES` trên M1, M2, M3, M4, M6 ở hai ngôn ngữ. |
| `DoD-I18N-08` | **Singleton Safety:** `_DASH_SINGLETON_KEY` và `app.layout` không bị mutate bởi ngôn ngữ phiên client trên Streamlit Cloud. | Test 2 session song song (`vi` và `en`) không rò trạng thái ngôn ngữ sang nhau hoặc vào `app.layout`. |
| `DoD-I18N-09` | Các câu cảnh báo, gợi ý chiến thuật và message hành động từ `services/*_service.py` hiển thị đúng ngôn ngữ `EN` khi `lang="en"` (vẫn giữ mặc định `lang="vi"`). | Test action & query outputs trên cả `alert`, `clearance`, `order`, `replenishment`, `crm`, `performance`. |
| `DoD-I18N-10` | Toàn bộ 73 test gốc + test i18n mới chạy PASS 100% không skip/lỗi. | `.venv/bin/python -m unittest discover tests -v` trả exit code `0`. |

### Ma trận Quản trị Rủi ro

| Rủi ro tiềm ẩn | Mức độ | Biện pháp phòng ngừa kỹ thuật |
| :--- | :---: | :--- |
| Rò ngôn ngữ giữa các user trên Streamlit Cloud do `_DASH_SINGLETON_KEY` cache chung 1 Dash app | **Cao** | Tuyệt đối không mutate `app.layout` hay biến global; mọi render phụ thuộc `store-lang` (per-client `localStorage`) và `st.session_state["lang"]`. |
| Reload `?lang=en` nhưng mất `?tab=mX` hoặc ngược lại | **Cao** | Dùng `merge_query_params()` ở backend và `URLSearchParams` + `history.replaceState` ở clientside callback để cập nhật chọn lọc mà bảo toàn toàn bộ params khác. |
| Reload `?lang=en` nhưng M1/M2/M3 hiển thị tiếng Việt do `prevent_initial_call=True` trên `on_m*_refresh` | **Cao** | Cho phép hydrate lần đầu qua `Input("store-lang", "data")` ở Phase 0–3 và viết test mô phỏng cold-load `?lang=en` ngay trong `test_dash_m1..m3.py`. |
| `m5SearchInput` trượt kết quả tiếng Anh vì `crm_svc.get_care_queue_dataframe(search=...)` lọc trong service | **Trung bình** | Lấy queue và thực hiện lọc song ngữ qua `matches_product_search()` ở tầng callback `m5_callbacks.py` (hoặc hỗ trợ thêm tập SKU khớp) mà không sửa chữ ký gốc của service. |
| Nhãn biểu đồ tiếng Anh dài làm đè chữ trên Scatter/Bar/Pie | **Trung bình** | Kiểm soát cứng mọi tên `short` trong `locales/products_en.json` `<= 21` ký tự và đặt tên đầy đủ `full` vào `hovertemplate` tooltip. |
| Vỡ 73 test hiện có đang assert cứng chuỗi tiếng Việt (`"1,27 tỷ"`, `"****** đ"`, `"Mã sản phẩm"`) | **Cao** | Bắt buộc mặc định `lang="vi"` cho tất cả hàm hiện có và giữ nguyên `src="./dash-app"` ở Streamlit bridge khi `lang="vi"`. |
| Lệch giữa sidebar `216px` và thu gọn `68px` khi thêm nút `VI \| EN` | **Thấp** | Dùng CSS Flexbox tương đồng `.role-switch-group` sẵn có và media/class rule `.sidebar-collapsed .lang-toggle-wrap` gọn trong `stock_sense.css`. |
