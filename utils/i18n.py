"""
Core internationalization (i18n) helper for Stock Sense (VI | EN).
Stdlib-only implementation with immutable @lru_cache locale loaders, domain
mappers, bilingual product search, VND formatting, and URL precedence helpers.
"""
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Dict, Iterable, Optional
import unicodedata
from urllib.parse import parse_qs, urlencode

SUPPORTED_LANGS = ("vi", "en")
DEFAULT_LANG = "vi"
APP_DEFAULT_LANG = "en"

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_LOCALES_DIR = _PROJECT_ROOT / "locales"


def normalize_lang(lang: Optional[str]) -> str:
    """Normalize arbitrary language code input to 'vi' or 'en' (default 'vi')."""
    if isinstance(lang, str):
        cleaned = lang.strip().lower()
        if cleaned in SUPPORTED_LANGS:
            return cleaned
    return DEFAULT_LANG


@lru_cache(maxsize=4)
def get_locale_bundle(lang: str = DEFAULT_LANG) -> Dict[str, Any]:
    """Load read-only JSON translation bundle for a normalized language code."""
    norm = normalize_lang(lang)
    path = _LOCALES_DIR / f"{norm}.json"
    if not path.exists():
        path = _LOCALES_DIR / f"{DEFAULT_LANG}.json"
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def get_products_en_map() -> Dict[str, Dict[str, str]]:
    """Load read-only SKU -> {'full': ..., 'short': ...} English product map."""
    path = _LOCALES_DIR / "products_en.json"
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}


def _lookup_nested(bundle: Dict[str, Any], key: str) -> Optional[str]:
    curr: Any = bundle
    for part in key.split("."):
        if isinstance(curr, dict) and part in curr:
            curr = curr[part]
        else:
            return None
    return curr if isinstance(curr, str) else None


def t(key: str, lang: str = DEFAULT_LANG, default: Optional[str] = None, **kwargs: Any) -> str:
    """Look up dot-delimited translation key with EN -> VI -> default -> key fallback."""
    norm = normalize_lang(lang)
    text = _lookup_nested(get_locale_bundle(norm), key)
    if text is None and norm != DEFAULT_LANG:
        text = _lookup_nested(get_locale_bundle(DEFAULT_LANG), key)
    if text is None:
        text = default if default is not None else key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def _translate_domain_map(section: str, raw_value: Optional[str], lang: str = DEFAULT_LANG) -> str:
    cleaned = (raw_value or "").strip()
    if not cleaned:
        return ""
    norm = normalize_lang(lang)
    if norm == DEFAULT_LANG:
        vi_map = get_locale_bundle(DEFAULT_LANG).get("domain", {}).get(section, {})
        return str(vi_map.get(cleaned, cleaned))
    lang_map = get_locale_bundle(norm).get("domain", {}).get(section, {})
    return str(lang_map.get(cleaned, cleaned))


def t_product_name(
    sku: Optional[str],
    fallback_vi: Optional[str] = None,
    lang: str = DEFAULT_LANG,
    short: bool = False,
) -> str:
    """
    Translate a SKU name by product_code using locales/products_en.json.
    Falls back cleanly to Vietnamese fallback_vi (or SKU) when untranslated.
    """
    clean_sku = (sku or "").strip()
    clean_vi = (fallback_vi or "").strip() or clean_sku
    if normalize_lang(lang) == DEFAULT_LANG:
        return clean_vi

    entry = get_products_en_map().get(clean_sku)
    if isinstance(entry, dict):
        field = "short" if short else "full"
        translated = (entry.get(field) or entry.get("full") or "").strip()
        if translated:
            return translated
    return clean_vi


def t_category(category: Optional[str], lang: str = DEFAULT_LANG, short: bool = False) -> str:
    """Translate macro categories, leaf categories, or 'A > B > C' category paths."""
    cleaned = (category or "").strip()
    if not cleaned:
        return ""
    norm = normalize_lang(lang)
    if norm == DEFAULT_LANG:
        return cleaned

    domain = get_locale_bundle(norm).get("domain", {})
    macro_short = domain.get("categories_macro_short", {})
    macro = domain.get("categories_macro", {})
    leaf = domain.get("categories_leaf", {})
    segments = domain.get("category_segments", {})

    if " > " in cleaned:
        parts = [p.strip() for p in cleaned.split(" > ") if p.strip()]
        translated_parts = [
            str(segments.get(p) or leaf.get(p) or macro.get(p) or p)
            for p in parts
        ]
        return " > ".join(translated_parts)

    if short and cleaned in macro_short:
        return str(macro_short[cleaned])
    return str(
        macro.get(cleaned)
        or leaf.get(cleaned)
        or segments.get(cleaned)
        or cleaned
    )


def t_shelf(shelf: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate warehouse/showroom shelf names with prefix fallback."""
    cleaned = (shelf or "").strip()
    if not cleaned:
        return ""
    norm = normalize_lang(lang)
    if norm == DEFAULT_LANG:
        return cleaned
    mapped = _translate_domain_map("shelves", cleaned, lang=norm)
    if mapped != cleaned:
        return mapped
    for vi_prefix, en_prefix in (("Kệ ", "Rack "), ("Kho ", "Warehouse "), ("Sảnh ", "Showroom ")):
        if cleaned.startswith(vi_prefix):
            return en_prefix + cleaned[len(vi_prefix):]
    return cleaned


def t_uom(uom: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate unit of measure (Cái/Bộ/Lần/Mét)."""
    return _translate_domain_map("uom", uom, lang=lang)


def t_status(status: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate operational/order/warranty/campaign/PO statuses."""
    return _translate_domain_map("statuses", status, lang=lang)


def t_vendor(vendor_name: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate supplier/vendor display name."""
    return _translate_domain_map("vendors", vendor_name, lang=lang)


def t_competitor(comp_name: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate competitor benchmark name."""
    return _translate_domain_map("competitors", comp_name, lang=lang)


def t_promo(promo_note: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate market promo benchmark notes."""
    return _translate_domain_map("promos", promo_note, lang=lang)


def t_employee_role(role_title: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate employee job title."""
    return _translate_domain_map("employee_roles", role_title, lang=lang)


def t_department(department: Optional[str], lang: str = DEFAULT_LANG) -> str:
    """Translate store department name."""
    return _translate_domain_map("departments", department, lang=lang)


def format_currency_vnd(
    value: Optional[float],
    role: str = "ROLE_OWNER",
    lang: str = DEFAULT_LANG,
    compact: bool = True,
) -> str:
    """
    Format currency strictly in VND for both VI and EN while preserving ROLE_SALES masking.
    VI compact: 1,27 tỷ / 15,5 tr / 450,000 đ / ****** đ
    EN compact: 1.27B VND / 15.5M VND / 450,000 VND / ****** VND
    """
    norm = normalize_lang(lang)
    if role == "ROLE_SALES" or value is None:
        return t("common.masked_currency", norm)

    num = float(value)
    if not compact:
        return f"{num:,.0f} đ" if norm == "vi" else f"{num:,.0f} VND"

    sign = "-" if num < 0 else ""
    abs_val = abs(num)
    if abs_val >= 1_000_000_000:
        scaled = abs_val / 1_000_000_000
        return f"{sign}{scaled:.2f}".replace(".", ",") + " tỷ" if norm == "vi" else f"{sign}{scaled:.2f}B VND"
    if abs_val >= 1_000_000:
        scaled = abs_val / 1_000_000
        return f"{sign}{scaled:.1f}".replace(".", ",") + " tr" if norm == "vi" else f"{sign}{scaled:.1f}M VND"
    return f"{sign}{abs_val:,.0f} đ" if norm == "vi" else f"{sign}{abs_val:,.0f} VND"


def _fold_text(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics for resilient bilingual search."""
    normalized = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn").lower()


_SEARCH_SYNONYMS = (
    ("dieu hoa", "air conditioner ac"),
    ("may giat", "washing machine washer"),
    ("tu lanh", "refrigerator fridge"),
    ("tivi", "television tv"),
    ("gia treo", "wall mount bracket"),
    ("ong dong", "copper pipe"),
    ("lap dat", "installation service"),
)


def matches_product_search(
    query: Optional[str],
    sku: str = "",
    name_vi: str = "",
    brand: str = "",
    extra_texts: Optional[Iterable[str]] = None,
) -> bool:
    """
    Match a query against SKU, VI product name, EN full/short product names,
    brand, bilingual category/appliance synonyms, and translated extras.
    """
    q_raw = (query or "").strip().lower()
    if not q_raw:
        return True

    en_entry = get_products_en_map().get((sku or "").strip(), {})
    haystack_parts = [
        sku or "",
        name_vi or "",
        en_entry.get("full", ""),
        en_entry.get("short", ""),
        brand or "",
    ]
    folded_vi = _fold_text(name_vi or "")
    for vi_stem, en_aliases in _SEARCH_SYNONYMS:
        if vi_stem in folded_vi:
            haystack_parts.append(en_aliases)
    if extra_texts:
        for item in extra_texts:
            if item:
                raw_item = str(item)
                haystack_parts.extend([
                    raw_item,
                    t_category(raw_item, lang="en"),
                    t_shelf(raw_item, lang="en"),
                    t_vendor(raw_item, lang="en"),
                ])

    combined_raw = " ".join(p.lower() for p in haystack_parts if p)
    combined_folded = _fold_text(combined_raw)

    if q_raw in combined_raw:
        return True

    q_folded = _fold_text(q_raw)
    if q_folded in combined_folded:
        return True

    tokens = [tok for tok in q_folded.split() if tok]
    return bool(tokens) and all(tok in combined_folded for tok in tokens)


def resolve_lang_precedence(
    url_search: Optional[str],
    stored_lang: Optional[str],
    default_lang: str = APP_DEFAULT_LANG,
) -> str:
    """
    Resolve active UI language with explicit precedence:
    URL query param (?lang=) > persisted store/localStorage > default ('en' on first open).
    """
    if url_search:
        qs = parse_qs(url_search.lstrip("?"))
        url_val = (qs.get("lang") or [None])[0]
        if isinstance(url_val, str) and url_val.strip().lower() in SUPPORTED_LANGS:
            return url_val.strip().lower()

    if isinstance(stored_lang, str) and stored_lang.strip().lower() in SUPPORTED_LANGS:
        return stored_lang.strip().lower()

    return normalize_lang(default_lang)


def merge_query_params(
    current_search: Optional[str],
    tab: Optional[str] = None,
    lang: Optional[str] = None,
) -> str:
    """
    Merge tab and/or lang into a URL query string while preserving all other query params.
    Returns a leading '?' string (e.g. '?tab=m3&lang=en') or '' when empty.
    """
    raw = (current_search or "").lstrip("?")
    parsed = parse_qs(raw, keep_blank_values=False)
    flat_pairs: Dict[str, Any] = {}
    for k, vals in parsed.items():
        if vals:
            flat_pairs[k] = vals[0] if len(vals) == 1 else vals

    if tab is not None and str(tab).strip():
        flat_pairs["tab"] = str(tab).strip()
    if lang is not None:
        flat_pairs["lang"] = normalize_lang(lang)

    if not flat_pairs:
        return ""
    return "?" + urlencode(flat_pairs, doseq=True)
