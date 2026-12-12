"""Senaryo 1 için şeffaf ve basit karar motoru.

Bu modül hackathon MVP'si için tasarlanmıştır. Gerçek satın alma emri oluşturmaz;
karar desteği, alternatif plan ve onay seviyesi üretir.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


def load_scenario(path: str | Path) -> dict[str, Any]:
    """JSON senaryo dosyasını okur."""
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def clone_scenario(data: dict[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(data)


def get_component(data: dict[str, Any], component_id: str) -> dict[str, Any]:
    for component in data["components"]:
        if component["id"] == component_id:
            return component
    raise KeyError(f"Bileşen bulunamadı: {component_id}")


def get_supplier(data: dict[str, Any], supplier_id: str) -> dict[str, Any]:
    for supplier in data["suppliers"]:
        if supplier["id"] == supplier_id:
            return supplier
    raise KeyError(f"Tedarikçi bulunamadı: {supplier_id}")


def component_metrics(component: dict[str, Any], rules: dict[str, Any]) -> dict[str, Any]:
    """Mevcut stok, tüketim ve güvenlik stoğu metriklerini hesaplar."""
    daily = float(component["daily_consumption"])
    stock = float(component["current_stock"])
    safety = float(component["safety_stock"])
    if daily <= 0:
        raise ValueError("Günlük tüketim sıfırdan büyük olmalıdır.")

    days_of_supply = stock / daily
    days_to_safety = max(0.0, (stock - safety) / daily)
    target_qty = max(0, int(round(component["target_coverage_days"] * daily - stock)))

    if days_of_supply <= rules["critical_days_of_supply_threshold"]:
        status = "KRİTİK"
    elif days_of_supply <= rules["warning_days_of_supply_threshold"]:
        status = "UYARI"
    else:
        status = "NORMAL"

    return {
        "days_of_supply": days_of_supply,
        "days_to_safety_stock": days_to_safety,
        "target_replenishment_qty": target_qty,
        "status": status,
    }


def supplier_options(data: dict[str, Any], component_id: str) -> list[dict[str, Any]]:
    """Bir bileşeni sağlayabilen tedarikçileri kapasite ve rota verileriyle döndürür."""
    options: list[dict[str, Any]] = []
    for supplier in data["suppliers"]:
        capability = supplier.get("capabilities", {}).get(component_id)
        if not capability:
            continue
        options.append({
            "supplier_id": supplier["id"],
            "supplier_name": supplier["name"],
            "region": supplier["region"],
            "route_mode": supplier["route_mode"],
            "status": supplier["status"],
            "lead_time_days": int(supplier["lead_time_days"]),
            "reliability_score": float(supplier["reliability_score"]),
            "route_risk": float(supplier["route_disruption_risk"]),
            "fixed_shipping_cost": float(supplier["fixed_shipping_cost_usd"]),
            "unit_cost": float(capability["unit_cost"]),
            "max_capacity": int(capability["max_capacity"]),
        })
    return options


def _allocate(
    required_qty: int,
    options: list[dict[str, Any]],
    strategy: str,
) -> dict[str, Any]:
    """Strateji sırasına göre kapasite tahsisi yapar; sabit nakliyeyi tedarikçi başına ekler."""
    if required_qty <= 0:
        return {
            "strategy": strategy,
            "allocations": [],
            "total_cost": 0.0,
            "max_lead_time": 0,
            "max_risk": 0.0,
            "unfilled_qty": 0,
            "covered": True,
        }

    active = [o for o in options if o["status"] == "ACTIVE"]
    if strategy == "fastest":
        ordered = sorted(active, key=lambda o: (o["lead_time_days"], o["route_risk"], o["unit_cost"]))
    elif strategy == "economic":
        ordered = sorted(
            active,
            key=lambda o: (
                o["unit_cost"] + o["fixed_shipping_cost"] / max(1, min(required_qty, o["max_capacity"])),
                o["lead_time_days"],
                o["route_risk"],
            ),
        )
    elif strategy == "balanced":
        max_unit = max((o["unit_cost"] for o in active), default=1.0)
        ordered = sorted(
            active,
            key=lambda o: (
                0.50 * o["route_risk"]
                + 0.35 * (o["lead_time_days"] / 10.0)
                + 0.15 * (o["unit_cost"] / max_unit),
                o["lead_time_days"],
                o["unit_cost"],
            ),
        )
    else:
        raise ValueError(f"Bilinmeyen plan stratejisi: {strategy}")

    remaining = required_qty
    allocations: list[dict[str, Any]] = []
    for option in ordered:
        if remaining <= 0:
            break
        quantity = min(remaining, option["max_capacity"])
        if quantity <= 0:
            continue
        line_cost = quantity * option["unit_cost"] + option["fixed_shipping_cost"]
        allocations.append({
            **option,
            "quantity": quantity,
            "line_cost": line_cost,
        })
        remaining -= quantity

    total_cost = sum(a["line_cost"] for a in allocations)
    return {
        "strategy": strategy,
        "allocations": allocations,
        "total_cost": total_cost,
        "max_lead_time": max((a["lead_time_days"] for a in allocations), default=0),
        "max_risk": max((a["route_risk"] for a in allocations), default=0.0),
        "unfilled_qty": remaining,
        "covered": remaining == 0,
    }


def generate_plans(data: dict[str, Any], component: dict[str, Any]) -> dict[str, Any]:
    """Hızlı, ekonomik ve dengeli plan üretir; kesintili tedarikçileri öneriye katmaz."""
    metrics = component_metrics(component, data["governance_rules"])
    required = metrics["target_replenishment_qty"]
    options = supplier_options(data, component["id"])
    plans = {
        "fastest": _allocate(required, options, "fastest"),
        "economic": _allocate(required, options, "economic"),
        "balanced": _allocate(required, options, "balanced"),
    }

    # Alternatif planlardan dengeli skorla öneri seç. Bu, hackathon MVP'si için
    # açıklanabilir bir sezgiseldir; matematiksel optimum garantisi vermez.
    non_empty = [p for p in plans.values() if p["allocations"]]
    max_cost = max((p["total_cost"] for p in non_empty), default=1.0) or 1.0
    max_lead = max((p["max_lead_time"] for p in non_empty), default=1) or 1
    max_risk = max((p["max_risk"] for p in non_empty), default=1.0) or 1.0
    for plan in plans.values():
        cost_score = plan["total_cost"] / max_cost
        lead_score = plan["max_lead_time"] / max_lead
        risk_score = plan["max_risk"] / max_risk
        gap_score = plan["unfilled_qty"] / max(1, required)
        plan["decision_score"] = round(0.40 * cost_score + 0.35 * lead_score + 0.25 * risk_score + 1.5 * gap_score, 4)

    recommended_key = min(plans, key=lambda k: plans[k]["decision_score"])
    recommended = plans[recommended_key]
    return {
        "metrics": metrics,
        "required_qty": required,
        "supplier_options": options,
        "plans": plans,
        "recommended_key": recommended_key,
        "recommended": recommended,
    }


def determine_approval(
    total_cost: float,
    max_risk: float,
    rules: dict[str, Any],
    unfilled_qty: int = 0,
) -> dict[str, Any]:
    """Bütçe/risk eşiklerine göre insan onayı seviyesini belirler."""
    budget_limit = float(rules["total_emergency_budget_usd"])
    if total_cost > budget_limit or total_cost > float(rules["manager_approve_budget_limit"]):
        level = "KRİZ MASASI ONAYI"
        color = "danger"
    elif (
        total_cost > float(rules["auto_approve_budget_limit"])
        or max_risk > float(rules["max_acceptable_risk_for_auto"])
        or unfilled_qty > 0
    ):
        level = "YÖNETİCİ ONAYI"
        color = "warning"
    else:
        level = "OTONOM ONAY"
        color = "success"

    reasons = []
    if total_cost > float(rules["auto_approve_budget_limit"]):
        reasons.append(f"Sipariş tutarı ${total_cost:,.0f}, otonom limitin üzerinde.")
    if max_risk > float(rules["max_acceptable_risk_for_auto"]):
        reasons.append(f"Rota riski {max_risk:.2f}; otonom risk sınırı {rules['max_acceptable_risk_for_auto']:.2f}.")
    if total_cost > budget_limit:
        reasons.append(f"Toplam acil bütçe ${budget_limit:,.0f} aşılıyor.")
    if unfilled_qty > 0:
        reasons.append(f"Hedef miktarın {unfilled_qty} adedi karşılanamıyor.")
    if not reasons:
        reasons.append("Tutar ve rota riski otonom onay sınırları içinde.")

    return {
        "level": level,
        "color": color,
        "reasons": reasons,
        "within_emergency_budget": total_cost <= budget_limit,
    }


def portfolio_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Her bileşen için ekonomik planı hesaplayıp toplu görünüm üretir."""
    rows = []
    for component in data["components"]:
        result = generate_plans(data, component)
        metrics = result["metrics"]
        plan = result["plans"]["economic"]
        rows.append({
            "Bileşen": component["name"],
            "ID": component["id"],
            "Mevcut stok": component["current_stock"],
            "Günlük tüketim": component["daily_consumption"],
            "Stok ömrü (gün)": round(metrics["days_of_supply"], 1),
            "Güvenlik stoğuna kalan (gün)": round(metrics["days_to_safety_stock"], 1),
            "Hedef ek ihtiyaç": metrics["target_replenishment_qty"],
            "Durum": metrics["status"],
            "Ekonomik plan maliyeti ($)": round(plan["total_cost"]),
            "En geç teslimat (gün)": plan["max_lead_time"],
            "Azami rota riski": round(plan["max_risk"], 2),
            "Karşılanamayan miktar": plan["unfilled_qty"],
        })
    total = sum(row["Ekonomik plan maliyeti ($)"] for row in rows)
    return {
        "rows": rows,
        "total_cost": total,
        "budget": float(data["governance_rules"]["total_emergency_budget_usd"]),
        "budget_gap": total - float(data["governance_rules"]["total_emergency_budget_usd"]),
    }
