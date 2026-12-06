"""Thin shim ensuring src/utils can always import utils from project root."""
import sys
from pathlib import Path

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from utils.i18n import (
    DEFAULT_LANG,
    SUPPORTED_LANGS,
    format_currency_vnd,
    get_locale_bundle,
    get_products_en_map,
    matches_product_search,
    merge_query_params,
    normalize_lang,
    resolve_lang_precedence,
    t,
    t_category,
    t_competitor,
    t_department,
    t_employee_role,
    t_product_name,
    t_promo,
    t_shelf,
    t_status,
    t_uom,
    t_vendor,
)

__all__ = [
    "DEFAULT_LANG",
    "SUPPORTED_LANGS",
    "format_currency_vnd",
    "get_locale_bundle",
    "get_products_en_map",
    "matches_product_search",
    "merge_query_params",
    "normalize_lang",
    "resolve_lang_precedence",
    "t",
    "t_category",
    "t_competitor",
    "t_department",
    "t_employee_role",
    "t_product_name",
    "t_promo",
    "t_shelf",
    "t_status",
    "t_uom",
    "t_vendor",
]
