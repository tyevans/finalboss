from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Union
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.inference_backend import (
    InferenceBackendCreate, InferenceBackendUpdate, InferenceBackendResponse,
    BackendHealthStatus, BackendMetrics, BackendType, BackendStatus,
    DummyBackendConfigCreate, DummyBackendConfigUpdate, DummyBackendConfigResponse,
    OllamaBackendConfigCreate, OllamaBackendConfigUpdate, OllamaBackendConfigResponse,
    OpenAIBackendConfigCreate, OpenAIBackendConfigUpdate, OpenAIBackendConfigResponse
)
from schemas.backend_configs import (
    DeepSeekBackendConfigCreate, DeepSeekBackendConfigUpdate, DeepSeekBackendConfigResponse,
    GeminiBackendConfigCreate, GeminiBackendConfigUpdate, GeminiBackendConfigResponse,
    GrokBackendConfigCreate, GrokBackendConfigUpdate, GrokBackendConfigResponse,
    AnthropicBackendConfigCreate, AnthropicBackendConfigUpdate, AnthropicBackendConfigResponse
)
from models.inference_backend import InferenceBackend, DummyBackendConfig, OllamaBackendConfig, OpenAIBackendConfig
from models.backend_configs import DeepSeekBackendConfig, GeminiBackendConfig, GrokBackendConfig, AnthropicBackendConfig
from models.organization import Organization

router = APIRouter(prefix="/api/inference-backends", tags=["inference-backends"])


@router.post("/", response_model=InferenceBackendResponse, status_code=status.HTTP_201_CREATED)
async def create_inference_backend(
    backend_data: InferenceBackendCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new inference backend"""
    # Check if user has access to the organization
    org = db.query(Organization).filter(Organization.id == backend_data.organization_id).first()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    
    await require_organization_access(str(backend_data.organization_id), current_user, db)
    
    # Check if name is unique within the organization
    existing_backend = db.query(InferenceBackend).filter(
        InferenceBackend.organization_id == backend_data.organization_id,
        InferenceBackend.name == backend_data.name
    ).first()
    if existing_backend:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Inference backend with this name already exists in the organization"
        )
    
    # Create the inference backend
    backend = InferenceBackend(**backend_data.model_dump())
    db.add(backend)
    db.commit()
    db.refresh(backend)
    
    return backend


@router.get("/", response_model=List[InferenceBackendResponse])
async def list_inference_backends(
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    backend_type: Optional[BackendType] = Query(None, description="Filter by backend type"),
    status: Optional[BackendStatus] = Query(None, description="Filter by backend status"),
    skip: int = Query(0, ge=0, description="Number of backends to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of backends to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List inference backends with optional filtering"""
    query = db.query(InferenceBackend)
    
    # If organization_id is provided, check access
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(InferenceBackend.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(InferenceBackend.organization_id.in_(user_orgs))
    
    # Apply filters
    if backend_type:
        query = query.filter(InferenceBackend.backend_type == backend_type)
    if status:
        query = query.filter(InferenceBackend.status == status)
    
    # Apply pagination
    backends = query.offset(skip).limit(limit).all()
    return backends


@router.get("/{backend_id}", response_model=InferenceBackendResponse)
async def get_inference_backend(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get inference backend by ID"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    return backend


@router.put("/{backend_id}", response_model=InferenceBackendResponse)
async def update_inference_backend(
    backend_id: UUID,
    backend_data: InferenceBackendUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update inference backend"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    # Update fields
    update_data = backend_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(backend, field, value)
    
    db.commit()
    db.refresh(backend)
    return backend


@router.delete("/{backend_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inference_backend(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete inference backend"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    # Check if any agents are using this backend
    from models.agent import Agent
    agents_using_backend = db.query(Agent).filter(Agent.inference_backend_id == backend_id).count()
    if agents_using_backend > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete backend: {agents_using_backend} agents are still using it"
        )
    
    db.delete(backend)
    db.commit()


@router.get("/{backend_id}/health", response_model=BackendHealthStatus)
async def get_backend_health(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get inference backend health status"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    return BackendHealthStatus(
        backend_id=backend.id,
        status=backend.status,
        is_healthy=backend.is_healthy(),
        last_health_check=backend.last_health_check,
        consecutive_failures=backend.consecutive_failures
    )


@router.get("/{backend_id}/metrics", response_model=BackendMetrics)
async def get_backend_metrics(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get inference backend performance metrics"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    return BackendMetrics(
        backend_id=backend.id,
        total_requests=backend.total_requests,
        successful_requests=backend.successful_requests,
        failed_requests=backend.failed_requests,
        success_rate=backend.success_rate,
        error_rate=backend.error_rate,
        total_tokens_used=backend.total_tokens_used,
        last_used_at=backend.last_used_at
    )


# Backend Configuration Endpoints

@router.post("/{backend_id}/config/dummy", response_model=DummyBackendConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_dummy_config(
    backend_id: UUID,
    config_data: DummyBackendConfigCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create dummy backend configuration"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    if backend.backend_type != BackendType.DUMMY:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Backend type must be dummy")
    
    # Check if config already exists
    existing_config = db.query(DummyBackendConfig).filter(
        DummyBackendConfig.inference_backend_id == backend_id
    ).first()
    if existing_config:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Configuration already exists")
    
    config = DummyBackendConfig(inference_backend_id=backend_id, **config_data.model_dump(exclude={'inference_backend_id'}))
    db.add(config)
    db.commit()
    db.refresh(config)
    
    return config


@router.get("/{backend_id}/config/dummy", response_model=DummyBackendConfigResponse)
async def get_dummy_config(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get dummy backend configuration"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    config = db.query(DummyBackendConfig).filter(
        DummyBackendConfig.inference_backend_id == backend_id
    ).first()
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Configuration not found")
    
    return config


@router.put("/{backend_id}/config/dummy", response_model=DummyBackendConfigResponse)
async def update_dummy_config(
    backend_id: UUID,
    config_data: DummyBackendConfigUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update dummy backend configuration"""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    await require_organization_access(str(backend.organization_id), current_user, db)
    
    config = db.query(DummyBackendConfig).filter(
        DummyBackendConfig.inference_backend_id == backend_id
    ).first()
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Configuration not found")
    
    # Update fields
    update_data = config_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(config, field, value)
    
    db.commit()
    db.refresh(config)
    return config
