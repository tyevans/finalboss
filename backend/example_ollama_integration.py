"""
Example script showing how to use the Ollama backend for agent queries.
This would typically be run from the FastAPI application.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Mock imports for demonstration (would be real imports in the actual app)
from services.agent_query_service import AgentQueryService
from schemas.agent_query import AgentQueryRequest
from models.agent import Agent, AgentType, AgentStatus
from models.inference_backend import InferenceBackend, BackendType, BackendStatus
from models.inference_backend import OllamaBackendConfig


async def example_ollama_query():
    """Example of how to query an agent using Ollama backend."""
    
    # This would typically be done through dependency injection in FastAPI
    # engine = create_engine("postgresql://...")
    # Session = sessionmaker(bind=engine)
    # db = Session()
    
    # For demonstration, we'll show the structure
    print("Example Ollama Query Integration")
    print("================================")
    
    # 1. Create or get an agent
    agent_data = {
        "id": uuid.uuid4(),
        "organization_id": uuid.uuid4(),
        "name": "Assistant Bot",
        "description": "A helpful AI assistant",
        "agent_type": AgentType.CONVERSATIONAL,
        "status": AgentStatus.ACTIVE,
        "config": {
            "system_prompt": "You are a helpful AI assistant. Respond concisely and accurately."
        }
    }
    print(f"Agent: {agent_data['name']}")
    
    # 2. Create or get an Ollama inference backend
    backend_data = {
        "id": uuid.uuid4(),
        "organization_id": agent_data["organization_id"],
        "name": "Local Ollama",
        "backend_type": BackendType.OLLAMA,
        "status": BackendStatus.ACTIVE
    }
    print(f"Backend: {backend_data['name']} ({backend_data['backend_type']})")
    
    # 3. Create Ollama backend configuration
    config_data = {
        "inference_backend_id": backend_data["id"],
        "base_url": "http://localhost:11434",
        "model_name": "llama2",
        "temperature": "0.7",
        "top_p": "0.9"
    }
    print(f"Config: {config_data['base_url']} - {config_data['model_name']}")
    
    # 4. Create query request
    query_request = AgentQueryRequest(
        message="What is the capital of France?",
        context={"user_id": "user123", "session_id": "session456"},
        max_tokens=150,
        temperature=0.7,
        stream=False
    )
    print(f"Query: {query_request.message}")
    
    # 5. Process the query (this would happen in the actual service)
    print("\nProcessing query through Ollama backend...")
    print("- Loading agent configuration")
    print("- Connecting to Ollama server")
    print("- Building conversation messages")
    print("- Making inference request")
    print("- Calculating tokens and cost")
    
    # 6. Expected response structure
    expected_response = {
        "query_id": uuid.uuid4(),
        "agent_id": agent_data["id"],
        "inference_backend_id": backend_data["id"],
        "message": query_request.message,
        "response": "The capital of France is Paris.",
        "context": query_request.context,
        "processing_time_ms": 1250,
        "tokens_used": 32,
        "cost": 0.0032,
        "created_at": datetime.now(timezone.utc),
        "completed_at": datetime.now(timezone.utc)
    }
    
    print(f"\nExpected Response:")
    print(f"- Response: {expected_response['response']}")
    print(f"- Processing time: {expected_response['processing_time_ms']}ms")
    print(f"- Tokens used: {expected_response['tokens_used']}")
    print(f"- Cost: ${expected_response['cost']}")
    
    print("\nIntegration complete! ✅")
    print("\nTo use this in production:")
    print("1. Ensure Ollama server is running")
    print("2. Create an inference backend with type 'ollama'")
    print("3. Configure the backend with Ollama server details")
    print("4. Create agents and assign them to the Ollama backend")
    print("5. Send queries through the /api/agents/{agent_id}/query endpoint")


if __name__ == "__main__":
    asyncio.run(example_ollama_query())
