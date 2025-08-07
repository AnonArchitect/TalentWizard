"""
GitHub candidate sourcing using PyGithub and GitHub REST API.
Searches for developers based on skills, location, and activity patterns.
"""

import asyncio
import httpx
from github import Github, GithubException
from typing import List, Optional, Dict, Any
from uuid import uuid4
from datetime import datetime, timedelta
from loguru import logger

from ...db.schemas import CandidateProfile
from ...config import settings


class GitHubSearcher:
    """GitHub candidate search with rate limiting and caching."""
    
    def __init__(self):
        """Initialize GitHub searcher with API client."""
        self.github = Github(settings.github_token)
        self.http_client = httpx.AsyncClient(
            headers={
                "Authorization": f"token {settings.github_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": f"{settings.app_name}/{settings.app_version}"
            },
            timeout=30.0
        )
        self.rate_limit_remaining = 5000
        self.rate_limit_reset = datetime.utcnow()
        
        logger.info("app/services/sourcing/github_search.py: GitHub searcher initialized")
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit with cleanup."""
        await self.http_client.aclose()
    
    async def check_rate_limit(self) -> bool:
        """
        Check GitHub API rate limit status.
        
        Returns:
            True if requests can be made, False if rate limited
        """
        try:
            rate_limit = self.github.get_rate_limit()
            self.rate_limit_remaining = rate_limit.core.remaining
            self.rate_limit_reset = rate_limit.core.reset
            
            if self.rate_limit_remaining < 10:
                wait_time = (self.rate_limit_reset - datetime.utcnow()).total_seconds()
                logger.warning(
                    "app/services/sourcing/github_search.py: GitHub rate limit low",
                    extra={
                        "remaining": self.rate_limit_remaining,
                        "reset_in_seconds": wait_time
                    }
                )
                return False
            
            return True
            
        except Exception as e:
            logger.error(
                "app/services/sourcing/github_search.py: Failed to check rate limit",
                extra={"error": str(e)}
            )
            return False
    
    def build_search_query(self, skills: List[str], location: Optional[str] = None) -> str:
        """
        Build GitHub user search query from skills and location.
        
        Args:
            skills: List of technical skills
            location: Optional location filter
            
        Returns:
            GitHub search query string
        """
        query_parts = []
        
        # Add language filters for programming languages
        programming_languages = {
            "python", "javascript", "typescript", "java", "go", "rust", 
            "php", "ruby", "swift", "kotlin", "scala", "c++", "c#"
        }
        
        for skill in skills[:3]:  # Limit to top 3 skills for query
            skill_lower = skill.lower()
            if skill_lower in programming_languages:
                query_parts.append(f"language:{skill_lower}")
            else:
                # Add as general keyword
                query_parts.append(f'"{skill}"')
        
        # Add location filter
        if location:
            query_parts.append(f'location:"{location}"')
        
        # Add activity filters
        query_parts.extend([
            "type:user",
            "repos:>5",  # Users with more than 5 repos
            "followers:>1"  # Users with at least 1 follower
        ])
        
        query = " ".join(query_parts)
        
        logger.debug(
            "app/services/sourcing/github_search.py: Built search query",
            extra={"query": query, "skills": skills[:3], "location": location}
        )
        
        return query
    
    async def search_users_api(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Search GitHub users using REST API for better async performance.
        
        Args:
            query: GitHub search query
            limit: Maximum number of results
            
        Returns:
            List of user data dictionaries
        """
        try:
            per_page = min(100, limit)
            url = "https://api.github.com/search/users"
            params = {
                "q": query,
                "per_page": per_page,
                "sort": "followers",
                "order": "desc"
            }
            
            response = await self.http_client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            users = data.get("items", [])[:limit]
            
            logger.info(
                "app/services/sourcing/github_search.py: GitHub user search completed",
                extra={
                    "query": query,
                    "total_count": data.get("total_count", 0),
                    "returned": len(users),
                    "limit": limit
                }
            )
            
            return users
            
        except httpx.HTTPStatusError as e:
            logger.error(
                "app/services/sourcing/github_search.py: GitHub API error",
                extra={"status_code": e.response.status_code, "error": str(e)}
            )
            return []
        except Exception as e:
            logger.error(
                "app/services/sourcing/github_search.py: Unexpected error in user search",
                extra={"error": str(e), "error_type": type(e).__name__}
            )
            return []
    
    async def get_user_details(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed user information and repository data.
        
        Args:
            username: GitHub username
            
        Returns:
            User details dictionary or None if error
        """
        try:
            # Get user profile
            user_url = f"https://api.github.com/users/{username}"
            user_response = await self.http_client.get(user_url)
            user_response.raise_for_status()
            user_data = user_response.json()
            
            # Get user repositories (top 10 most starred)
            repos_url = f"https://api.github.com/users/{username}/repos"
            repos_params = {
                "sort": "stars",
                "direction": "desc",
                "per_page": 10
            }
            repos_response = await self.http_client.get(repos_url, params=repos_params)
            repos_response.raise_for_status()
            repos_data = repos_response.json()
            
            # Combine user and repo data
            detailed_data = {
                **user_data,
                "repositories": repos_data,
                "repo_count": len(repos_data),
                "total_stars": sum(repo.get("stargazers_count", 0) for repo in repos_data),
                "languages": list(set(
                    repo.get("language") for repo in repos_data 
                    if repo.get("language")
                ))
            }
            
            logger.debug(
                "app/services/sourcing/github_search.py: Retrieved user details",
                extra={
                    "username": username,
                    "public_repos": user_data.get("public_repos", 0),
                    "followers": user_data.get("followers", 0),
                    "languages": detailed_data["languages"][:5]
                }
            )
            
            return detailed_data
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.debug(f"app/services/sourcing/github_search.py: User not found: {username}")
            else:
                logger.warning(
                    f"app/services/sourcing/github_search.py: API error for user {username}",
                    extra={"status_code": e.response.status_code}
                )
            return None
        except Exception as e:
            logger.error(
                f"app/services/sourcing/github_search.py: Error getting details for {username}",
                extra={"error": str(e)}
            )
            return None
    
    def calculate_github_score(self, user_data: Dict[str, Any], skills: List[str]) -> float:
        """
        Calculate relevance score for GitHub user based on profile and skills.
        
        Args:
            user_data: GitHub user data
            skills: Required skills list
            
        Returns:
            Score between 0.0 and 100.0
        """
        score = 0.0
        
        # Base activity score (0-30 points)
        followers = user_data.get("followers", 0)
        public_repos = user_data.get("public_repos", 0)
        total_stars = user_data.get("total_stars", 0)
        
        # Follower score (0-10 points)
        if followers > 100:
            score += 10
        elif followers > 50:
            score += 7
        elif followers > 10:
            score += 5
        elif followers > 1:
            score += 2
        
        # Repository score (0-10 points)
        if public_repos > 50:
            score += 10
        elif public_repos > 20:
            score += 7
        elif public_repos > 10:
            score += 5
        elif public_repos > 5:
            score += 3
        
        # Star score (0-10 points)
        if total_stars > 100:
            score += 10
        elif total_stars > 50:
            score += 7
        elif total_stars > 20:
            score += 5
        elif total_stars > 5:
            score += 2
        
        # Skill matching score (0-40 points)
        user_languages = [lang.lower() for lang in user_data.get("languages", [])]
        user_bio = (user_data.get("bio") or "").lower()
        
        skill_matches = []
        for skill in skills:
            skill_lower = skill.lower()
            if skill_lower in user_languages:
                score += 8  # Strong match for programming language
                skill_matches.append(skill)
            elif skill_lower in user_bio:
                score += 5  # Medium match in bio
                skill_matches.append(skill)
        
        # Recent activity bonus (0-10 points)
        updated_at = user_data.get("updated_at")
        if updated_at:
            try:
                last_update = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
                days_since_update = (datetime.utcnow().replace(tzinfo=None) - 
                                   last_update.replace(tzinfo=None)).days
                
                if days_since_update <= 7:
                    score += 10
                elif days_since_update <= 30:
                    score += 7
                elif days_since_update <= 90:
                    score += 5
                elif days_since_update <= 180:
                    score += 2
            except:
                pass  # Ignore date parsing errors
        
        # Company/hireable bonus (0-10 points)
        if user_data.get("hireable"):
            score += 5
        if user_data.get("company"):
            score += 3
        if user_data.get("email"):
            score += 2
        
        logger.debug(
            "app/services/sourcing/github_search.py: Calculated GitHub score",
            extra={
                "username": user_data.get("login"),
                "score": score,
                "followers": followers,
                "repos": public_repos,
                "stars": total_stars,
                "skill_matches": len(skill_matches)
            }
        )
        
        return min(100.0, score)
    
    def create_candidate_profile(self, user_data: Dict[str, Any], skills: List[str]) -> CandidateProfile:
        """
        Create candidate profile from GitHub user data.
        
        Args:
            user_data: GitHub user data
            skills: Required skills list
            
        Returns:
            CandidateProfile object
        """
        # Calculate skill matches
        user_languages = [lang.lower() for lang in user_data.get("languages", [])]
        user_bio = (user_data.get("bio") or "").lower()
        
        skill_matches = []
        all_skills = list(user_data.get("languages", []))
        
        for skill in skills:
            skill_lower = skill.lower()
            if skill_lower in user_languages or skill_lower in user_bio:
                skill_matches.append(skill)
        
        # Calculate score
        score = self.calculate_github_score(user_data, skills)
        
        # Build profile
        profile = CandidateProfile(
            id=uuid4(),
            name=user_data.get("name") or user_data.get("login", "Unknown"),
            headline=user_data.get("bio"),
            location=user_data.get("location"),
            email=user_data.get("email"),
            skill_matches=skill_matches,
            all_skills=all_skills,
            score=score,
            sources=["github"],
            source_urls={"github": user_data.get("html_url", "")},
            extra_data={
                "github": {
                    "username": user_data.get("login"),
                    "followers": user_data.get("followers", 0),
                    "following": user_data.get("following", 0),
                    "public_repos": user_data.get("public_repos", 0),
                    "public_gists": user_data.get("public_gists", 0),
                    "total_stars": user_data.get("total_stars", 0),
                    "hireable": user_data.get("hireable", False),
                    "company": user_data.get("company"),
                    "blog": user_data.get("blog"),
                    "twitter_username": user_data.get("twitter_username"),
                    "created_at": user_data.get("created_at"),
                    "updated_at": user_data.get("updated_at"),
                    "languages": user_data.get("languages", [])
                }
            }
        )
        
        return profile


async def search_github(
    skills: List[str], 
    location: Optional[str] = None, 
    limit: int = 50
) -> List[CandidateProfile]:
    """
    Search GitHub for candidate profiles based on skills and location.
    
    Args:
        skills: List of required technical skills
        location: Optional location filter
        limit: Maximum number of candidates to return
        
    Returns:
        List of candidate profiles from GitHub
        
    Raises:
        Exception: If GitHub API is unavailable or rate limited
    """
    logger.info(
        "app/services/sourcing/github_search.py: Starting GitHub candidate search",
        extra={"skills": skills, "location": location, "limit": limit}
    )
    
    async with GitHubSearcher() as searcher:
        # Check rate limit
        if not await searcher.check_rate_limit():
            logger.warning("app/services/sourcing/github_search.py: GitHub rate limit exceeded")
            return []
        
        # Build and execute search query
        query = searcher.build_search_query(skills, location)
        users = await searcher.search_users_api(query, limit * 2)  # Oversample for filtering
        
        if not users:
            logger.warning("app/services/sourcing/github_search.py: No users found")
            return []
        
        # Get detailed information for each user (with concurrency control)
        semaphore = asyncio.Semaphore(5)  # Limit concurrent requests
        
        async def get_user_with_semaphore(username: str):
            async with semaphore:
                return await searcher.get_user_details(username)
        
        # Fetch user details concurrently
        user_details_tasks = [
            get_user_with_semaphore(user["login"]) 
            for user in users[:limit * 2]
        ]
        
        user_details_list = await asyncio.gather(*user_details_tasks, return_exceptions=True)
        
        # Process results and create candidate profiles
        candidates = []
        for user_details in user_details_list:
            if isinstance(user_details, Exception):
                logger.debug(f"app/services/sourcing/github_search.py: Error in user details: {user_details}")
                continue
            
            if user_details is None:
                continue
            
            try:
                candidate = searcher.create_candidate_profile(user_details, skills)
                
                # Filter candidates with minimum requirements
                if (candidate.score >= 10.0 and  # Minimum score threshold
                    len(candidate.skill_matches) > 0):  # Must have skill matches
                    candidates.append(candidate)
                
            except Exception as e:
                logger.error(
                    "app/services/sourcing/github_search.py: Error creating candidate profile",
                    extra={"error": str(e), "user": user_details.get("login", "unknown")}
                )
        
        # Sort by score and limit results
        candidates.sort(key=lambda c: c.score, reverse=True)
        final_candidates = candidates[:limit]
        
        logger.info(
            "app/services/sourcing/github_search.py: GitHub search completed",
            extra={
                "total_users_found": len(users),
                "detailed_profiles": len([d for d in user_details_list if d is not None]),
                "qualified_candidates": len(final_candidates),
                "top_score": final_candidates[0].score if final_candidates else 0
            }
        )
        
        return final_candidates