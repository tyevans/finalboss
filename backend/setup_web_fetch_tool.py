#!/usr/bin/env python3
"""
Script to create and register the Web Fetch built-in tool.
This tool allows agents to fetch content from web URLs via HTTP GET requests.
"""

import sys
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import Base
from models.tool import Tool, ToolType, ToolCategory, ToolStatus, BuiltInTool
from config import settings
from finalboss.builtin_tools.web_fetch import WebFetchTool

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_web_fetch_tool():
    """Create and register the Web Fetch built-in tool"""
    logger.info("Creating Web Fetch built-in tool...")
    
    # Create engine and session
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Check if the tool already exists
        existing_tool = db.query(Tool).filter(Tool.slug == "web-fetch").first()
        if existing_tool:
            logger.info("✅ Web Fetch tool already exists in database")
            logger.info(f"Tool ID: {existing_tool.id}")
            return existing_tool
        
        # Create the base tool
        tool = Tool(
            name="Web Fetch",
            slug="web-fetch",
            description="Fetch content from web URLs using HTTP GET requests. Supports text and binary content with configurable timeouts and size limits.",
            version="1.0.0",
            tool_type=ToolType.BUILT_IN,
            category=ToolCategory.INTEGRATION,
            status=ToolStatus.ACTIVE,
            author="Final Boss Platform",
            documentation_url=None,
            source_url=None,
            tags=["web", "fetch", "http", "get", "url", "content", "integration"],
            input_schema=WebFetchTool.get_input_schema(),
            output_schema=WebFetchTool.get_output_schema(),
            config_schema=WebFetchTool.get_config_schema(),
            default_config={
                "timeout": WebFetchTool.DEFAULT_TIMEOUT,
                "max_size": WebFetchTool.DEFAULT_MAX_SIZE,
                "user_agent": WebFetchTool.DEFAULT_USER_AGENT,
                "allow_redirects": True
            },
            requires_auth=False,
            is_async=True,
            supports_streaming=False,
            max_requests_per_minute=60,  # Rate limit: 60 requests per minute
            max_concurrent_requests=5,   # Max 5 concurrent requests
            timeout_seconds=30,
            estimated_cost_per_use=0,    # Free to use
            is_enabled=True,
            is_public=True,              # Available to all organizations
            organization_id=None         # Global tool
        )
        
        db.add(tool)
        db.flush()  # Get the tool ID
        
        # Create the built-in tool details
        builtin_tool = BuiltInTool(
            tool_id=tool.id,
            implementation_class="WebFetchTool",
            module_path="finalboss.builtin_tools.web_fetch",
            supports_parallel_execution=True,
            requires_sandbox=False,
            memory_limit_mb=None,
            cpu_limit_percent=None,
            is_core=True,  # This is a core system tool
            auto_update=True
        )
        
        db.add(builtin_tool)
        db.commit()
        db.refresh(tool)
        
        logger.info("✅ Web Fetch tool created successfully")
        logger.info(f"Tool ID: {tool.id}")
        logger.info(f"Tool Name: {tool.name}")
        logger.info(f"Tool Slug: {tool.slug}")
        logger.info(f"Tool Type: {tool.tool_type}")
        logger.info(f"Tool Category: {tool.category}")
        logger.info(f"Built-in Tool ID: {builtin_tool.id}")
        
        return tool
        
    except Exception as e:
        logger.error(f"❌ Failed to create Web Fetch tool: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def verify_tool_creation():
    """Verify that the tool was created successfully"""
    logger.info("Verifying Web Fetch tool creation...")
    
    # Create engine and session
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Find the tool
        tool = db.query(Tool).filter(Tool.slug == "web-fetch").first()
        if not tool:
            logger.error("❌ Web Fetch tool not found in database")
            return False
        
        # Find the built-in tool details
        builtin_tool = db.query(BuiltInTool).filter(BuiltInTool.tool_id == tool.id).first()
        if not builtin_tool:
            logger.error("❌ Web Fetch built-in tool details not found")
            return False
        
        logger.info("✅ Web Fetch tool verification successful")
        logger.info(f"Tool: {tool.name} (ID: {tool.id})")
        logger.info(f"Built-in implementation: {builtin_tool.implementation_class}")
        logger.info(f"Module path: {builtin_tool.module_path}")
        logger.info(f"Schema validation:")
        logger.info(f"  - Input schema: {'✅' if tool.input_schema else '❌'}")
        logger.info(f"  - Output schema: {'✅' if tool.output_schema else '❌'}")
        logger.info(f"  - Config schema: {'✅' if tool.config_schema else '❌'}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error verifying tool creation: {e}")
        return False
    finally:
        db.close()


def main():
    """Main function to create the Web Fetch tool"""
    logger.info("=== Web Fetch Tool Setup ===")
    
    try:
        # Create the tool
        tool = create_web_fetch_tool()
        
        # Verify creation
        verification_success = verify_tool_creation()
        
        if verification_success:
            logger.info("✅ Web Fetch tool setup completed successfully")
            logger.info("\nNext steps:")
            logger.info("1. The tool is now available in the system")
            logger.info("2. You can assign it to agents or projects via the API")
            logger.info("3. Test the tool using the tool execution endpoint")
            logger.info("\nExample API usage:")
            logger.info('POST /api/tool-execution/execute')
            logger.info('{"tool_id": "' + str(tool.id) + '", "parameters": {"url": "https://example.com"}}')
        else:
            logger.error("❌ Web Fetch tool setup failed verification")
            sys.exit(1)
        
    except Exception as e:
        logger.error(f"❌ Web Fetch tool setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
