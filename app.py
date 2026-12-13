"""Relay KDS v3 — yönetici arayüzü (Senaryo 1).

Çalıştırma:  streamlit run app.py
Ekip adı ve üye isimleri: relay_team.json
"""
from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import decision_engine as E

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "scenario.json"
POLICY_PATH = BASE_DIR / "relay_policy.json"
TEAM_PATH = BASE_DIR / "relay_team.json"

TEAM = json.loads(TEAM_PATH.read_text(encoding="utf-8")) if TEAM_PATH.exists() else {}

ASSETS = BASE_DIR / "assets"
LOGO_PATH = ASSETS / "relay_logo.png"
ICON_PATH = ASSETS / "relay_icon.png"


def _b64(path: Path) -> str:
    import base64
    return base64.b64encode(path.read_bytes()).decode() if path.exists() else ""


LOGO_B64 = _b64(LOGO_PATH)

st.set_page_config(
    page_title=f"{TEAM.get('product_name', 'Relay KDS')} · Kriz Tedarik Karar Destek",
    page_icon=str(ICON_PATH) if ICON_PATH.exists() else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Görünüm. Kural: renkli her öğe kendi zemin ve yazı rengini birlikte taşır;
# renksiz öğelerde yazı rengi temadan gelir. Böylece açık, koyu ve sistem
# temalarının hepsinde okunur kalır.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&display=swap');
  .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp td, .stApp th,
  div[data-testid="stMarkdownContainer"], .stApp button p, .rk { font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }
  div[data-testid="stMarkdownContainer"] p, div[data-testid="stMarkdownContainer"] li, .stApp label p { font-weight: 600; }
  .stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-weight: 800 !important; letter-spacing: -.01em; }
  /* Üst boşluk: Streamlit'in sabit üst çubuğu (~3,75rem) başlığın üstünü örtmesin */
  .block-container { padding-top: 4.6rem; max-width: 1360px; }

  /* Başlık kartı: logonun açık zeminde durması için tek sabit zeminli öğe */
  .rk-hero { position: relative; overflow: hidden;
             background: linear-gradient(115deg, #ffffff 0%, #f4f7ff 50%, #e3e9fb 100%); border: 1px solid #d5ddf5;
             border-radius: 22px; padding: 20px 30px; display: flex; align-items: center; gap: 26px; margin-bottom: 16px;
             box-shadow: 0 6px 24px rgba(61, 86, 170, .10); }
  .rk-hero::after { content: ""; position: absolute; right: -80px; top: -120px; width: 340px; height: 340px; border-radius: 50%;
                    background: radial-gradient(circle, rgba(143, 166, 236, .22) 0%, rgba(143, 166, 236, 0) 70%); pointer-events: none; }
  .rk-hero img { height: 96px; width: auto; flex-shrink: 0; filter: drop-shadow(0 4px 10px rgba(61, 86, 170, .18)); }
  .rk-hero-main { flex: 1; min-width: 0; position: relative; z-index: 1; }
  .rk-kicker { color: #6a7bb6; font-size: .72rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }
  .rk-title { color: #1d2a5c; font-size: 2.4rem; font-weight: 900; line-height: 1.05; letter-spacing: -.02em; margin-top: 2px; }
  .rk-title span { color: #5b74c9; }
  .rk-title .rk-badge { display: inline-block; vertical-align: middle; margin-left: 12px; padding: 4px 11px; border-radius: 999px;
              background: #e3e9fb; border: 1px solid #c3cff3; color: #3f57b0; font-size: .74rem; font-weight: 800;
              letter-spacing: .08em; text-transform: uppercase; }
  .rk-subtitle { color: #45547d; font-size: .98rem; font-weight: 600; margin-top: 5px; }
  .rk-team { position: relative; z-index: 1; text-align: right; color: #2b3a6e; font-size: .82rem; font-weight: 700;
             line-height: 1.65; padding-left: 22px; border-left: 2px solid #d5ddf5; }
  .rk-team b { color: #1d2a5c; font-weight: 900; }
  @media (max-width: 900px) {
    .rk-hero { flex-wrap: wrap; padding: 16px 18px; gap: 14px; }
    .rk-hero img { height: 64px; }
    .rk-title { font-size: 1.8rem; }
    .rk-team { text-align: left; border-left: none; padding-left: 0; width: 100%; }
  }

  /* Nötr yüzeyler: zemin temadan, renk yalnızca metinde */
  .rk-surface { background: rgba(128, 128, 140, .06); border: 1px solid rgba(128, 128, 140, .22); border-radius: 14px; }
  .rk-crisis { padding: 10px 16px; font-weight: 700; font-size: .92rem; margin-bottom: 14px; }
  .rk-tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 4px 0 16px 0; }
  .rk-tile { padding: 14px 16px; }
  .rk-tile .lbl { font-size: .72rem; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; opacity: .65; }
  .rk-tile .val { font-size: 1.75rem; font-weight: 900; line-height: 1.15; margin-top: 4px; }
  .rk-tile .sub { font-size: .82rem; font-weight: 700; margin-top: 2px; opacity: .8; }

  .rk-row { display: grid; grid-template-columns: 2.3fr 1.1fr 2.9fr 1.3fr; gap: 14px; align-items: center;
            padding: 14px 18px; margin-bottom: 10px; }
  .rk-code { font-size: 1.45rem; font-weight: 900; letter-spacing: -.01em; line-height: 1.1; }
  .rk-name { font-size: .9rem; font-weight: 700; opacity: .75; margin: 2px 0 5px 0; }
  .rk-tag { font-size: .74rem; font-weight: 900; letter-spacing: .06em; text-transform: uppercase; margin-right: 10px; white-space: nowrap; }
  .rk-day { font-size: 1.35rem; font-weight: 900; }
  .rk-dsub { font-size: .78rem; font-weight: 700; opacity: .7; margin-top: 2px; }
  .rk-ship { font-size: .9rem; font-weight: 800; margin-right: 14px; white-space: nowrap; }
  .rk-ship span { font-weight: 700; opacity: .65; }
  .rk-meta { font-size: .8rem; font-weight: 700; opacity: .75; margin-top: 4px; }
  .rk-level { font-size: .95rem; font-weight: 900; }
  .rk-was { font-size: .74rem; font-weight: 700; opacity: .65; margin-top: 3px; }

  .rk-dhead { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; margin: 4px 0 12px 0; }
  .rk-dcode { font-size: 2rem; font-weight: 900; line-height: 1; }
  .rk-dname { font-size: 1rem; font-weight: 700; opacity: .75; margin: 4px 0 4px 0; }

  .rk-table { width: 100%; border-collapse: collapse; }
  .rk-table th { font-size: .7rem; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; opacity: .6;
                 text-align: left; padding: 6px 10px; border-bottom: 2px solid rgba(128, 128, 140, .35); }
  .rk-table td { font-weight: 700; font-size: .9rem; padding: 10px; border-bottom: 1px solid rgba(128, 128, 140, .2); }
  .rk-table tr.total td { font-weight: 900; border-top: 2px solid rgba(128, 128, 140, .45); border-bottom: none; }
  .rk-table .muted { opacity: .6; font-size: .78rem; font-weight: 700; }

  .rk-tl { position: relative; height: 118px; margin: 10px 6px 4px 6px; }
  .rk-tl .bar { position: absolute; top: 38px; left: 0; right: 0; height: 8px; border-radius: 4px; }
  .rk-tl .lab { position: absolute; transform: translateX(-50%); font-size: .74rem; font-weight: 800; white-space: nowrap; }
  .rk-tl .tick { position: absolute; top: 50px; transform: translateX(-50%); font-size: .68rem; font-weight: 700; opacity: .55; }

  .rk-rule { display: flex; justify-content: space-between; gap: 10px; padding: 9px 2px; font-size: .86rem; font-weight: 700;
             border-bottom: 1px solid rgba(128, 128, 140, .2); }
  .rk-rule .rv { font-weight: 900; }
  .rk-rule .rc { font-size: .74rem; font-weight: 900; letter-spacing: .05em; white-space: nowrap; }
  .rk-decision { padding: 14px 18px; margin-bottom: 10px; }
  .rk-decision b { font-size: 1.35rem; font-weight: 900; display: block; }
  .rk-decision div { font-size: .88rem; font-weight: 700; opacity: .8; margin-top: 2px; }
  .rk-side-logo { background: #ffffff; border-radius: 14px; padding: 10px 12px; text-align: center; margin-bottom: 6px; }
  .rk-side-logo img { height: 48px; }
  .rk-side-logo div { color: #1d2a5c; font-weight: 900; font-size: 1rem; letter-spacing: .04em; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Veri ve durum
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _load_base() -> tuple[dict, dict]:
    return E.load_scenario(DATA_PATH), E.load_policy(POLICY_PATH)


BASE, BASE_POLICY = _load_base()
COMP_IDS = [c["id"] for c in BASE["components"]]
COMP_NAME = {c["id"]: c["name"] for c in BASE["components"]}
ROUTE_TR = {"AIR": "Hava", "ROAD": "Kara", "SEA": "Deniz", "MULTIMODAL": "Çoklu mod"}
MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
LEVEL_TEXT = {0: "Otonom onay", 1: "Yönetici onayı", 2: "Kriz Masası onayı"}
LEVEL_WHO = {0: "Sistem siparişi kendisi açar ve kayda geçirir",
             1: "Tedarik / Operasyon Yöneticisi onaylamalı",
             2: "Kriz Masası çift onayla karar vermeli"}


def default_state() -> dict:
    d: dict = {}
    for c in BASE["components"]:
        d[f"c_stock_{c['id']}"] = int(c["current_stock"])
        d[f"c_cons_{c['id']}"] = float(c["daily_consumption"])
        d[f"c_cov_{c['id']}"] = int(c["target_coverage_days"])
    for s in BASE["suppliers"]:
        d[f"s_status_{s['id']}"] = s["status"]
        d[f"s_lead_{s['id']}"] = int(s["lead_time_days"])
        d[f"s_risk_{s['id']}"] = float(s["route_disruption_risk"])
        d[f"s_fixed_{s['id']}"] = int(s["fixed_shipping_cost_usd"])
        for cid, cap in s.get("capabilities", {}).items():
            d[f"k_cap_{s['id']}_{cid}"] = int(cap["max_capacity"])
            d[f"k_unit_{s['id']}_{cid}"] = int(cap["unit_cost"])
    g = BASE["governance_rules"]
    d.update({
        "g_auto": int(g["auto_approve_budget_limit"]), "g_mgr": int(g["manager_approve_budget_limit"]),
        "g_budget": int(g["total_emergency_budget_usd"]), "g_risk": float(g["max_acceptable_risk_for_auto"]),
        "g_prem": float(g["max_budget_overrun_percent_for_auto"]),
        "g_crit_risk": float(BASE_POLICY["approval"]["crisis_risk_threshold"]),
        "x_delay": int(BASE["disruption_event"]["expected_delay_days"]),
        "x_credit": bool(BASE_POLICY["modeling"]["credit_delayed_in_transit"]),
        "sel": "CMP-105",
    })
    return d


DEFAULTS = default_state()
# Görünmeyen girdilerin (ör. seçili olmayan bileşen) değerleri kaybolmasın.
for _k, _v in DEFAULTS.items():
    st.session_state[_k] = st.session_state[_k] if _k in st.session_state else _v
st.session_state.setdefault("active_tests", [])
st.session_state.setdefault("audit", [])


def build_scenario() -> tuple[dict, dict]:
    """Ham veri + ekrandaki What-If değerleri → çalışma kopyası (dosya değişmez)."""
    ss = st.session_state
    data = copy.deepcopy(BASE)
    for c in data["components"]:
        c["current_stock"] = int(ss[f"c_stock_{c['id']}"])
        c["daily_consumption"] = float(ss[f"c_cons_{c['id']}"])
        c["target_coverage_days"] = int(ss[f"c_cov_{c['id']}"])
    for s in data["suppliers"]:
        s["status"] = ss[f"s_status_{s['id']}"]
        s["lead_time_days"] = int(ss[f"s_lead_{s['id']}"])
        s["route_disruption_risk"] = float(ss[f"s_risk_{s['id']}"])
        s["fixed_shipping_cost_usd"] = int(ss[f"s_fixed_{s['id']}"])
        for cid, cap in s.get("capabilities", {}).items():
            cap["max_capacity"] = int(ss[f"k_cap_{s['id']}_{cid}"])
            cap["unit_cost"] = int(ss[f"k_unit_{s['id']}_{cid}"])
    g = data["governance_rules"]
    g["auto_approve_budget_limit"] = int(ss["g_auto"])
    g["manager_approve_budget_limit"] = int(ss["g_mgr"])
    g["total_emergency_budget_usd"] = int(ss["g_budget"])
    g["max_acceptable_risk_for_auto"] = float(ss["g_risk"])
    g["max_budget_overrun_percent_for_auto"] = float(ss["g_prem"])
    E.apply_disruption_delay(data, int(ss["x_delay"]))
    policy = copy.deepcopy(BASE_POLICY)
    policy["approval"]["crisis_risk_threshold"] = float(ss["g_crit_risk"])
    policy["modeling"]["credit_delayed_in_transit"] = bool(ss["x_credit"])
    return data, policy


@st.cache_data(show_spinner="Relay KDS hesaplıyor…", max_entries=64)
def compute(payload: str) -> tuple[dict, dict]:
    data, policy = json.loads(payload)
    analyses = E.analyze_all(data, policy, with_portfolio=True)
    return analyses, E.optimize_portfolio(data, policy, analyses)


def run(data: dict, policy: dict) -> tuple[dict, dict]:
    try:
        return compute(json.dumps([data, policy], sort_keys=True, ensure_ascii=False))
    except E.InputError as ex:
        st.error("Girilen değerler mantıksal kısıtlarla çelişiyor; sistem yanlış hesap yapmak yerine durdu:")
        for m in ex.errors:
            st.markdown("• " + m)
        st.stop()


PRESETS = {p["id"]: p for p in BASE.get("stress_test_presets", [])}


def preset_state(path: str, value) -> tuple[str, object]:
    """Organizatör JSON'undaki stres testi yolunu ekran girdisine çevirir (değer JSON'dan gelir)."""
    head, *rest = path.split(".")
    if head.startswith("CMP-") and rest == ["daily_consumption"]:
        return f"c_cons_{head}", float(value)
    if head.startswith("CMP-") and rest == ["current_stock"]:
        return f"c_stock_{head}", int(value)
    if head.startswith("CMP-") and rest == ["target_coverage_days"]:
        return f"c_cov_{head}", int(value)
    if head.startswith("SUP-") and rest == ["lead_time_days"]:
        return f"s_lead_{head}", int(value)
    if head.startswith("SUP-") and rest == ["route_disruption_risk"]:
        return f"s_risk_{head}", float(value)
    if head.startswith("SUP-") and rest == ["status"]:
        return f"s_status_{head}", str(value)
    if head.startswith("SUP-") and len(rest) == 3 and rest[0] == "capabilities":
        return (f"k_cap_{head}_{rest[1]}", int(value)) if rest[2] == "max_capacity" else (f"k_unit_{head}_{rest[1]}", int(value))
    if head == "governance_rules":
        key = {"auto_approve_budget_limit": "g_auto", "manager_approve_budget_limit": "g_mgr",
               "total_emergency_budget_usd": "g_budget", "max_acceptable_risk_for_auto": "g_risk",
               "max_budget_overrun_percent_for_auto": "g_prem"}[rest[0]]
        return key, (float(value) if key in ("g_risk", "g_prem") else int(value))
    raise KeyError(f"Desteklenmeyen stres testi alanı: {path}")


def preset_focus(preset: dict) -> str | None:
    for path in preset["changes"]:
        for token in path.split("."):
            if token.startswith("CMP-"):
                return token
    return None


# ---------------------------------------------------------------------------
# Biçim yardımcıları (Türkçe sayı biçimi)
# ---------------------------------------------------------------------------
def money(x: float | None) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = f"{abs(x):,.0f}".replace(",", ".")
    return f"-{s} $" if x < -0.5 else f"{s} $"


def mmoney(x: float | None) -> str:
    """Markdown metni içinde güvenli tutar: Streamlit iki $ arasını formül sanmasın diye $ kaçırılır."""
    return money(x).replace("$", "\\$")


def num(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tr_date(day: float | None) -> str:
    iso = E.day_to_date(DATA, day)
    if iso is None:
        return "—"
    y, m, dd = iso.split("-")
    return f"{int(dd)} {MONTHS[int(m) - 1]}"


# Stok günü renk kuralı (yönetici paleti): < 5 kırmızı · 5–7 (dahil) sarı · > 7 yeşil
DAY_RED, DAY_YELLOW = 5.0, 7.0


def _theme_type() -> str:
    try:
        return st.context.theme.type or "light"       # Streamlit ≥ 1.46
    except Exception:
        return "light"


# Renk yalnızca metne uygulanır; tonlar açık ve koyu zeminde okunur olacak şekilde temaya göre seçilir.
_PALETTES = {
    "light": {"red": "#c62828", "yel": "#a86b00", "grn": "#1b7a44", "blue": "#3f57b0", "orange": "#c25700", "grey": "#5f6b7a"},
    "dark": {"red": "#ff6b6b", "yel": "#f5c542", "grn": "#4cd387", "blue": "#8fa3ff", "orange": "#ff9f43", "grey": "#a7b0be"},
}
COL = _PALETTES.get(_theme_type(), _PALETTES["light"])
LEVEL_COL = {0: COL["grn"], 1: COL["orange"], 2: COL["red"]}
CRIT_STYLE = {"CRITICAL": ("red", "Kritik önem"), "HIGH": ("orange", "Yüksek önem"),
              "MEDIUM": ("blue", "Orta önem"), "LOW": ("grey", "Düşük önem")}
STATUS_STYLE = {"KRİTİK": ("red", "Stok kritik"), "UYARI": ("yel", "Stok uyarıda"), "NORMAL": ("grn", "Stok normal")}


def day_key(days: float) -> str:
    if days < DAY_RED - 1e-9:
        return "red"
    if days <= DAY_YELLOW + 1e-9:
        return "yel"
    return "grn"


def tag(key: str, text: str) -> str:
    return f'<span class="rk-tag" style="color:{COL[key]}">{text}</span>'


def colored(key: str, text: str) -> str:
    return f'<span style="color:{COL[key]};font-weight:900">{text}</span>'


def risk_key(r: float) -> str:
    return "grn" if r <= rules["max_acceptable_risk_for_auto"] + 1e-9 else (
        "yel" if r <= POLICY["approval"]["crisis_risk_threshold"] + 1e-9 else "red")


def ship_chips(plan: dict) -> str:
    if not plan["allocations"]:
        return '<span class="rk-meta">Sipariş yok</span>'
    return "".join(f'<span class="rk-ship">{l["quantity"]} adet <span>{ROUTE_TR.get(l["route_mode"], l["route_mode"])}</span></span>'
                   for l in plan["allocations"])


def alloc_friendly(plan: dict) -> str:
    if not plan["allocations"]:
        return "Sipariş yok"
    return " + ".join(f"{l['quantity']} adet {ROUTE_TR.get(l['route_mode'], l['route_mode'])} ({l['supplier_id']})"
                      for l in plan["allocations"])


def level_badge(plan: dict) -> str:
    if plan["quantity"] == 0:
        return f'<span class="rk-level" style="color:{COL["grey"]}">Sipariş gerekmiyor</span>'
    lvl = plan["approval"]["level"]
    return f'<span class="rk-level" style="color:{LEVEL_COL[lvl]}">{LEVEL_TEXT[lvl]}</span>'


def rule_rows(plan: dict, ctx) -> str:
    """Yetki kontrolü: her ölçüt tek satır; değer sınır içindeyse yeşil, aşıldıysa kırmızı yazılır.

    Tutar (R1–R3) ve tedarikçi riski (R4–R5) birleşik gösterilir: satır, kararı belirleyen sınırı yazar.
    """
    ap = POLICY["approval"]
    chk = {c["Kod"]: c for c in plan["approval"]["checks"]}
    rows = []

    def row(label, value, ok, limit_txt, fail_level=None, na=False):
        if na:
            key, tail = "grey", "UYGULANMAZ"
        elif ok:
            key, tail = "grn", "GÜVENDE"
        else:
            key, tail = "red", f"AŞILDI → {LEVEL_TEXT[fail_level].upper()}"
        rows.append(f'<div class="rk-rule"><div>{label}: <span class="rv" style="color:{COL[key]}">{value}</span>'
                    f' <span style="opacity:.65">· {limit_txt}</span></div><div class="rc" style="color:{COL[key]}">{tail}</div></div>')

    cost = money(plan["total_cost"])
    if not chk["R3"]["ok"]:
        row("Sipariş tutarı", cost, False, f"acil bütçe {money(rules['total_emergency_budget_usd'])}", 2)
    elif not chk["R2"]["ok"]:
        row("Sipariş tutarı", cost, False, f"yönetici limiti {money(rules['manager_approve_budget_limit'])}", 2)
    elif not chk["R1"]["ok"]:
        row("Sipariş tutarı", cost, False, f"otonom limit {money(rules['auto_approve_budget_limit'])}", 1)
    else:
        row("Sipariş tutarı", cost, True, f"otonom limit {money(rules['auto_approve_budget_limit'])}")

    na = chk["R4"]["Sonuç"].startswith("—")
    risk = num(plan["max_risk"], 2)
    if not chk["R5"]["ok"]:
        row("En riskli tedarikçi", risk, False, f"Kriz Masası eşiği {num(ap['crisis_risk_threshold'], 2)}", 2)
    elif not chk["R4"]["ok"]:
        row("En riskli tedarikçi", risk, False, f"otonom sınır {num(rules['max_acceptable_risk_for_auto'], 2)}", 1)
    else:
        row("En riskli tedarikçi", risk, True, f"otonom sınır {num(rules['max_acceptable_risk_for_auto'], 2)}", na=na)

    c = chk["R6"]
    row("En ucuz plana göre fark", f"%{num(plan['cost_premium_pct'])}", c["ok"],
        f"sınır %{num(rules['max_budget_overrun_percent_for_auto'], 0)}", c["fail_level"], na=c["Sonuç"].startswith("—"))
    c = chk["R7"]
    row("Karşılanamayan miktar", f"{plan['unfilled_qty']} adet", c["ok"], "sınır 0 adet", c["fail_level"])
    c = chk["R8"]
    row("Hat duruşu", f"{num(plan['stockout_days'], 1)} gün", c["ok"], "sınır 0 gün", c["fail_level"])
    c = chk["R9"]
    crit_tr = CRIT_STYLE[ctx.criticality][1].lower()
    stat_tr = STATUS_STYLE[ctx.status][1].lower()
    row("Önem ve stok", f"{crit_tr} · {stat_tr}", c["ok"], "kritik/yüksek önemli bileşende stok acil olmamalı",
        c["fail_level"], na=c["Sonuç"].startswith("—"))
    return "".join(rows)


def tile(key: str | None, label: str, value: str, sub: str = "") -> str:
    color = f"color:{COL[key]}" if key else ""
    return (f'<div class="rk-tile rk-surface"><div class="lbl">{label}</div><div class="val" style="{color}">{value}</div>'
            f'<div class="sub">{sub}</div></div>')


def alloc_short(plan: dict) -> str:
    if not plan["allocations"]:
        return "Sipariş yok"
    return " + ".join(f"{l['supplier_id']}×{l['quantity']}" for l in plan["allocations"])


def log(action: str, comp_id: str, plan: dict | None, label: str, who: str, reason: str = "") -> None:
    st.session_state.audit.append({
        "Zaman": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Bileşen": comp_id, "Plan": label,
        "Tahsis": alloc_short(plan) if plan else "—", "Tutar": money(plan["total_cost"]) if plan else "—",
        "Gereken seviye": E.LEVEL_SHORT[plan["approval"]["level"]] if plan else "—",
        "Aksiyon": action, "Rol / Onaylayan": who, "Gerekçe": reason,
    })


# ---------------------------------------------------------------------------
# Kenar çubuğu — senaryoyu değiştir
# ---------------------------------------------------------------------------
def reset_inputs() -> None:
    for k, v in DEFAULTS.items():
        if k != "sel":
            st.session_state[k] = v
    st.session_state.active_tests = []


with st.sidebar:
    if LOGO_B64:
        st.markdown(f'<div class="rk-side-logo rk"><img src="data:image/png;base64,{LOGO_B64}"><div>RELAY KDS</div></div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f"### {TEAM.get('product_name', 'Relay KDS')}")
    st.caption("Senaryoyu değiştirin; tüm kararlar anında yeniden hesaplanır.")

    st.markdown("**Hazır stres testleri**")
    for pid, preset in PRESETS.items():
        if st.button(f"{pid} · {preset['name']}", key=f"preset_{pid}"):
            reset_inputs()
            desc = []
            for path, value in preset["changes"].items():
                key, val = preset_state(path, value)
                old = st.session_state[key]
                st.session_state[key] = val
                desc.append(f"{path}: {old:g} → {val:g}" if isinstance(val, (int, float)) else f"{path}: {old} → {val}")
            focus = preset_focus(preset)
            if focus is None:   # eşik testleri: kuralları değişecek ilk siparişli bileşen (otonom limitine en yakın)
                d_now, p_now = build_scenario()
                A_now = E.analyze_all(d_now, p_now)
                focus = min(COMP_IDS, key=lambda c: abs(A_now[c]["recommended"]["total_cost"]
                                                         - d_now["governance_rules"]["auto_approve_budget_limit"]))
            st.session_state.sel = focus
            st.session_state.active_tests = [f"{pid} · {preset['name']} — " + "; ".join(desc)]
            st.rerun()
    if st.button("Jüri sorusu · Limit −%20, tedarikçi +3 gün"):
        d_now, p_now = build_scenario()
        a_now = E.analyze_component(d_now, E.get_component(d_now, st.session_state.sel), p_now)
        lines = a_now["recommended"]["allocations"]
        new_lim = int(round(st.session_state.g_auto * 0.8))
        st.session_state.g_auto = new_lim
        msg = f"Jüri sorusu · Otonom limit −%20 → {mmoney(new_lim)}"
        if lines:
            primary = max(lines, key=lambda l: (l["quantity"], -l["arrival_day"]))["supplier_id"]
            st.session_state[f"s_lead_{primary}"] = int(st.session_state[f"s_lead_{primary}"]) + 3
            msg += f" · {primary} (birincil tedarikçi) teslim süresi +3 gün"
        st.session_state.active_tests.append(msg)
        st.rerun()
    if st.button("Başlangıç verisine dön"):
        reset_inputs()
        st.rerun()

    st.divider()
    sel = st.session_state.sel
    st.markdown(f"**{sel} · {COMP_NAME[sel]}**")
    st.number_input("Mevcut stok (adet)", min_value=0, max_value=100000, step=1, key=f"c_stock_{sel}")
    st.number_input("Günlük tüketim (adet)", min_value=0.1, max_value=1000.0, step=0.1, format="%.2f",
                    key=f"c_cons_{sel}")
    st.slider("Hedef kapsama (gün)", min_value=1, max_value=60, key=f"c_cov_{sel}")

    st.divider()
    st.markdown("**Kriz ve yetki**")
    st.slider("Liman kesinti süresi (gün)", min_value=0, max_value=30, key="x_delay",
              help="Gecikmiş sevkiyatların yeni varış günü = planlanan gün + kesinti süresi.")
    st.number_input("Otonom onay limiti ($)", min_value=0, max_value=1_000_000, step=5000, key="g_auto")
    st.number_input("Toplam acil bütçe ($)", min_value=0, max_value=5_000_000, step=10000, key="g_budget")

    with st.expander("Gelişmiş ayarlar"):
        st.number_input("Yönetici onay limiti ($)", min_value=0, max_value=2_000_000, step=5000, key="g_mgr")
        st.number_input("Otonom risk sınırı", min_value=0.0, max_value=1.0, step=0.01, format="%.2f", key="g_risk")
        st.number_input("Kriz risk eşiği", min_value=0.0, max_value=1.0, step=0.01, format="%.2f", key="g_crit_risk")
        st.number_input("Otonom maliyet primi sınırı (%)", min_value=0.0, max_value=200.0, step=1.0, format="%.1f",
                        key="g_prem")
        st.toggle("Gecikmiş sevkiyatı ihtiyaçtan düş", key="x_credit",
                  help="Kapalı (önerilen): kesintideki tedarikçinin yoldaki malı garanti sayılmaz.")
        st.caption("Tedarikçi fiyat, kapasite ve teslim süreleri: **Teknik ayrıntı** sekmesi.")

# ---------------------------------------------------------------------------
# Hesaplama
# ---------------------------------------------------------------------------
DATA, POLICY = build_scenario()
rules = DATA["governance_rules"]
A, PF = run(DATA, POLICY)
A0, PF0 = run(*_load_base())

# ---------------------------------------------------------------------------
# Otonom yürütme (YBS Seviye 0: "otomatik aksiyon alır ve loglar").
# Kullanıcı tıklaması beklenmez. Aynı karar yalnızca bir kez uygulanır; veri değişip
# öneri değişirse sistem yeniden planlar ve yeni kararı yine kendisi uygular.
# Seviye 1/2 kararları onay kuyruğuna bir kez yazılır.
# ---------------------------------------------------------------------------
st.session_state.setdefault("auto_done", {})     # bileşen → {"sig", "idx", "undone"}
st.session_state.setdefault("queued", {})        # bileşen → imza


def decision_sig(plan: dict) -> tuple:
    return (alloc_short(plan), round(plan["total_cost"], 2), plan["approval"]["level"])


for _cid in COMP_IDS:
    _r = A[_cid]["recommended"]
    if _r["quantity"] == 0:
        continue
    _sig = decision_sig(_r)
    if _r["approval"]["level"] == 0:
        if st.session_state.auto_done.get(_cid, {}).get("sig") != _sig:
            log("OTONOM UYGULANDI", _cid, _r, _r["label"], "Sistem (Relay KDS)")
            st.session_state.auto_done[_cid] = {"sig": _sig, "idx": len(st.session_state.audit) - 1, "undone": False}
    elif st.session_state.queued.get(_cid) != _sig:
        log("ONAY BEKLİYOR", _cid, _r, _r["label"], LEVEL_TEXT[_r["approval"]["level"]])
        st.session_state.queued[_cid] = _sig


def undo_auto(cid: str, who: str, reason: str) -> str | None:
    """Otonom kararı geri alır; hata varsa mesaj döner."""
    info = st.session_state.auto_done.get(cid)
    if not info or info["undone"]:
        return "Geri alınacak otonom karar yok."
    entry = st.session_state.audit[info["idx"]]
    window = POLICY["approval"]["override_undo_window_minutes"]
    age = (dt.datetime.now() - dt.datetime.strptime(entry["Zaman"], "%Y-%m-%d %H:%M:%S")).total_seconds() / 60
    if age > window:
        return f"{window} dakikalık geri alma süresi doldu; işlem Kriz Masası kaydıyla yapılmalı."
    if not who.strip() or not reason.strip():
        return "Gerekçe ve yönetici adı zorunlu."
    st.session_state.audit.append({**entry, "Zaman": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                   "Aksiyon": "GERİ ALINDI", "Rol / Onaylayan": who.strip(), "Gerekçe": reason.strip()})
    info["undone"] = True
    return None

# ---------------------------------------------------------------------------
# Başlık
# ---------------------------------------------------------------------------
members = " · ".join(m["name"] for m in TEAM.get("members", []))
logo_html = f'<img src="data:image/png;base64,{LOGO_B64}" alt="Relay KDS">' if LOGO_B64 else ""
st.markdown(f"""
<div class="rk-hero rk">
  {logo_html}
  <div class="rk-hero-main">
    <div class="rk-kicker">{TEAM.get('event', '')}</div>
    <div class="rk-title">RELAY <span>KDS</span><span class="rk-badge">Karar Destek Sistemi</span></div>
    <div class="rk-subtitle">{TEAM.get('product_long_name', '')}</div>
  </div>
  <div class="rk-team"><b>Takım {TEAM.get('team_name', '')}</b><br>{members}</div>
</div>
""", unsafe_allow_html=True)

ev = DATA["disruption_event"]
st.markdown(
    f'<div class="rk-crisis rk-surface rk" style="border-left:5px solid {COL["orange"]}">'
    f'<span style="color:{COL["orange"]};font-weight:900">AKTİF KRİZ</span> · Liman kesintisi: deniz yolu '
    f'({", ".join(ev["affected_supplier_ids"])}) kapalı, yoldaki sevkiyatlar <b>{ev["expected_delay_days"]} gün</b> gecikmeli '
    f'· Durum tarihi <b>{tr_date(0)} 2026</b></div>', unsafe_allow_html=True)
for t in st.session_state.active_tests:
    st.info("Stres testi: " + t)

# ---------------------------------------------------------------------------
# 1) Yönetici özeti
# ---------------------------------------------------------------------------
order = sorted(COMP_IDS, key=lambda c: A[c]["metrics"]["days_of_supply"])
first = order[0]
rec_total = sum(A[c]["recommended"]["total_cost"] for c in COMP_IDS)
noact = sum(A[c]["metrics"]["no_order_penalty"] for c in COMP_IDS)
so_after = sum(1 for c in COMP_IDS if A[c]["recommended"]["stockout_days"] > 1e-6)
lv = [A[c]["recommended"]["approval"]["level"] for c in COMP_IDS if A[c]["recommended"]["quantity"] > 0]
budget = rules["total_emergency_budget_usd"]
n_by = {k: sum(1 for c in COMP_IDS if day_key(A[c]["metrics"]["days_of_supply"]) == k) for k in ("red", "yel", "grn")}
dfirst = A[first]["metrics"]["days_of_supply"]
st.markdown('<div class="rk-tiles rk">'
            + tile(day_key(dfirst), "İlk tükenen", first,
                   f"{num(dfirst)} gün · {tr_date(dfirst)} · {colored('red', str(n_by['red']))} kırmızı, "
                   f"{colored('yel', str(n_by['yel']))} sarı, {colored('grn', str(n_by['grn']))} yeşil")
            + tile("red", "Hiçbir şey yapılmazsa kayıp", money(noact), "hat duruşu cezası toplamı")
            + tile("red" if rec_total > budget else "grn", "Önerilen siparişler", money(rec_total),
                   (f"bütçeyi {money(rec_total - budget)} aşıyor" if rec_total > budget else f"bütçe içinde ({money(budget)})"))
            + tile("grn" if so_after == 0 else "red", "Relay ile hat duruşu", f"{so_after} bileşen",
                   f"{colored('grn', str(lv.count(0)))} otonom · {colored('orange', str(lv.count(1)))} yönetici · "
                   f"{colored('red', str(lv.count(2)))} kriz masası")
            + '</div>', unsafe_allow_html=True)

changes = []
for cid in COMP_IDS:
    r, r0 = A[cid]["recommended"], A0[cid]["recommended"]
    parts = []
    if alloc_short(r) != alloc_short(r0):
        parts.append(f"plan değişti → **{alloc_friendly(r)}** ({mmoney(r0['total_cost'])} → {mmoney(r['total_cost'])})")
    lv0, lv1 = r0["approval"]["level"], r["approval"]["level"]
    if lv0 != lv1:
        parts.append(f"yetki {LEVEL_TEXT[lv0]} → **{LEVEL_TEXT[lv1]}**")
    f0 = {c["Kod"] for c in r0["approval"]["checks"] if not c["ok"]}
    f1 = {c["Kod"] for c in r["approval"]["checks"] if not c["ok"]}
    if f1 - f0:
        parts.append("yeni aşılan kural: **" + ", ".join(sorted(f1 - f0)) + "**")
    if f0 - f1:
        parts.append("artık güvende: " + ", ".join(sorted(f0 - f1)))
    d_dos = A[cid]["metrics"]["days_of_supply"] - A0[cid]["metrics"]["days_of_supply"]
    if abs(d_dos) > 1e-9:
        parts.append(f"stok ömrü {num(A0[cid]['metrics']['days_of_supply'])} → **{num(A[cid]['metrics']['days_of_supply'])} gün**")
    if parts:
        changes.append(f"**{cid}** · " + " · ".join(parts))
    if not A[cid]["metrics"]["exact"]:
        st.warning(f"{cid}: arama uzayı çok büyük; bu girdide sonuç yaklaşıktır.")
if changes:
    with st.expander(f"Başlangıca göre değişenler ({len(changes)} bileşen)", expanded=True):
        for line in changes:
            st.markdown("- " + line)

# ---------------------------------------------------------------------------
# 2) Karar listesi
# ---------------------------------------------------------------------------
st.markdown("### Kararlar · aciliyete göre")
rows_html = []
for cid in order:
    a = A[cid]
    m, r = a["metrics"], a["recommended"]
    r0 = A0[cid]["recommended"]
    dk = day_key(m["days_of_supply"])
    ck, ctext = CRIT_STYLE[m["criticality"]]
    sk, stext = STATUS_STYLE[m["status"]]
    dur = (colored("grn", "hat duruşu yok") if r["stockout_days"] < 1e-6
           else colored("red", f"{num(r['stockout_days'], 1)} gün duruş"))
    prev = r0["approval"]["level"]
    was = (f'<div class="rk-was">önce: {LEVEL_TEXT[prev]}</div>'
           if r["quantity"] > 0 and r0["quantity"] > 0 and prev != r["approval"]["level"] else "")
    rows_html.append(
        f'<div class="rk-row rk-surface rk" style="border-left:4px solid {COL[dk]}">'
        f'<div><div class="rk-code">{cid}</div><div class="rk-name">{COMP_NAME[cid]}</div>{tag(ck, ctext)}{tag(sk, stext)}</div>'
        f'<div><div class="rk-day" style="color:{COL[dk]}">{num(m["days_of_supply"])} gün</div>'
        f'<div class="rk-dsub">stok {tr_date(m["days_of_supply"])} tarihinde biter</div></div>'
        f'<div>{ship_chips(r)}<div class="rk-meta">{money(r["total_cost"])} · {dur} · duruş riski '
        f'%{num(r["stockout_probability"] * 100, 0)}</div></div>'
        f'<div>{level_badge(r)}{was}</div></div>')
st.markdown("".join(rows_html), unsafe_allow_html=True)
st.caption("Stok günü rengi: 5 günden az kırmızı · 5–7 gün sarı · 7 günden fazla yeşil.")

# ---------------------------------------------------------------------------
# 3) Karar ayrıntısı
# ---------------------------------------------------------------------------
st.markdown("### Karar ayrıntısı")
st.radio("Bileşen", COMP_IDS, key="sel", horizontal=True, label_visibility="collapsed",
         format_func=lambda c: f"{c} · {COMP_NAME[c].split()[0]}")
sel = st.session_state.sel
an, an0 = A[sel], A0[sel]
metrics, plans, rec = an["metrics"], an["plans"], an["recommended"]
eco = plans["economic"]
lvl = rec["approval"]["level"]
ctx = an["context"]
dk = day_key(metrics["days_of_supply"])
ck, ctext = CRIT_STYLE[metrics["criticality"]]
sk, stext = STATUS_STYLE[metrics["status"]]

st.markdown(f'<div class="rk-dhead rk"><div><div class="rk-dcode">{sel}</div><div class="rk-dname">{COMP_NAME[sel]}</div>'
            f'{tag(ck, ctext)}{tag(sk, stext)}</div><div>{level_badge(rec)}</div></div>', unsafe_allow_html=True)

plan_ok = rec["stockout_days"] < 1e-6
st.markdown('<div class="rk-tiles rk">'
            + tile(dk, "Stok biter", f"{num(metrics['days_of_supply'])} gün",
                   f"{tr_date(metrics['days_of_supply'])} · günde {num(ctx.daily, 1)} adet tüketim")
            + tile("red" if metrics["no_order_stockout_days"] > 1e-6 else "grn", "Hiçbir şey yapılmazsa duruş",
                   f"{num(metrics['no_order_stockout_days'])} gün", f"{int(metrics['horizon_days'])} günlük dönemde")
            + tile("red" if metrics["no_order_penalty"] > 0 else "grn", "Olası kayıp", money(metrics["no_order_penalty"]),
                   f"günlük {money(metrics['daily_penalty'])} ceza")
            + tile("grn" if plan_ok else "yel", "Relay önerisiyle", money(rec["total_cost"]),
                   (colored("grn", "hat duruşu yok") if plan_ok else colored("red", f"{num(rec['stockout_days'], 1)} gün duruş"))
                   + f" · duruş riski %{num(rec['stockout_probability'] * 100, 0)}")
            + '</div>', unsafe_allow_html=True)

left, right = st.columns([1.6, 1], gap="large")
with left:
    st.markdown("#### Önerilen teslimat sırası")
    if rec["allocations"]:
        trs = []
        for i, l in enumerate(rec["allocations"], 1):
            trs.append(
                f'<tr><td style="color:{COL["blue"]};font-weight:900">{i}.</td>'
                f'<td>{ROUTE_TR.get(l["route_mode"], l["route_mode"])}</td>'
                f'<td>{l["supplier_name"]}<br><span class="muted">{l["supplier_id"]}</span></td>'
                f'<td style="font-size:1.05rem;font-weight:900">{l["quantity"]} adet</td>'
                f'<td>{tr_date(l["arrival_day"])}<br><span class="muted">{num(l["arrival_day"], 0)}. gün</span></td>'
                f'<td>{money(l["line_cost"])}</td>'
                f'<td>{colored(risk_key(l["risk"]), num(l["risk"], 2))}</td></tr>')
        trs.append(f'<tr class="total"><td></td><td colspan="2">Toplam</td><td>{rec["quantity"]} adet</td>'
                   f'<td>{tr_date(rec["completion_day"])}</td><td>{money(rec["total_cost"])}</td><td></td></tr>')
        st.markdown('<table class="rk-table rk"><tr><th>Sıra</th><th>Taşıma</th><th>Tedarikçi</th><th>Miktar</th>'
                    '<th>Teslim</th><th>Tutar</th><th>Risk</th></tr>' + "".join(trs) + '</table>', unsafe_allow_html=True)

        # Zaman çizelgesi: siparişsiz stoğun bitişi ve teslimatlar
        H = metrics["horizon_days"]
        pos = lambda d: max(0.0, min(100.0, d / H * 100))
        lpos = lambda d: max(7.0, min(93.0, pos(d)))
        dos = metrics["days_of_supply"]
        bar = (f"linear-gradient(90deg, {COL['grn']} 0%, {COL['grn']} {pos(max(0, dos - 2))}%, {COL['yel']} {pos(max(0, dos - 2))}%, "
               f"{COL['yel']} {pos(dos)}%, {COL['red']} {pos(dos)}%, {COL['red']} 100%)")
        stop_txt = f"siparişsiz stok {num(dos)} günde biter" if dos < H else f"mevcut stok {int(H)} günü karşılıyor"
        marks = [f'<div class="lab" style="left:{lpos(dos)}%;top:12px;color:{COL["red"]}">{stop_txt}</div>']
        for i, l in enumerate(rec["allocations"]):
            marks.append(f'<div class="lab" style="left:{lpos(l["arrival_day"])}%;top:{72 + (i % 2) * 20}px;color:{COL["blue"]}">'
                         f'+{l["quantity"]} adet · {ROUTE_TR.get(l["route_mode"], "")} · {tr_date(l["arrival_day"])}</div>')
            marks.append(f'<div style="position:absolute;left:{pos(l["arrival_day"])}%;top:30px;width:3px;height:24px;'
                         f'background:{COL["blue"]};border-radius:2px;transform:translateX(-50%)"></div>')
        ticks = "".join(f'<div class="tick" style="left:{pos(d)}%">{d}</div>' for d in range(0, int(H) + 1, 2))
        st.markdown(f'<div class="rk-tl rk"><div class="bar" style="background:{bar}"></div>{ticks}{"".join(marks)}</div>',
                    unsafe_allow_html=True)
        st.caption("Çizelge, siparişsiz stoğun ne zaman biteceğini (kırmızı bölge) ve Relay teslimatlarının ne zaman geldiğini gösterir.")
    elif metrics["target_replenishment_qty"] == 0:
        st.success("Bu dönem için ek sipariş gerekmiyor.")
    else:
        st.error("Bu bileşeni sağlayabilecek aktif tedarikçi kalmadı.")

    if rec["allocations"] and eco["allocations"] and alloc_short(eco) == alloc_short(rec):
        st.markdown("#### Neden bu plan?")
        st.success("Önerilen plan aynı zamanda en ucuz seçenek; hat duruşu yok ve ek maliyet ödenmiyor.")
    elif rec["allocations"] and eco["allocations"]:
        st.markdown("#### Neden bu plan?")
        rows_cmp = [
            ("Satın alma", rec["total_cost"], eco["total_cost"], money),
            ("Kesin hat duruşu", rec["stockout_days"], eco["stockout_days"], lambda x: f"{num(x, 1)} gün"),
            ("Duruş olasılığı", rec["stockout_probability"], eco["stockout_probability"], lambda x: f"%{num(x * 100, 0)}"),
            ("Beklenen toplam maliyet", rec["expected_impact"], eco["expected_impact"], money),
        ]

        def cell(v, other, fmt):
            if abs(v - other) < 1e-6:
                return f"<td>{fmt(v)}</td>"
            return f"<td>{colored('grn' if v < other else 'red', fmt(v))}</td>"

        trs = [f"<tr><td>{label}</td>{cell(rv, ev_, fmt)}{cell(ev_, rv, fmt)}</tr>" for label, rv, ev_, fmt in rows_cmp]
        st.markdown('<table class="rk-table rk"><tr><th></th><th>Relay önerisi</th><th>En ucuz seçenek</th></tr>'
                    + "".join(trs) + '</table>', unsafe_allow_html=True)
        st.caption(f"En ucuz seçenek: {alloc_friendly(eco)}. Yeşil daha iyi, kırmızı daha kötü. Öneri, beklenen toplam "
                   f"maliyeti en düşük olan planı seçer (satın alma + olası hat duruşu cezası).")

    with st.expander("Stok seviyesi grafiği"):
        H = metrics["horizon_days"]
        curves = {"Hiçbir şey yapılmazsa": list(ctx.fixed_arrivals), "Relay önerisi": rec["arrivals"]}
        grid = set(np.round(np.arange(0.0, H + 1e-9, 0.05), 4).tolist())
        for arr in curves.values():
            t_c, _ = E.inventory_curve(ctx.stock, ctx.daily, H, arr)
            grid.update(np.round(t_c, 4).tolist())
        times = np.array(sorted(grid))
        chart = pd.DataFrame({"Gün": times})
        for name, arr in curves.items():
            chart[name] = E.levels_at(ctx.stock, ctx.daily, arr, times)
        chart["Güvenlik stoğu"] = ctx.safety
        st.line_chart(chart, x="Gün", y=["Hiçbir şey yapılmazsa", "Relay önerisi", "Güvenlik stoğu"],
                      color=[COL["red"], COL["blue"], COL["yel"]], height=250)
        st.caption("Stok eksiye düşmez; sıfırda kaldığı süre üretim hattının durduğu süredir.")

with right:
    title = LEVEL_TEXT[lvl] if rec["quantity"] > 0 else "Sipariş gerekmiyor"
    sub = LEVEL_WHO[lvl] if rec["quantity"] > 0 else "Ek sipariş gerekmiyor"
    color = LEVEL_COL[lvl] if rec["quantity"] > 0 else COL["grey"]
    st.markdown(f'<div class="rk-decision rk-surface rk" style="border-left:5px solid {color}">'
                f'<b style="color:{color}">{title}</b><div>{sub}</div></div>', unsafe_allow_html=True)
    prev = an0["recommended"]["approval"]["level"]
    if rec["quantity"] > 0 and an0["recommended"]["quantity"] > 0 and prev != lvl:
        st.warning(f"Yetki seviyesi değişti: {LEVEL_TEXT[prev]} → {LEVEL_TEXT[lvl]}")
    if rec["quantity"] > 0:
        st.markdown("#### Yetki kontrolü")
        st.markdown(f'<div class="rk">{rule_rows(rec, ctx)}</div>', unsafe_allow_html=True)
        st.caption("Yeşil: sınır içinde · Kırmızı: sınır aşıldı. En yüksek aşılan seviye kararı belirler.")

        st.markdown("#### Karar")
        reason_req = bool(rules.get("override_requires_reason", True))
        if lvl == 0:
            info = st.session_state.auto_done.get(sel)
            window = POLICY["approval"]["override_undo_window_minutes"]
            if info and info["undone"]:
                st.warning("Bu otonom sipariş bir yönetici tarafından geri alındı (ayrıntı: Karar kaydı).")
            elif info:
                when = st.session_state.audit[info["idx"]]["Zaman"][11:16]
                st.success(f"Sistem bu siparişi **{when}** itibarıyla kendisi açtı ve karar kaydına yazdı. "
                           f"Onay gerekmez; yönetici {window} dk içinde gerekçe yazarak geri alabilir.")
                with st.expander(f"Geri al (yönetici · {window} dk)"):
                    u_who = st.text_input("Geri alan yönetici", key="undo_who_detail")
                    u_reason = st.text_input("Gerekçe (zorunlu)", key="undo_reason_detail")
                    if st.button("Otonom siparişi geri al", key="undo_detail"):
                        err = undo_auto(sel, u_who, u_reason)
                        if err:
                            st.error(err)
                        else:
                            st.success("Geri alındı ve kayda geçti.")
        else:
            who = st.text_input("Onaylayan", key="act_approver", placeholder="Ad Soyad / Unvan")
            who2 = st.text_input("İkinci onaylayan", key="act_approver2", placeholder="Kriz Masası çift onay") if lvl == 2 else ""
            note = st.text_input("Not / red gerekçesi", key="act_reject_reason")
            b1, b2 = st.columns(2)
            if b1.button("Onayla", key="act_approve"):
                if not who.strip():
                    st.error("Onaylayan adı gerekli.")
                elif lvl == 2 and (not who2.strip() or who2.strip() == who.strip()):
                    st.error("Kriz Masası için iki farklı kişinin onayı gerekli.")
                else:
                    log("ONAYLANDI", sel, rec, rec["label"], who.strip() + (f" + {who2.strip()}" if lvl == 2 else ""), note.strip())
                    st.success("Onay kayda geçti.")
            if b2.button("Reddet", key="act_reject"):
                if reason_req and not note.strip():
                    st.error("Red için gerekçe yazılmalı.")
                else:
                    log("REDDEDİLDİ", sel, rec, rec["label"], who.strip() or "—", note.strip())
                    st.success("Red kayda geçti.")
        with st.expander("Başka bir plan seç (override)"):
            alt_keys = [k for k in E.PLAN_KEYS if k != "recommended"]
            alt = st.selectbox("Plan", alt_keys, key="ovr_plan",
                               format_func=lambda k: f"{E.PLAN_LABELS[k]} · {alloc_friendly(plans[k])} · {money(plans[k]['total_cost'])}")
            p = plans[alt]
            st.caption(f"{mmoney(p['total_cost'])} · duruş {num(p['stockout_days'], 2)} gün · gereken yetki: "
                       f"{LEVEL_TEXT[p['approval']['level']]}")
            ovr_reason = st.text_area("Gerekçe (zorunlu)", key="ovr_reason", height=70)
            ovr_who = st.text_input("Karar veren", key="ovr_who")
            if st.button("Override'ı kaydet", key="ovr_go"):
                if reason_req and not ovr_reason.strip():
                    st.error("Gerekçe zorunlu.")
                elif not ovr_who.strip():
                    st.error("Karar veren adı gerekli.")
                else:
                    log("OVERRIDE", sel, p, E.PLAN_LABELS[alt], ovr_who.strip(), ovr_reason.strip())
                    st.success("Override kayda geçti.")

# ---------------------------------------------------------------------------
# 4) Alt bölümler
# ---------------------------------------------------------------------------
st.markdown("")
tabs = st.tabs(["Bütçe", "Kurallar ve süreç", "Karar kaydı", "Teknik ayrıntı"])

with tabs[0]:
    if PF.get("feasible"):
        b1, b2, b3 = st.columns(3)
        b1.metric("Acil durum bütçesi", money(budget))
        b2.metric("Tüm önerilerin toplamı", money(PF["unconstrained_cost"]))
        extra = PF["cost_of_budget_cap"]
        b3.metric("Bütçe sınırının bedeli", money(extra), help="Bütçe yetmediği için ortaya çıkan ek beklenen kayıp.")
        if PF["over_budget"]:
            short = [c for c in COMP_IDS if PF["chosen"][c]["stockout_days"] > 1e-6
                     and A[c]["component"]["criticality_level"] == "CRITICAL"]
            st.error(f"**Portföy kararı: {LEVEL_TEXT[PF['approval_level']]}.** Bütçe tüm önerileri karşılamıyor; bütçeye sığan en iyi dağıtım aşağıda."
                     + (f" Bu dağıtımda **{', '.join(short)}** kritik bileşeninde hat duruşu oluşuyor; bu yüzden karar "
                        f"**Kriz Masası**'na gider. **{mmoney(PF['unconstrained_cost'] - budget)}** ek bütçe, beklenen "
                        f"kaybı **{mmoney(extra)}** azaltır." if short else ""))
        else:
            st.success("Tüm öneriler bütçe içinde.")
        st.dataframe(pd.DataFrame([{
            "Bileşen": f"{c} · {COMP_NAME[c]}", "Bütçe içi plan": alloc_friendly(PF["chosen"][c]),
            "Harcama": money(PF["chosen"][c]["total_cost"]),
            "Hat duruşu (gün)": num(PF["chosen"][c]["stockout_days"], 2),
            "Bütçe sınırsız olsaydı": f"{alloc_friendly(A[c]['recommended'])} · {money(A[c]['recommended']['total_cost'])}",
        } for c in COMP_IDS]), hide_index=True)
        cur = pd.DataFrame(PF["curve"], columns=["Harcama ($)", "Beklenen toplam kayıp ($)"])
        cur = cur[cur["Harcama ($)"] <= max(PF["unconstrained_cost"], budget) * 1.05]
        st.line_chart(cur, x="Harcama ($)", y="Beklenen toplam kayıp ($)", color="#12908f", height=240)
        st.caption("Her harcama düzeyinde ulaşılabilecek en düşük beklenen kayıp (satın alma + hat duruşu). "
                   "Eğrinin düzleştiği yerde ek bütçenin getirisi azalır.")
    else:
        st.error("Bu bütçeyle uygun bir dağıtım bulunamadı.")

with tabs[1]:
    ap = POLICY["approval"]
    st.markdown("**Kim neye karar verir?**")
    st.dataframe(pd.DataFrame([
        ["Otonom", f"≤ {money(rules['auto_approve_budget_limit'])}",
         f"Tedarikçi riski ≤ {num(rules['max_acceptable_risk_for_auto'], 2)}, en ucuza göre en fazla %{num(rules['max_budget_overrun_percent_for_auto'], 0)} pahalı, hat duruşu yok, CRITICAL/HIGH bileşende stok acil değil",
         "Sistem", "Anında", f"{ap['override_undo_window_minutes']} dk içinde geri alınabilir"],
        ["Yönetici", f"{money(rules['auto_approve_budget_limit'] + 1)} – {money(rules['manager_approve_budget_limit'])}",
         f"Tedarikçi riski {num(rules['max_acceptable_risk_for_auto'], 2)}–{num(ap['crisis_risk_threshold'], 2)}, maliyet sapması aşımı veya CRITICAL/HIGH bileşende stok KRİTİK/UYARI",
         "Tedarik / Operasyon Yöneticisi", f"{ap['sla_minutes']['1']} dk", "Gerekçe zorunlu"],
        ["Kriz Masası", f"> {money(rules['manager_approve_budget_limit'])}",
         f"Tedarikçi riski > {num(ap['crisis_risk_threshold'], 2)}, CRITICAL bileşende duruş/eksik miktar veya portföy bütçe aşımı",
         "Kriz Masası / Üst Komuta", f"{ap['sla_minutes']['2']} dk", "Çift onay"],
    ], columns=["Seviye", "Tutar", "Ek koşul", "Karar veren", "Süre", "Denetim"]), hide_index=True)
    st.caption("Birden fazla koşul tetiklenirse en yüksek seviye geçerlidir. Tedarikçi riski = 1 − güvenilirlik × (1 − rota riski). "
               "Kuralların kod karşılığı (R1–R9): Teknik ayrıntı.")

    st.markdown("**Süreç: eskiden → Relay ile**")
    edge = 'edge [color="#8a96a3", fontcolor="#8a96a3", fontname="Helvetica", fontsize=10];'
    g1, g2 = st.columns(2)
    with g1:
        st.caption(f"Eskiden · ortalama {POLICY['modeling']['as_is_decision_hours']:.0f} saat")
        st.graphviz_chart('digraph { bgcolor="transparent"; rankdir=TB; ' + edge +
                          ' node [shape=box, style="rounded,filled", fillcolor="#f6d5d1", color="#c0392b", fontcolor="#2b1210", fontname="Helvetica", fontsize=11];'
                          ' A [label="Stok düşüşü fark edilir"]; B [label="E-posta / telefonla teyit"];'
                          ' C [label="Excel ile teklif toplama"]; D [label="Çok katmanlı imza"];'
                          ' E [label="Satın alma emri"]; A -> B -> C -> D -> E; }')
    with g2:
        st.caption("Relay KDS ile · hedef 15 dakikanın altı")
        st.graphviz_chart('digraph { bgcolor="transparent"; rankdir=TB; ' + edge +
                          ' node [shape=box, style="rounded,filled", fillcolor="#cdeeea", color="#12908f", fontcolor="#0b2a3c", fontname="Helvetica", fontsize=11];'
                          ' A [label="Anlık darboğaz tespiti"]; B [label="4 alternatif plan + risk"];'
                          ' C [label="Yetki kontrolü", shape=diamond, fillcolor="#fbe7bf", color="#c27300"];'
                          ' D [label="Otonom sipariş", fillcolor="#cfeedd", color="#1e8e5a"];'
                          ' E [label="Yönetici tek tık", fillcolor="#fbe7bf", color="#c27300"];'
                          ' F [label="Kriz Masası", fillcolor="#f6d5d1", color="#c0392b"];'
                          ' A -> B -> C; C -> D; C -> E; C -> F; }')
    st.markdown("**Performans göstergeleri (canlı)**")
    kpis = E.compute_kpis(DATA, POLICY, A, st.session_state.audit)
    st.dataframe(pd.DataFrame(kpis)[["KPI", "Değer", "Hedef", "Durum", "Formül"]], hide_index=True)

with tabs[2]:
    st.caption("Otonom (Seviye 0) kararlar sistem tarafından kendiliğinden uygulanır ve buraya yazılır; Yönetici ve "
               "Kriz Masası kararları \"ONAY BEKLİYOR\" olarak kuyruğa düşer. Veri değişip öneri değişirse sistem yeniden planlar.")
    undoable = [c for c, i in st.session_state.auto_done.items() if not i["undone"]]
    if undoable:
        with st.expander("Otonom bir kararı geri al"):
            u_cid = st.selectbox("Bileşen", undoable, key="undo_idx",
                                 format_func=lambda c: f"{c} · {st.session_state.audit[st.session_state.auto_done[c]['idx']]['Tahsis']}")
            undo_reason = st.text_input("Gerekçe (zorunlu)", key="undo_reason")
            undo_who = st.text_input("Geri alan yönetici", key="undo_who")
            if st.button("Geri al", key="undo_go"):
                err = undo_auto(u_cid, undo_who, undo_reason)
                if err:
                    st.error(err)
                else:
                    st.success("Geri alındı ve kayda geçti.")
    if st.session_state.audit:
        audit_df = pd.DataFrame(st.session_state.audit)
        st.dataframe(audit_df.iloc[::-1], hide_index=True)
        st.download_button("Kaydı indir (CSV)", audit_df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="relay_kds_karar_kaydi.csv", mime="text/csv")
    else:
        st.info("Henüz kayıt yok.")

with tabs[3]:
    st.caption("Bu bölüm teknik ekip ve jüri soruları içindir. Tüm hesaplar karar motorunda arka planda yapılır.")
    with st.expander(f"Plan kıyaslaması · {sel}", expanded=True):
        st.dataframe(pd.DataFrame([{
            "Plan": E.PLAN_LABELS[k], "Dağılım": alloc_friendly(plans[k]), "Satın alma": money(plans[k]["total_cost"]),
            "Hat duruşu (gün)": num(plans[k]["stockout_days"], 2),
            "Beklenen duruş (gün)": num(plans[k]["expected_stockout_days"], 3),
            "Duruş olasılığı": f"%{num(plans[k]['stockout_probability'] * 100)}",
            "Beklenen toplam etki": money(plans[k]["expected_impact"]),
            "Son teslim (gün)": num(plans[k]["completion_day"], 1), "En riskli tedarikçi": num(plans[k]["max_risk"], 3),
            "Maliyet primi": f"%{num(plans[k]['cost_premium_pct'])}",
            "Yetki": LEVEL_TEXT[plans[k]["approval"]["level"]] if plans[k]["quantity"] > 0 else "—",
        } for k in E.PLAN_KEYS]), hide_index=True)
        for k in E.PLAN_KEYS:
            st.caption(f"**{E.PLAN_LABELS[k]}:** {E.PLAN_DESCRIPTIONS[k]}")
        for n in an["notes"]:
            st.caption(n)
    with st.expander(f"Yetki kuralı kontrolü (R1–R9) · {sel}"):
        st.dataframe(pd.DataFrame(rec["approval"]["checks"])[["Kod", "Kural", "Plan değeri", "Sınır", "Sonuç"]],
                     hide_index=True)
    with st.expander("Tüm bileşenler · ayrıntılı tablo"):
        st.dataframe(pd.DataFrame([{
            "ID": c, "Stok": A[c]["component"]["current_stock"], "Tüketim/gün": A[c]["component"]["daily_consumption"],
            "Stok ömrü (gün)": round(A[c]["metrics"]["days_of_supply"], 2),
            "Güvenlik stoğuna (gün)": round(A[c]["metrics"]["days_to_safety_stock"], 2),
            "Hedef ihtiyaç": A[c]["metrics"]["target_replenishment_qty"],
            "Aktif kapasite": A[c]["metrics"]["active_capacity"],
            "Beklenen duruş (gün)": round(A[c]["recommended"]["expected_stockout_days"], 3),
            "Kriz primi (%)": round(A[c]["recommended"]["crisis_premium_pct"], 1),
        } for c in COMP_IDS]), hide_index=True)
    with st.expander(f"Tedarikçi seçenekleri · {sel}"):
        dos = metrics["days_of_supply"]
        st.dataframe(pd.DataFrame([{
            "Tedarikçi": f"{s.supplier_id} · {s.supplier_name}", "Rota": ROUTE_TR.get(s.route_mode, s.route_mode),
            "Durum": "Aktif" if s.status == "ACTIVE" else "Kesintide", "Birim fiyat": money(s.unit_cost),
            "Sabit nakliye": money(s.fixed_cost), "Kapasite": s.max_capacity, "Teslim (gün)": s.lead_time_days,
            "Stok bitmeden yetişir mi?": "Evet" if s.arrival <= dos + 1e-9 else f"Hayır ({num(s.arrival - dos, 2)} gün geç)",
            "Güvenilirlik": f"%{s.reliability * 100:.0f}", "Rota riski": num(s.route_risk, 2),
            "Birleşik risk": num(s.risk, 3),
        } for s in an["supplier_options"]]), hide_index=True)
    with st.expander("Tedarikçi parametrelerini değiştir (What-If)"):
        for s in BASE["suppliers"]:
            sid = s["id"]
            st.markdown(f"**{sid} · {s['name']}** · {ROUTE_TR.get(s['route_mode'], s['route_mode'])}")
            a1, a2, a3, a4 = st.columns(4)
            a1.selectbox("Durum", ["ACTIVE", "DISRUPTED"], key=f"s_status_{sid}",
                         format_func=lambda x: "Aktif" if x == "ACTIVE" else "Kesintide")
            a2.number_input("Teslim (gün)", min_value=0, max_value=120, step=1, key=f"s_lead_{sid}")
            a3.number_input("Rota riski", min_value=0.0, max_value=1.0, step=0.01, format="%.2f", key=f"s_risk_{sid}")
            a4.number_input("Sabit nakliye ($)", min_value=0, max_value=1_000_000, step=100, key=f"s_fixed_{sid}")
            for cid in s.get("capabilities", {}):
                b1, b2, b3 = st.columns([1.2, 1, 1])
                b1.caption(f"{cid} · {COMP_NAME[cid]}")
                b2.number_input("Kapasite", min_value=0, max_value=10000, step=1, key=f"k_cap_{sid}_{cid}")
                b3.number_input("Birim fiyat ($)", min_value=1, max_value=10_000_000, step=10, key=f"k_unit_{sid}_{cid}")
    with st.expander("Veri doğrulama ve indirmeler"):
        st.dataframe(pd.DataFrame(E.data_quality_report(BASE, BASE_POLICY)), hide_index=True)
        enriched = E.enrich_scenario(DATA, POLICY, A)
        d1, d2 = st.columns(2)
        d1.download_button("Zenginleştirilmiş analiz (JSON)", json.dumps(enriched, ensure_ascii=False, indent=2).encode("utf-8"),
                           file_name="relay_kds_zenginlestirilmis.json", mime="application/json")
        d2.download_button("Çalışan senaryo (JSON)", json.dumps(DATA, ensure_ascii=False, indent=2).encode("utf-8"),
                           file_name="relay_kds_whatif_senaryo.json", mime="application/json")
    with st.expander("Model özeti"):
        st.markdown(r"""
- **Stok modeli:** stok eksiye düşmez; stok bitince üretim durur, duruş günleri telafi edilmez. Duruş süresi kapalı formla kesin hesaplanır: $\max(0,\ \max_\tau [d\,\tau - S - \sum_{t_i<\tau} q_i]) / d$.
- **Hedef ihtiyaç:** $\lceil H\cdot d - S\rceil$ · **Satın alma:** $\sum (q_i c_i + F_i[q_i>0])$ · **Ceza:** duruş günü × günlük ceza.
- **Tedarikçi riski:** $1 - \text{güvenilirlik}\times(1-\text{rota riski})$; riskli sevkiyat gerçekleşmezse ufuk içinde hiç gelmez. $2^k$ senaryonun tamamı hesaplanır.
- **Planlar:** tüm tamsayı sipariş dağılımları taranır; dört plan bu listeden leksikografik kurallarla seçilir (kesin optimum).
- **Portföy:** bileşen başına Pareto cepheleri birleştirilir → bütçe altında kesin optimum; bütçe aşımı Kriz Masası'na gider.
- **Doğrulama:** `tests/` altında 481 otomatik test; binlerce rastgele senaryoda bağımsız kaba-kuvvet ve adım adım simülasyon karşılaştırması.
""")

st.divider()
st.caption(f"{TEAM.get('product_name', 'Relay KDS')} · {TEAM.get('event', '')} · Karar destek prototipidir, gerçek satın alma "
           "emri oluşturmaz. Tüm sonuçlar ham veriden anlık hesaplanır.")
