"""
SmartCure FastAPI Application with full CRUD support.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import db
from .live_weather import fetch_live_conditions
from .model_service import predict_strength, CURING_METHODS, get_model_insights
from .optimizer import (
    CostConfig,
    ELEMENT_MIN_DEMOULD_DAYS,
    INDIAN_CITY_PRESETS,
    REGION_CLIMATE_BIAS,
    demould_time_days,
    evaluate_strategy,
    feasibility_snapshot,
    generate_consultation,
    optimize_strategies,
    simulate_curve,
)
from .schemas import (
    LiveOptimizeRequest,
    MixDesignCreate,
    MixDesignResponse,
    MixDesignUpdate,
    OptimizationPlanCreate,
    OptimizationPlanResponse,
    OptimizationPlanUpdate,
    OptimizeRequest,
    PredictRequest,
    PredictResponse,
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
    SimulateRequest,
    SimulateResponse,
)

# Initialize FastAPI app
app = FastAPI(
    title="SmartCure API",
    description="Intelligent Concrete Curing Optimization API",
    version="1.0.0",
)

# Add CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup static files and frontend
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


def _to_mix_dict(mix_obj) -> Dict[str, float]:
    """Convert MixDesign model to dictionary."""
    return mix_obj.model_dump()


# ===================== Health & Landing Routes =====================
@app.get("/", tags=["Health"])
def landing() -> FileResponse:
    """Serve landing page."""
    page = FRONTEND_DIR / "index.html"
    if not page.exists():
        raise HTTPException(status_code=404, detail="Landing page not found")
    return FileResponse(page)


@app.get("/dashboard", tags=["Health"])
def dashboard() -> FileResponse:
    """Serve dashboard page."""
    page = FRONTEND_DIR / "dashboard.html"
    if not page.exists():
        raise HTTPException(status_code=404, detail="Dashboard page not found")
    return FileResponse(page)


@app.get("/health", tags=["Health"])
def health() -> Dict[str, Any]:
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


# ===================== Mix Design CRUD Routes =====================
@app.post("/api/mix-designs", response_model=Dict[str, Any], tags=["Mix Designs"])
def create_mix_design(req: MixDesignCreate) -> Dict[str, Any]:
    """
    Create a new mix design.
    
    - **name**: Name of the mix design
    - **description**: Optional description
    - **mix**: Mix design parameters (cement, water, aggregates, etc.)
    - **tags**: Optional list of tags
    """
    data = req.model_dump()
    result = db.create_mix_design(data)
    return result


@app.get("/api/mix-designs", response_model=List[Dict[str, Any]], tags=["Mix Designs"])
def list_mix_designs(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> List[Dict[str, Any]]:
    """
    List all mix designs with pagination.
    """
    return db.list_mix_designs(limit=limit, offset=offset)


@app.get("/api/mix-designs/{mix_id}", response_model=Dict[str, Any], tags=["Mix Designs"])
def get_mix_design(mix_id: str) -> Dict[str, Any]:
    """
    Get a specific mix design by ID.
    """
    result = db.get_mix_design(mix_id)
    if not result:
        raise HTTPException(status_code=404, detail="Mix design not found")
    return result


@app.put("/api/mix-designs/{mix_id}", response_model=Dict[str, Any], tags=["Mix Designs"])
def update_mix_design(mix_id: str, req: MixDesignUpdate) -> Dict[str, Any]:
    """
    Update an existing mix design.
    Only provided fields will be updated.
    """
    data = {k: v for k, v in req.model_dump().items() if v is not None}
    result = db.update_mix_design(mix_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Mix design not found")
    return result


@app.delete("/api/mix-designs/{mix_id}", tags=["Mix Designs"])
def delete_mix_design(mix_id: str) -> Dict[str, str]:
    """
    Delete a mix design by ID.
    """
    if not db.delete_mix_design(mix_id):
        raise HTTPException(status_code=404, detail="Mix design not found")
    return {"message": "Mix design deleted successfully"}


# ===================== Project CRUD Routes =====================
@app.post("/api/projects", response_model=Dict[str, Any], tags=["Projects"])
def create_project(req: ProjectCreate) -> Dict[str, Any]:
    """
    Create a new project.
    
    - **name**: Project name
    - **description**: Optional description
    - **project_type**: building or infrastructure
    - **element_type**: slab, beam, column, etc.
    - **region**: coastal, composite, arid, cold
    - **target_strength_mpa**: Target demould strength
    - **num_moulds**: Number of moulds
    """
    data = req.model_dump()
    result = db.create_project(data)
    return result


@app.get("/api/projects", response_model=List[Dict[str, Any]], tags=["Projects"])
def list_projects(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> List[Dict[str, Any]]:
    """
    List all projects with pagination.
    """
    return db.list_projects(limit=limit, offset=offset)


@app.get("/api/projects/{project_id}", response_model=Dict[str, Any], tags=["Projects"])
def get_project(project_id: str) -> Dict[str, Any]:
    """
    Get a specific project by ID.
    """
    result = db.get_project(project_id)
    if not result:
        raise HTTPException(status_code=404, detail="Project not found")
    return result


@app.put("/api/projects/{project_id}", response_model=Dict[str, Any], tags=["Projects"])
def update_project(project_id: str, req: ProjectUpdate) -> Dict[str, Any]:
    """
    Update an existing project.
    Only provided fields will be updated.
    """
    data = {k: v for k, v in req.model_dump().items() if v is not None}
    result = db.update_project(project_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Project not found")
    return result


@app.delete("/api/projects/{project_id}", tags=["Projects"])
def delete_project(project_id: str) -> Dict[str, str]:
    """
    Delete a project by ID.
    """
    if not db.delete_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "Project deleted successfully"}


# ===================== Optimization Plan CRUD Routes =====================
@app.post("/api/optimization-plans", response_model=Dict[str, Any], tags=["Optimization Plans"])
def create_optimization_plan(req: OptimizationPlanCreate) -> Dict[str, Any]:
    """
    Create a new optimization plan.
    """
    data = req.model_dump()
    result = db.create_optimization_plan(data)
    return result


@app.get("/api/optimization-plans", response_model=List[Dict[str, Any]], tags=["Optimization Plans"])
def list_optimization_plans(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    project_id: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    """
    List all optimization plans with pagination.
    Optionally filter by project_id.
    """
    return db.list_optimization_plans(limit=limit, offset=offset, project_id=project_id)


@app.get("/api/optimization-plans/{plan_id}", response_model=Dict[str, Any], tags=["Optimization Plans"])
def get_optimization_plan(plan_id: str) -> Dict[str, Any]:
    """
    Get a specific optimization plan by ID.
    """
    result = db.get_optimization_plan(plan_id)
    if not result:
        raise HTTPException(status_code=404, detail="Optimization plan not found")
    return result


@app.put("/api/optimization-plans/{plan_id}", response_model=Dict[str, Any], tags=["Optimization Plans"])
def update_optimization_plan(plan_id: str, req: OptimizationPlanUpdate) -> Dict[str, Any]:
    """
    Update an existing optimization plan.
    """
    data = {k: v for k, v in req.model_dump().items() if v is not None}
    result = db.update_optimization_plan(plan_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Optimization plan not found")
    return result


@app.delete("/api/optimization-plans/{plan_id}", tags=["Optimization Plans"])
def delete_optimization_plan(plan_id: str) -> Dict[str, str]:
    """
    Delete an optimization plan by ID.
    """
    if not db.delete_optimization_plan(plan_id):
        raise HTTPException(status_code=404, detail="Optimization plan not found")
    return {"message": "Optimization plan deleted successfully"}


@app.post("/api/optimization-plans/{plan_id}/run", response_model=Dict[str, Any], tags=["Optimization Plans"])
def run_optimization_plan(plan_id: str) -> Dict[str, Any]:
    """
    Execute an optimization plan and store results.
    """
    plan = db.get_optimization_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Optimization plan not found")
    
    # Get the optimization request
    request_data = plan.get("request", {})
    if not request_data:
        raise HTTPException(status_code=400, detail="No optimization request in plan")
    
    # Convert to OptimizeRequest and run optimization
    try:
        req = OptimizeRequest.model_validate(request_data)
        result = optimize_plan_internal(req)
        
        # Update plan with results
        db.update_optimization_plan(plan_id, {
            "results": result.get("recommendations", []),
            "status": "completed",
        })
        
        return result
    except Exception as e:
        db.update_optimization_plan(plan_id, {"status": "failed"})
        raise HTTPException(status_code=400, detail=str(e))


# ===================== Optimization Endpoints =====================
def optimize_plan_internal(req: OptimizeRequest) -> Dict[str, Any]:
    """Internal function for optimization logic."""
    mix = _to_mix_dict(req.mix)
    cost_cfg = {
        int(method): CostConfig(**cfg.model_dump())
        for method, cfg in req.cost_by_method.items()
    }

    warnings: list[str] = []

    strategies = optimize_strategies(
        mix=mix,
        target_strength_mpa=req.target_strength_mpa,
        num_moulds=req.num_moulds,
        temps_c=req.temps_c,
        curing_methods=req.curing_methods,
        automation_levels=req.automation_levels,
        cost_by_method=cost_cfg,
        element_type=req.element_type,
        project_type=req.project_type,
        region=req.region,
        ambient_temp_c=req.ambient_temp_c,
        relative_humidity_pct=req.relative_humidity_pct,
        rainfall_mm_day=req.rainfall_mm_day,
        max_cycle_time_days=req.max_cycle_time_days,
        top_k=req.top_k,
        weight_cost=req.weight_cost,
        weight_cycle=req.weight_cycle,
    )

    if not strategies:
        relaxed_target = max(1.0, req.target_strength_mpa - 1.5)
        warnings.append(
            f"No feasible strategy with target {req.target_strength_mpa:.1f} MPa. "
            f"Retrying with relaxed target {relaxed_target:.1f} MPa."
        )
        strategies = optimize_strategies(
            mix=mix,
            target_strength_mpa=relaxed_target,
            num_moulds=req.num_moulds,
            temps_c=req.temps_c,
            curing_methods=req.curing_methods,
            automation_levels=req.automation_levels,
            cost_by_method=cost_cfg,
            element_type=req.element_type,
            project_type=req.project_type,
            region=req.region,
            ambient_temp_c=req.ambient_temp_c,
            relative_humidity_pct=req.relative_humidity_pct,
            rainfall_mm_day=req.rainfall_mm_day,
            max_cycle_time_days=None,
            top_k=req.top_k,
            weight_cost=req.weight_cost,
            weight_cycle=req.weight_cycle,
        )

    if not strategies:
        diagnostic = feasibility_snapshot(
            mix=mix,
            temps_c=sorted(set(req.temps_c + [12, 20, 30, 45, 60])),
            curing_methods=[0, 1, 2, 3],
            target_strength_mpa=req.target_strength_mpa,
        )
        warnings.append("No feasible strategy found. See diagnostic data.")
        return {"recommendations": [], "count": 0, "warnings": warnings, "diagnostic": diagnostic}

    response: Dict[str, Any] = {
        "recommendations": strategies,
        "count": len(strategies),
        "warnings": warnings,
    }

    # Add comparison with current condition if provided
    if req.current_condition:
        current_eval = evaluate_strategy(
            mix=mix,
            target_strength_mpa=req.target_strength_mpa,
            curing_temp_c=req.current_condition.curing_temp_c,
            curing_method=req.current_condition.curing_method,
            num_moulds=req.num_moulds,
            automation_level=req.current_condition.automation_level,
            cost=cost_cfg.get(req.current_condition.curing_method, CostConfig()),
            element_type=req.element_type,
            project_type=req.project_type,
            region=req.region,
            ambient_temp_c=req.ambient_temp_c,
            relative_humidity_pct=req.relative_humidity_pct,
            rainfall_mm_day=req.rainfall_mm_day,
            max_cycle_time_days=req.max_cycle_time_days,
        )

        if current_eval and strategies:
            ideal = strategies[0]
            tips = generate_consultation(
                current=current_eval,
                ideal=ideal,
                element_type=req.element_type,
                project_type=req.project_type,
                region=req.region,
            )
            response["comparison"] = {
                "current": current_eval,
                "ideal": ideal,
                "cycle_time_gain_days": float(current_eval["cycle_time_days"] - ideal["cycle_time_days"]),
                "cost_saving_inr": float(current_eval["total_cost_inr"] - ideal["total_cost_inr"]),
                "personalized_consultation": tips,
            }

    return response


@app.post("/api/optimize", response_model=Dict[str, Any], tags=["Optimization"])
def optimize_plan(req: OptimizeRequest) -> Dict[str, Any]:
    """
    Run optimization without saving a plan.
    
    Returns optimal curing strategies based on mix design and constraints.
    """
    return optimize_plan_internal(req)


@app.post("/optimize_plan", response_model=Dict[str, Any], tags=["Optimization"])
def optimize_plan_legacy(req: OptimizeRequest) -> Dict[str, Any]:
    """Legacy endpoint for backward compatibility."""
    return optimize_plan_internal(req)


# ===================== Prediction Endpoints =====================
@app.post("/api/predict", response_model=PredictResponse, tags=["Prediction"])
def predict_strength_endpoint(req: PredictRequest) -> Dict[str, float]:
    """
    Predict concrete strength for given mix and curing conditions.
    """
    mix = _to_mix_dict(req.mix)
    try:
        pred = predict_strength(
            mix=mix,
            age_days=req.age_days,
            curing_temp_c=req.curing_temp_c,
            curing_method=req.curing_method,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"predicted_strength_mpa": float(pred)}


@app.post("/predict_strength", response_model=Dict[str, float], tags=["Prediction"])
def predict_strength_legacy(req: PredictRequest) -> Dict[str, float]:
    """Legacy endpoint for backward compatibility."""
    return predict_strength_endpoint(req)


@app.post("/api/simulate", response_model=SimulateResponse, tags=["Prediction"])
def simulate_endpoint(req: SimulateRequest) -> Dict[str, Any]:
    """
    Simulate strength development curve over time.
    """
    mix = _to_mix_dict(req.mix)
    points = simulate_curve(
        mix=mix,
        curing_temp_c=req.curing_temp_c,
        curing_method=req.curing_method,
        ages=req.ages_days,
    )
    demould = demould_time_days(
        mix=mix,
        curing_temp_c=req.curing_temp_c,
        curing_method=req.curing_method,
        target_strength_mpa=req.target_strength_mpa,
        ages=req.ages_days,
    )
    return {
        "target_strength_mpa": float(req.target_strength_mpa),
        "demould_time_days": demould,
        "curve": points,
    }


@app.post("/simulate_scenario", response_model=Dict[str, Any], tags=["Prediction"])
def simulate_legacy(req: SimulateRequest) -> Dict[str, Any]:
    """Legacy endpoint for backward compatibility."""
    return simulate_endpoint(req)


# ===================== Live Weather Endpoints =====================
@app.get("/api/live-conditions", response_model=Dict[str, Any], tags=["Live Weather"])
def live_conditions(place: str = Query(..., min_length=2)) -> Dict[str, Any]:
    """
    Get live weather conditions for a place.
    """
    try:
        return fetch_live_conditions(place)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/live_conditions", response_model=Dict[str, Any], tags=["Live Weather"])
def live_conditions_legacy(place: str = Query(..., min_length=2)) -> Dict[str, Any]:
    """Legacy endpoint for backward compatibility."""
    return live_conditions(place)


@app.post("/api/optimize-live", response_model=Dict[str, Any], tags=["Live Weather"])
def optimize_live_plan(req: LiveOptimizeRequest) -> Dict[str, Any]:
    """
    Optimize using live weather conditions from a place.
    """
    try:
        live = fetch_live_conditions(req.place)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    opt = req.optimize.model_copy(deep=True)
    opt.ambient_temp_c = float(live["ambient_temp_c"])
    opt.relative_humidity_pct = float(live["relative_humidity_pct"])
    opt.rainfall_mm_day = float(live["rainfall_mm_day"])
    opt.region = str(live["region_suggested"])

    result = optimize_plan_internal(opt)
    result["live_conditions"] = live
    return result


@app.post("/optimize_live_plan", response_model=Dict[str, Any], tags=["Live Weather"])
def optimize_live_legacy(req: LiveOptimizeRequest) -> Dict[str, Any]:
    """Legacy endpoint for backward compatibility."""
    return optimize_live_plan(req)


# ===================== Utility Endpoints =====================
@app.get("/api/curing-methods", response_model=Dict[int, str], tags=["Utility"])
def get_curing_methods() -> Dict[int, str]:
    """Get available curing methods."""
    return dict(CURING_METHODS)


@app.get("/api/element-types", response_model=List[str], tags=["Utility"])
def get_element_types() -> List[str]:
    """Get available element types."""
    return list(ELEMENT_MIN_DEMOULD_DAYS.keys())


@app.get("/api/project-types", response_model=List[str], tags=["Utility"])
def get_project_types() -> List[str]:
    """Get available project types."""
    return ["building", "infrastructure"]


@app.get("/api/regions", response_model=List[str], tags=["Utility"])
def get_regions() -> List[str]:
    """Get available regions/climate zones."""
    return list(REGION_CLIMATE_BIAS.keys())


@app.get("/api/city-presets", response_model=Dict[str, Any], tags=["Utility"])
def get_city_presets() -> Dict[str, Any]:
    """Get Indian city climate presets."""
    return INDIAN_CITY_PRESETS


@app.get("/api/model-insights", response_model=Dict[str, Any], tags=["Utility"])
def get_model_insights_endpoint() -> Dict[str, Any]:
    """
    Get ML model metrics and feature importance data.
    Used for displaying model visualizations on the dashboard.
    """
    return get_model_insights()
