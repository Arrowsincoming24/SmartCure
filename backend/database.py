"""
Simple in-memory database service for PrecastIQ.
For production, replace with SQLAlchemy + PostgreSQL/SQLite.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4


class InMemoryDB:
    """Simple in-memory database with file persistence."""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        self._mix_designs: Dict[str, Dict[str, Any]] = {}
        self._projects: Dict[str, Dict[str, Any]] = {}
        self._optimization_plans: Dict[str, Dict[str, Any]] = {}
        
        self._load_data()
    
    def _load_data(self) -> None:
        """Load data from JSON files."""
        for name, store in [
            ("mix_designs", self._mix_designs),
            ("projects", self._projects),
            ("optimization_plans", self._optimization_plans),
        ]:
            file_path = self.data_dir / f"{name}.json"
            if file_path.exists():
                try:
                    data = json.loads(file_path.read_text(encoding="utf-8"))
                    store.update(data)
                except Exception:
                    pass
    
    def _save_collection(self, name: str, data: Dict[str, Any]) -> None:
        """Save a collection to JSON file."""
        file_path = self.data_dir / f"{name}.json"
        file_path.write_text(json.dumps(data, default=str, indent=2), encoding="utf-8")
    
    # ===================== Mix Designs CRUD =====================
    def create_mix_design(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new mix design."""
        id_ = str(uuid4())
        now = datetime.utcnow().isoformat()
        record = {
            "id": id_,
            **data,
            "created_at": now,
            "updated_at": now,
        }
        self._mix_designs[id_] = record
        self._save_collection("mix_designs", self._mix_designs)
        return record
    
    def get_mix_design(self, id_: str) -> Optional[Dict[str, Any]]:
        """Get a mix design by ID."""
        return self._mix_designs.get(id_)
    
    def list_mix_designs(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """List all mix designs."""
        items = list(self._mix_designs.values())
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[offset:offset + limit]
    
    def update_mix_design(self, id_: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a mix design."""
        if id_ not in self._mix_designs:
            return None
        record = self._mix_designs[id_]
        for key, value in data.items():
            if value is not None:
                record[key] = value
        record["updated_at"] = datetime.utcnow().isoformat()
        self._mix_designs[id_] = record
        self._save_collection("mix_designs", self._mix_designs)
        return record
    
    def delete_mix_design(self, id_: str) -> bool:
        """Delete a mix design."""
        if id_ not in self._mix_designs:
            return False
        del self._mix_designs[id_]
        self._save_collection("mix_designs", self._mix_designs)
        return True
    
    # ===================== Projects CRUD =====================
    def create_project(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new project."""
        id_ = str(uuid4())
        now = datetime.utcnow().isoformat()
        record = {
            "id": id_,
            **data,
            "status": data.get("status", "planning"),
            "created_at": now,
            "updated_at": now,
        }
        self._projects[id_] = record
        self._save_collection("projects", self._projects)
        return record
    
    def get_project(self, id_: str) -> Optional[Dict[str, Any]]:
        """Get a project by ID."""
        return self._projects.get(id_)
    
    def list_projects(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """List all projects."""
        items = list(self._projects.values())
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[offset:offset + limit]
    
    def update_project(self, id_: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a project."""
        if id_ not in self._projects:
            return None
        record = self._projects[id_]
        for key, value in data.items():
            if value is not None:
                record[key] = value
        record["updated_at"] = datetime.utcnow().isoformat()
        self._projects[id_] = record
        self._save_collection("projects", self._projects)
        return record
    
    def delete_project(self, id_: str) -> bool:
        """Delete a project."""
        if id_ not in self._projects:
            return False
        del self._projects[id_]
        self._save_collection("projects", self._projects)
        return True
    
    # ===================== Optimization Plans CRUD =====================
    def create_optimization_plan(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new optimization plan."""
        id_ = str(uuid4())
        now = datetime.utcnow().isoformat()
        record = {
            "id": id_,
            **data,
            "status": data.get("status", "pending"),
            "results": None,
            "created_at": now,
            "updated_at": now,
        }
        self._optimization_plans[id_] = record
        self._save_collection("optimization_plans", self._optimization_plans)
        return record
    
    def get_optimization_plan(self, id_: str) -> Optional[Dict[str, Any]]:
        """Get an optimization plan by ID."""
        return self._optimization_plans.get(id_)
    
    def list_optimization_plans(self, limit: int = 100, offset: int = 0, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all optimization plans."""
        items = list(self._optimization_plans.values())
        if project_id:
            items = [i for i in items if i.get("project_id") == project_id]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[offset:offset + limit]
    
    def update_optimization_plan(self, id_: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update an optimization plan."""
        if id_ not in self._optimization_plans:
            return None
        record = self._optimization_plans[id_]
        for key, value in data.items():
            if value is not None:
                record[key] = value
        record["updated_at"] = datetime.utcnow().isoformat()
        self._optimization_plans[id_] = record
        self._save_collection("optimization_plans", self._optimization_plans)
        return record
    
    def delete_optimization_plan(self, id_: str) -> bool:
        """Delete an optimization plan."""
        if id_ not in self._optimization_plans:
            return False
        del self._optimization_plans[id_]
        self._save_collection("optimization_plans", self._optimization_plans)
        return True


# Singleton database instance
db = InMemoryDB()
