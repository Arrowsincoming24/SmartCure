"""
Enhanced Concrete strength prediction and optimization service.
Based on the original PrecastIQ implementation.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class CostConfig:
    """Cost configuration for optimization."""
    mould_cost_per_day: float = 3500.0
    energy_cost_per_mould_day: float = 0.0
    labor_cost_per_cycle: float = 500.0
    reset_time_hours: float = 4.0


# Default ages for evaluation
DEFAULT_AGES: List[float] = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 14, 21, 28, 35, 42, 56]

# Curing method mappings
CURING_METHODS = {
    0: "Cold Curing",
    1: "Ambient/Water Curing",
    2: "Hot Curing",
    3: "Steam Curing",
}

# Element type minimum demould days (more granular)
ELEMENT_MIN_DEMOULD_DAYS: Dict[str, float] = {
    "paver": 0.25,
    "wall_panel": 0.5,
    "slab": 0.75,
    "beam": 1.0,
    "column": 1.0,
    "tunnel_segment": 1.0,
    "girder": 1.5,
    "foundation": 0.75,
    "wall": 0.5,
}

# Project type strength buffers (MPa)
PROJECT_STRENGTH_BUFFER_MPA: Dict[str, float] = {
    "building": 1.0,
    "infrastructure": 2.0,
}

# Region climate bias factors
REGION_CLIMATE_BIAS: Dict[str, float] = {
    "coastal": 0.08,
    "hot_dry": 0.04,
    "hot_humid": 0.12,
    "composite": 0.06,
    "cold": 0.18,
    "temperate": 0.03,
    "arid": 0.05,
}

# Practical maximum demould days
PRACTICAL_MAX_DEMOULD_DAYS = 14.0

# Feature importance from ML model (for display)
SHAP_IMPORTANCE = [
    {"feature": "age", "importance": 4.29},
    {"feature": "binder_content", "importance": 3.50},
    {"feature": "wc_ratio", "importance": 2.70},
    {"feature": "water", "importance": 2.19},
    {"feature": "log_age", "importance": 2.17},
    {"feature": "agg_binder_ratio", "importance": 1.94},
    {"feature": "maturity_index", "importance": 1.56},
    {"feature": "cement", "importance": 0.92},
    {"feature": "blast_furnace_slag", "importance": 0.84},
    {"feature": "sp_effectiveness", "importance": 0.51},
    {"feature": "superplasticizer", "importance": 0.49},
    {"feature": "fly_ash", "importance": 0.47},
    {"feature": "fine_aggregate", "importance": 0.39},
    {"feature": "scm_ratio", "importance": 0.37},
    {"feature": "coarse_aggregate", "importance": 0.34},
    {"feature": "paste_volume", "importance": 0.27},
    {"feature": "curing_temp", "importance": 0.27},
    {"feature": "curing_method", "importance": 0.07},
]

# Model metrics
MODEL_METRICS = {
    "r2": 0.9297,
    "rmse": 4.26,
    "mae": 2.82,
    "n_samples": 1030,
    "best_cv_r2": 0.9318,
}

# Indian city presets
INDIAN_CITY_PRESETS = {
    "mumbai": {"region": "coastal", "ambient_temp_c": 31, "humidity_pct": 82, "rainfall_mm": 6, "curing_temp": 30},
    "delhi": {"region": "hot_dry", "ambient_temp_c": 38, "humidity_pct": 42, "rainfall_mm": 1, "curing_temp": 35},
    "chennai": {"region": "hot_humid", "ambient_temp_c": 34, "humidity_pct": 84, "rainfall_mm": 5, "curing_temp": 33},
    "bengaluru": {"region": "temperate", "ambient_temp_c": 27, "humidity_pct": 65, "rainfall_mm": 3, "curing_temp": 27},
    "ahmedabad": {"region": "hot_dry", "ambient_temp_c": 40, "humidity_pct": 36, "rainfall_mm": 0, "curing_temp": 38},
    "kolkata": {"region": "hot_humid", "ambient_temp_c": 33, "humidity_pct": 85, "rainfall_mm": 6, "curing_temp": 32},
    "shimla": {"region": "cold", "ambient_temp_c": 12, "humidity_pct": 55, "rainfall_mm": 2, "curing_temp": 14},
    "hyderabad": {"region": "composite", "ambient_temp_c": 32, "humidity_pct": 55, "rainfall_mm": 2, "curing_temp": 30},
    "pune": {"region": "composite", "ambient_temp_c": 28, "humidity_pct": 60, "rainfall_mm": 3, "curing_temp": 27},
    "jaipur": {"region": "hot_dry", "ambient_temp_c": 36, "humidity_pct": 40, "rainfall_mm": 1, "curing_temp": 34},
}


def calculate_water_cement_ratio(mix: Dict[str, float]) -> float:
    """Calculate water/cement ratio."""
    total_cementitious = mix["cement"] + mix.get("blast_furnace_slag", 0) + mix.get("fly_ash", 0)
    if total_cementitious <= 0:
        return 1.0
    return mix["water"] / total_cementitious


def build_features(mix: Dict[str, float], age_days: float, curing_temp_c: float, curing_method: int) -> Dict[str, float]:
    """Build feature set for prediction (ML-style)."""
    cement = max(float(mix["cement"]), 1e-6)
    water = max(float(mix["water"]), 1e-6)
    binder = cement + float(mix.get("blast_furnace_slag", 0)) + float(mix.get("fly_ash", 0))
    binder = max(binder, 1e-6)
    
    return {
        "cement": cement,
        "blast_furnace_slag": float(mix.get("blast_furnace_slag", 0)),
        "fly_ash": float(mix.get("fly_ash", 0)),
        "water": water,
        "superplasticizer": float(mix.get("superplasticizer", 0)),
        "coarse_aggregate": float(mix.get("coarse_aggregate", 0)),
        "fine_aggregate": float(mix.get("fine_aggregate", 0)),
        "age": float(age_days),
        "curing_temp": float(curing_temp_c),
        "maturity_index": float(curing_temp_c) * float(age_days),
        "curing_method": int(curing_method),
        "wc_ratio": water / cement,
        "binder_content": binder,
        "agg_binder_ratio": (float(mix.get("coarse_aggregate", 0)) + float(mix.get("fine_aggregate", 0))) / binder,
        "scm_ratio": (float(mix.get("blast_furnace_slag", 0)) + float(mix.get("fly_ash", 0))) / binder,
        "paste_volume": (cement + water + float(mix.get("superplasticizer", 0))) / 1000.0,
        "log_age": math.log1p(max(age_days, 0.0)),
        "sp_effectiveness": float(mix.get("superplasticizer", 0)) / water if water > 0 else 0,
    }


def predict_strength(
    mix: Dict[str, float],
    age_days: float,
    curing_temp_c: float,
    curing_method: int,
) -> float:
    """
    Predict concrete compressive strength using enhanced model.
    This is a simplified approximation of the ML model.
    """
    features = build_features(mix, age_days, curing_temp_c, curing_method)
    
    # Base strength from w/c ratio (Abrams' law)
    wc_ratio = features["wc_ratio"]
    base_strength = 120 / (0.5 + wc_ratio) - 20
    
    # Maturity factor (Nurse-Saul approximation)
    reference_temp = 20
    maturity = age_days * max(0, curing_temp_c + 10)
    ref_maturity = 28 * (reference_temp + 10)
    
    # Strength development factor
    alpha = 0.7
    development = alpha * math.log(1 + maturity / ref_maturity * 10) / math.log(10)
    development = min(1.3, max(0.1, development))
    
    # Curing method efficiency
    curing_efficiency = {
        0: 0.85,   # Cold - slower
        1: 1.0,    # Ambient - standard
        2: 1.10,   # Hot - faster
        3: 1.20,   # Steam - fastest
    }
    
    # SCM bonus (late strength gain)
    scm_bonus = 0
    if mix.get("fly_ash", 0) > 0:
        scm_bonus += 0.05 * min(1, age_days / 28)
    if mix.get("blast_furnace_slag", 0) > 0:
        scm_bonus += 0.08 * min(1, age_days / 28)
    
    # Superplasticizer bonus
    sp_bonus = min(0.1, mix.get("superplasticizer", 0) * 0.01)
    
    # Temperature effect on early age strength
    temp_factor = 1.0
    if curing_temp_c < 15:
        temp_factor = 0.8 + (curing_temp_c / 75)
    elif curing_temp_c > 35:
        temp_factor = 1.1 - (curing_temp_c - 35) * 0.01
    
    strength = base_strength * development * curing_efficiency.get(curing_method, 1.0) * (1 + scm_bonus + sp_bonus) * temp_factor
    
    return max(0.5, round(strength, 2))


def demould_time_days(
    mix: Dict[str, float],
    curing_temp_c: float,
    curing_method: int,
    target_strength_mpa: float,
    ages: Optional[List[float]] = None,
) -> Optional[float]:
    """Estimate time to reach target demould strength."""
    ages_eval = ages or DEFAULT_AGES
    
    for age in ages_eval:
        s = predict_strength(mix, age, curing_temp_c, curing_method)
        if s >= target_strength_mpa:
            return float(age)
    
    return None


def simulate_curve(
    mix: Dict[str, float],
    curing_temp_c: float,
    curing_method: int,
    ages: Optional[List[float]] = None,
) -> List[Dict[str, float]]:
    """Simulate strength development curve over time."""
    ages_eval = ages or DEFAULT_AGES
    
    points = []
    for age in ages_eval:
        strength = predict_strength(mix, age, curing_temp_c, curing_method)
        points.append({
            "age_days": float(age),
            "strength_mpa": float(strength),
        })
    
    return points


def _climate_delay_days(
    ambient_temp_c: float,
    relative_humidity_pct: float,
    rainfall_mm_day: float,
    region: str,
    curing_method: int,
) -> float:
    """Calculate climate-based delay in days."""
    delay = 0.0
    
    # Temperature impact
    if ambient_temp_c < 15:
        delay += 0.25
    elif ambient_temp_c < 20:
        delay += 0.10
    elif ambient_temp_c > 40:
        delay += 0.08
    
    # Humidity impact
    if relative_humidity_pct > 85:
        delay += 0.08
    elif relative_humidity_pct < 30:
        delay += 0.05
    
    # Rainfall impact
    if rainfall_mm_day > 15:
        delay += 0.12
    elif rainfall_mm_day > 5:
        delay += 0.05
    
    # Regional bias
    delay += REGION_CLIMATE_BIAS.get(region, 0.06)
    
    # Steam curing offsets adverse climate effects
    if curing_method == 3:
        delay = max(0.0, delay - 0.15)
    
    return max(delay, 0.0)


def _risk_penalty_inr(
    ambient_temp_c: float,
    relative_humidity_pct: float,
    curing_method: int,
    project_type: str,
) -> float:
    """Calculate risk penalty in INR."""
    risk = 0.0
    
    if ambient_temp_c < 18 and curing_method in (0, 1):
        risk += 12000
    if relative_humidity_pct > 85 and curing_method == 0:
        risk += 9000
    if project_type == "infrastructure" and curing_method == 0:
        risk += 7000
    
    return risk


def evaluate_strategy(
    mix: Dict[str, float],
    target_strength_mpa: float,
    curing_temp_c: float,
    curing_method: int,
    num_moulds: int,
    automation_level: int,
    cost: CostConfig,
    element_type: str = "slab",
    project_type: str = "building",
    region: str = "composite",
    ambient_temp_c: float = 30,
    relative_humidity_pct: float = 60,
    rainfall_mm_day: float = 0,
    max_cycle_time_days: Optional[float] = None,
    allow_long_cycle: bool = False,
) -> Optional[Dict[str, Any]]:
    """Evaluate a single curing strategy with full metrics."""
    # Project buffer
    project_buffer = PROJECT_STRENGTH_BUFFER_MPA.get(project_type, 1.0)
    effective_target = target_strength_mpa + project_buffer
    
    # Calculate demould time
    demould_raw = demould_time_days(mix, curing_temp_c, curing_method, effective_target)
    if demould_raw is None:
        return None
    
    if (not allow_long_cycle) and float(demould_raw) > PRACTICAL_MAX_DEMOULD_DAYS:
        return None
    
    # Element minimum floor
    min_floor = ELEMENT_MIN_DEMOULD_DAYS.get(element_type, 0.75)
    demould_days = max(float(demould_raw), float(min_floor))
    
    # Automation factor
    automation_factor = max(0, min(automation_level, 3)) / 3.0
    reset_days = (cost.reset_time_hours / 24.0) * (1.0 - 0.5 * automation_factor)
    
    # Climate delay
    climate_delay = _climate_delay_days(
        ambient_temp_c=ambient_temp_c,
        relative_humidity_pct=relative_humidity_pct,
        rainfall_mm_day=rainfall_mm_day,
        region=region,
        curing_method=curing_method,
    )
    
    # Total cycle time
    cycle_time_days = demould_days + reset_days + climate_delay
    
    if max_cycle_time_days is not None and cycle_time_days > max_cycle_time_days:
        return None
    
    # Cost calculations
    mould_cost = cost.mould_cost_per_day * num_moulds * cycle_time_days
    energy_cost = cost.energy_cost_per_mould_day * num_moulds * cycle_time_days
    labor_cost = cost.labor_cost_per_cycle * num_moulds * (1.0 - 0.25 * automation_factor)
    
    risk_penalty = _risk_penalty_inr(
        ambient_temp_c=ambient_temp_c,
        relative_humidity_pct=relative_humidity_pct,
        curing_method=curing_method,
        project_type=project_type,
    )
    
    total_cost = mould_cost + energy_cost + labor_cost + risk_penalty
    
    # Productivity
    elements_per_week = (7.0 / cycle_time_days) * num_moulds if cycle_time_days > 0 else 0.0
    
    # Achieved strength
    strength_achieved = predict_strength(mix, demould_days, curing_temp_c, curing_method)
    
    return {
        "curing_temp_c": float(curing_temp_c),
        "curing_method": int(curing_method),
        "curing_method_name": CURING_METHODS.get(curing_method, "Unknown"),
        "automation_level": int(automation_level),
        "effective_target_strength_mpa": float(effective_target),
        "strength_achieved_mpa": float(strength_achieved),
        "demould_raw_days": float(demould_raw),
        "demould_min_floor_days": float(min_floor),
        "demould_time_days": float(demould_days),
        "climate_delay_days": round(float(climate_delay), 3),
        "cycle_time_days": round(float(cycle_time_days), 3),
        "mould_cost_inr": round(float(mould_cost), 2),
        "energy_cost_inr": round(float(energy_cost), 2),
        "labor_cost_inr": round(float(labor_cost), 2),
        "risk_penalty_inr": round(float(risk_penalty), 2),
        "total_cost_inr": round(float(total_cost), 2),
        "elements_per_week": round(float(elements_per_week), 1),
    }


def optimize_strategies(
    mix: Dict[str, float],
    target_strength_mpa: float,
    num_moulds: int,
    temps_c: List[float],
    curing_methods: List[int],
    automation_levels: List[int],
    cost_by_method: Dict[int, CostConfig],
    element_type: str = "slab",
    project_type: str = "building",
    region: str = "composite",
    ambient_temp_c: float = 30,
    relative_humidity_pct: float = 60,
    rainfall_mm_day: float = 0,
    max_cycle_time_days: Optional[float] = None,
    top_k: int = 3,
    weight_cost: float = 1.0,
    weight_cycle: float = 10000.0,
    allow_long_cycle: bool = False,
) -> List[Dict[str, Any]]:
    """Find optimal curing strategies."""
    candidates: List[Dict[str, Any]] = []
    
    for temp in temps_c:
        for method in curing_methods:
            for auto_level in automation_levels:
                strategy = evaluate_strategy(
                    mix=mix,
                    target_strength_mpa=target_strength_mpa,
                    curing_temp_c=temp,
                    curing_method=method,
                    num_moulds=num_moulds,
                    automation_level=auto_level,
                    cost=cost_by_method.get(method, CostConfig()),
                    element_type=element_type,
                    project_type=project_type,
                    region=region,
                    ambient_temp_c=ambient_temp_c,
                    relative_humidity_pct=relative_humidity_pct,
                    rainfall_mm_day=rainfall_mm_day,
                    max_cycle_time_days=max_cycle_time_days,
                    allow_long_cycle=allow_long_cycle,
                )
                
                if strategy is None:
                    continue
                
                # Objective score (lower is better)
                strategy["objective_score"] = (
                    weight_cost * strategy["total_cost_inr"]
                    + weight_cycle * strategy["cycle_time_days"]
                )
                candidates.append(strategy)
    
    candidates.sort(key=lambda x: x["objective_score"])
    return candidates[:max(top_k, 1)]


def generate_consultation(
    current: Dict[str, Any],
    ideal: Dict[str, Any],
    element_type: str,
    project_type: str,
    region: str,
) -> List[str]:
    """Generate personalized consultation tips."""
    tips: List[str] = []
    
    cycle_gap = current["cycle_time_days"] - ideal["cycle_time_days"]
    cost_gap = current["total_cost_inr"] - ideal["total_cost_inr"]
    
    if cycle_gap > 0.2:
        tips.append(
            f"Cycle time can be reduced by {cycle_gap:.2f} days by moving to "
            f"curing method {ideal['curing_method_name']} and automation level {ideal['automation_level']}."
        )
    
    if cost_gap > 10000:
        tips.append(f"Estimated savings: INR {cost_gap:,.0f} per cycle if ideal strategy is adopted.")
    
    if current["climate_delay_days"] > 0.12:
        tips.append(
            "Climate impact is high. Use enclosed curing bays, moisture control, "
            "or steam-assisted curing during adverse weather."
        )
    
    if element_type in ("girder", "beam") and current["demould_time_days"] < 1.0:
        tips.append(
            f"For {element_type}s, keep demoulding not earlier than 1 day to reduce crack and edge damage risk."
        )
    
    if project_type == "infrastructure":
        tips.append(
            "Infrastructure mode: keep stricter early-strength QA and monitor 1-day test cubes."
        )
    
    if region in ("coastal", "hot_humid"):
        tips.append(
            "Regional advisory: prioritize humidity-controlled curing and corrosion-resistant admixture strategy."
        )
    
    if region == "cold":
        tips.append(
            "Cold region: consider insulation or heated enclosures to maintain curing temperature."
        )
    
    if not tips:
        tips.append("Current setup is close to ideal. Maintain strategy and monitor strength variation.")
    
    return tips


def feasibility_snapshot(
    mix: Dict[str, float],
    temps_c: List[float],
    curing_methods: List[int],
    target_strength_mpa: float,
) -> Dict[str, Any]:
    """Generate diagnostic snapshot for infeasible scenarios."""
    max_strength = 0.0
    best_temp = 0.0
    best_method = 0
    age_probe = [1, 3, 7, 14, 28, 42, 56]
    
    for temp in temps_c:
        for method in curing_methods:
            for age in age_probe:
                s = predict_strength(mix, age, temp, method)
                if s > max_strength:
                    max_strength = float(s)
                    best_temp = float(temp)
                    best_method = int(method)
    
    return {
        "target_strength_mpa": float(target_strength_mpa),
        "max_predicted_strength_mpa": round(float(max_strength), 2),
        "best_temp_c": float(best_temp),
        "best_curing_method": int(best_method),
        "best_method_name": CURING_METHODS.get(best_method, "Unknown"),
    }


def get_model_insights() -> Dict[str, Any]:
    """Return model metrics and feature importance."""
    return {
        "model_metrics": MODEL_METRICS,
        "shap_importance": SHAP_IMPORTANCE,
        "curing_methods": CURING_METHODS,
        "element_types": list(ELEMENT_MIN_DEMOULD_DAYS.keys()),
        "regions": list(REGION_CLIMATE_BIAS.keys()),
        "city_presets": INDIAN_CITY_PRESETS,
    }
