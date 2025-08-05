import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from uuid import uuid4
from datetime import datetime, timezone
from services.agent_chat_session_service import AgentChatSessionService
from models.agent import Agent
from models.agent_chat_session import AgentChatSession, ChatSessionStatus
from models.agent_chat_session import AgentChatMessage, MessageType, MessageStatus
from schemas.agent_chat_session import (
    AgentChatSessionCreate, AgentChatSessionUpdate, AgentChatSessionResponse,
    ChatSessionFilter, PaginatedChatSessions, AgentChatMessageCreate, ChatMessageQuery, ChatMessageQueryResponse
)
from schemas.agent_query import AgentQueryRequest, AgentQueryResponse

class DummyDB:
    def __init__(self):
        self.added = []
        self.committed = False
        self.refreshed = []
        self.queries = {}
    def query(self, model):
        return self.queries.get(model, MagicMock())
    def add(self, obj):
        self.added.append(obj)
    def commit(self):
        self.committed = True
    def refresh(self, obj):
        self.refreshed.append(obj)

@pytest.fixture
def dummy_db():
    return DummyDB()

@pytest.fixture
def service(dummy_db):
    return AgentChatSessionService(dummy_db)

# --- Unit tests ---
def test_create_session_success(service, dummy_db):
    agent_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    agent = Agent(id=agent_id, organization_id=org_id, is_active=True)
    dummy_db.queries[Agent] = MagicMock()
    dummy_db.queries[Agent].filter.return_value.first.return_value = agent
    session_data = AgentChatSessionCreate(agent_id=agent_id, title="Test", description="Desc")
    resp = service.create_session(user_id, org_id, session_data)
    assert isinstance(resp, AgentChatSessionResponse)
    assert dummy_db.committed

def test_create_session_agent_not_found(service, dummy_db):
    agent_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    dummy_db.queries[Agent] = MagicMock()
    dummy_db.queries[Agent].filter.return_value.first.return_value = None
    session_data = AgentChatSessionCreate(agent_id=agent_id, title="Test", description="Desc")
    with pytest.raises(ValueError):
        service.create_session(user_id, org_id, session_data)

def test_get_session_found(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    session = AgentChatSession(id=session_id, user_id=user_id, organization_id=org_id, status=ChatSessionStatus.ACTIVE)
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = session
    resp = service.get_session(session_id, user_id, org_id)
    assert isinstance(resp, AgentChatSessionResponse)

def test_get_session_not_found(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = None
    resp = service.get_session(session_id, user_id, org_id)
    assert resp is None

def test_update_session_success(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    session = AgentChatSession(id=session_id, user_id=user_id, organization_id=org_id, status=ChatSessionStatus.ACTIVE)
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = session
    update_data = AgentChatSessionUpdate(title="New Title")
    resp = service.update_session(session_id, user_id, org_id, update_data)
    assert isinstance(resp, AgentChatSessionResponse)
    assert dummy_db.committed

def test_update_session_not_found(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = None
    update_data = AgentChatSessionUpdate(title="New Title")
    resp = service.update_session(session_id, user_id, org_id, update_data)
    assert resp is None

def test_archive_session_success(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    session = AgentChatSession(id=session_id, user_id=user_id, organization_id=org_id, status=ChatSessionStatus.ACTIVE)
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = session
    result = service.archive_session(session_id, user_id, org_id)
    assert result is True
    assert session.status == ChatSessionStatus.ARCHIVED

def test_archive_session_not_found(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = None
    result = service.archive_session(session_id, user_id, org_id)
    assert result is False

def test_delete_session_success(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    session = AgentChatSession(id=session_id, user_id=user_id, organization_id=org_id, status=ChatSessionStatus.ACTIVE)
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = session
    result = service.delete_session(session_id, user_id, org_id)
    assert result is True
    assert session.status == ChatSessionStatus.DELETED

def test_delete_session_not_found(service, dummy_db):
    session_id = uuid4()
    user_id = uuid4()
    org_id = uuid4()
    dummy_db.queries[AgentChatSession] = MagicMock()
    dummy_db.queries[AgentChatSession].filter.return_value.first.return_value = None
    result = service.delete_session(session_id, user_id, org_id)
    assert result is False

# More tests for list_user_sessions, send_message, get_session_messages, get_session_stats, get_user_chat_stats, cleanup can be added similarly.
# Integration tests should be added in a real DB environment with fixtures for agents, sessions, and messages.
