"""
Candidate ranking and scoring system for AI Sourcer MVP.
Implements sophisticated ranking algorithms to prioritize the best-fit candidates.
"""

import math
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter
from datetime import datetime, timedelta
from loguru import logger

from ..db.schemas import CandidateProfile
from ..config import settings


class CandidateRanker:
    """Advanced candidate ranking system with multiple scoring factors."""
    
    def __init__(self):
        """Initialize the candidate ranker with scoring weights."""
        # Scoring weights (must sum to 1.0)
        self.weights = {
            "skill_match": 0.35,      # How well skills match requirements
            "platform_score": 0.25,   # Original platform-specific score
            "diversity": 0.15,        # Source diversity bonus
            "experience": 0.15,       # Experience indicators
            "availability": 0.10      # Contact availability and recency
        }
        
        # Platform reliability scores
        self.platform_reliability = {
            "github": 0.9,
            "stackoverflow": 0.85,
            "linkedin": 0.95,
            "kaggle": 0.8,
            "xray": 0.7,
            "web": 0.6
        }
        
        logger.info(
            "app/services/ranking.py: Candidate ranker initialized",
            extra={"weights": self.weights, "platform_reliability": self.platform_reliability}
        )
    
    def calculate_skill_match_score(self, candidate: CandidateProfile, required_skills: List[str]) -> float:
        """
        Calculate skill matching score based on overlap and skill importance.
        
        Args:
            candidate: Candidate profile
            required_skills: Required skills for the job
            
        Returns:
            Skill match score between 0.0 and 100.0
        """
        if not required_skills:
            return 50.0  # Neutral score if no requirements
        
        # Get candidate skills (both matched and all detected)
        candidate_skills = set(skill.lower() for skill in candidate.skill_matches)
        all_candidate_skills = set(skill.lower() for skill in candidate.all_skills)
        required_skills_lower = set(skill.lower() for skill in required_skills)
        
        # Direct skill matches (high weight)
        direct_matches = candidate_skills & required_skills_lower
        direct_match_score = (len(direct_matches) / len(required_skills_lower)) * 70
        
        # Related skill matches (medium weight)
        related_matches = (all_candidate_skills & required_skills_lower) - direct_matches
        related_match_score = (len(related_matches) / len(required_skills_lower)) * 20
        
        # Skill breadth bonus (low weight)
        skill_breadth = min(len(all_candidate_skills) / 10, 1.0) * 10  # Up to 10 points
        
        total_score = direct_match_score + related_match_score + skill_breadth
        
        logger.debug(
            "app/services/ranking.py: Calculated skill match score",
            extra={
                "candidate_name": candidate.name,
                "direct_matches": len(direct_matches),
                "related_matches": len(related_matches),
                "skill_breadth": len(all_candidate_skills),
                "score": total_score
            }
        )
        
        return min(100.0, total_score)
    
    def calculate_platform_score(self, candidate: CandidateProfile) -> float:
        """
        Calculate weighted platform score based on source reliability.
        
        Args:
            candidate: Candidate profile
            
        Returns:
            Platform-weighted score between 0.0 and 100.0
        """
        if not candidate.sources:
            return candidate.score
        
        # Weight the original score by platform reliability
        total_weight = 0
        weighted_score = 0
        
        for source in candidate.sources:
            reliability = self.platform_reliability.get(source.lower(), 0.5)
            weighted_score += candidate.score * reliability
            total_weight += reliability
        
        if total_weight == 0:
            return candidate.score
        
        final_score = weighted_score / total_weight
        
        logger.debug(
            "app/services/ranking.py: Calculated platform score",
            extra={
                "candidate_name": candidate.name,
                "sources": candidate.sources,
                "original_score": candidate.score,
                "platform_weighted_score": final_score
            }
        )
        
        return final_score
    
    def calculate_diversity_score(self, candidate: CandidateProfile, all_candidates: List[CandidateProfile]) -> float:
        """
        Calculate diversity bonus to promote varied candidate sources.
        
        Args:
            candidate: Candidate profile
            all_candidates: All candidates in the pool
            
        Returns:
            Diversity score between 0.0 and 100.0
        """
        if not all_candidates:
            return 50.0
        
        # Count source distribution
        source_counts = Counter()
        for c in all_candidates:
            for source in c.sources:
                source_counts[source] += 1
        
        # Calculate diversity bonus (inverse of source popularity)
        diversity_score = 0
        for source in candidate.sources:
            source_count = source_counts.get(source, 1)
            total_candidates = len(all_candidates)
            
            # Less common sources get higher diversity scores
            source_rarity = 1 - (source_count / total_candidates)
            diversity_score += source_rarity * 100
        
        # Average across sources
        if candidate.sources:
            diversity_score /= len(candidate.sources)
        else:
            diversity_score = 0
        
        logger.debug(
            "app/services/ranking.py: Calculated diversity score",
            extra={
                "candidate_name": candidate.name,
                "sources": candidate.sources,
                "diversity_score": diversity_score
            }
        )
        
        return diversity_score
    
    def calculate_experience_score(self, candidate: CandidateProfile) -> float:
        """
        Calculate experience score based on profile indicators.
        
        Args:
            candidate: Candidate profile
            
        Returns:
            Experience score between 0.0 and 100.0
        """
        score = 0
        
        # GitHub-specific experience indicators
        if "github" in candidate.sources:
            github_data = candidate.extra_data.get("github", {})
            
            # Repository count
            repos = github_data.get("public_repos", 0)
            if repos >= 50:
                score += 25
            elif repos >= 20:
                score += 20
            elif repos >= 10:
                score += 15
            elif repos >= 5:
                score += 10
            
            # Follower count
            followers = github_data.get("followers", 0)
            if followers >= 100:
                score += 15
            elif followers >= 50:
                score += 12
            elif followers >= 20:
                score += 8
            elif followers >= 10:
                score += 5
            
            # Star count
            stars = github_data.get("total_stars", 0)
            if stars >= 100:
                score += 10
            elif stars >= 50:
                score += 8
            elif stars >= 20:
                score += 5
            elif stars >= 5:
                score += 3
        
        # Stack Overflow experience indicators
        if "stackoverflow" in candidate.sources:
            so_data = candidate.extra_data.get("stackoverflow", {})
            
            # Reputation
            reputation = so_data.get("reputation", 0)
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
            
            # Badge count
            badges = so_data.get("badges", {})
            gold = badges.get("gold", 0)
            silver = badges.get("silver", 0)
            score += min(10, gold * 2 + silver * 1)
        
        # Kaggle experience indicators
        if "kaggle" in candidate.sources:
            kaggle_data = candidate.extra_data.get("kaggle", {})
            
            # Tier-based scoring
            tier = kaggle_data.get("tier", "").lower()
            if "grandmaster" in tier:
                score += 40
            elif "master" in tier:
                score += 35
            elif "expert" in tier:
                score += 25
            elif "contributor" in tier:
                score += 15
            
            # Competition medals
            comp_stats = kaggle_data.get("competition_stats", {})
            gold_medals = comp_stats.get("gold_medals", 0)
            silver_medals = comp_stats.get("silver_medals", 0)
            bronze_medals = comp_stats.get("bronze_medals", 0)
            score += gold_medals * 5 + silver_medals * 3 + bronze_medals * 1
        
        # X-Ray experience indicators
        if "xray" in candidate.sources:
            xray_data = candidate.extra_data.get("xray", {})
            experience_indicators = xray_data.get("experience_indicators", [])
            
            # Count experience-related mentions
            for indicator in experience_indicators:
                indicator_lower = indicator.lower()
                if any(term in indicator_lower for term in ["senior", "lead", "principal", "architect"]):
                    score += 10
                elif any(term in indicator_lower for term in ["years", "experience"]):
                    score += 5
                elif any(term in indicator_lower for term in ["founded", "created", "built"]):
                    score += 8
        
        # Normalize score
        final_score = min(100.0, score)
        
        logger.debug(
            "app/services/ranking.py: Calculated experience score",
            extra={
                "candidate_name": candidate.name,
                "sources": candidate.sources,
                "experience_score": final_score
            }
        )
        
        return final_score
    
    def calculate_availability_score(self, candidate: CandidateProfile) -> float:
        """
        Calculate availability score based on contact info and recent activity.
        
        Args:
            candidate: Candidate profile
            
        Returns:
            Availability score between 0.0 and 100.0
        """
        score = 0
        
        # Email availability bonus
        if candidate.email:
            score += 30
        
        # Contact method diversity
        contact_methods = 0
        if candidate.email:
            contact_methods += 1
        
        # Check for additional contact methods in source URLs
        if candidate.source_urls:
            if candidate.source_urls.get("linkedin"):
                contact_methods += 1
            if candidate.source_urls.get("github"):
                contact_methods += 1
            if candidate.source_urls.get("twitter"):
                contact_methods += 1
        
        score += min(20, contact_methods * 7)  # Up to 20 points for contact diversity
        
        # Recent activity indicators
        for source in candidate.sources:
            source_data = candidate.extra_data.get(source, {})
            
            # GitHub recent activity
            if source == "github":
                updated_at = source_data.get("updated_at")
                if updated_at:
                    try:
                        last_update = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
                        days_since_update = (datetime.utcnow().replace(tzinfo=None) - 
                                           last_update.replace(tzinfo=None)).days
                        
                        if days_since_update <= 7:
                            score += 25
                        elif days_since_update <= 30:
                            score += 20
                        elif days_since_update <= 90:
                            score += 15
                        elif days_since_update <= 180:
                            score += 10
                        elif days_since_update <= 365:
                            score += 5
                    except:
                        pass  # Ignore date parsing errors
            
            # Other activity indicators
            if source_data.get("hireable"):  # GitHub hireable flag
                score += 15
        
        # Already contacted penalty
        if candidate.contacted:
            score *= 0.3  # Significant penalty for already contacted candidates
        
        final_score = min(100.0, score)
        
        logger.debug(
            "app/services/ranking.py: Calculated availability score",
            extra={
                "candidate_name": candidate.name,
                "has_email": bool(candidate.email),
                "contact_methods": contact_methods,
                "contacted": candidate.contacted,
                "availability_score": final_score
            }
        )
        
        return final_score
    
    def calculate_composite_score(
        self, 
        candidate: CandidateProfile, 
        required_skills: List[str],
        all_candidates: List[CandidateProfile]
    ) -> float:
        """
        Calculate composite ranking score using all factors.
        
        Args:
            candidate: Candidate profile
            required_skills: Required skills for the job
            all_candidates: All candidates in the pool
            
        Returns:
            Composite score between 0.0 and 100.0
        """
        # Calculate individual scores
        skill_score = self.calculate_skill_match_score(candidate, required_skills)
        platform_score = self.calculate_platform_score(candidate)
        diversity_score = self.calculate_diversity_score(candidate, all_candidates)
        experience_score = self.calculate_experience_score(candidate)
        availability_score = self.calculate_availability_score(candidate)
        
        # Calculate weighted composite score
        composite_score = (
            skill_score * self.weights["skill_match"] +
            platform_score * self.weights["platform_score"] +
            diversity_score * self.weights["diversity"] +
            experience_score * self.weights["experience"] +
            availability_score * self.weights["availability"]
        )
        
        logger.debug(
            "app/services/ranking.py: Calculated composite score",
            extra={
                "candidate_name": candidate.name,
                "skill_score": skill_score,
                "platform_score": platform_score,
                "diversity_score": diversity_score,
                "experience_score": experience_score,
                "availability_score": availability_score,
                "composite_score": composite_score
            }
        )
        
        return composite_score
    
    def add_ranking_metadata(
        self, 
        candidate: CandidateProfile, 
        composite_score: float,
        rank: int,
        total_candidates: int
    ) -> None:
        """
        Add ranking metadata to candidate profile.
        
        Args:
            candidate: Candidate profile to update
            composite_score: Calculated composite score
            rank: Candidate's rank (1-based)
            total_candidates: Total number of candidates
        """
        # Update the candidate's score with the composite score
        candidate.score = composite_score
        
        # Add ranking metadata to extra_data
        if "ranking" not in candidate.extra_data:
            candidate.extra_data["ranking"] = {}
        
        candidate.extra_data["ranking"] = {
            "composite_score": composite_score,
            "rank": rank,
            "total_candidates": total_candidates,
            "percentile": ((total_candidates - rank + 1) / total_candidates) * 100,
            "ranking_timestamp": datetime.utcnow().isoformat(),
            "ranking_factors": {
                "skill_match_weight": self.weights["skill_match"],
                "platform_weight": self.weights["platform_score"],
                "diversity_weight": self.weights["diversity"],
                "experience_weight": self.weights["experience"],
                "availability_weight": self.weights["availability"]
            }
        }


def rank_candidates(
    candidates: List[CandidateProfile], 
    required_skills: List[str],
    custom_weights: Optional[Dict[str, float]] = None
) -> List[CandidateProfile]:
    """
    Rank candidates using sophisticated multi-factor scoring algorithm.
    
    Args:
        candidates: List of candidate profiles to rank
        required_skills: Required skills for the job
        custom_weights: Optional custom weights for ranking factors
        
    Returns:
        List of candidates sorted by composite ranking score (highest first)
        
    Raises:
        ValueError: If candidates list is empty or weights are invalid
    """
    if not candidates:
        logger.warning("app/services/ranking.py: No candidates provided for ranking")
        return []
    
    logger.info(
        "app/services/ranking.py: Starting candidate ranking process",
        extra={
            "candidate_count": len(candidates),
            "required_skills": required_skills,
            "custom_weights": custom_weights is not None
        }
    )
    
    # Initialize ranker
    ranker = CandidateRanker()
    
    # Apply custom weights if provided
    if custom_weights:
        # Validate weights sum to 1.0
        total_weight = sum(custom_weights.values())
        if not (0.95 <= total_weight <= 1.05):  # Allow small floating point errors
            raise ValueError(f"Custom weights must sum to 1.0, got {total_weight}")
        
        ranker.weights.update(custom_weights)
        logger.info(
            "app/services/ranking.py: Applied custom ranking weights",
            extra={"custom_weights": custom_weights}
        )
    
    # Calculate composite scores for all candidates
    scored_candidates = []
    for candidate in candidates:
        try:
            composite_score = ranker.calculate_composite_score(
                candidate, required_skills, candidates
            )
            scored_candidates.append((candidate, composite_score))
            
        except Exception as e:
            logger.error(
                "app/services/ranking.py: Error calculating score for candidate",
                extra={
                    "candidate_name": candidate.name,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            # Include candidate with original score as fallback
            scored_candidates.append((candidate, candidate.score))
    
    # Sort by composite score (highest first)
    scored_candidates.sort(key=lambda x: x[1], reverse=True)
    
    # Add ranking metadata and extract candidates
    ranked_candidates = []
    for rank, (candidate, composite_score) in enumerate(scored_candidates, 1):
        ranker.add_ranking_metadata(candidate, composite_score, rank, len(scored_candidates))
        ranked_candidates.append(candidate)
    
    # Log ranking results
    top_candidates = ranked_candidates[:5]
    logger.info(
        "app/services/ranking.py: Candidate ranking completed successfully",
        extra={
            "total_candidates": len(ranked_candidates),
            "top_5_scores": [c.score for c in top_candidates],
            "top_5_names": [c.name for c in top_candidates],
            "score_range": {
                "highest": ranked_candidates[0].score if ranked_candidates else 0,
                "lowest": ranked_candidates[-1].score if ranked_candidates else 0
            }
        }
    )
    
    return ranked_candidates


def filter_candidates(
    candidates: List[CandidateProfile],
    min_score: float = 0.0,
    max_results: Optional[int] = None,
    required_skills: Optional[List[str]] = None,
    exclude_contacted: bool = True,
    location_filter: Optional[str] = None
) -> List[CandidateProfile]:
    """
    Filter candidates based on various criteria.
    
    Args:
        candidates: List of candidate profiles to filter
        min_score: Minimum score threshold
        max_results: Maximum number of results to return
        required_skills: Skills that must be present in candidate matches
        exclude_contacted: Whether to exclude already contacted candidates
        location_filter: Optional location filter
        
    Returns:
        Filtered list of candidates
    """
    logger.info(
        "app/services/ranking.py: Starting candidate filtering",
        extra={
            "input_count": len(candidates),
            "min_score": min_score,
            "max_results": max_results,
            "required_skills": required_skills,
            "exclude_contacted": exclude_contacted,
            "location_filter": location_filter
        }
    )
    
    filtered_candidates = []
    
    for candidate in candidates:
        # Score threshold filter
        if candidate.score < min_score:
            continue
        
        # Contacted filter
        if exclude_contacted and candidate.contacted:
            continue
        
        # Required skills filter
        if required_skills:
            candidate_skills_lower = set(skill.lower() for skill in candidate.skill_matches)
            required_skills_lower = set(skill.lower() for skill in required_skills)
            
            # Must have at least one required skill
            if not (candidate_skills_lower & required_skills_lower):
                continue
        
        # Location filter
        if location_filter and candidate.location:
            if location_filter.lower() not in candidate.location.lower():
                continue
        
        filtered_candidates.append(candidate)
    
    # Limit results if specified
    if max_results:
        filtered_candidates = filtered_candidates[:max_results]
    
    logger.info(
        "app/services/ranking.py: Candidate filtering completed",
        extra={
            "input_count": len(candidates),
            "output_count": len(filtered_candidates),
            "filter_efficiency": len(filtered_candidates) / len(candidates) if candidates else 0
        }
    )
    
    return filtered_candidates