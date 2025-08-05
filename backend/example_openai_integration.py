#!/usr/bin/env python3
"""
Example script showing how to use the OpenAI backend for agent queries.
"""

import asyncio
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import structlog
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import get_db
from models.agent import Agent
from models.organization import Organization 
from models.user import User
from models.inference_backend import InferenceBackend, BackendType, BackendStatus, OpenAIBackendConfig
from schemas.agent_query import AgentQueryRequest
from services.agent_query_service import AgentQueryService

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

async def example_openai_query():
    """Example of how to query an agent using OpenAI backend."""
    
    # Make sure you have your OpenAI API key set
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: Please set your OPENAI_API_KEY environment variable")
        print("You can get an API key from: https://platform.openai.com/api-keys")
        return
    
    print("Example OpenAI Query Integration")
    print("=================================")
    
    # Create database session
    db = next(get_db())
    
    try:
        # 1. Get or create organization and user
        org = db.query(Organization).first()
        if not org:
            print("No organization found. Please run the setup script first.")
            return
        
        user = db.query(User).filter(User.organization_id == org.id).first()
        if not user:
            print("No user found. Please run the setup script first.")
            return
        
        # 2. Create or get an OpenAI inference backend
        backend_data = {
            "name": "OpenAI GPT-4o-mini",
            "backend_type": BackendType.OPENAI,
            "description": "OpenAI GPT-4o-mini backend for fast responses",
            "organization_id": org.id,
            "status": BackendStatus.ACTIVE
        }
        
        # 3. Create OpenAI backend configuration
        backend = InferenceBackend(**backend_data)
        db.add(backend)
        db.commit()
        db.refresh(backend)
        
        # Create configuration for the OpenAI backend
        config_data = {
            "inference_backend_id": backend.id,
            "api_key": api_key,
            "model_name": "gpt-4o-mini",  # Using the latest fast model
            "temperature": "0.7",
            "max_tokens": 1000,
            "use_functions": True,
            "use_tools": True
        }
        
        config = OpenAIBackendConfig(**config_data)
        db.add(config)
        db.commit()
        
        # 4. Create an agent that uses this backend
        agent_data = {
            "name": "OpenAI Assistant",
            "description": "An AI assistant powered by OpenAI GPT-4o-mini",
            "organization_id": org.id,
            "user_id": user.id,
            "inference_backend_id": backend.id,
            "is_active": True,
            "config": {
                "system_prompt": "You are a helpful AI assistant. Respond clearly and concisely to user questions."
            }
        }
        
        agent = Agent(**agent_data)
        db.add(agent)
        db.commit()
        db.refresh(agent)
        
        print(f"✓ Created OpenAI backend: {backend.name}")
        print(f"✓ Created agent: {agent.name}")
        
        # 5. Test the agent query
        print("\nProcessing query through OpenAI backend...")
        print("- Connecting to OpenAI API")
        print("- Sending query to GPT-4o-mini")
        
        query_service = AgentQueryService(db)
        
        request = AgentQueryRequest(
            message="Hello! Can you explain what you are and how you work?",
            temperature=0.7,
            max_tokens=500,
            stream=False
        )
        
        response = await query_service.query_agent(
            agent_id=agent.id,
            request=request,
            organization_id=org.id
        )
        
        print(f"\n✓ Query successful!")
        print(f"Agent Response: {response.response}")
        print(f"Tokens Used: {response.tokens_used}")
        print(f"Cost: ${response.cost:.6f}")
        print(f"Processing Time: {response.processing_time_ms}ms")
        
        # 6. Test streaming query
        print("\n" + "="*50)
        print("Testing streaming response...")
        print("="*50)
        
        streaming_request = AgentQueryRequest(
            message="Count from 1 to 10 and explain each number briefly.",
            temperature=0.7,
            max_tokens=500,
            stream=True
        )
        
        print("Streaming response:")
        print("-" * 30)
        async for chunk in query_service.stream_agent_query(
            agent_id=agent.id,
            request=streaming_request,
            organization_id=org.id
        ):
            print(chunk, end="", flush=True)
        
        print("\n" + "-" * 30)
        print("✓ Streaming complete!")
        
    except Exception as e:
        print(f"Error during query: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await query_service.cleanup()
        db.close()

def main():
    print("OpenAI Integration Example")
    print("=========================")
    print("This example demonstrates:")
    print("1. Setting up an OpenAI inference backend")
    print("2. Creating an agent that uses OpenAI")
    print("3. Sending queries to the agent")
    print("4. Testing streaming responses")
    print("5. Getting token usage and cost information")
    print()
    print("Prerequisites:")
    print("- Set OPENAI_API_KEY environment variable")
    print("- Ensure database is set up with organization and user")
    print()
    
    try:
        asyncio.run(example_openai_query())
    except KeyboardInterrupt:
        print("\nExample interrupted by user")
    except Exception as e:
        print(f"Example failed: {e}")

if __name__ == "__main__":
    main()
