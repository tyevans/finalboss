"""File system management system for ECS workspace."""

import os
import hashlib
import ast
import re
from typing import Optional, List, Dict, Set, Any
from pathlib import Path
from datetime import datetime
from uuid import UUID

from ..core.system import System
from ..core.entity import Entity
from ..core.world import World
from ..components.filesystem import (
    FileInodeComponent, FileContentComponent, WorkspaceComponent,
    PythonFileComponent, CSSFileComponent, MarkdownFileComponent,
    JavaScriptFileComponent, FileWatchComponent
)


class FileSystemManager(System):
    """System for managing file workspaces and file operations."""
    
    def __init__(self, world: World):
        super().__init__(world)
        self._file_analyzers = {
            '.py': self._analyze_python_file,
            '.css': self._analyze_css_file,
            '.md': self._analyze_markdown_file,
            '.js': self._analyze_javascript_file,
            '.jsx': self._analyze_javascript_file,
            '.ts': self._analyze_javascript_file,
            '.tsx': self._analyze_javascript_file,
        }
    
    def create_workspace(self, name: str, root_path: str, description: str = "") -> Entity:
        """Create a new file workspace entity."""
        entity = self.world.entity_manager.create_entity()
        
        workspace = WorkspaceComponent(
            name=name,
            root_path=os.path.abspath(root_path),
            description=description
        )
        
        self.world.add_component(entity, workspace)
        return entity
    
    def scan_workspace(self, workspace_entity: Entity, force_rescan: bool = False) -> Dict[str, Any]:
        """Scan a workspace and create file entities for all discovered files."""
        workspace = self.world.get_component(workspace_entity, WorkspaceComponent)
        if not workspace:
            raise ValueError("Entity is not a workspace")
        
        # Check if we need to scan
        if not force_rescan and workspace.last_scan:
            time_since_scan = datetime.utcnow() - workspace.last_scan
            if time_since_scan.seconds < 300:  # Don't scan more than once per 5 minutes
                return {"skipped": True, "reason": "Recent scan"}
        
        root_path = Path(workspace.root_path)
        if not root_path.exists():
            raise ValueError(f"Workspace root path does not exist: {workspace.root_path}")
        
        # Clear previous file entities if force rescan
        if force_rescan:
            self._cleanup_workspace_files(workspace_entity, workspace)
        
        # Scan directory structure
        scan_results = {
            "files_discovered": 0,
            "directories_discovered": 0,
            "files_analyzed": 0,
            "errors": []
        }
        
        try:
            # Create root directory entity
            root_entity = self._create_file_entity(str(root_path), workspace.workspace_id, is_root=True)
            workspace.root_inode_id = self.world.get_component(root_entity, FileInodeComponent).inode_id
            
            # Recursively scan all files
            self._scan_directory_recursive(root_path, workspace, scan_results)
            
            workspace.last_scan = datetime.utcnow()
            
        except Exception as e:
            scan_results["errors"].append(f"Scan failed: {str(e)}")
        
        return scan_results
    
    def _scan_directory_recursive(self, directory: Path, workspace: WorkspaceComponent, scan_results: Dict[str, Any]) -> None:
        """Recursively scan a directory and create file entities."""
        try:
            for item in directory.iterdir():
                # Check ignore patterns
                if self._should_ignore_path(str(item), workspace.ignore_patterns):
                    continue
                
                if item.is_dir():
                    scan_results["directories_discovered"] += 1
                    dir_entity = self._create_file_entity(str(item), workspace.workspace_id)
                    workspace.add_file(self.world.get_component(dir_entity, FileInodeComponent).inode_id)
                    
                    # Recursively scan subdirectory
                    self._scan_directory_recursive(item, workspace, scan_results)
                
                elif item.is_file():
                    scan_results["files_discovered"] += 1
                    file_entity = self._create_file_entity(str(item), workspace.workspace_id)
                    file_inode = self.world.get_component(file_entity, FileInodeComponent)
                    workspace.add_file(file_inode.inode_id)
                    
                    # Analyze file content if it's a text file
                    if self._is_text_file(item):
                        try:
                            self._analyze_file_content(file_entity, item)
                            scan_results["files_analyzed"] += 1
                        except Exception as e:
                            scan_results["errors"].append(f"Failed to analyze {item}: {str(e)}")
        
        except PermissionError as e:
            scan_results["errors"].append(f"Permission denied: {str(e)}")
        except Exception as e:
            scan_results["errors"].append(f"Error scanning directory {directory}: {str(e)}")
    
    def _create_file_entity(self, file_path: str, workspace_id: UUID, is_root: bool = False) -> Entity:
        """Create a new file entity with basic components."""
        entity = self.world.entity_manager.create_entity()
        
        # Create base inode component
        inode = FileInodeComponent.from_path(file_path, workspace_id)
        self.world.add_component(entity, inode)
        
        # Add content component for files
        if not inode.is_directory:
            content = FileContentComponent()
            self.world.add_component(entity, content)
        
        # Add watch component if enabled
        watch = FileWatchComponent()
        self.world.add_component(entity, watch)
        
        return entity
    
    def _analyze_file_content(self, file_entity: Entity, file_path: Path) -> None:
        """Analyze file content and add appropriate components."""
        inode = self.world.get_component(file_entity, FileInodeComponent)
        content_comp = self.world.get_component(file_entity, FileContentComponent)
        
        if not inode or not content_comp:
            return
        
        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            content_comp.set_content(content)
            
            # Calculate content hash
            inode.content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
            
            # Analyze based on file extension
            extension = inode.get_extension()
            if extension and extension in self._file_analyzers:
                self._file_analyzers[extension](file_entity, content)
        
        except Exception as e:
            # For binary files or read errors, mark as binary
            try:
                with open(file_path, 'rb') as f:
                    binary_content = f.read()
                content_comp.set_binary_content(binary_content)
                inode.content_hash = hashlib.sha256(binary_content).hexdigest()
            except Exception:
                pass  # Skip files we can't read
    
    def _analyze_python_file(self, file_entity: Entity, content: str) -> None:
        """Analyze Python file and add Python-specific components."""
        python_comp = PythonFileComponent()
        
        try:
            # Parse the AST to extract information
            tree = ast.parse(content)
            
            # Extract imports, classes, and functions
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        python_comp.add_import(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        python_comp.add_import(f"{module}.{alias.name}" if module else alias.name)
                elif isinstance(node, ast.ClassDef):
                    python_comp.add_class(node.name)
                elif isinstance(node, ast.FunctionDef):
                    python_comp.add_function(node.name)
            
            # Check for docstring
            if (tree.body and isinstance(tree.body[0], ast.Expr) and 
                isinstance(tree.body[0].value, ast.Constant) and 
                isinstance(tree.body[0].value.value, str)):
                python_comp.has_docstring = True
            
            # Check for test functions
            python_comp.has_tests = any(
                func.startswith('test_') for func in python_comp.functions
            )
        
        except SyntaxError:
            python_comp.syntax_errors.append("Invalid Python syntax")
        except Exception as e:
            python_comp.syntax_errors.append(f"Parse error: {str(e)}")
        
        content_comp = self.world.get_component(file_entity, FileContentComponent)
        if content_comp:
            content_comp.language = "python"
        
        self.world.add_component(file_entity, python_comp)
    
    def _analyze_css_file(self, file_entity: Entity, content: str) -> None:
        """Analyze CSS file and add CSS-specific components."""
        css_comp = CSSFileComponent()
        
        # Extract CSS selectors
        selector_pattern = r'([^{}]+)\s*{'
        selectors = re.findall(selector_pattern, content)
        for selector in selectors:
            css_comp.add_selector(selector.strip())
        
        # Check for CSS features
        css_comp.uses_grid = 'display: grid' in content or 'grid-template' in content
        css_comp.uses_flexbox = 'display: flex' in content or 'flex-' in content
        css_comp.has_vendor_prefixes = any(prefix in content for prefix in ['-webkit-', '-moz-', '-ms-'])
        
        # Extract imports
        import_pattern = r'@import\s+["\']([^"\']+)["\']'
        imports = re.findall(import_pattern, content)
        css_comp.imports.extend(imports)
        
        # Extract CSS variables
        var_pattern = r'--([^:;]+)'
        variables = re.findall(var_pattern, content)
        css_comp.variables.extend(variables)
        
        content_comp = self.world.get_component(file_entity, FileContentComponent)
        if content_comp:
            content_comp.language = "css"
        
        self.world.add_component(file_entity, css_comp)
    
    def _analyze_markdown_file(self, file_entity: Entity, content: str) -> None:
        """Analyze Markdown file and add Markdown-specific components."""
        md_comp = MarkdownFileComponent()
        
        # Extract headings
        heading_pattern = r'^(#{1,6})\s+(.+)$'
        for match in re.finditer(heading_pattern, content, re.MULTILINE):
            level = len(match.group(1))
            text = match.group(2).strip()
            md_comp.add_heading(level, text)
        
        # Extract links
        link_pattern = r'\[([^\]]+)\]\(([^)]+)\)'
        links = re.findall(link_pattern, content)
        md_comp.links.extend([link[1] for link in links])
        
        # Extract images
        image_pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
        images = re.findall(image_pattern, content)
        md_comp.images.extend([img[1] for img in images])
        
        # Check for features
        md_comp.has_code_blocks = '```' in content
        md_comp.has_tables = '|' in content and re.search(r'\|.+\|', content)
        md_comp.has_math = '$' in content or '$$' in content
        
        # Count words
        words = re.findall(r'\b\w+\b', content)
        md_comp.word_count = len(words)
        
        content_comp = self.world.get_component(file_entity, FileContentComponent)
        if content_comp:
            content_comp.language = "markdown"
        
        self.world.add_component(file_entity, md_comp)
    
    def _analyze_javascript_file(self, file_entity: Entity, content: str) -> None:
        """Analyze JavaScript/TypeScript file and add JS-specific components."""
        js_comp = JavaScriptFileComponent()
        
        # Determine if it's JSX
        inode = self.world.get_component(file_entity, FileInodeComponent)
        if inode:
            extension = inode.get_extension()
            js_comp.is_jsx = extension in ['.jsx', '.tsx']
        
        # Extract imports/exports
        import_pattern = r'import\s+.*?\s+from\s+["\']([^"\']+)["\']'
        imports = re.findall(import_pattern, content)
        js_comp.imports.extend(imports)
        
        export_pattern = r'export\s+(?:default\s+)?(?:function|class|const|let|var)\s+([a-zA-Z_$][a-zA-Z0-9_$]*)'
        exports = re.findall(export_pattern, content)
        js_comp.exports.extend(exports)
        
        # Extract function declarations
        func_pattern = r'function\s+([a-zA-Z_$][a-zA-Z0-9_$]*)'
        functions = re.findall(func_pattern, content)
        js_comp.functions.extend(functions)
        
        # Extract class declarations
        class_pattern = r'class\s+([a-zA-Z_$][a-zA-Z0-9_$]*)'
        classes = re.findall(class_pattern, content)
        js_comp.classes.extend(classes)
        
        # Check for modern JavaScript features
        js_comp.uses_async_await = 'async' in content and 'await' in content
        js_comp.uses_destructuring = re.search(r'{[^}]+}\s*=', content) is not None
        js_comp.uses_arrow_functions = '=>' in content
        
        # React-specific analysis for JSX files
        if js_comp.is_jsx:
            # Extract React components
            component_pattern = r'(?:function|const)\s+([A-Z][a-zA-Z0-9_$]*)'
            components = re.findall(component_pattern, content)
            js_comp.components.extend(components)
            
            # Extract React hooks usage
            hooks = ['useState', 'useEffect', 'useContext', 'useReducer', 'useMemo', 'useCallback']
            for hook in hooks:
                if hook in content:
                    js_comp.hooks_used.append(hook)
        
        content_comp = self.world.get_component(file_entity, FileContentComponent)
        if content_comp:
            if inode and inode.get_extension() in ['.ts', '.tsx']:
                content_comp.language = "typescript"
            else:
                content_comp.language = "javascript"
        
        self.world.add_component(file_entity, js_comp)
    
    def _is_text_file(self, file_path: Path) -> bool:
        """Check if a file is likely a text file."""
        text_extensions = {
            '.py', '.js', '.jsx', '.ts', '.tsx', '.css', '.html', '.htm',
            '.md', '.txt', '.json', '.yaml', '.yml', '.xml', '.sql',
            '.sh', '.bash', '.zsh', '.fish', '.ps1', '.bat', '.cmd',
            '.ini', '.cfg', '.conf', '.toml', '.env', '.gitignore'
        }
        
        extension = file_path.suffix.lower()
        return extension in text_extensions
    
    def _should_ignore_path(self, path: str, ignore_patterns: List[str]) -> bool:
        """Check if a path should be ignored based on patterns."""
        path_obj = Path(path)
        
        for pattern in ignore_patterns:
            if path_obj.match(pattern):
                return True
        
        return False
    
    def _cleanup_workspace_files(self, workspace_entity: Entity, workspace: WorkspaceComponent) -> None:
        """Remove all file entities associated with a workspace."""
        # Find all file entities in this workspace
        file_entities = []
        for entity in self.world.entity_manager.get_entities_with_components(FileInodeComponent):
            inode = self.world.get_component(entity, FileInodeComponent)
            if inode and inode.workspace_id == workspace.workspace_id:
                file_entities.append(entity)
        
        # Destroy file entities
        for entity in file_entities:
            self.world.entity_manager.destroy_entity(entity)
        
        # Clear workspace file index
        workspace.indexed_files.clear()
        workspace.root_inode_id = None
    
    def get_workspace_files(self, workspace_entity: Entity, file_type: Optional[str] = None) -> List[Entity]:
        """Get all file entities in a workspace, optionally filtered by type."""
        workspace = self.world.get_component(workspace_entity, WorkspaceComponent)
        if not workspace:
            return []
        
        files = []
        for entity in self.world.entity_manager.get_entities_with_components(FileInodeComponent):
            inode = self.world.get_component(entity, FileInodeComponent)
            if inode and inode.workspace_id == workspace.workspace_id:
                if file_type is None:
                    files.append(entity)
                else:
                    extension = inode.get_extension()
                    if extension == file_type:
                        files.append(entity)
        
        return files
    
    def update(self, delta_time: float) -> None:
        """Update file system state (check for changes, etc.)."""
        # This could be used for file watching and change detection
        # For now, we'll keep it simple
        pass