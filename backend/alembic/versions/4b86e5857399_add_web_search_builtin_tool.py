"""add_web_search_builtin_tool

Revision ID: 4b86e5857399
Revises: 191a1822265c
Create Date: 2025-08-04 16:11:54.754998

"""
from typing import Sequence, Union
import uuid
import json

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision: str = '4b86e5857399'
down_revision: Union[str, Sequence[str], None] = '191a1822265c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Import the WebSearchTool to get schema definitions
    import sys
    import os
    
    # Add the backend directory to the Python path
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if backend_dir not in sys.path:
        sys.path.append(backend_dir)
    
    from finalboss.builtin_tools.web_search import WebSearchTool
    
    # Get database connection
    connection = op.get_bind()
    
    # Generate UUIDs for the tool and built-in tool
    tool_id = str(uuid.uuid4())
    builtin_tool_id = str(uuid.uuid4())
    
    # Define the tool data
    tool_data = {
        'id': tool_id,
        'organization_id': None,  # Global tool
        'name': 'Web Search',
        'slug': 'web-search',
        'description': 'Search the web using multiple search engines (DuckDuckGo, Google, Bing, etc.) with support for text, images, videos, news, and books',
        'version': '1.0.0',
        'tool_type': 'BUILT_IN',
        'category': 'INTEGRATION',
        'status': 'ACTIVE',
        'author': 'Final Boss Platform',
        'documentation_url': None,
        'source_url': None,
        'tags': '["search", "web", "ddgs", "duckduckgo", "google", "bing", "images", "videos", "news", "books", "integration"]',
        'input_schema': json.dumps(WebSearchTool.get_input_schema()),
        'output_schema': json.dumps(WebSearchTool.get_output_schema()),
        'config_schema': json.dumps(WebSearchTool.get_config_schema()),
        'default_config': json.dumps({
            "timeout": WebSearchTool.DEFAULT_TIMEOUT,
            "max_results": WebSearchTool.DEFAULT_MAX_RESULTS,
            "region": WebSearchTool.DEFAULT_REGION,
            "safesearch": WebSearchTool.DEFAULT_SAFESEARCH,
            "backend": WebSearchTool.DEFAULT_BACKEND,
            "search_type": WebSearchTool.DEFAULT_SEARCH_TYPE,
            "verify_ssl": True
        }),
        'requires_auth': False,
        'is_async': True,
        'supports_streaming': False,
        'max_requests_per_minute': 30,  # Lower than web fetch due to search provider limits
        'max_concurrent_requests': 3,
        'timeout_seconds': 10,
        'estimated_cost_per_use': 0,
        'total_uses': 0,
        'successful_uses': 0,
        'failed_uses': 0,
        'average_execution_time_ms': None,
        'is_enabled': True,
        'is_public': True,
        'last_used_at': None
    }
    
    # Define the built-in tool data
    builtin_tool_data = {
        'id': builtin_tool_id,
        'tool_id': tool_id,
        'implementation_class': 'WebSearchTool',
        'module_path': 'finalboss.builtin_tools.web_search',
        'supports_parallel_execution': True,
        'requires_sandbox': False,
        'memory_limit_mb': None,
        'cpu_limit_percent': None,
        'is_core': True,
        'auto_update': True
    }
    
    # Check if the tool already exists
    result = connection.execute(
        sa.text("SELECT id FROM tools WHERE slug = 'web-search'")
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
                    :average_execution_time_ms, :is_enabled, :is_public, NOW(), NOW(), :last_used_at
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
                    NOW(), NOW()
                )
            """),
            builtin_tool_data
        )
        
        print(f"✅ Web Search tool created with ID: {tool_id}")
    else:
        print("✅ Web Search tool already exists, skipping creation")


def downgrade() -> None:
    """Downgrade schema."""
    # Get database connection
    connection = op.get_bind()
    
    # Remove the built-in tool first (due to foreign key constraint)
    connection.execute(
        sa.text("""
            DELETE FROM builtin_tools 
            WHERE tool_id IN (SELECT id FROM tools WHERE slug = 'web-search')
        """)
    )
    
    # Remove the tool
    connection.execute(
        sa.text("DELETE FROM tools WHERE slug = 'web-search'")
    )
    
    print("✅ Web Search tool removed")
