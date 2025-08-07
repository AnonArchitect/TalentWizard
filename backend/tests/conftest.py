"""
Pytest configuration and fixtures for AI Sourcer MVP tests.
Provides shared fixtures and test utilities.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from typing import AsyncGenerator
import os
import sys

# Add app to Python path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no external dependencies)")
    config.addinivalue_line("markers", "integration: Integration tests (may require external services)")
    config.addinivalue_line("markers", "slow: Slow tests (may take several seconds)")


def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--integration",
        action="store_true",
        default=False,
        help="Run integration tests that require external services"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection based on command line options."""
    if not config.getoption("--integration"):
        # Skip integration tests unless --integration flag is provided
        skip_integration = pytest.mark.skip(reason="need --integration option to run")
        for item in items:
            if "integration" in item.keywords:
                item.add_marker(skip_integration)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_settings():
    """Mock application settings for testing."""
    from app.config import Settings
    
    settings = Settings(
        app_name="AI Sourcer Test",
        app_version="0.1.0-test",
        debug=True,
        database_url="postgresql+asyncpg://test:test@localhost:5432/test_db",
        supabase_url="https://test.supabase.co",
        supabase_key="test-key",
        supabase_service_key="test-service-key",
        github_token="test-github-token",
        google_api_key="test-google-key",
        google_cse_id="test-cse-id",
        openai_api_key="test-openai-key",
        log_level="DEBUG"
    )
    
    return settings


@pytest.fixture
def mock_database_session():
    """Mock database session for testing."""
    mock_session = AsyncMock()
    mock_session.add = Mock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.execute = AsyncMock()
    mock_session.scalar_one_or_none = AsyncMock()
    mock_session.scalars = Mock()
    
    return mock_session


@pytest.fixture
def sample_job_description():
    """Sample job description for testing."""
    return """
    Senior Full Stack Developer - Remote
    
    TechCorp Inc is looking for a Senior Full Stack Developer to join our growing team.
    This is a remote-first position based in San Francisco, CA.
    
    Required Skills:
    - 5+ years of experience in full-stack development
    - Proficiency in Python and JavaScript/TypeScript
    - Experience with React.js and Node.js
    - Strong knowledge of PostgreSQL and Redis
    - Familiarity with AWS cloud services
    
    Nice to Have:
    - Machine learning experience
    - GraphQL API development
    - Docker and Kubernetes
    """


@pytest.fixture
def sample_candidate_data():
    """Sample candidate data for testing."""
    return {
        "login": "testuser",
        "name": "Test User",
        "bio": "Senior Python developer with 8 years of experience",
        "location": "San Francisco, CA",
        "email": "test@example.com",
        "public_repos": 45,
        "followers": 250,
        "following": 100,
        "total_stars": 180,
        "languages": ["Python", "JavaScript", "Go"],
        "html_url": "https://github.com/testuser",
        "hireable": True,
        "company": "TechCorp Inc"
    }


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response for testing."""
    mock_response = Mock()
    mock_choice = Mock()
    mock_message = Mock()
    mock_message.content = """
    Hi Test User,
    
    I came across your impressive Python work on GitHub and was particularly drawn to your experience with FastAPI and PostgreSQL. Your background aligns perfectly with a Senior Python Developer role we have at TechCorp.
    
    We're building next-generation AI applications and could really use someone with your expertise. Would you be interested in a brief chat to learn more about the opportunity?
    
    Best regards,
    The TechCorp Team
    """
    
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]
    
    return mock_response


@pytest.fixture
async def mock_http_client():
    """Mock HTTP client for testing external API calls."""
    mock_client = AsyncMock()
    
    # Mock successful response
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"status": "success"}
    mock_response.text = "Mock response text"
    mock_response.raise_for_status = Mock()
    
    mock_client.get.return_value = mock_response
    mock_client.post.return_value = mock_response
    mock_client.aclose = AsyncMock()
    
    return mock_client


class MockAsyncContextManager:
    """Helper class for mocking async context managers."""
    
    def __init__(self, return_value):
        self.return_value = return_value
    
    async def __aenter__(self):
        return self.return_value
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


@pytest.fixture
def mock_github_searcher():
    """Mock GitHub searcher for testing."""
    mock_searcher = Mock()
    mock_searcher.check_rate_limit = AsyncMock(return_value=True)
    mock_searcher.build_search_query.return_value = "test query"
    mock_searcher.search_users_api = AsyncMock(return_value=[])
    mock_searcher.get_user_details = AsyncMock(return_value=None)
    mock_searcher.create_candidate_profile = Mock()
    
    return mock_searcher


@pytest.fixture
def mock_supabase_user():
    """Mock Supabase user for authentication testing."""
    mock_user = Mock()
    mock_user.id = "test-user-id-123"
    mock_user.email = "test@example.com"
    mock_user.email_confirmed_at = "2024-01-01T00:00:00Z"
    mock_user.created_at = "2024-01-01T00:00:00Z"
    mock_user.last_sign_in_at = "2024-01-15T10:30:00Z"
    mock_user.user_metadata = {"name": "Test User"}
    mock_user.app_metadata = {"roles": ["recruiter"]}
    
    return mock_user


# Test utilities
def assert_valid_uuid(uuid_string):
    """Assert that a string is a valid UUID."""
    import uuid
    try:
        uuid.UUID(uuid_string)
        return True
    except (ValueError, TypeError):
        return False


def assert_valid_email(email_string):
    """Assert that a string is a valid email address."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email_string) is not None


def create_mock_candidate_profile(**kwargs):
    """Create a mock candidate profile with default values."""
    from uuid import uuid4
    from app.db.schemas import CandidateProfile
    
    defaults = {
        "id": uuid4(),
        "name": "Test Candidate",
        "skill_matches": ["python", "javascript"],
        "all_skills": ["python", "javascript", "react", "sql"],
        "score": 75.0,
        "sources": ["github"],
        "source_urls": {"github": "https://github.com/testuser"},
        "extra_data": {"github": {"public_repos": 20, "followers": 100}}
    }
    
    defaults.update(kwargs)
    return CandidateProfile(**defaults)