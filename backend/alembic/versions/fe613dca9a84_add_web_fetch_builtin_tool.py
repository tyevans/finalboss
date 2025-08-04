"""add_web_fetch_builtin_tool

Revision ID: fe613dca9a84
Revises: 161b426f81fe
Create Date: 2025-08-04 11:20:55.417550

"""
from typing import Sequence, Union
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision: str = 'fe613dca9a84'
down_revision: Union[str, Sequence[str], None] = '161b426f81fe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Import the WebFetchTool to get schema definitions
    import sys
    import os
    
    # Add the backend directory to the Python path
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if backend_dir not in sys.path:
        sys.path.append(backend_dir)
    
    from finalboss.builtin_tools.web_fetch import WebFetchTool
    
    # Get database connection
    connection = op.get_bind()
    
    # Generate UUIDs for the tool and built-in tool
    tool_id = str(uuid.uuid4())
    builtin_tool_id = str(uuid.uuid4())
    
    # Define the tool data
    tool_data = {
        'id': tool_id,
        'organization_id': None,  # Global tool
        'name': 'Web Fetch',
        'slug': 'web-fetch',
        'description': 'Fetch content from web URLs using HTTP GET requests. Supports text and binary content with configurable timeouts and size limits.',
        'version': '1.0.0',
        'tool_type': 'built_in',
        'category': 'integration',
        'status': 'active',
        'author': 'Final Boss Platform',
        'documentation_url': None,
        'source_url': None,
        'tags': '["web", "fetch", "http", "get", "url", "content", "integration"]',
        'input_schema': WebFetchTool.get_input_schema(),
        'output_schema': WebFetchTool.get_output_schema(),
        'config_schema': WebFetchTool.get_config_schema(),
        'default_config': {
            "timeout": WebFetchTool.DEFAULT_TIMEOUT,
            "max_size": WebFetchTool.DEFAULT_MAX_SIZE,
            "user_agent": WebFetchTool.DEFAULT_USER_AGENT,
            "allow_redirects": True
        },
        'requires_auth': False,
        'is_async': True,
        'supports_streaming': False,
        'max_requests_per_minute': 60,
        'max_concurrent_requests': 5,
        'timeout_seconds': 30,
        'estimated_cost_per_use': 0,
        'total_uses': 0,
        'successful_uses': 0,
        'failed_uses': 0,
        'average_execution_time_ms': None,
        'is_enabled': True,
        'is_public': True,
        'created_at': sa.func.now(),
        'updated_at': sa.func.now(),
        'last_used_at': None
    }
    
    # Define the built-in tool data
    builtin_tool_data = {
        'id': builtin_tool_id,
        'tool_id': tool_id,
        'implementation_class': 'WebFetchTool',
        'module_path': 'finalboss.builtin_tools.web_fetch',
        'supports_parallel_execution': True,
        'requires_sandbox': False,
        'memory_limit_mb': None,
        'cpu_limit_percent': None,
        'is_core': True,
        'auto_update': True,
        'created_at': sa.func.now(),
        'updated_at': sa.func.now()
    }
    
    # Check if the tool already exists
    result = connection.execute(
        sa.text("SELECT id FROM tools WHERE slug = 'web-fetch'")
    ).fetchone()
    
    if not result:
        # Insert the tool
        connection.execute(
            sa.text("""
                INSERT INTO tools (
                    id, organization_id, name, slug, description, version, tool_type, category, status,
                    author, documentation_url, source_url, tags, input_schema, output_schema, 
                    config_schema, default_config, requires_auth, is_async, supports_streaming,
                    max_requests_per_minute, max_concurrent_requests, timeout_seconds, 
                    estimated_cost_per_use, total_uses, successful_uses, failed_uses,
                    average_execution_time_ms, is_enabled, is_public, created_at, updated_at, last_used_at
                ) VALUES (
                    :id, :organization_id, :name, :slug, :description, :version, :tool_type, :category, :status,
                    :author, :documentation_url, :source_url, :tags, :input_schema, :output_schema,
                    :config_schema, :default_config, :requires_auth, :is_async, :supports_streaming,
                    :max_requests_per_minute, :max_concurrent_requests, :timeout_seconds,
                    :estimated_cost_per_use, :total_uses, :successful_uses, :failed_uses,
                    :average_execution_time_ms, :is_enabled, :is_public, :created_at, :updated_at, :last_used_at
                )
            """),
            tool_data
        )
        
        # Insert the built-in tool
        connection.execute(
            sa.text("""
                INSERT INTO builtin_tools (
                    id, tool_id, implementation_class, module_path, supports_parallel_execution,
                    requires_sandbox, memory_limit_mb, cpu_limit_percent, is_core, auto_update,
                    created_at, updated_at
                ) VALUES (
                    :id, :tool_id, :implementation_class, :module_path, :supports_parallel_execution,
                    :requires_sandbox, :memory_limit_mb, :cpu_limit_percent, :is_core, :auto_update,
                    :created_at, :updated_at
                )
            """),
            builtin_tool_data
        )
        
        print(f"✅ Web Fetch tool created with ID: {tool_id}")
    else:
        print("✅ Web Fetch tool already exists, skipping creation")


def downgrade() -> None:
    """Downgrade schema."""
    # Get database connection
    connection = op.get_bind()
    
    # Remove the built-in tool first (due to foreign key constraint)
    connection.execute(
        sa.text("""
            DELETE FROM builtin_tools 
            WHERE tool_id IN (SELECT id FROM tools WHERE slug = 'web-fetch')
        """)
    )
    
    # Remove the tool
    connection.execute(
        sa.text("DELETE FROM tools WHERE slug = 'web-fetch'")
    )
    
    print("✅ Web Fetch tool removed")
