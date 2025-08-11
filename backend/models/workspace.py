"""Database models for file workspace system."""

from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from database import Base


class Workspace(Base):
    """Database model for file workspaces."""
    
    __tablename__ = "workspaces"
    
    # Primary identification
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    
    # File system properties
    root_path = Column(String(1024), nullable=False)
    project_type = Column(String(50))  # python, javascript, mixed, etc.
    
    # Scanning and indexing
    last_scan = Column(DateTime(timezone=True))
    scan_patterns = Column(JSON, default=lambda: ["**/*"])
    ignore_patterns = Column(JSON, default=lambda: [".git/**", "__pycache__/**", "node_modules/**"])
    
    # Access control
    read_only = Column(Boolean, default=False)
    
    # Organization and project association
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(String(255))
    
    # Relationships
    organization = relationship("Organization", back_populates="workspaces")
    project = relationship("Project", back_populates="workspaces")
    workspace_files = relationship("WorkspaceFile", back_populates="workspace", cascade="all, delete-orphan")
    workspace_access = relationship("WorkspaceAccess", back_populates="workspace", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Workspace(id={self.id}, name='{self.name}', root_path='{self.root_path}')>"


class WorkspaceFile(Base):
    """Database model for files within workspaces."""
    
    __tablename__ = "workspace_files"
    
    # Primary identification
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # File system properties
    name = Column(String(255), nullable=False)
    path = Column(String(2048), nullable=False, index=True)
    parent_path = Column(String(2048))
    is_directory = Column(Boolean, default=False)
    
    # File metadata
    size = Column(Integer, default=0)
    mime_type = Column(String(100))
    encoding = Column(String(50), default="utf-8")
    content_hash = Column(String(64))  # SHA-256 hash
    
    # File system timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    modified_at = Column(DateTime(timezone=True), server_default=func.now())
    accessed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Content analysis results
    language = Column(String(50))
    line_count = Column(Integer, default=0)
    is_binary = Column(Boolean, default=False)
    
    # File-specific analysis (stored as JSON)
    analysis_data = Column(JSON)  # Stores parsed imports, classes, functions, etc.
    
    # Relationships
    workspace = relationship("Workspace", back_populates="workspace_files")
    
    def __repr__(self):
        return f"<WorkspaceFile(id={self.id}, name='{self.name}', path='{self.path}')>"


class WorkspaceAccess(Base):
    """Database model for workspace access control."""
    
    __tablename__ = "workspace_access"
    
    # Primary identification
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    
    # Access permissions
    can_read = Column(Boolean, default=True)
    can_write = Column(Boolean, default=False)
    can_execute = Column(Boolean, default=False)
    can_admin = Column(Boolean, default=False)
    
    # Metadata
    granted_at = Column(DateTime(timezone=True), server_default=func.now())
    granted_by = Column(String(255))
    
    # Relationships
    workspace = relationship("Workspace", back_populates="workspace_access")
    agent = relationship("Agent", back_populates="workspace_access")
    
    def __repr__(self):
        return f"<WorkspaceAccess(workspace_id={self.workspace_id}, agent_id={self.agent_id})>"