import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime, timezone

from services.agent_query_service import AgentQueryService
from schemas.agent_query import AgentQueryRequest, AgentQueryResponse
from models.agent import Agent
from models.inference_backend import InferenceBackend, BackendStatus
from models.agent_query import AgentQuery, QueryStatus

@pytest.fixture
def db_session():
    return MagicMock()

@pytest.fixture
def agent():
    agent = MagicMock(spec=Agent)
    agent.id = uuid4()
    agent.organization_id = uuid4()
    agent.is_active = True
    agent.inference_backend_id = uuid4()
    agent.total_requests = 0
    agent.successful_requests = 0
    agent.failed_requests = 0
    agent.last_activity_at = None
    return agent

@pytest.fixture
def backend():
    backend = MagicMock(spec=InferenceBackend)
    backend.id = uuid4()
    backend.organization_id = uuid4()
    backend.status = BackendStatus.ACTIVE
    backend.total_requests = 0
    backend.successful_requests = 0
    backend.failed_requests = 0
    backend.last_used_at = None
    backend.total_tokens_used = 0
    return backend

@pytest.fixture
def agent_query_service(db_session):
    service = AgentQueryService(db_session)
    service.inference_service = AsyncMock()
    service.tool_execution_service = AsyncMock()
    service.query_stats_service = MagicMock()
    service.conversation_service = AsyncMock()
    return service

@pytest.mark.asyncio
async def test_query_agent_success(agent_query_service, agent, backend, db_session):
    agent_id = agent.id
    org_id = agent.organization_id
    request = AgentQueryRequest(
        message="Hello",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=False,
        context={}
    )
    db_session.query.return_value.filter.return_value.first.side_effect = [agent, backend]
    agent_query_service.inference_service.process_query.return_value = ("response", 5, 0.01)
    agent_query_service.tool_execution_service.parse_tool_calls.return_value = []
    agent_query_service.conversation_service.store_conversation_memory.return_value = AsyncMock()

    response = await agent_query_service.query_agent(agent_id, request, org_id)
    assert isinstance(response, AgentQueryResponse)
    assert response.response == "response"
    assert response.tokens_used == 5
    assert response.cost == 0.01

@pytest.mark.asyncio
async def test_query_agent_backend_inactive(agent_query_service, agent, backend, db_session):
    agent_id = agent.id
    org_id = agent.organization_id
    request = AgentQueryRequest(
        message="Hello",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=False,
        context={}
    )
    backend.status = BackendStatus.INACTIVE
    db_session.query.return_value.filter.return_value.first.side_effect = [agent, backend]
    with pytest.raises(ValueError):
        await agent_query_service.query_agent(agent_id, request, org_id)

@pytest.mark.asyncio
async def test_query_agent_no_agent(agent_query_service, db_session, backend):
    agent_id = uuid4()
    org_id = uuid4()
    request = AgentQueryRequest(
        message="Hello",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=False,
        context={}
    )
    db_session.query.return_value.filter.return_value.first.side_effect = [None]
    with pytest.raises(ValueError):
        await agent_query_service.query_agent(agent_id, request, org_id)

@pytest.mark.asyncio
async def test_process_query_with_tools_no_tool_calls(agent_query_service, agent, backend):
    request = AgentQueryRequest(
        message="Test",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=False,
        context={}
    )
    agent_query_service.inference_service.process_query.return_value = ("response", 3, 0.02)
    agent_query_service.tool_execution_service.parse_tool_calls.return_value = []
    result = await agent_query_service._process_query_with_tools(agent, backend, request)
    assert result[0] == "response"
    assert result[1] == 3
    assert result[2] == 0.02

@pytest.mark.asyncio
async def test_process_query_with_tools_with_tool_calls(agent_query_service, agent, backend):
    request = AgentQueryRequest(
        message="Test",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=False,
        context={}
    )
    agent_query_service.inference_service.process_query.side_effect = [
        ("tool_call", 2, 0.01),
        ("final_response", 4, 0.03)
    ]
    agent_query_service.tool_execution_service.parse_tool_calls.side_effect = [[{"tool": "search"}], []]
    agent_query_service.tool_execution_service.execute_tool_calls.return_value = {"search": "result"}
    agent_query_service.tool_execution_service.format_tool_results.return_value = "search: result"
    result = await agent_query_service._process_query_with_tools(agent, backend, request)
    assert result[0] == "final_response"
    assert result[1] == 6  # 2 + 4
    assert result[2] == 0.04  # 0.01 + 0.03

def test_get_agent_query_history(agent_query_service):
    agent_id = uuid4()
    org_id = uuid4()
    agent_query_service.query_stats_service.get_agent_query_history.return_value = [MagicMock()]
    result = agent_query_service.get_agent_query_history(agent_id, org_id)
    assert isinstance(result, list)

def test_get_agent_query_stats(agent_query_service):
    agent_id = uuid4()
    org_id = uuid4()
    agent_query_service.query_stats_service.get_agent_query_stats.return_value = MagicMock()
    result = agent_query_service.get_agent_query_stats(agent_id, org_id)
    assert result is not None

@pytest.mark.asyncio
async def test_cleanup(agent_query_service):
    await agent_query_service.cleanup()
    agent_query_service.inference_service.cleanup.assert_awaited()

@pytest.mark.asyncio
async def test_stream_agent_query_success(agent_query_service, agent, backend, db_session):
    agent_id = agent.id
    org_id = agent.organization_id
    request = AgentQueryRequest(
        message="Hello",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=True,
        context={}
    )
    db_session.query.return_value.filter.return_value.first.side_effect = [agent, backend]
    agent_query_service._process_streaming_query_with_tools = AsyncMock()
    agent_query_service._process_streaming_query_with_tools.return_value = iter(["chunk1", "chunk2"])
    chunks = []
    async for chunk in agent_query_service.stream_agent_query(agent_id, request, org_id):
        chunks.append(chunk)
    assert "chunk1" in chunks
    assert "chunk2" in chunks

@pytest.mark.asyncio
async def test_stream_agent_query_error(agent_query_service, agent, backend, db_session):
    agent_id = agent.id
    org_id = agent.organization_id
    request = AgentQueryRequest(
        message="Hello",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=True,
        context={}
    )
    db_session.query.return_value.filter.return_value.first.side_effect = [agent, backend]
    agent_query_service._process_streaming_query_with_tools = AsyncMock(side_effect=Exception("fail"))
    with pytest.raises(Exception):
        async for _ in agent_query_service.stream_agent_query(agent_id, request, org_id):
            pass

@pytest.mark.asyncio
async def test__process_streaming_query_with_tools_final_response(agent_query_service, agent, backend):
    request = AgentQueryRequest(
        message="Test",
        inference_backend_id=backend.id,
        max_tokens=10,
        temperature=0.5,
        stream=True,
        context={}
    )
    agent_query_service.inference_service.stream_query = AsyncMock(return_value=iter(["chunk1", "chunk2"]))
    agent_query_service.tool_execution_service.parse_tool_calls.return_value = []
    chunks = []
    async for chunk in agent_query_service._process_streaming_query_with_tools(agent, backend, request):
        chunks.append(chunk)
    assert "chunk1" in chunks
    assert "chunk2" in chunks
