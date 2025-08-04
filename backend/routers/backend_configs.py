from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Union, Dict, Type, Tuple
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.inference_backend import (
    BackendType,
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

router = APIRouter(prefix="/api/inference-backends", tags=["backend-configurations"])

# Configuration type registry
CONFIG_REGISTRY: Dict[BackendType, Tuple[Type, Type, Type, Type]] = {
    BackendType.DUMMY: (
        DummyBackendConfig,
        DummyBackendConfigCreate,
        DummyBackendConfigUpdate,
        DummyBackendConfigResponse
    ),
    BackendType.OLLAMA: (
        OllamaBackendConfig,
        OllamaBackendConfigCreate,
        OllamaBackendConfigUpdate,
        OllamaBackendConfigResponse
    ),
    BackendType.OPENAI: (
        OpenAIBackendConfig,
        OpenAIBackendConfigCreate,
        OpenAIBackendConfigUpdate,
        OpenAIBackendConfigResponse
    ),
    BackendType.DEEPSEEK: (
        DeepSeekBackendConfig,
        DeepSeekBackendConfigCreate,
        DeepSeekBackendConfigUpdate,
        DeepSeekBackendConfigResponse
    ),
    BackendType.GEMINI: (
        GeminiBackendConfig,
        GeminiBackendConfigCreate,
        GeminiBackendConfigUpdate,
        GeminiBackendConfigResponse
    ),
    BackendType.GROK: (
        GrokBackendConfig,
        GrokBackendConfigCreate,
        GrokBackendConfigUpdate,
        GrokBackendConfigResponse
    ),
    BackendType.ANTHROPIC: (
        AnthropicBackendConfig,
        AnthropicBackendConfigCreate,
        AnthropicBackendConfigUpdate,
        AnthropicBackendConfigResponse
    ),
}

# Union types for request bodies
CreateConfigRequest = Union[
    DummyBackendConfigCreate,
    OllamaBackendConfigCreate,
    OpenAIBackendConfigCreate,
    DeepSeekBackendConfigCreate,
    GeminiBackendConfigCreate,
    GrokBackendConfigCreate,
    AnthropicBackendConfigCreate
]

UpdateConfigRequest = Union[
    DummyBackendConfigUpdate,
    OllamaBackendConfigUpdate,
    OpenAIBackendConfigUpdate,
    DeepSeekBackendConfigUpdate,
    GeminiBackendConfigUpdate,
    GrokBackendConfigUpdate,
    AnthropicBackendConfigUpdate
]

ConfigResponse = Union[
    DummyBackendConfigResponse,
    OllamaBackendConfigResponse,
    OpenAIBackendConfigResponse,
    DeepSeekBackendConfigResponse,
    GeminiBackendConfigResponse,
    GrokBackendConfigResponse,
    AnthropicBackendConfigResponse
]


async def _get_backend_with_access(
    backend_id: UUID, 
    current_user: CurrentUser, 
    db: Session
) -> InferenceBackend:
    """Get backend and validate user has access to it."""
    backend = db.query(InferenceBackend).filter(InferenceBackend.id == backend_id).first()
    if not backend:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference backend not found")
    
    await require_organization_access(str(backend.organization_id), current_user, db)
    return backend


def _get_config_classes(backend_type: BackendType) -> Tuple[Type, Type, Type, Type]:
    """Get the configuration classes for a backend type."""
    if backend_type not in CONFIG_REGISTRY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported backend type: {backend_type}"
        )
    return CONFIG_REGISTRY[backend_type]


@router.get("/{backend_id}/config", response_model=ConfigResponse)
async def get_config(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get backend configuration"""
    backend = await _get_backend_with_access(backend_id, current_user, db)
    model_class, _, _, _ = _get_config_classes(backend.backend_type)
    
    config = db.query(model_class).filter(
        model_class.inference_backend_id == backend_id
    ).first()
    
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Configuration not found")
    
    return config


@router.post("/{backend_id}/config", response_model=ConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_config(
    backend_id: UUID,
    config_data: dict,  # Accept raw dict to avoid Union validation issues
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create backend configuration"""
    backend = await _get_backend_with_access(backend_id, current_user, db)
    model_class, create_schema, _, _ = _get_config_classes(backend.backend_type)
    
    # Check if config already exists
    existing_config = db.query(model_class).filter(
        model_class.inference_backend_id == backend_id
    ).first()
    if existing_config:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, 
            detail="Configuration already exists"
        )
    
    # Add the backend_id to the config data and validate
    config_data['inference_backend_id'] = backend_id
    validated_config = create_schema(**config_data)
    
    # Create new configuration
    config = model_class(
        **validated_config.model_dump()
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    
    return config


@router.put("/{backend_id}/config", response_model=ConfigResponse)
async def update_config(
    backend_id: UUID,
    config_data: UpdateConfigRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update backend configuration"""
    backend = await _get_backend_with_access(backend_id, current_user, db)
    model_class, _, _, _ = _get_config_classes(backend.backend_type)
    
    config = db.query(model_class).filter(
        model_class.inference_backend_id == backend_id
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


@router.delete("/{backend_id}/config", status_code=status.HTTP_204_NO_CONTENT)
async def delete_config(
    backend_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete backend configuration"""
    backend = await _get_backend_with_access(backend_id, current_user, db)
    model_class, _, _, _ = _get_config_classes(backend.backend_type)
    
    config = db.query(model_class).filter(
        model_class.inference_backend_id == backend_id
    ).first()
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Configuration not found")
    
    db.delete(config)
    db.commit()
