"""
Google X-Ray search for candidate sourcing across multiple platforms.
Uses advanced Google search operators to find developer profiles and contact information.
"""

import asyncio
import httpx
import re
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from typing import List, Optional, Dict, Any, Set
from uuid import uuid4
from urllib.parse import urlparse, urljoin
from loguru import logger

from ...db.schemas import CandidateProfile
from ...config import settings


class XRaySearcher:
    """Google X-Ray search for finding candidates across multiple platforms."""
    
    def __init__(self):
        """Initialize X-Ray searcher."""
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
        
        # Common professional platforms to search
        self.target_platforms = [
            "linkedin.com",
            "github.com", 
            "stackoverflow.com",
            "dev.to",
            "medium.com",
            "personal websites",
            "company pages"
        ]
        
        logger.info("app/services/sourcing/xray_search.py: X-Ray searcher initialized")
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit with cleanup."""
        await self.http_client.aclose()
    
    def build_xray_queries(self, skills: List[str], location: Optional[str] = None) -> List[str]:
        """
        Build multiple X-Ray search queries for comprehensive candidate discovery.
        
        Args:
            skills: List of technical skills
            location: Optional location filter
            
        Returns:
            List of Google search queries
        """
        queries = []
        
        # Primary skills (use top 2-3)
        primary_skills = skills[:3]
        
        # LinkedIn X-Ray searches
        linkedin_query = f'site:linkedin.com/in {" OR ".join(primary_skills)}'
        if location:
            linkedin_query += f' "{location}"'
        linkedin_query += ' (developer OR engineer OR programmer OR "software engineer")'
        queries.append(linkedin_query)
        
        # GitHub profile searches
        github_query = f'site:github.com {" AND ".join(primary_skills[:2])}'
        if location:
            github_query += f' location:"{location}"'
        github_query += ' (followers OR repositories OR "years of experience")'
        queries.append(github_query)
        
        # Personal website/portfolio searches
        portfolio_query = f'({" AND ".join(primary_skills[:2])}) (portfolio OR "about me" OR resume OR cv)'
        if location:
            portfolio_query += f' "{location}"'
        portfolio_query += ' -site:linkedin.com -site:indeed.com -site:glassdoor.com'
        queries.append(portfolio_query)
        
        # Stack Overflow and dev community searches
        dev_community_query = f'(site:stackoverflow.com OR site:dev.to OR site:medium.com) {" OR ".join(primary_skills)}'
        if location:
            dev_community_query += f' "{location}"'
        dev_community_query += ' (author OR profile OR "years experience")'
        queries.append(dev_community_query)
        
        # Company-specific searches for senior developers
        if any(skill.lower() in ["senior", "lead", "architect", "principal"] for skill in skills):
            company_query = f'({" OR ".join(primary_skills)}) ("senior developer" OR "lead engineer" OR "tech lead")'
            if location:
                company_query += f' "{location}"'
            company_query += ' -site:linkedin.com (company OR team OR about)'
            queries.append(company_query)
        
        logger.debug(
            "app/services/sourcing/xray_search.py: Built X-Ray queries",
            extra={"query_count": len(queries), "skills": primary_skills, "location": location}
        )
        
        return queries
    
    async def execute_search_query(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Execute a single Google Custom Search query.
        
        Args:
            query: Search query string
            max_results: Maximum results to return
            
        Returns:
            List of search result dictionaries
        """
        try:
            # Execute Google Custom Search
            result = self.cse_service.cse().list(
                q=query,
                cx=settings.google_cse_id,
                num=min(10, max_results)
            ).execute()
            
            # Extract and clean results
            search_results = []
            items = result.get("items", [])
            
            for item in items:
                search_result = {
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                    "display_link": item.get("displayLink", ""),
                    "query": query
                }
                
                # Filter out job boards and irrelevant results
                if not self.is_relevant_result(search_result):
                    continue
                
                search_results.append(search_result)
            
            logger.debug(
                "app/services/sourcing/xray_search.py: Search query executed",
                extra={
                    "query": query[:100] + "..." if len(query) > 100 else query,
                    "total_results": result.get("searchInformation", {}).get("totalResults", 0),
                    "relevant_results": len(search_results)
                }
            )
            
            return search_results
            
        except HttpError as e:
            logger.error(
                "app/services/sourcing/xray_search.py: Google CSE API error",
                extra={"query": query, "error": str(e), "error_code": getattr(e, 'resp', {}).get('status')}
            )
            return []
        except Exception as e:
            logger.error(
                "app/services/sourcing/xray_search.py: Unexpected error in search execution",
                extra={"query": query, "error": str(e), "error_type": type(e).__name__}
            )
            return []
    
    def is_relevant_result(self, result: Dict[str, Any]) -> bool:
        """
        Filter out irrelevant search results like job boards.
        
        Args:
            result: Search result dictionary
            
        Returns:
            True if result is relevant for candidate sourcing
        """
        link = result.get("link", "").lower()
        title = result.get("title", "").lower()
        snippet = result.get("snippet", "").lower()
        
        # Exclude job boards and recruitment sites
        excluded_domains = [
            "indeed.com", "glassdoor.com", "monster.com", "ziprecruiter.com",
            "careerbuilder.com", "simplyhired.com", "jobs.com", "workable.com",
            "lever.co", "greenhouse.io", "jobvite.com", "smartrecruiters.com"
        ]
        
        if any(domain in link for domain in excluded_domains):
            return False
        
        # Exclude obvious job postings
        job_keywords = ["job", "hiring", "career", "vacancy", "opening", "position available"]
        if any(keyword in title for keyword in job_keywords):
            return False
        
        # Include profile-like results
        profile_keywords = ["profile", "about", "bio", "portfolio", "resume", "cv", "experience"]
        if any(keyword in title or keyword in snippet for keyword in profile_keywords):
            return True
        
        # Include developer community sites
        dev_domains = ["github.com", "stackoverflow.com", "dev.to", "medium.com", "linkedin.com"]
        if any(domain in link for domain in dev_domains):
            return True
        
        return True
    
    async def extract_candidate_info(self, result: Dict[str, Any], skills: List[str]) -> Optional[Dict[str, Any]]:
        """
        Extract candidate information from search result.
        
        Args:
            result: Search result dictionary
            skills: Required skills for matching
            
        Returns:
            Candidate information dictionary or None
        """
        try:
            url = result.get("link", "")
            title = result.get("title", "")
            snippet = result.get("snippet", "")
            
            # Try to fetch the actual page for more information
            page_content = await self.fetch_page_content(url)
            
            # Extract information from result and page content
            candidate_info = {
                "source_url": url,
                "source_platform": self.identify_platform(url),
                "title": title,
                "snippet": snippet,
                "page_content": page_content
            }
            
            # Extract name
            candidate_info["name"] = self.extract_name(title, snippet, page_content)
            
            # Extract location
            candidate_info["location"] = self.extract_location(snippet, page_content)
            
            # Extract skills and experience
            candidate_info["detected_skills"] = self.extract_skills(snippet, page_content, skills)
            candidate_info["experience_indicators"] = self.extract_experience_indicators(snippet, page_content)
            
            # Extract contact information
            candidate_info["contact_info"] = self.extract_contact_info(page_content)
            
            # Extract bio/summary
            candidate_info["bio"] = self.extract_bio(snippet, page_content)
            
            # Only return if we have meaningful information
            if (candidate_info["name"] and candidate_info["name"] != "Unknown" and
                (candidate_info["detected_skills"] or candidate_info["experience_indicators"])):
                
                logger.debug(
                    "app/services/sourcing/xray_search.py: Extracted candidate info",
                    extra={
                        "name": candidate_info["name"],
                        "platform": candidate_info["source_platform"],
                        "skills": len(candidate_info["detected_skills"])
                    }
                )
                
                return candidate_info
            
            return None
            
        except Exception as e:
            logger.error(
                "app/services/sourcing/xray_search.py: Error extracting candidate info",
                extra={"url": result.get("link", ""), "error": str(e)}
            )
            return None
    
    async def fetch_page_content(self, url: str) -> str:
        """
        Fetch page content for additional information extraction.
        
        Args:
            url: URL to fetch
            
        Returns:
            Page content text or empty string if error
        """
        try:
            response = await self.http_client.get(url)
            response.raise_for_status()
            
            # Parse with BeautifulSoup and extract text
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text content
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text[:5000]  # Limit to first 5000 characters
            
        except Exception as e:
            logger.debug(f"app/services/sourcing/xray_search.py: Could not fetch page content: {url} - {e}")
            return ""
    
    def identify_platform(self, url: str) -> str:
        """Identify the platform/source from URL."""
        domain = urlparse(url).netloc.lower()
        
        if "linkedin.com" in domain:
            return "linkedin"
        elif "github.com" in domain:
            return "github"
        elif "stackoverflow.com" in domain:
            return "stackoverflow"
        elif "dev.to" in domain:
            return "dev.to"
        elif "medium.com" in domain:
            return "medium"
        else:
            return "web"
    
    def extract_name(self, title: str, snippet: str, content: str) -> str:
        """Extract candidate name from title, snippet, or content."""
        # Try to extract name from title (common pattern: "Name - Title" or "Name | Title")
        name_patterns = [
            r"^([A-Z][a-z]+ [A-Z][a-z]+)(?:\s*[-|]\s*)",  # "John Doe - Title"
            r"([A-Z][a-z]+ [A-Z][a-z]+)(?:\s*\|\s*)",      # "John Doe | Title"
            r"^([A-Z][a-z]+ [A-Z][a-z]+)",                  # "John Doe" at start
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, title)
            if match:
                name = match.group(1).strip()
                if len(name.split()) == 2 and all(part.isalpha() for part in name.split()):
                    return name
        
        # Try to extract from content (look for "I'm" or "My name is" patterns)
        content_patterns = [
            r"I'm ([A-Z][a-z]+ [A-Z][a-z]+)",
            r"My name is ([A-Z][a-z]+ [A-Z][a-z]+)",
            r"Hi,? I'm ([A-Z][a-z]+ [A-Z][a-z]+)"
        ]
        
        for pattern in content_patterns:
            match = re.search(pattern, content[:1000])  # Search in first 1000 chars
            if match:
                name = match.group(1).strip()
                if len(name.split()) == 2:
                    return name
        
        return "Unknown"
    
    def extract_location(self, snippet: str, content: str) -> Optional[str]:
        """Extract location information."""
        text = (snippet + " " + content[:1000]).lower()
        
        # Common location patterns
        location_patterns = [
            r"(?:based in|located in|from|in)\s+([A-Z][a-z]+(?:,?\s+[A-Z][a-z]+)*)",
            r"([A-Z][a-z]+,\s*[A-Z]{2})",  # City, State
            r"([A-Z][a-z]+,\s*[A-Z][a-z]+)",  # City, Country
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                location = match.group(1).strip()
                if 3 <= len(location) <= 50:  # Reasonable location length
                    return location
        
        return None
    
    def extract_skills(self, snippet: str, content: str, required_skills: List[str]) -> List[str]:
        """Extract technical skills from text."""
        text = (snippet + " " + content).lower()
        detected_skills = []
        
        # Check for required skills
        for skill in required_skills:
            if skill.lower() in text:
                detected_skills.append(skill)
        
        # Check for common technical skills
        common_skills = [
            "python", "javascript", "java", "c++", "c#", "go", "rust", "php", "ruby",
            "react", "angular", "vue", "node.js", "express", "django", "flask",
            "postgresql", "mysql", "mongodb", "redis", "aws", "azure", "docker",
            "kubernetes", "git", "linux", "agile", "scrum", "rest", "api"
        ]
        
        for skill in common_skills:
            if skill.lower() in text and skill not in detected_skills:
                detected_skills.append(skill)
        
        return detected_skills[:10]  # Limit to top 10
    
    def extract_experience_indicators(self, snippet: str, content: str) -> List[str]:
        """Extract experience indicators and achievements."""
        text = snippet + " " + content
        indicators = []
        
        # Experience patterns
        exp_patterns = [
            r"(\d+\+?\s*years?\s*(?:of\s+)?experience)",
            r"(senior|lead|principal|staff)\s+(?:developer|engineer)",
            r"(founded|created|built|developed)\s+\w+",
            r"(published|authored|wrote)\s+\w+",
            r"(speaker|presenter)\s+at",
            r"(contributor|maintainer)\s+(?:of|to)",
        ]
        
        for pattern in exp_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = " ".join(match)
                indicators.append(match.strip())
        
        return indicators[:5]  # Limit to top 5
    
    def extract_contact_info(self, content: str) -> Dict[str, str]:
        """Extract contact information from content."""
        contact_info = {}
        
        # Email pattern
        email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        email_match = re.search(email_pattern, content)
        if email_match:
            contact_info["email"] = email_match.group()
        
        # Social media patterns
        social_patterns = {
            "linkedin": r"linkedin\.com/in/([a-zA-Z0-9-]+)",
            "github": r"github\.com/([a-zA-Z0-9-]+)",
            "twitter": r"twitter\.com/([a-zA-Z0-9_]+)"
        }
        
        for platform, pattern in social_patterns.items():
            match = re.search(pattern, content)
            if match:
                contact_info[platform] = match.group()
        
        return contact_info
    
    def extract_bio(self, snippet: str, content: str) -> str:
        """Extract bio/summary from content."""
        # Use snippet as primary source, supplement with content
        bio = snippet
        
        if content:
            # Look for "about" or "bio" sections
            about_patterns = [
                r"(?i)about\s+me[:\s]*([^.]{100,500})",
                r"(?i)bio[:\s]*([^.]{100,500})",
                r"(?i)summary[:\s]*([^.]{100,500})"
            ]
            
            for pattern in about_patterns:
                match = re.search(pattern, content)
                if match:
                    potential_bio = match.group(1).strip()
                    if len(potential_bio) > len(bio):
                        bio = potential_bio
                    break
        
        return bio[:300] if bio else ""  # Limit to 300 characters
    
    def calculate_xray_score(self, candidate_info: Dict[str, Any], skills: List[str]) -> float:
        """
        Calculate relevance score for X-Ray found candidate.
        
        Args:
            candidate_info: Candidate information dictionary
            skills: Required skills list
            
        Returns:
            Score between 0.0 and 100.0
        """
        score = 0.0
        
        # Platform-based scoring
        platform = candidate_info.get("source_platform", "")
        if platform == "linkedin":
            score += 20  # LinkedIn profiles are high value
        elif platform == "github":
            score += 25  # GitHub profiles show actual code
        elif platform in ["stackoverflow", "dev.to"]:
            score += 15  # Developer community participation
        else:
            score += 10  # Other web presence
        
        # Skill matching score (0-40 points)
        detected_skills = candidate_info.get("detected_skills", [])
        skill_matches = []
        
        for skill in skills:
            if skill.lower() in [s.lower() for s in detected_skills]:
                score += 8  # Strong skill match
                skill_matches.append(skill)
        
        candidate_info["skill_matches"] = skill_matches
        
        # Experience indicators score (0-20 points)
        experience_indicators = candidate_info.get("experience_indicators", [])
        score += min(20, len(experience_indicators) * 4)
        
        # Contact information bonus (0-10 points)
        contact_info = candidate_info.get("contact_info", {})
        if contact_info.get("email"):
            score += 5
        if contact_info.get("linkedin") or contact_info.get("github"):
            score += 3
        if len(contact_info) > 2:
            score += 2
        
        # Bio/content quality bonus (0-10 points)
        bio = candidate_info.get("bio", "")
        if bio and len(bio) > 100:
            score += 5
        if bio and len(bio) > 200:
            score += 3
        if candidate_info.get("page_content") and len(candidate_info.get("page_content", "")) > 1000:
            score += 2
        
        logger.debug(
            "app/services/sourcing/xray_search.py: Calculated X-Ray score",
            extra={
                "name": candidate_info.get("name"),
                "platform": platform,
                "score": score,
                "skill_matches": len(skill_matches),
                "experience_indicators": len(experience_indicators)
            }
        )
        
        return min(100.0, score)
    
    def create_candidate_profile(self, candidate_info: Dict[str, Any], skills: List[str]) -> CandidateProfile:
        """
        Create candidate profile from X-Ray search result.
        
        Args:
            candidate_info: Candidate information dictionary
            skills: Required skills list
            
        Returns:
            CandidateProfile object
        """
        # Calculate score and get skill matches
        score = self.calculate_xray_score(candidate_info, skills)
        skill_matches = candidate_info.get("skill_matches", [])
        
        # Extract contact information
        contact_info = candidate_info.get("contact_info", {})
        email = contact_info.get("email")
        
        # Build source URLs
        source_urls = {"xray": candidate_info.get("source_url", "")}
        if contact_info.get("linkedin"):
            source_urls["linkedin"] = contact_info["linkedin"]
        if contact_info.get("github"):
            source_urls["github"] = contact_info["github"]
        
        # Build candidate profile
        profile = CandidateProfile(
            id=uuid4(),
            name=candidate_info.get("name", "Unknown"),
            headline=candidate_info.get("bio")[:200] if candidate_info.get("bio") else None,
            location=candidate_info.get("location"),
            email=email,
            skill_matches=skill_matches,
            all_skills=candidate_info.get("detected_skills", []),
            score=score,
            sources=["xray"],
            source_urls=source_urls,
            extra_data={
                "xray": {
                    "source_platform": candidate_info.get("source_platform"),
                    "source_url": candidate_info.get("source_url"),
                    "title": candidate_info.get("title", ""),
                    "snippet": candidate_info.get("snippet", ""),
                    "bio": candidate_info.get("bio", ""),
                    "detected_skills": candidate_info.get("detected_skills", []),
                    "experience_indicators": candidate_info.get("experience_indicators", []),
                    "contact_info": contact_info
                }
            }
        )
        
        return profile


async def search_xray(
    skills: List[str],
    location: Optional[str] = None,
    limit: int = 25
) -> List[CandidateProfile]:
    """
    Search for candidates using Google X-Ray techniques across multiple platforms.
    
    Args:
        skills: List of required technical skills
        location: Optional location filter
        limit: Maximum number of candidates to return
        
    Returns:
        List of candidate profiles from X-Ray search
    """
    logger.info(
        "app/services/sourcing/xray_search.py: Starting X-Ray candidate search",
        extra={"skills": skills, "location": location, "limit": limit}
    )
    
    async with XRaySearcher() as searcher:
        # Build search queries
        queries = searcher.build_xray_queries(skills, location)
        
        # Execute all queries concurrently
        search_tasks = [
            searcher.execute_search_query(query, max_results=10)
            for query in queries
        ]
        
        search_results_list = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        # Flatten and deduplicate results
        all_results = []
        seen_urls = set()
        
        for search_results in search_results_list:
            if isinstance(search_results, Exception):
                logger.debug(f"app/services/sourcing/xray_search.py: Search error: {search_results}")
                continue
            
            for result in search_results:
                url = result.get("link", "")
                if url not in seen_urls:
                    seen_urls.add(url)
                    all_results.append(result)
        
        if not all_results:
            logger.warning("app/services/sourcing/xray_search.py: No search results found")
            return []
        
        # Extract candidate information with concurrency control
        semaphore = asyncio.Semaphore(5)  # Limit concurrent page fetches
        
        async def extract_with_semaphore(result):
            async with semaphore:
                await asyncio.sleep(0.2)  # Rate limiting
                return await searcher.extract_candidate_info(result, skills)
        
        # Process results concurrently
        extraction_tasks = [extract_with_semaphore(result) for result in all_results[:limit * 2]]
        candidate_info_list = await asyncio.gather(*extraction_tasks, return_exceptions=True)
        
        # Create candidate profiles
        candidates = []
        for candidate_info in candidate_info_list:
            if isinstance(candidate_info, Exception):
                logger.debug(f"app/services/sourcing/xray_search.py: Extraction error: {candidate_info}")
                continue
            
            if candidate_info is None:
                continue
            
            try:
                candidate = searcher.create_candidate_profile(candidate_info, skills)
                
                # Filter candidates with minimum requirements
                if (candidate.score >= 15.0 and  # Minimum score for X-Ray results
                    len(candidate.skill_matches) > 0):  # Must have skill matches
                    candidates.append(candidate)
                
            except Exception as e:
                logger.error(
                    "app/services/sourcing/xray_search.py: Error creating candidate profile",
                    extra={"error": str(e), "candidate": candidate_info.get("name", "unknown")}
                )
        
        # Sort by score and limit results
        candidates.sort(key=lambda c: c.score, reverse=True)
        final_candidates = candidates[:limit]
        
        logger.info(
            "app/services/sourcing/xray_search.py: X-Ray search completed",
            extra={
                "queries_executed": len(queries),
                "search_results_found": len(all_results),
                "candidate_info_extracted": len([c for c in candidate_info_list if c is not None]),
                "qualified_candidates": len(final_candidates),
                "top_score": final_candidates[0].score if final_candidates else 0
            }
        )
        
        return final_candidates