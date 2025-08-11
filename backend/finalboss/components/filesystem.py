"""File system components for ECS-based file workspace."""

import os
import mimetypes
from typing import Optional, Dict, List, Any, Set
from pathlib import Path
from datetime import datetime
from uuid import UUID, uuid4
from pydantic import Field

from ..core.component import Component


class FileInodeComponent(Component):
    """Base component representing a file system inode (file or directory)."""
    
    # Core inode properties
    inode_id: UUID = Field(default_factory=uuid4)
    name: str
    path: str
    parent_path: Optional[str] = None
    
    # File system properties
    is_directory: bool = False
    size: int = 0
    mime_type: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    modified_at: datetime = Field(default_factory=datetime.utcnow)
    accessed_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Permissions and metadata
    permissions: str = "644"  # Unix-style permissions
    owner: Optional[str] = None
    group: Optional[str] = None
    
    # Content hash for integrity checking
    content_hash: Optional[str] = None
    encoding: str = "utf-8"
    
    # ECS relationships
    children: Set[UUID] = Field(default_factory=set)
    workspace_id: Optional[UUID] = None
    
    @classmethod
    def from_path(cls, file_path: str, workspace_id: Optional[UUID] = None) -> "FileInodeComponent":
        """Create an inode component from a file system path."""
        path_obj = Path(file_path)
        
        # Get file stats if it exists
        size = 0
        mime_type = None
        is_dir = False
        
        if path_obj.exists():
            stat = path_obj.stat()
            size = stat.st_size
            is_dir = path_obj.is_dir()
            
            if not is_dir:
                mime_type, _ = mimetypes.guess_type(str(path_obj))
        
        return cls(
            name=path_obj.name,
            path=str(path_obj.absolute()),
            parent_path=str(path_obj.parent) if path_obj.parent != path_obj else None,
            is_directory=is_dir,
            size=size,
            mime_type=mime_type,
            workspace_id=workspace_id
        )
    
    def add_child(self, child_inode_id: UUID) -> None:
        """Add a child inode to this directory."""
        if self.is_directory:
            self.children.add(child_inode_id)
    
    def remove_child(self, child_inode_id: UUID) -> None:
        """Remove a child inode from this directory."""
        self.children.discard(child_inode_id)
    
    def get_extension(self) -> Optional[str]:
        """Get the file extension."""
        return Path(self.name).suffix.lower() if not self.is_directory else None


class FileContentComponent(Component):
    """Component containing actual file content."""
    
    content: str = ""
    binary_content: Optional[bytes] = None
    is_binary: bool = False
    line_count: int = 0
    
    # Content analysis
    language: Optional[str] = None  # Programming language detected
    content_type: str = "text"  # text, binary, image, etc.
    
    def set_content(self, content: str) -> None:
        """Set text content and update metadata."""
        self.content = content
        self.is_binary = False
        self.binary_content = None
        self.line_count = len(content.splitlines()) if content else 0
    
    def set_binary_content(self, content: bytes) -> None:
        """Set binary content and update metadata."""
        self.binary_content = content
        self.is_binary = True
        self.content = ""
        self.line_count = 0
        self.content_type = "binary"
    
    def get_size(self) -> int:
        """Get content size in bytes."""
        if self.is_binary and self.binary_content:
            return len(self.binary_content)
        return len(self.content.encode('utf-8')) if self.content else 0


class PythonFileComponent(Component):
    """Component for Python-specific file properties."""
    
    # Python-specific metadata
    imports: List[str] = Field(default_factory=list)
    classes: List[str] = Field(default_factory=list)
    functions: List[str] = Field(default_factory=list)
    
    # Code quality
    has_docstring: bool = False
    has_tests: bool = False
    complexity_score: Optional[int] = None
    
    # Python version compatibility
    min_python_version: Optional[str] = None
    syntax_errors: List[str] = Field(default_factory=list)
    
    def add_import(self, import_name: str) -> None:
        """Add an import to the list."""
        if import_name not in self.imports:
            self.imports.append(import_name)
    
    def add_class(self, class_name: str) -> None:
        """Add a class to the list."""
        if class_name not in self.classes:
            self.classes.append(class_name)
    
    def add_function(self, function_name: str) -> None:
        """Add a function to the list."""
        if function_name not in self.functions:
            self.functions.append(function_name)


class CSSFileComponent(Component):
    """Component for CSS-specific file properties."""
    
    # CSS-specific metadata
    selectors: List[str] = Field(default_factory=list)
    properties: List[str] = Field(default_factory=list)
    media_queries: List[str] = Field(default_factory=list)
    
    # CSS organization
    imports: List[str] = Field(default_factory=list)
    variables: List[str] = Field(default_factory=list)
    
    # Code quality
    has_vendor_prefixes: bool = False
    uses_grid: bool = False
    uses_flexbox: bool = False
    
    def add_selector(self, selector: str) -> None:
        """Add a CSS selector to the list."""
        if selector not in self.selectors:
            self.selectors.append(selector)


class MarkdownFileComponent(Component):
    """Component for Markdown-specific file properties."""
    
    # Markdown structure
    headings: List[Dict[str, Any]] = Field(default_factory=list)
    links: List[str] = Field(default_factory=list)
    images: List[str] = Field(default_factory=list)
    
    # Content organization
    table_of_contents: List[str] = Field(default_factory=list)
    word_count: int = 0
    
    # Markdown features
    has_code_blocks: bool = False
    has_tables: bool = False
    has_math: bool = False
    
    def add_heading(self, level: int, text: str) -> None:
        """Add a heading to the structure."""
        self.headings.append({"level": level, "text": text})


class JavaScriptFileComponent(Component):
    """Component for JavaScript/JSX-specific file properties."""
    
    # JavaScript-specific metadata
    imports: List[str] = Field(default_factory=list)
    exports: List[str] = Field(default_factory=list)
    functions: List[str] = Field(default_factory=list)
    classes: List[str] = Field(default_factory=list)
    
    # React/JSX specific
    is_jsx: bool = False
    components: List[str] = Field(default_factory=list)
    hooks_used: List[str] = Field(default_factory=list)
    
    # Modern JavaScript features
    uses_async_await: bool = False
    uses_destructuring: bool = False
    uses_arrow_functions: bool = False
    es_version: Optional[str] = None


class WorkspaceComponent(Component):
    """Component for managing file workspaces."""
    
    # Workspace identification
    workspace_id: UUID = Field(default_factory=uuid4)
    name: str
    description: str = ""
    
    # Workspace structure
    root_path: str
    root_inode_id: Optional[UUID] = None
    
    # Discovery and indexing
    indexed_files: Set[UUID] = Field(default_factory=set)
    last_scan: Optional[datetime] = None
    scan_patterns: List[str] = Field(default_factory=lambda: ["**/*"])
    ignore_patterns: List[str] = Field(default_factory=lambda: [".git/**", "__pycache__/**", "node_modules/**"])
    
    # Workspace metadata
    project_type: Optional[str] = None  # python, javascript, mixed, etc.
    languages: Set[str] = Field(default_factory=set)
    
    # Agent access control
    accessible_by: Set[UUID] = Field(default_factory=set)  # Agent entity IDs
    read_only: bool = False
    
    def add_file(self, inode_id: UUID) -> None:
        """Add a file inode to the workspace index."""
        self.indexed_files.add(inode_id)
    
    def remove_file(self, inode_id: UUID) -> None:
        """Remove a file inode from the workspace index."""
        self.indexed_files.discard(inode_id)
    
    def grant_access(self, agent_id: UUID) -> None:
        """Grant workspace access to an agent."""
        self.accessible_by.add(agent_id)
    
    def revoke_access(self, agent_id: UUID) -> None:
        """Revoke workspace access from an agent."""
        self.accessible_by.discard(agent_id)
    
    def has_access(self, agent_id: UUID) -> bool:
        """Check if an agent has access to this workspace."""
        return agent_id in self.accessible_by


class FileWatchComponent(Component):
    """Component for file system watching and change detection."""
    
    # Watch configuration
    watch_enabled: bool = True
    watch_recursive: bool = True
    watch_patterns: List[str] = Field(default_factory=lambda: ["**/*"])
    
    # Change tracking
    last_modified: Optional[datetime] = None
    change_count: int = 0
    
    # Event handling
    notify_on_create: bool = True
    notify_on_modify: bool = True
    notify_on_delete: bool = True
    notify_on_move: bool = True
    
    def record_change(self, change_type: str) -> None:
        """Record a file system change."""
        self.last_modified = datetime.utcnow()
        self.change_count += 1