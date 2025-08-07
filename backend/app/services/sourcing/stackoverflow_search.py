"""
Stack Overflow candidate sourcing using Google Custom Search API.
Searches for developer profiles based on skills and reputation.
"""

import asyncio
import httpx
import re
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from typing import List, Optional, Dict, Any
from uuid import uuid4
from loguru import logger

from ...db.schemas import CandidateProfile
from ...config import settings


class StackOverflowSearcher:
    """Stack Overflow candidate search using Google CSE and web scraping."""
    
    def __init__(self):
        """Initialize Stack Overflow searcher."""
        self.cse_service = build(
            "customsearch", "v1", 
            developerKey=settings.google_api_key
        )
        self.http_client = httpx.AsyncClient(
            headers={
                "User-Agent": f"{settings.app_name}/{settings.app_version} (compatible; candidate sourcing)"
            },
            timeout=30.0,
            follow_redirects=True
        )
        
        logger.info("app/services/sourcing/stackoverflow_search.py: Stack Overflow searcher initialized")
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit with cleanup."""
        await self.http_client.aclose()
    
    def build_search_query(self, skills: List[str], location: Optional[str] = None) -> str:
        """
        Build Google Custom Search query for Stack Overflow profiles.
        
        Args:
            skills: List of technical skills
            location: Optional location filter
            
        Returns:
            Google CSE query string
        """
        # Focus on user profiles and high-reputation users
        query_parts = [
            "site:stackoverflow.com/users",
            "OR site:stackexchange.com/users"
        ]
        
        # Add skill-based keywords
        skill_terms = []
        for skill in skills[:3]:  # Limit to top 3 skills
            skill_clean = skill.lower().replace("-", " ").replace(".", "")
            skill_terms.append(f'"{skill_clean}"')
        
        if skill_terms:
            query_parts.append(f"({' OR '.join(skill_terms)})")
        
        # Add location if provided
        if location:
            query_parts.append(f'"{location}"')
        
        # Add reputation and activity indicators
        query_parts.extend([
            "(reputation OR answers OR questions)",
            "(developer OR engineer OR programmer)"
        ])
        
        query = " ".join(query_parts)
        
        logger.debug(
            "app/services/sourcing/stackoverflow_search.py: Built search query",
            extra={"query": query, "skills": skills[:3], "location": location}
        )
        
        return query
    
    async def search_profiles(self, query: str, limit: int = 30) -> List[str]:
        """
        Search for Stack Overflow profile URLs using Google CSE.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of Stack Overflow profile URLs
        """
        try:
            # Execute Google Custom Search
            result = self.cse_service.cse().list(
                q=query,
                cx=settings.google_cse_id,
                num=min(10, limit)  # Google CSE max per request
            ).execute()
            
            # Extract profile URLs
            profile_urls = []
            items = result.get("items", [])
            
            for item in items:
                url = item.get("link", "")
                
                # Filter for actual Stack Overflow user profile URLs
                if self.is_valid_profile_url(url):
                    profile_urls.append(url)
            
            logger.info(
                "app/services/sourcing/stackoverflow_search.py: Google CSE search completed",
                extra={
                    "query": query,
                    "total_results": result.get("searchInformation", {}).get("totalResults", 0),
                    "profile_urls_found": len(profile_urls)
                }
            )
            
            return profile_urls[:limit]
            
        except HttpError as e:
            logger.error(
                "app/services/sourcing/stackoverflow_search.py: Google CSE API error",
                extra={"error": str(e), "error_code": getattr(e, 'resp', {}).get('status')}
            )
            return []
        except Exception as e:
            logger.error(
                "app/services/sourcing/stackoverflow_search.py: Unexpected error in profile search",
                extra={"error": str(e), "error_type": type(e).__name__}
            )
            return []
    
    def is_valid_profile_url(self, url: str) -> bool:
        """
        Check if URL is a valid Stack Overflow user profile.
        
        Args:
            url: URL to validate
            
        Returns:
            True if valid profile URL
        """
        # Stack Overflow user profile patterns
        profile_patterns = [
            r"stackoverflow\.com/users/\d+/[^/]+/?$",
            r"stackexchange\.com/users/\d+/[^/]+/?$",
            r"stackoverflow\.com/users/\d+/?$"
        ]
        
        return any(re.search(pattern, url) for pattern in profile_patterns)
    
    async def scrape_profile(self, url: str, skills: List[str]) -> Optional[Dict[str, Any]]:
        """
        Scrape Stack Overflow profile data.
        
        Args:
            url: Profile URL to scrape
            skills: Required skills for matching
            
        Returns:
            Profile data dictionary or None if error
        """
        try:
            response = await self.http_client.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract profile information
            profile_data = self.extract_profile_data(soup, url, skills)
            
            if profile_data:
                logger.debug(
                    "app/services/sourcing/stackoverflow_search.py: Successfully scraped profile",
                    extra={
                        "url": url,
                        "username": profile_data.get("username"),
                        "reputation": profile_data.get("reputation", 0)
                    }
                )
            
            return profile_data
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.debug(f"app/services/sourcing/stackoverflow_search.py: Profile not found: {url}")
            else:
                logger.warning(
                    f"app/services/sourcing/stackoverflow_search.py: HTTP error scraping profile: {url}",
                    extra={"status_code": e.response.status_code}
                )
            return None
        except Exception as e:
            logger.error(
                f"app/services/sourcing/stackoverflow_search.py: Error scraping profile: {url}",
                extra={"error": str(e)}
            )
            return None
    
    def extract_profile_data(self, soup: BeautifulSoup, url: str, skills: List[str]) -> Optional[Dict[str, Any]]:
        """
        Extract profile data from Stack Overflow profile page.
        
        Args:
            soup: BeautifulSoup parsed HTML
            url: Profile URL
            skills: Required skills for matching
            
        Returns:
            Profile data dictionary or None
        """
        try:
            # Extract username
            username_elem = soup.find("h2", class_="user-card-name")
            if not username_elem:
                username_elem = soup.find("div", class_="name")
            
            username = username_elem.get_text().strip() if username_elem else "Unknown"
            
            # Extract reputation
            reputation = 0
            rep_elem = soup.find("div", class_="reputation")
            if rep_elem:
                rep_text = rep_elem.get_text().strip()
                # Parse reputation (handle k, m suffixes)
                rep_match = re.search(r'([\d,]+)([km]?)', rep_text.lower())
                if rep_match:
                    base_rep = int(rep_match.group(1).replace(',', ''))
                    suffix = rep_match.group(2)
                    if suffix == 'k':
                        reputation = base_rep * 1000
                    elif suffix == 'm':
                        reputation = base_rep * 1000000
                    else:
                        reputation = base_rep
            
            # Extract location
            location = None
            location_elem = soup.find("li", class_="location")
            if location_elem:
                location = location_elem.get_text().strip()
            
            # Extract about/bio section
            about = ""
            about_elem = soup.find("div", class_="user-about")
            if about_elem:
                about = about_elem.get_text().strip()
            
            # Extract badges
            badges = {"gold": 0, "silver": 0, "bronze": 0}
            badge_elements = soup.find_all("span", class_="badge")
            for badge_elem in badge_elements:
                badge_text = badge_elem.get_text().strip()
                if "gold" in badge_text.lower():
                    badges["gold"] = int(re.search(r'\d+', badge_text).group()) if re.search(r'\d+', badge_text) else 0
                elif "silver" in badge_text.lower():
                    badges["silver"] = int(re.search(r'\d+', badge_text).group()) if re.search(r'\d+', badge_text) else 0
                elif "bronze" in badge_text.lower():
                    badges["bronze"] = int(re.search(r'\d+', badge_text).group()) if re.search(r'\d+', badge_text) else 0
            
            # Extract top tags/skills
            detected_skills = []
            tag_elements = soup.find_all("a", class_="post-tag")
            for tag_elem in tag_elements[:10]:  # Top 10 tags
                tag = tag_elem.get_text().strip()
                detected_skills.append(tag)
            
            # Extract activity stats
            activity_stats = {}
            
            # Questions and answers count
            stats_elements = soup.find_all("div", class_="stat")
            for stat_elem in stats_elements:
                stat_text = stat_elem.get_text().strip().lower()
                if "question" in stat_text:
                    questions_match = re.search(r'(\d+)', stat_text)
                    if questions_match:
                        activity_stats["questions"] = int(questions_match.group(1))
                elif "answer" in stat_text:
                    answers_match = re.search(r'(\d+)', stat_text)
                    if answers_match:
                        activity_stats["answers"] = int(answers_match.group(1))
            
            # Extract user ID from URL
            user_id_match = re.search(r'/users/(\d+)', url)
            user_id = user_id_match.group(1) if user_id_match else None
            
            # Build profile data
            profile_data = {
                "username": username,
                "user_id": user_id,
                "reputation": reputation,
                "location": location,
                "about": about,
                "badges": badges,
                "detected_skills": detected_skills,
                "activity_stats": activity_stats,
                "profile_url": url,
                "platform": "stackoverflow"
            }
            
            return profile_data
            
        except Exception as e:
            logger.error(
                "app/services/sourcing/stackoverflow_search.py: Error extracting profile data",
                extra={"url": url, "error": str(e)}
            )
            return None
    
    def calculate_stackoverflow_score(self, profile_data: Dict[str, Any], skills: List[str]) -> float:
        """
        Calculate relevance score for Stack Overflow profile.
        
        Args:
            profile_data: Profile data dictionary
            skills: Required skills list
            
        Returns:
            Score between 0.0 and 100.0
        """
        score = 0.0
        
        # Reputation score (0-30 points)
        reputation = profile_data.get("reputation", 0)
        if reputation >= 10000:
            score += 30
        elif reputation >= 5000:
            score += 25
        elif reputation >= 2000:
            score += 20
        elif reputation >= 1000:
            score += 15
        elif reputation >= 500:
            score += 10
        elif reputation >= 100:
            score += 5
        
        # Badge score (0-15 points)
        badges = profile_data.get("badges", {})
        gold_badges = badges.get("gold", 0)
        silver_badges = badges.get("silver", 0)
        bronze_badges = badges.get("bronze", 0)
        
        score += min(10, gold_badges * 2)  # Up to 10 points for gold badges
        score += min(3, silver_badges * 0.5)  # Up to 3 points for silver badges
        score += min(2, bronze_badges * 0.1)  # Up to 2 points for bronze badges
        
        # Activity score (0-20 points)
        activity = profile_data.get("activity_stats", {})
        questions = activity.get("questions", 0)
        answers = activity.get("answers", 0)
        
        if answers >= 100:
            score += 15
        elif answers >= 50:
            score += 12
        elif answers >= 20:
            score += 8
        elif answers >= 10:
            score += 5
        elif answers >= 1:
            score += 2
        
        if questions >= 50:
            score += 5
        elif questions >= 20:
            score += 3
        elif questions >= 10:
            score += 2
        
        # Skill matching score (0-35 points)
        detected_skills = [skill.lower() for skill in profile_data.get("detected_skills", [])]
        about_text = (profile_data.get("about", "") or "").lower()
        
        skill_matches = []
        for skill in skills:
            skill_lower = skill.lower()
            if skill_lower in detected_skills:
                score += 7  # Strong match for tagged skill
                skill_matches.append(skill)
            elif skill_lower in about_text:
                score += 4  # Medium match in about section
                skill_matches.append(skill)
        
        profile_data["skill_matches"] = skill_matches
        
        logger.debug(
            "app/services/sourcing/stackoverflow_search.py: Calculated Stack Overflow score",
            extra={
                "username": profile_data.get("username"),
                "score": score,
                "reputation": reputation,
                "badges": badges,
                "skill_matches": len(skill_matches)
            }
        )
        
        return min(100.0, score)
    
    def create_candidate_profile(self, profile_data: Dict[str, Any], skills: List[str]) -> CandidateProfile:
        """
        Create candidate profile from Stack Overflow profile data.
        
        Args:
            profile_data: Stack Overflow profile data
            skills: Required skills list
            
        Returns:
            CandidateProfile object
        """
        # Calculate score and get skill matches
        score = self.calculate_stackoverflow_score(profile_data, skills)
        skill_matches = profile_data.get("skill_matches", [])
        
        # Build candidate profile
        profile = CandidateProfile(
            id=uuid4(),
            name=profile_data.get("username", "Unknown"),
            headline=profile_data.get("about")[:200] if profile_data.get("about") else None,
            location=profile_data.get("location"),
            skill_matches=skill_matches,
            all_skills=profile_data.get("detected_skills", []),
            score=score,
            sources=["stackoverflow"],
            source_urls={"stackoverflow": profile_data.get("profile_url", "")},
            extra_data={
                "stackoverflow": {
                    "user_id": profile_data.get("user_id"),
                    "username": profile_data.get("username"),
                    "reputation": profile_data.get("reputation", 0),
                    "badges": profile_data.get("badges", {}),
                    "activity_stats": profile_data.get("activity_stats", {}),
                    "detected_skills": profile_data.get("detected_skills", []),
                    "about": profile_data.get("about", "")
                }
            }
        )
        
        return profile


async def search_stackoverflow(
    skills: List[str],
    location: Optional[str] = None,
    limit: int = 30
) -> List[CandidateProfile]:
    """
    Search Stack Overflow for candidate profiles based on skills.
    
    Args:
        skills: List of required technical skills
        location: Optional location filter
        limit: Maximum number of candidates to return
        
    Returns:
        List of candidate profiles from Stack Overflow
    """
    logger.info(
        "app/services/sourcing/stackoverflow_search.py: Starting Stack Overflow candidate search",
        extra={"skills": skills, "location": location, "limit": limit}
    )
    
    async with StackOverflowSearcher() as searcher:
        # Build and execute search query
        query = searcher.build_search_query(skills, location)
        profile_urls = await searcher.search_profiles(query, limit * 2)  # Oversample
        
        if not profile_urls:
            logger.warning("app/services/sourcing/stackoverflow_search.py: No profile URLs found")
            return []
        
        # Scrape profiles with concurrency control
        semaphore = asyncio.Semaphore(3)  # Limit concurrent requests to be respectful
        
        async def scrape_with_semaphore(url: str):
            async with semaphore:
                await asyncio.sleep(0.5)  # Rate limiting delay
                return await searcher.scrape_profile(url, skills)
        
        # Scrape profiles concurrently
        scrape_tasks = [scrape_with_semaphore(url) for url in profile_urls]
        profile_data_list = await asyncio.gather(*scrape_tasks, return_exceptions=True)
        
        # Process results and create candidate profiles
        candidates = []
        for profile_data in profile_data_list:
            if isinstance(profile_data, Exception):
                logger.debug(f"app/services/sourcing/stackoverflow_search.py: Error in profile scraping: {profile_data}")
                continue
            
            if profile_data is None:
                continue
            
            try:
                candidate = searcher.create_candidate_profile(profile_data, skills)
                
                # Filter candidates with minimum requirements
                if (candidate.score >= 5.0 and  # Minimum score threshold
                    len(candidate.skill_matches) > 0):  # Must have skill matches
                    candidates.append(candidate)
                
            except Exception as e:
                logger.error(
                    "app/services/sourcing/stackoverflow_search.py: Error creating candidate profile",
                    extra={"error": str(e), "profile": profile_data.get("username", "unknown")}
                )
        
        # Sort by score and limit results
        candidates.sort(key=lambda c: c.score, reverse=True)
        final_candidates = candidates[:limit]
        
        logger.info(
            "app/services/sourcing/stackoverflow_search.py: Stack Overflow search completed",
            extra={
                "profile_urls_found": len(profile_urls),
                "profiles_scraped": len([d for d in profile_data_list if d is not None]),
                "qualified_candidates": len(final_candidates),
                "top_score": final_candidates[0].score if final_candidates else 0
            }
        )
        
        return final_candidates