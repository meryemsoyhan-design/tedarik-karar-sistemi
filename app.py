from __future__ import annotations

import copy
from pathlib import Path

import pandas as pd
import streamlit as st

from decision_engine import (
    component_metrics,
    determine_approval,
    generate_plans,
    load_scenario,
    portfolio_summary,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "scenario.json"

st.set_page_config(
    page_title="Tedarik Kriz Kontrol Merkezi",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  .stApp { background: #f4f7fb; }
  [data-testid="stSidebar"] { background: #10243a; }
  [data-testid="stSidebar"] * { color: #f3f6fa !important; }
  .main-title { color: #10243a; font-size: 2rem; font-weight: 800; margin-bottom: 0.2rem; }
  .sub-title { color: #5e7084; font-size: 0.92rem; margin-bottom: 1.1rem; }
  .small-note { color: #68788b; font-size: 0.78rem; }
  div[data-testid="stMetric"] { background: white; border: 1px solid #dce5ef; padding: 12px 14px; border-radius: 12px; }
  div[data-testid="stMetricLabel"] { color: #5e7084; }
  div[data-testid="stMetricValue"] { color: #10243a; }
  .block-container { padding-top: 1.6rem; }
</style>
""", unsafe_allow_html=True)

if "working_data" not in st.session_state:
    st.session_state.working_data = load_scenario(DATA_PATH)
if "active_test" not in st.session_state:
    st.session_state.active_test = "Başlangıç verisi"

# Sidebar controls and demo buttons. Buttons are intentionally created before
# the widgets whose session-state values they modify.
with st.sidebar:
    st.markdown("## 📦 Tedarik Kontrolü")
    st.caption("Senaryo 1 · Arka Hat")

    if st.button("↺ Başlangıç verisine dön", use_container_width=True):
        st.session_state.working_data = load_scenario(DATA_PATH)
        st.session_state.active_test = "Başlangıç verisi"
        for key in list(st.session_state.keys()):
            if key == "selected_component_id" or key.startswith(("stock_", "cons_", "coverage_", "auto_budget", "shock_delay")):
                del st.session_state[key]
        st.rerun()

    # Stress-test actions run before selectbox/number_input creation so that
    # Streamlit session-state changes do not modify an already-instantiated widget.
    st.markdown("### Jüri stres testleri")
    if st.button("TEST 1A · Tüketimi %40 artır", use_container_width=True):
        # Kaynak JSON'daki tam sayı presetleri korunur (13 ve 10 adet/gün).
        st.session_state["cons_CMP-101"] = 13.0
        st.session_state["cons_CMP-105"] = 10.0
        st.session_state["selected_component_id"] = "CMP-101"
        st.session_state.active_test = "TEST 1A · Tüketim artışı"
        st.rerun()
    if st.button("TEST 1B · Kapasite / rota şoku", use_container_width=True):
        base = st.session_state.working_data
        sup2 = next(s for s in base["suppliers"] if s["id"] == "SUP-02")
        sup3 = next(s for s in base["suppliers"] if s["id"] == "SUP-03")
        sup2["capabilities"]["CMP-101"]["max_capacity"] = 20
        sup3["lead_time_days"] = 7
        st.session_state["selected_component_id"] = "CMP-101"
        st.session_state.active_test = "TEST 1B · Kapasite / rota şoku"
        st.rerun()
    if st.button("TEST 1C · Otonom bütçe limitini düşür", use_container_width=True):
        st.session_state["auto_budget_limit"] = 30000
        st.session_state["selected_component_id"] = "CMP-103"
        st.session_state.active_test = "TEST 1C · Bütçe eşiği daraltma"
        st.rerun()

    st.markdown("---")
    st.markdown("### Canlı simülasyon")
    component_labels = {
        c["id"]: f"{c['id']} · {c['name']}" for c in st.session_state.working_data["components"]
    }
    if "selected_component_id" not in st.session_state:
        st.session_state["selected_component_id"] = "CMP-105"
    selected_id = st.selectbox(
        "İncelenecek bileşen",
        options=list(component_labels.keys()),
        format_func=lambda x: component_labels[x],
        key="selected_component_id",
    )
    selected_component_data = next(c for c in st.session_state.working_data["components"] if c["id"] == selected_id)
    stock_key = f"stock_{selected_id}"
    consumption_key = f"cons_{selected_id}"
    coverage_key = f"coverage_{selected_id}"
    if stock_key not in st.session_state:
        st.session_state[stock_key] = int(selected_component_data["current_stock"])
    if consumption_key not in st.session_state:
        st.session_state[consumption_key] = float(selected_component_data["daily_consumption"])
    if coverage_key not in st.session_state:
        st.session_state[coverage_key] = int(selected_component_data["target_coverage_days"])

    stock_input = st.number_input("Mevcut stok (adet)", min_value=0, max_value=10000, step=1, key=stock_key)
    consumption_input = st.number_input("Günlük tüketim (adet)", min_value=0.1, max_value=1000.0, step=0.5, key=consumption_key)
    coverage_input = st.slider("Hedef kapsama (gün)", min_value=3, max_value=30, key=coverage_key)

    auto_budget_key = "auto_budget_limit"
    if auto_budget_key not in st.session_state:
        st.session_state[auto_budget_key] = int(st.session_state.working_data["governance_rules"]["auto_approve_budget_limit"])
    auto_budget_input = st.number_input("Otonom onay bütçe limiti ($)", min_value=5000, max_value=250000, step=5000, key=auto_budget_key)
    st.caption(f"Aktif görünüm: {st.session_state.active_test}")

# Create a working simulation copy and apply current widget values
scenario = copy.deepcopy(st.session_state.working_data)
component = next(c for c in scenario["components"] if c["id"] == selected_id)
component["current_stock"] = int(stock_input)
component["daily_consumption"] = float(consumption_input)
component["target_coverage_days"] = int(coverage_input)
scenario["governance_rules"]["auto_approve_budget_limit"] = int(auto_budget_input)

st.markdown('<div class="main-title">Kriz Anında Otonom Tedarik ve Alternatif Rota Sistemi</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Stok darboğazı · Tedarikçi alternatifleri · Maliyet / süre / risk · İnsan onay mekanizması</div>', unsafe_allow_html=True)

portfolio = portfolio_summary(scenario)
critical_count = sum(1 for r in portfolio["rows"] if r["Durum"] == "KRİTİK")
warning_count = sum(1 for r in portfolio["rows"] if r["Durum"] == "UYARI")
disrupted_count = sum(1 for s in scenario["suppliers"] if s["status"] == "DISRUPTED")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Kritik bileşen", f"{critical_count} / {len(scenario['components'])}")
m2.metric("Stok uyarısı", f"{warning_count} bileşen")
m3.metric("Kesintili tedarikçi", f"{disrupted_count} / {len(scenario['suppliers'])}")
m4.metric("Acil durum bütçesi", f"${scenario['governance_rules']['total_emergency_budget_usd']:,.0f}")

if st.session_state.active_test != "Başlangıç verisi":
    st.info(f"Aktif demo senaryosu: **{st.session_state.active_test}**. Başlangıç verisine dönmek için sol menüyü kullanabilirsin.")

st.markdown("### Bileşenlerin genel durumu")
portfolio_df = pd.DataFrame(portfolio["rows"])
show_cols = ["ID", "Bileşen", "Mevcut stok", "Günlük tüketim", "Stok ömrü (gün)", "Güvenlik stoğuna kalan (gün)", "Hedef ek ihtiyaç", "Durum"]
st.dataframe(
    portfolio_df[show_cols],
    use_container_width=True,
    hide_index=True,
    column_config={
        "Stok ömrü (gün)": st.column_config.NumberColumn(format="%.1f gün"),
        "Güvenlik stoğuna kalan (gün)": st.column_config.NumberColumn(format="%.1f gün"),
    },
)

st.markdown("---")
tab_sim, tab_options, tab_governance = st.tabs(["🔎 Seçili bileşen", "🚚 Tedarik alternatifleri", "🛡️ Yetki ve bütçe"])

with tab_sim:
    result = generate_plans(scenario, component)
    metrics = result["metrics"]
    recommended = result["recommended"]
    approval = determine_approval(
        recommended["total_cost"], recommended["max_risk"], scenario["governance_rules"], recommended["unfilled_qty"]
    )
    st.subheader(component["name"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stok ömrü", f"{metrics['days_of_supply']:.1f} gün")
    c2.metric("Güvenlik stoğuna kalan", f"{metrics['days_to_safety_stock']:.1f} gün")
    c3.metric("14 günlük hedef için ek ihtiyaç", f"{metrics['target_replenishment_qty']} adet")
    c4.metric("Stok durumu", metrics["status"])

    left, right = st.columns([1.3, 1])
    with left:
        st.markdown("#### Önerilen plan")
        st.success(f"Öneri: **{result['recommended_key'].upper()}** plan")
        st.metric("Tahmini toplam maliyet", f"${recommended['total_cost']:,.0f}")
        st.write(f"En geç teslimat: **{recommended['max_lead_time']} gün**")
        st.write(f"Azami rota riski: **{recommended['max_risk']:.2f}**")
        if recommended["unfilled_qty"]:
            st.error(f"Hedef ihtiyacın {recommended['unfilled_qty']} adedi aktif tedarikçilerle karşılanamıyor.")
        else:
            st.write("Hedef miktar aktif tedarikçi kapasitesiyle karşılanabiliyor.")
        st.markdown("**Planın tedarik dağılımı**")
        alloc_df = pd.DataFrame([
            {
                "Tedarikçi": a["supplier_name"],
                "Rota": a["route_mode"],
                "Adet": a["quantity"],
                "Birim fiyat": a["unit_cost"],
                "Teslimat": a["lead_time_days"],
                "Risk": a["route_risk"],
                "Maliyet": a["line_cost"],
            }
            for a in recommended["allocations"]
        ])
        if not alloc_df.empty:
            st.dataframe(
                alloc_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Birim fiyat": st.column_config.NumberColumn(format="$%.0f"),
                    "Maliyet": st.column_config.NumberColumn(format="$%.0f"),
                    "Risk": st.column_config.NumberColumn(format="%.2f"),
                    "Teslimat": st.column_config.NumberColumn(format="%d gün"),
                },
            )
    with right:
        st.markdown("#### Karar yetkisi")
        if approval["color"] == "success":
            st.success(approval["level"])
        elif approval["color"] == "warning":
            st.warning(approval["level"])
        else:
            st.error(approval["level"])
        for reason in approval["reasons"]:
            st.write(f"• {reason}")
        st.markdown("#### Karar gerekçesi")
        if metrics["days_of_supply"] <= scenario["governance_rules"]["critical_days_of_supply_threshold"]:
            st.write("• Stok ömrü kritik eşik olan 5 günün altında veya eşit.")
        if metrics["days_to_safety_stock"] <= 2:
            st.write("• Güvenlik stoğuna çok kısa sürede ulaşılacak.")
        if component.get("in_transit_delayed"):
            delayed = component["in_transit_delayed"]
            st.write(f"• {delayed['quantity']} adetlik gecikmiş sevkiyatın revize ETA'sı {delayed['revised_eta_days']} gün.")
        if recommended["allocations"]:
            st.write("• Kesintili durumdaki tedarikçiler öneri planından çıkarıldı.")

    st.markdown("#### Hızlı / ekonomik / dengeli plan kıyaslaması")
    plan_rows = []
    for key, plan in result["plans"].items():
        plan_rows.append({
            "Plan": {"fastest":"En hızlı","economic":"En ekonomik","balanced":"Dengeli"}[key],
            "Maliyet ($)": round(plan["total_cost"]),
            "En geç teslimat (gün)": plan["max_lead_time"],
            "Azami rota riski": plan["max_risk"],
            "Karşılanamayan adet": plan["unfilled_qty"],
            "Karar skoru (düşük iyi)": plan["decision_score"],
        })
    st.dataframe(pd.DataFrame(plan_rows), use_container_width=True, hide_index=True)

with tab_options:
    st.markdown("#### Seçili bileşeni sağlayabilecek tedarikçiler")
    result = generate_plans(scenario, component)
    options_df = pd.DataFrame([
        {
            "Tedarikçi": o["supplier_name"],
            "Rota": o["route_mode"],
            "Durum": "Kesintili" if o["status"] == "DISRUPTED" else "Aktif",
            "Birim fiyat ($)": o["unit_cost"],
            "Maks. kapasite": o["max_capacity"],
            "Teslimat (gün)": o["lead_time_days"],
            "Güvenilirlik": o["reliability_score"],
            "Rota riski": o["route_risk"],
        }
        for o in result["supplier_options"]
    ])
    st.dataframe(
        options_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Birim fiyat ($)": st.column_config.NumberColumn(format="$%.0f"),
            "Güvenilirlik": st.column_config.NumberColumn(format="%.0%"),
            "Rota riski": st.column_config.NumberColumn(format="%.0%"),
        },
    )
    st.caption("Başlangıç önerilerinde DISRUPTED durumundaki tedarikçiler kullanılmaz; tabloda yine de görünürler.")

    if st.session_state.active_test.startswith("TEST 1B") and selected_id == "CMP-101":
        sup6 = next(o for o in result["supplier_options"] if o["supplier_id"] == "SUP-06")
        st.warning(
            "TEST 1B veri tutarlılığı notu: SUP-06 kapasitesi 100 adet ve risk skoru 0,31 olarak kalıyor. "
            "90 adetlik hedefi tek başına karşılayabilir; ancak risk eşiği 0,25'in üzerinde olduğu için yönetici onayı gerektirir. "
            "Split-order'ı zorunlu kılmak istiyorsanız SUP-06 kapasitesini de 90'ın altına indirin veya yüksek riskli rotaları plan filtresinden çıkarın."
        )

with tab_governance:
    st.markdown("#### Yetki matrisi")
    rules = scenario["governance_rules"]
    matrix = pd.DataFrame([
        [f"≤ ${rules['auto_approve_budget_limit']:,.0f}", f"Rota riski ≤ {rules['max_acceptable_risk_for_auto']:.2f}", "Otonom onay"],
        [f"${rules['auto_approve_budget_limit']+1:,.0f} – ${rules['manager_approve_budget_limit']:,.0f}", "Yüksek rota riski veya ara bütçe aralığı", "Yönetici onayı"],
        [f"> ${rules['manager_approve_budget_limit']:,.0f}", "Acil bütçe aşımı / üst seviye kriz", "Kriz masası"],
    ], columns=["Sipariş tutarı", "Ek koşul", "Yetki seviyesi"])
    st.dataframe(matrix, use_container_width=True, hide_index=True)
    st.markdown("#### Portföy bütçe görünümü")
    st.metric("14 günlük hedeflerin ekonomik toplamı", f"${portfolio['total_cost']:,.0f}")
    st.metric("Acil durum bütçesi", f"${portfolio['budget']:,.0f}")
    if portfolio["budget_gap"] > 0:
        st.error(f"Bütün bileşenleri hedefe taşımak bütçeyi ${portfolio['budget_gap']:,.0f} aşıyor. Önceliklendirme gerekli.")
    st.markdown("#### İş akışı")
    st.write("Talep ve stok kontrolü → alternatif tedarik planı → bütçe/risk kontrolü → otonom karar veya insan onayı → denetim kaydı.")
    st.caption("Bu prototip karar desteği sunar. Gerçek satın alma/sipariş emri oluşturmaz.")

st.markdown("---")
st.caption("MVP notu: Kararlar JSON verisi ve görünür sezgisel kurallarla hesaplanır. Plan skoru maliyet %40, teslimat süresi %35, rota riski %25 ağırlığıyla hesaplanır; matematiksel optimum garantisi vermez.")
