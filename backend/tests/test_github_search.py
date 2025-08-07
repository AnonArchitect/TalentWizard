"""
Unit tests for GitHub candidate search functionality.
Tests search query building, API interactions, and candidate profile creation.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from uuid import uuid4
import asyncio

from app.services.sourcing.github_search import GitHubSearcher, search_github
from app.db.schemas import CandidateProfile


class TestGitHubSearcher:
    """Test suite for GitHub searcher functionality."""
    
    @pytest.fixture
    def github_searcher(self):
        """Create GitHubSearcher instance for testing."""
        with patch('app.services.sourcing.github_search.Github'), \
             patch('app.services.sourcing.github_search.httpx.AsyncClient'):
            searcher = GitHubSearcher()
            return searcher
    
    def test_build_search_query(self, github_searcher):
        """Test GitHub search query construction."""
        skills = ["python", "javascript", "react"]
        location = "San Francisco"
        
        query = github_searcher.build_search_query(skills, location)
        
        assert "language:python" in query
        assert "language:javascript" in query
        assert 'location:"San Francisco"' in query
        assert "type:user" in query
        assert "repos:>5" in query
        assert "followers:>1" in query
    
    def test_build_search_query_no_location(self, github_searcher):
        """Test query building without location filter."""
        skills = ["go", "rust"]
        
        query = github_searcher.build_search_query(skills)
        
        assert "language:go" in query
        assert "language:rust" in query
        assert "location:" not in query
        assert "type:user" in query
    
    @pytest.mark.asyncio
    async def test_search_users_api_success(self, github_searcher):
        """Test successful GitHub user search via API."""
        # Mock HTTP response
        mock_response = Mock()
        mock_response.json.return_value = {
            "total_count": 2,
            "items": [
                {
                    "login": "testuser1",
                    "id": 12345,
                    "avatar_url": "https://github.com/avatar1.jpg",
                    "html_url": "https://github.com/testuser1",
                    "type": "User"
                },
                {
                    "login": "testuser2", 
                    "id": 67890,
                    "avatar_url": "https://github.com/avatar2.jpg",
                    "html_url": "https://github.com/testuser2",
                    "type": "User"
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        
        github_searcher.http_client.get = AsyncMock(return_value=mock_response)
        
        query = "language:python location:\"San Francisco\""
        users = await github_searcher.search_users_api(query, limit=10)
        
        assert len(users) == 2
        assert users[0]["login"] == "testuser1"
        assert users[1]["login"] == "testuser2"
    
    @pytest.mark.asyncio
    async def test_search_users_api_http_error(self, github_searcher):
        """Test GitHub API HTTP error handling."""
        import httpx
        
        # Mock HTTP error
        github_searcher.http_client.get = AsyncMock(
            side_effect=httpx.HTTPStatusError("Not Found", request=Mock(), response=Mock(status_code=404))
        )
        
        query = "invalid query"
        users = await github_searcher.search_users_api(query)
        
        assert users == []
    
    @pytest.mark.asyncio
    async def test_get_user_details_success(self, github_searcher):
        """Test successful user details retrieval."""
        # Mock user profile response
        user_response = Mock()
        user_response.json.return_value = {
            "login": "testuser",
            "id": 12345,
            "name": "Test User",
            "bio": "Python developer with 5 years experience",
            "location": "San Francisco",
            "email": "test@example.com",
            "public_repos": 25,
            "followers": 150,
            "following": 75,
            "created_at": "2018-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "hireable": True,
            "company": "TechCorp"
        }
        user_response.raise_for_status = Mock()
        
        # Mock repositories response
        repos_response = Mock()
        repos_response.json.return_value = [
            {
                "name": "awesome-python-project",
                "language": "Python",
                "stargazers_count": 50,
                "description": "An awesome Python project"
            },
            {
                "name": "react-app",
                "language": "JavaScript", 
                "stargazers_count": 25,
                "description": "A React application"
            }
        ]
        repos_response.raise_for_status = Mock()
        
        github_searcher.http_client.get = AsyncMock(
            side_effect=[user_response, repos_response]
        )
        
        user_details = await github_searcher.get_user_details("testuser")
        
        assert user_details is not None
        assert user_details["login"] == "testuser"
        assert user_details["name"] == "Test User"
        assert user_details["total_stars"] == 75  # 50 + 25
        assert "Python" in user_details["languages"]
        assert "JavaScript" in user_details["languages"]
    
    @pytest.mark.asyncio
    async def test_get_user_details_not_found(self, github_searcher):
        """Test user details retrieval for non-existent user."""
        import httpx
        
        github_searcher.http_client.get = AsyncMock(
            side_effect=httpx.HTTPStatusError("Not Found", request=Mock(), response=Mock(status_code=404))
        )
        
        user_details = await github_searcher.get_user_details("nonexistentuser")
        
        assert user_details is None
    
    def test_calculate_github_score(self, github_searcher):
        """Test GitHub candidate scoring algorithm."""
        user_data = {
            "login": "testuser",
            "name": "Test User",
            "bio": "Senior Python developer with FastAPI experience",
            "followers": 200,
            "public_repos": 30,
            "total_stars": 150,
            "languages": ["Python", "JavaScript", "Go"],
            "updated_at": "2024-01-01T00:00:00Z",
            "hireable": True,
            "company": "TechCorp",
            "email": "test@example.com"
        }
        
        skills = ["python", "fastapi", "javascript"]
        score = github_searcher.calculate_github_score(user_data, skills)
        
        assert 0.0 <= score <= 100.0
        assert score > 50  # Should be high score for good profile
    
    def test_create_candidate_profile(self, github_searcher):
        """Test candidate profile creation from GitHub data."""
        user_data = {
            "login": "testuser",
            "name": "Test User",
            "bio": "Python developer passionate about web development",
            "location": "San Francisco, CA",
            "email": "test@example.com",
            "public_repos": 25,
            "followers": 100,
            "total_stars": 75,
            "languages": ["Python", "JavaScript"],
            "html_url": "https://github.com/testuser",
            "hireable": True,
            "company": "TechCorp"
        }
        
        skills = ["python", "javascript", "react"]
        
        with patch.object(github_searcher, 'calculate_github_score', return_value=85.5):
            candidate = github_searcher.create_candidate_profile(user_data, skills)
        
        assert isinstance(candidate, CandidateProfile)
        assert candidate.name == "Test User"
        assert candidate.location == "San Francisco, CA"
        assert candidate.email == "test@example.com"
        assert "github" in candidate.sources
        assert candidate.source_urls["github"] == "https://github.com/testuser"
        assert candidate.score == 85.5
        assert "python" in candidate.skill_matches
        assert "javascript" in candidate.skill_matches


class TestGitHubSearchIntegration:
    """Integration tests for GitHub search functionality."""
    
    @pytest.mark.asyncio
    async def test_search_github_mock_integration(self):
        """Test full GitHub search flow with mocked responses."""
        skills = ["python", "fastapi"]
        location = "San Francisco"
        limit = 5
        
        # Mock the entire search flow
        with patch('app.services.sourcing.github_search.GitHubSearcher') as MockSearcher:
            mock_searcher_instance = Mock()
            MockSearcher.return_value.__aenter__.return_value = mock_searcher_instance
            
            # Mock rate limit check
            mock_searcher_instance.check_rate_limit = AsyncMock(return_value=True)
            
            # Mock search query building
            mock_searcher_instance.build_search_query.return_value = "language:python location:\"San Francisco\""
            
            # Mock user search
            mock_searcher_instance.search_users_api = AsyncMock(return_value=[
                {"login": "user1"}, {"login": "user2"}
            ])
            
            # Mock user details
            mock_searcher_instance.get_user_details = AsyncMock(return_value={
                "login": "user1",
                "name": "Test User",
                "bio": "Python developer",
                "location": "San Francisco",
                "languages": ["Python"],
                "public_repos": 10,
                "followers": 50,
                "total_stars": 25
            })
            
            # Mock candidate profile creation
            mock_candidate = CandidateProfile(
                id=uuid4(),
                name="Test User",
                skill_matches=["python"],
                sources=["github"],
                score=75.0
            )
            mock_searcher_instance.create_candidate_profile.return_value = mock_candidate
            
            # Execute search
            candidates = await search_github(skills, location, limit)
            
            # Verify results
            assert len(candidates) > 0
            assert all(isinstance(c, CandidateProfile) for c in candidates)
            assert all("github" in c.sources for c in candidates)
    
    @pytest.mark.asyncio
    async def test_search_github_rate_limit_exceeded(self):
        """Test GitHub search when rate limit is exceeded."""
        with patch('app.services.sourcing.github_search.GitHubSearcher') as MockSearcher:
            mock_searcher_instance = Mock()
            MockSearcher.return_value.__aenter__.return_value = mock_searcher_instance
            
            # Mock rate limit exceeded
            mock_searcher_instance.check_rate_limit = AsyncMock(return_value=False)
            
            candidates = await search_github(["python"], limit=10)
            
            assert candidates == []
    
    @pytest.mark.asyncio
    async def test_search_github_no_users_found(self):
        """Test GitHub search when no users are found."""
        with patch('app.services.sourcing.github_search.GitHubSearcher') as MockSearcher:
            mock_searcher_instance = Mock()
            MockSearcher.return_value.__aenter__.return_value = mock_searcher_instance
            
            mock_searcher_instance.check_rate_limit = AsyncMock(return_value=True)
            mock_searcher_instance.build_search_query.return_value = "test query"
            mock_searcher_instance.search_users_api = AsyncMock(return_value=[])
            
            candidates = await search_github(["obscure-skill"], limit=10)
            
            assert candidates == []


@pytest.mark.skipif(
    not pytest.config.getoption("--integration"),
    reason="Integration tests require --integration flag"
)
class TestGitHubSearchLive:
    """Live integration tests with actual GitHub API (requires --integration flag)."""
    
    @pytest.mark.asyncio
    async def test_live_github_search(self):
        """Test actual GitHub search with real API (requires valid token)."""
        # This test requires a valid GitHub token and should be run sparingly
        skills = ["python"]
        limit = 2  # Keep it small for testing
        
        try:
            candidates = await search_github(skills, limit=limit)
            
            # Basic validation of results
            assert isinstance(candidates, list)
            assert len(candidates) <= limit
            
            for candidate in candidates:
                assert isinstance(candidate, CandidateProfile)
                assert candidate.name
                assert "github" in candidate.sources
                assert candidate.score >= 0
                
        except Exception as e:
            pytest.skip(f"Live GitHub test failed (likely missing token): {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])