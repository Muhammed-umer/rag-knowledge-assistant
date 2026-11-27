"""Health Check Schemas"""
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class ServiceStatus(BaseModel):
    configured: bool
    status: str
    details: Optional[str] = None


class HealthResponse(BaseModel):
    status: str = Field(..., description="Overall service status (healthy, degraded, unconfigured)")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    environment: str
    version: str = "1.0.0"
    services: Dict[str, Any]
