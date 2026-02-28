"""
Pydantic schemas for PrecastIQ API requests and responses.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


# ===================== Mix Design Schemas =====================
class MixDesign(BaseModel):
    """Concrete mix design parameters."""
    cement: float = Field(..., gt=0, description="Cement content in kg/m³")
    blast_furnace_slag: float = Field(0, ge=0, description="Blast furnace slag in kg/m³")
    fly_ash: float = Field(0, ge=0, description="Fly ash in kg/m³")
    water: float = Field(..., gt=0, description="Water content in kg/m³")
    superplasticizer: float = Field(0, ge=0, description="Superplasticizer in kg/m³")
    coarse_aggregate: float = Field(..., gt=0, description="Coarse aggregate in kg/m³")
    fine_aggregate: float = Field(..., gt=0, description="Fine aggregate in kg/m³")


class MixDesignCreate(BaseModel):
    """Schema for creating a new mix design."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    mix: MixDesign
    tags: List[str] = Field(default_factory=list)


class MixDesignUpdate(BaseModel):
    """Schema for updating an existing mix design."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    mix: Optional[MixDesign] = None
    tags: Optional[List[str]] = None


class MixDesignResponse(BaseModel):
    """Schema for mix design response."""
    id: str
    name: str
    description: Optional[str]
    mix: MixDesign
    tags: List[str]
    created_at: datetime
    updated_at: datetime


# ===================== Project Schemas =====================
class ProjectCreate(BaseModel):
    """Schema for creating a new project."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    project_type: str = Field("building", description="building or infrastructure")
    element_type: str = Field("slab", description="slab, beam, column, etc.")
    region: str = Field("composite", description="coastal, composite, arid, cold")
    target_strength_mpa: float = Field(15.0, gt=0)
    num_moulds: int = Field(50, gt=0)


class ProjectUpdate(BaseModel):
    """Schema for updating an existing project."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    project_type: Optional[str] = None
    element_type: Optional[str] = None
    region: Optional[str] = None
    target_strength_mpa: Optional[float] = Field(None, gt=0)
    num_moulds: Optional[int] = Field(None, gt=0)
    status: Optional[str] = None


class ProjectResponse(BaseModel):
    """Schema for project response."""
    id: str
    name: str
    description: Optional[str]
    project_type: str
    element_type: str
    region: str
    target_strength_mpa: float
    num_moulds: int
    status: str
    created_at: datetime
    updated_at: datetime


# ===================== Optimization Schemas =====================
class CostConfigRequest(BaseModel):
    """Cost configuration for optimization."""
    mould_cost_per_day: float = Field(3500, ge=0)
    energy_cost_per_mould_day: float = Field(0, ge=0)
    labor_cost_per_cycle: float = Field(500, ge=0)
    reset_time_hours: float = Field(4, ge=0)


class CurrentCondition(BaseModel):
    """Current curing conditions."""
    curing_temp_c: float
    curing_method: int = Field(..., ge=0, le=3)
    automation_level: int = Field(..., ge=0, le=3)


class OptimizeRequest(BaseModel):
    """Request schema for optimization."""
    mix: MixDesign
    target_strength_mpa: float = Field(15.0, gt=0)
    num_moulds: int = Field(50, gt=0)
    temps_c: List[float] = Field(default_factory=lambda: [15, 25, 35, 60])
    curing_methods: List[int] = Field(default_factory=lambda: [0, 1, 2, 3])
    automation_levels: List[int] = Field(default_factory=lambda: [0, 1, 2, 3])
    max_cycle_time_days: Optional[float] = Field(default=None, gt=0)
    top_k: int = Field(3, ge=1, le=20)
    weight_cost: float = Field(1.0, ge=0)
    weight_cycle: float = Field(10000.0, ge=0)
    element_type: str = Field("slab")
    project_type: str = Field("building")
    region: str = Field("composite")
    ambient_temp_c: float = Field(30)
    relative_humidity_pct: float = Field(60, ge=0, le=100)
    rainfall_mm_day: float = Field(0, ge=0)
    current_condition: Optional[CurrentCondition] = None
    cost_by_method: Dict[int, CostConfigRequest] = Field(
        default_factory=lambda: {
            0: CostConfigRequest(energy_cost_per_mould_day=850),
            1: CostConfigRequest(energy_cost_per_mould_day=0),
            2: CostConfigRequest(energy_cost_per_mould_day=200),
            3: CostConfigRequest(energy_cost_per_mould_day=850),
        }
    )


class OptimizationPlanCreate(BaseModel):
    """Schema for creating an optimization plan."""
    name: str = Field(..., min_length=1, max_length=100)
    project_id: Optional[str] = None
    mix_design_id: Optional[str] = None
    request: OptimizeRequest


class OptimizationPlanUpdate(BaseModel):
    """Schema for updating an optimization plan."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    project_id: Optional[str] = None
    mix_design_id: Optional[str] = None
    request: Optional[OptimizeRequest] = None
    status: Optional[str] = None


class OptimizationResult(BaseModel):
    """Optimization result details."""
    curing_temp_c: float
    curing_method: int
    automation_level: int
    cycle_time_days: float
    total_cost_inr: float
    strength_achieved_mpa: float


class OptimizationPlanResponse(BaseModel):
    """Schema for optimization plan response."""
    id: str
    name: str
    project_id: Optional[str]
    mix_design_id: Optional[str]
    request: OptimizeRequest
    results: Optional[List[OptimizationResult]]
    status: str
    created_at: datetime
    updated_at: datetime


# ===================== Live Weather Schemas =====================
class LiveOptimizeRequest(BaseModel):
    """Request for optimization with live weather conditions."""
    place: str = Field(..., min_length=2)
    optimize: OptimizeRequest


class LiveConditionsResponse(BaseModel):
    """Response for live weather conditions."""
    place: str
    ambient_temp_c: float
    relative_humidity_pct: float
    rainfall_mm_day: float
    region_suggested: str
    timestamp: datetime


# ===================== Prediction Schemas =====================
class PredictRequest(BaseModel):
    """Request for strength prediction."""
    mix: MixDesign
    age_days: float = Field(..., gt=0)
    curing_temp_c: float
    curing_method: int = Field(..., ge=0, le=3)


class PredictResponse(BaseModel):
    """Response for strength prediction."""
    predicted_strength_mpa: float


class SimulateRequest(BaseModel):
    """Request for curing simulation."""
    mix: MixDesign
    curing_temp_c: float
    curing_method: int = Field(..., ge=0, le=3)
    ages_days: Optional[List[float]] = None
    target_strength_mpa: float = Field(15.0, gt=0)


class SimulateResponse(BaseModel):
    """Response for curing simulation."""
    target_strength_mpa: float
    demould_time_days: Optional[float]
    curve: List[Dict[str, float]]
