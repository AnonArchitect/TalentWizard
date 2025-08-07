"""
Kaggle candidate sourcing using web scraping and Google Custom Search.
Searches for data scientists and ML engineers based on competition history and datasets.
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


class KaggleSearcher:
    """Kaggle candidate search using Google CSE and profile scraping."""
    
    def __init__(self):
        """Initialize Kaggle searcher."""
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
        
        logger.info("app/services/sourcing/kaggle_search.py: Kaggle searcher initialized")
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit with cleanup."""
        await self.http_client.aclose()
    
    def build_search_query(self, skills: List[str], location: Optional[str] = None) -> str:
        """
        Build Google Custom Search query for Kaggle profiles.
        
        Args:
            skills: List of technical skills (focus on ML/data science)
            location: Optional location filter
            
        Returns:
            Google CSE query string for Kaggle profiles
        """
        # Focus on Kaggle user profiles
        query_parts = ["site:kaggle.com/users", "OR site:kaggle.com"]
        
        # Data science and ML specific skills
        ml_skills = {
            "python", "r", "tensorflow", "pytorch", "scikit-learn", "pandas", 
            "numpy", "keras", "xgboost", "lightgbm", "catboost", "opencv",
            "matplotlib", "seaborn", "plotly", "jupyter", "sql", "spark"
        }
        
        # Add skill-based keywords
        skill_terms = []
        for skill in skills[:3]:
            skill_lower = skill.lower()
            if skill_lower in ml_skills or any(ml_term in skill_lower for ml_term in ["machine learning", "data science", "deep learning", "ai", "nlp"]):
                skill_terms.append(f'"{skill_lower}"')
        
        # If no ML skills found, add general data science terms
        if not skill_terms:
            skill_terms = ['"machine learning"', '"data science"', '"python"']
        
        query_parts.append(f"({' OR '.join(skill_terms)})")
        
        # Add location if provided
        if location:
            query_parts.append(f'"{location}"')
        
        # Add Kaggle-specific terms
        query_parts.extend([
            "(competition OR dataset OR notebook OR grandmaster OR expert OR master)",
            "(data scientist OR machine learning OR ai OR analytics)"
        ])
        
        query = " ".join(query_parts)
        
        logger.debug(
            "app/services/sourcing/kaggle_search.py: Built search query",
            extra={"query": query, "skills": skills[:3], "location": location}
        )
        
        return query
    
    async def search_profiles(self, query: str, limit: int = 20) -> List[str]:
        """
        Search for Kaggle profile URLs using Google CSE.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of Kaggle profile URLs
        """
        try:
            # Execute Google Custom Search
            result = self.cse_service.cse().list(
                q=query,
                cx=settings.google_cse_id,
                num=min(10, limit)
            ).execute()
            
            # Extract profile URLs
            profile_urls = []
            items = result.get("items", [])
            
            for item in items:
                url = item.get("link", "")
                
                # Filter for actual Kaggle user profile URLs
                if self.is_valid_profile_url(url):
                    profile_urls.append(url)
            
            # Also try direct Kaggle search approach
            if len(profile_urls) < limit // 2:
                additional_urls = await self.search_kaggle_directly(skills=[], limit=limit-len(profile_urls))
                profile_urls.extend(additional_urls)
            
            logger.info(
                "app/services/sourcing/kaggle_search.py: Google CSE search completed",
                extra={
                    "query": query,
                    "total_results": result.get("searchInformation", {}).get("totalResults", 0),
                    "profile_urls_found": len(profile_urls)
                }
            )
            
            return profile_urls[:limit]
            
        except HttpError as e:
            logger.error(
                "app/services/sourcing/kaggle_search.py: Google CSE API error",
                extra={"error": str(e), "error_code": getattr(e, 'resp', {}).get('status')}
            )
            return []
        except Exception as e:
            logger.error(
                "app/services/sourcing/kaggle_search.py: Unexpected error in profile search",
                extra={"error": str(e), "error_type": type(e).__name__}
            )
            return []
    
    def is_valid_profile_url(self, url: str) -> bool:
        """
        Check if URL is a valid Kaggle user profile.
        
        Args:
            url: URL to validate
            
        Returns:
            True if valid Kaggle profile URL
        """
        # Kaggle user profile patterns
        profile_patterns = [
            r"kaggle\.com/[^/]+/?$",
            r"kaggle\.com/users/[^/]+/?$"
        ]
        
        # Exclude non-profile URLs
        exclude_patterns = [
            r"kaggle\.com/competitions",
            r"kaggle\.com/datasets",
            r"kaggle\.com/code",
            r"kaggle\.com/learn",
            r"kaggle\.com/discussions"
        ]
        
        is_profile = any(re.search(pattern, url) for pattern in profile_patterns)
        is_excluded = any(re.search(pattern, url) for pattern in exclude_patterns)
        
        return is_profile and not is_excluded
    
    async def search_kaggle_directly(self, skills: List[str], limit: int = 10) -> List[str]:
        """
        Search Kaggle directly for high-ranking users.
        
        Args:
            skills: Skills to search for
            limit: Maximum results
            
        Returns:
            List of Kaggle profile URLs
        """
        try:
            # Search Kaggle leaderboards and user rankings
            search_urls = [
                "https://www.kaggle.com/rankings",  # Overall rankings
                "https://www.kaggle.com/progression-system/grandmasters",  # Grandmasters
                "https://www.kaggle.com/progression-system/masters"  # Masters
            ]
            
            profile_urls = []
            
            for search_url in search_urls:
                try:
                    response = await self.http_client.get(search_url)
                    response.raise_for_status()
                    
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Find user profile links
                    user_links = soup.find_all("a", href=re.compile(r"/[^/]+$"))
                    
                    for link in user_links[:limit]:
                        href = link.get("href", "")
                        if href.startswith("/") and not any(excluded in href for excluded in ["/competitions", "/datasets", "/code"]):
                            full_url = f"https://www.kaggle.com{href}"
                            if self.is_valid_profile_url(full_url):
                                profile_urls.append(full_url)
                    
                    await asyncio.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    logger.debug(f"app/services/sourcing/kaggle_search.py: Error searching {search_url}: {e}")
                    continue
            
            # Remove duplicates and limit
            unique_urls = list(set(profile_urls))[:limit]
            
            logger.debug(
                "app/services/sourcing/kaggle_search.py: Direct Kaggle search completed",
                extra={"profile_urls_found": len(unique_urls)}
            )
            
            return unique_urls
            
        except Exception as e:
            logger.error(
                "app/services/sourcing/kaggle_search.py: Error in direct Kaggle search",
                extra={"error": str(e)}
            )
            return []
    
    async def scrape_profile(self, url: str, skills: List[str]) -> Optional[Dict[str, Any]]:
        """
        Scrape Kaggle profile data.
        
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
                    "app/services/sourcing/kaggle_search.py: Successfully scraped profile",
                    extra={
                        "url": url,
                        "username": profile_data.get("username"),
                        "tier": profile_data.get("tier")
                    }
                )
            
            return profile_data
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.debug(f"app/services/sourcing/kaggle_search.py: Profile not found: {url}")
            else:
                logger.warning(
                    f"app/services/sourcing/kaggle_search.py: HTTP error scraping profile: {url}",
                    extra={"status_code": e.response.status_code}
                )
            return None
        except Exception as e:
            logger.error(
                f"app/services/sourcing/kaggle_search.py: Error scraping profile: {url}",
                extra={"error": str(e)}
            )
            return None
    
    def extract_profile_data(self, soup: BeautifulSoup, url: str, skills: List[str]) -> Optional[Dict[str, Any]]:
        """
        Extract profile data from Kaggle profile page.
        
        Args:
            soup: BeautifulSoup parsed HTML
            url: Profile URL
            skills: Required skills for matching
            
        Returns:
            Profile data dictionary or None
        """
        try:
            # Extract username from URL or page
            username_match = re.search(r"kaggle\.com/([^/]+)/?$", url)
            username = username_match.group(1) if username_match else "Unknown"
            
            # Extract display name
            display_name = username
            name_elem = soup.find("h1", class_="profile-name")
            if not name_elem:
                name_elem = soup.find("div", class_="profile-name")
            if name_elem:
                display_name = name_elem.get_text().strip()
            
            # Extract bio/about
            bio = ""
            bio_elem = soup.find("div", class_="profile-bio")
            if not bio_elem:
                bio_elem = soup.find("div", class_="about-me")
            if bio_elem:
                bio = bio_elem.get_text().strip()
            
            # Extract location
            location = None
            location_elem = soup.find("div", class_="location")
            if location_elem:
                location = location_elem.get_text().strip()
            
            # Extract tier/ranking information
            tier = "Novice"
            tier_elem = soup.find("div", class_="tier")
            if not tier_elem:
                tier_elem = soup.find("span", class_="tier")
            if tier_elem:
                tier = tier_elem.get_text().strip()
            
            # Extract competition stats
            competition_stats = {}
            
            # Look for competition medals/rankings
            medal_elements = soup.find_all("div", class_=re.compile(r"medal|ranking|competition"))
            for medal_elem in medal_elements:
                text = medal_elem.get_text().lower()
                if "gold" in text:
                    competition_stats["gold_medals"] = competition_stats.get("gold_medals", 0) + 1
                elif "silver" in text:
                    competition_stats["silver_medals"] = competition_stats.get("silver_medals", 0) + 1
                elif "bronze" in text:
                    competition_stats["bronze_medals"] = competition_stats.get("bronze_medals", 0) + 1
            
            # Extract dataset and notebook stats
            activity_stats = {}
            
            # Look for activity numbers
            stat_elements = soup.find_all("div", class_=re.compile(r"stat|count|number"))
            for stat_elem in stat_elements:
                text = stat_elem.get_text().strip()
                if "dataset" in text.lower():
                    dataset_match = re.search(r'(\d+)', text)
                    if dataset_match:
                        activity_stats["datasets"] = int(dataset_match.group(1))
                elif "notebook" in text.lower() or "kernel" in text.lower():
                    notebook_match = re.search(r'(\d+)', text)
                    if notebook_match:
                        activity_stats["notebooks"] = int(notebook_match.group(1))
                elif "competition" in text.lower():
                    comp_match = re.search(r'(\d+)', text)
                    if comp_match:
                        activity_stats["competitions"] = int(comp_match.group(1))
            
            # Extract skills from bio and activity
            detected_skills = []
            
            # Common data science skills to look for
            ml_skills = [
                "python", "r", "tensorflow", "pytorch", "keras", "scikit-learn",
                "pandas", "numpy", "matplotlib", "seaborn", "plotly", "jupyter",
                "sql", "spark", "hadoop", "aws", "gcp", "azure", "docker",
                "machine learning", "deep learning", "nlp", "computer vision",
                "data science", "analytics", "statistics", "xgboost", "lightgbm"
            ]
            
            text_content = (bio + " " + tier).lower()
            for skill in ml_skills:
                if skill.lower() in text_content:
                    detected_skills.append(skill)
            
            # Extract social links
            social_links = {}
            link_elements = soup.find_all("a", href=True)
            for link_elem in link_elements:
                href = link_elem.get("href", "")
                if "linkedin.com" in href:
                    social_links["linkedin"] = href
                elif "github.com" in href:
                    social_links["github"] = href
                elif "twitter.com" in href:
                    social_links["twitter"] = href
            
            # Build profile data
            profile_data = {
                "username": username,
                "display_name": display_name,
                "bio": bio,
                "location": location,
                "tier": tier,
                "competition_stats": competition_stats,
                "activity_stats": activity_stats,
                "detected_skills": detected_skills,
                "social_links": social_links,
                "profile_url": url,
                "platform": "kaggle"
            }
            
            return profile_data
            
        except Exception as e:
            logger.error(
                "app/services/sourcing/kaggle_search.py: Error extracting profile data",
                extra={"url": url, "error": str(e)}
            )
            return None
    
    def calculate_kaggle_score(self, profile_data: Dict[str, Any], skills: List[str]) -> float:
        """
        Calculate relevance score for Kaggle profile.
        
        Args:
            profile_data: Profile data dictionary
            skills: Required skills list
            
        Returns:
            Score between 0.0 and 100.0
        """
        score = 0.0
        
        # Tier-based score (0-40 points)
        tier = profile_data.get("tier", "").lower()
        if "grandmaster" in tier:
            score += 40
        elif "master" in tier:
            score += 35
        elif "expert" in tier:
            score += 30
        elif "contributor" in tier:
            score += 20
        elif "novice" in tier:
            score += 10
        
        # Competition performance score (0-30 points)
        comp_stats = profile_data.get("competition_stats", {})
        gold_medals = comp_stats.get("gold_medals", 0)
        silver_medals = comp_stats.get("silver_medals", 0)
        bronze_medals = comp_stats.get("bronze_medals", 0)
        
        score += min(15, gold_medals * 5)    # Up to 15 points for gold medals
        score += min(10, silver_medals * 3)  # Up to 10 points for silver medals
        score += min(5, bronze_medals * 1)   # Up to 5 points for bronze medals
        
        # Activity score (0-15 points)
        activity = profile_data.get("activity_stats", {})
        datasets = activity.get("datasets", 0)
        notebooks = activity.get("notebooks", 0)
        competitions = activity.get("competitions", 0)
        
        if notebooks >= 20:
            score += 8
        elif notebooks >= 10:
            score += 5
        elif notebooks >= 5:
            score += 3
        
        if datasets >= 10:
            score += 4
        elif datasets >= 5:
            score += 2
        elif datasets >= 1:
            score += 1
        
        if competitions >= 10:
            score += 3
        elif competitions >= 5:
            score += 2
        elif competitions >= 1:
            score += 1
        
        # Skill matching score (0-15 points)
        detected_skills = [skill.lower() for skill in profile_data.get("detected_skills", [])]
        bio_text = (profile_data.get("bio", "") or "").lower()
        
        skill_matches = []
        for skill in skills:
            skill_lower = skill.lower()
            if skill_lower in detected_skills:
                score += 3  # Match for detected skill
                skill_matches.append(skill)
            elif skill_lower in bio_text:
                score += 2  # Match in bio
                skill_matches.append(skill)
        
        profile_data["skill_matches"] = skill_matches
        
        logger.debug(
            "app/services/sourcing/kaggle_search.py: Calculated Kaggle score",
            extra={
                "username": profile_data.get("username"),
                "score": score,
                "tier": tier,
                "medals": comp_stats,
                "skill_matches": len(skill_matches)
            }
        )
        
        return min(100.0, score)
    
    def create_candidate_profile(self, profile_data: Dict[str, Any], skills: List[str]) -> CandidateProfile:
        """
        Create candidate profile from Kaggle profile data.
        
        Args:
            profile_data: Kaggle profile data
            skills: Required skills list
            
        Returns:
            CandidateProfile object
        """
        # Calculate score and get skill matches
        score = self.calculate_kaggle_score(profile_data, skills)
        skill_matches = profile_data.get("skill_matches", [])
        
        # Build candidate profile
        profile = CandidateProfile(
            id=uuid4(),
            name=profile_data.get("display_name") or profile_data.get("username", "Unknown"),
            headline=profile_data.get("bio")[:200] if profile_data.get("bio") else f"Kaggle {profile_data.get('tier', 'User')}",
            location=profile_data.get("location"),
            skill_matches=skill_matches,
            all_skills=profile_data.get("detected_skills", []),
            score=score,
            sources=["kaggle"],
            source_urls={"kaggle": profile_data.get("profile_url", "")},
            extra_data={
                "kaggle": {
                    "username": profile_data.get("username"),
                    "display_name": profile_data.get("display_name"),
                    "tier": profile_data.get("tier"),
                    "bio": profile_data.get("bio", ""),
                    "competition_stats": profile_data.get("competition_stats", {}),
                    "activity_stats": profile_data.get("activity_stats", {}),
                    "detected_skills": profile_data.get("detected_skills", []),
                    "social_links": profile_data.get("social_links", {})
                }
            }
        )
        
        return profile


async def search_kaggle(
    skills: List[str],
    location: Optional[str] = None,
    limit: int = 20
) -> List[CandidateProfile]:
    """
    Search Kaggle for candidate profiles based on ML/data science skills.
    
    Args:
        skills: List of required technical skills
        location: Optional location filter
        limit: Maximum number of candidates to return
        
    Returns:
        List of candidate profiles from Kaggle
    """
    logger.info(
        "app/services/sourcing/kaggle_search.py: Starting Kaggle candidate search",
        extra={"skills": skills, "location": location, "limit": limit}
    )
    
    async with KaggleSearcher() as searcher:
        # Build and execute search query
        query = searcher.build_search_query(skills, location)
        profile_urls = await searcher.search_profiles(query, limit * 2)  # Oversample
        
        if not profile_urls:
            logger.warning("app/services/sourcing/kaggle_search.py: No profile URLs found")
            return []
        
        # Scrape profiles with concurrency control
        semaphore = asyncio.Semaphore(2)  # Very conservative rate limiting for Kaggle
        
        async def scrape_with_semaphore(url: str):
            async with semaphore:
                await asyncio.sleep(1)  # Rate limiting delay
                return await searcher.scrape_profile(url, skills)
        
        # Scrape profiles concurrently
        scrape_tasks = [scrape_with_semaphore(url) for url in profile_urls]
        profile_data_list = await asyncio.gather(*scrape_tasks, return_exceptions=True)
        
        # Process results and create candidate profiles
        candidates = []
        for profile_data in profile_data_list:
            if isinstance(profile_data, Exception):
                logger.debug(f"app/services/sourcing/kaggle_search.py: Error in profile scraping: {profile_data}")
                continue
            
            if profile_data is None:
                continue
            
            try:
                candidate = searcher.create_candidate_profile(profile_data, skills)
                
                # Filter candidates with minimum requirements
                if (candidate.score >= 10.0 and  # Higher minimum for Kaggle (quality over quantity)
                    len(candidate.skill_matches) > 0):  # Must have skill matches
                    candidates.append(candidate)
                
            except Exception as e:
                logger.error(
                    "app/services/sourcing/kaggle_search.py: Error creating candidate profile",
                    extra={"error": str(e), "profile": profile_data.get("username", "unknown")}
                )
        
        # Sort by score and limit results
        candidates.sort(key=lambda c: c.score, reverse=True)
        final_candidates = candidates[:limit]
        
        logger.info(
            "app/services/sourcing/kaggle_search.py: Kaggle search completed",
            extra={
                "profile_urls_found": len(profile_urls),
                "profiles_scraped": len([d for d in profile_data_list if d is not None]),
                "qualified_candidates": len(final_candidates),
                "top_score": final_candidates[0].score if final_candidates else 0
            }
        )
        
        return final_candidates