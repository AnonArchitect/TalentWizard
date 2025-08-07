"""
Candidate search and management API endpoints.
Handles candidate sourcing, ranking, and shortlist management.
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from typing import List, Dict, Any, Optional
from uuid import UUID
from loguru import logger

from ..db.database import get_database_session
from ..db.schemas import CandidateSearchIn, CandidateProfile, CandidateSearchOut, ShortlistIn, ShortlistOut
from ..db.models import Job, Candidate, Shortlist
from ..services.sourcing.github_search import search_github
from ..services.sourcing.stackoverflow_search import search_stackoverflow
from ..services.sourcing.kaggle_search import search_kaggle
from ..services.sourcing.xray_search import search_xray
from ..services.ranking import rank_candidates, filter_candidates
from ..routers.auth_dep import get_current_user_id


# Create router
router = APIRouter(
    prefix="/jobs",
    tags=["Candidate Sourcing"],
    responses={404: {"description": "Not found"}}
)


@router.post(
    "/{job_id}/candidates",
    response_model=CandidateSearchOut,
    summary="Search for Candidates",
    description="Search for candidates across multiple platforms based on job requirements"
)
async def search_candidates(
    job_id: UUID,
    search_input: CandidateSearchIn,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> CandidateSearchOut:
    """
    Search for candidates across multiple platforms (GitHub, Stack Overflow, Kaggle, X-Ray).
    
    This endpoint:
    1. Validates job ownership and retrieves job details
    2. Searches across specified platforms concurrently
    3. Ranks and filters candidates using sophisticated algorithms
    4. Saves qualified candidates to database
    5. Returns ranked candidate list with search metadata
    
    Args:
        job_id: Job ID to search candidates for
        search_input: Search parameters and filters
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        Search results with ranked candidates and metadata
        
    Raises:
        HTTPException: If job not found, access denied, or search fails
    """
    logger.info(
        "app/routers/candidates.py: Starting candidate search",
        extra={
            "job_id": str(job_id),
            "user_id": current_user_id,
            "skills": search_input.skills,
            "platforms": search_input.platforms,
            "max_results": search_input.max_results
        }
    )
    
    try:
        # Verify job exists and user has access
        result = await db.execute(
            select(Job).where(and_(Job.id == job_id, Job.created_by == UUID(current_user_id)))
        )
        job = result.scalar_one_or_none()
        
        if not job:
            logger.warning(
                "app/routers/candidates.py: Job not found or access denied",
                extra={"job_id": str(job_id), "user_id": current_user_id}
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found or you don't have access to it"
            )
        
        # Update job status to searching
        job.status = "searching"
        await db.commit()
        
        # Prepare search parameters
        search_skills = search_input.skills
        location = search_input.location
        per_platform_limit = max(10, search_input.max_results // len(search_input.platforms))
        
        # Execute searches across platforms concurrently
        search_tasks = []
        platform_results = {}
        
        if "github" in search_input.platforms:
            search_tasks.append(("github", search_github(search_skills, location, per_platform_limit)))
        
        if "stackoverflow" in search_input.platforms:
            search_tasks.append(("stackoverflow", search_stackoverflow(search_skills, location, per_platform_limit)))
        
        if "kaggle" in search_input.platforms:
            search_tasks.append(("kaggle", search_kaggle(search_skills, location, per_platform_limit)))
        
        if "xray" in search_input.platforms:
            search_tasks.append(("xray", search_xray(search_skills, location, per_platform_limit)))
        
        # Execute all searches concurrently
        search_start_time = asyncio.get_event_loop().time()
        
        search_results = await asyncio.gather(
            *[task for _, task in search_tasks],
            return_exceptions=True
        )
        
        search_end_time = asyncio.get_event_loop().time()
        search_duration = search_end_time - search_start_time
        
        # Process search results
        all_candidates = []
        for i, (platform_name, _) in enumerate(search_tasks):
            result = search_results[i]
            
            if isinstance(result, Exception):
                logger.error(
                    f"app/routers/candidates.py: {platform_name} search failed",
                    extra={"error": str(result), "job_id": str(job_id)}
                )
                platform_results[platform_name] = 0
            else:
                candidates = result or []
                all_candidates.extend(candidates)
                platform_results[platform_name] = len(candidates)
                logger.info(
                    f"app/routers/candidates.py: {platform_name} search completed",
                    extra={"candidates_found": len(candidates), "job_id": str(job_id)}
                )
        
        if not all_candidates:
            logger.warning(
                "app/routers/candidates.py: No candidates found across all platforms",
                extra={"job_id": str(job_id), "platforms": search_input.platforms}
            )
            
            # Update job status
            job.status = "completed"
            await db.commit()
            
            return CandidateSearchOut(
                candidates=[],
                total_found=0,
                search_metadata={
                    "search_duration_seconds": search_duration,
                    "platforms_searched": search_input.platforms,
                    "skills_searched": search_skills,
                    "location_filter": location
                },
                platform_results=platform_results
            )
        
        # Rank candidates using sophisticated algorithm
        logger.info(
            "app/routers/candidates.py: Ranking candidates",
            extra={"total_candidates": len(all_candidates), "job_id": str(job_id)}
        )
        
        ranked_candidates = rank_candidates(all_candidates, job.skills or search_skills)
        
        # Apply filters
        filtered_candidates = filter_candidates(
            ranked_candidates,
            min_score=search_input.min_score,
            max_results=search_input.max_results,
            exclude_contacted=search_input.exclude_contacted,
            location_filter=search_input.location
        )
        
        # Save candidates to database
        saved_count = 0
        for candidate in filtered_candidates:
            try:
                # Check if candidate already exists for this job
                existing_result = await db.execute(
                    select(Candidate).where(
                        and_(
                            Candidate.job_id == job_id,
                            or_(
                                Candidate.name == candidate.name,
                                Candidate.email == candidate.email
                            )
                        )
                    )
                )
                existing_candidate = existing_result.scalar_one_or_none()
                
                if existing_candidate:
                    # Update existing candidate with new information
                    existing_candidate.skill_matches = candidate.skill_matches
                    existing_candidate.all_skills = candidate.all_skills
                    existing_candidate.score = candidate.score
                    existing_candidate.sources = candidate.sources
                    existing_candidate.source_urls = candidate.source_urls
                    existing_candidate.extra_data = candidate.extra_data
                else:
                    # Create new candidate record
                    db_candidate = Candidate(
                        id=candidate.id,
                        job_id=job_id,
                        name=candidate.name,
                        headline=candidate.headline,
                        location=candidate.location,
                        email=candidate.email,
                        skill_matches=candidate.skill_matches,
                        all_skills=candidate.all_skills,
                        score=candidate.score,
                        sources=candidate.sources,
                        source_urls=candidate.source_urls,
                        extra_data=candidate.extra_data
                    )
                    db.add(db_candidate)
                
                saved_count += 1
                
            except Exception as e:
                logger.error(
                    "app/routers/candidates.py: Error saving candidate to database",
                    extra={
                        "candidate_name": candidate.name,
                        "job_id": str(job_id),
                        "error": str(e)
                    }
                )
        
        # Update job status to completed
        job.status = "completed"
        await db.commit()
        
        # Prepare search metadata
        search_metadata = {
            "search_duration_seconds": search_duration,
            "platforms_searched": search_input.platforms,
            "skills_searched": search_skills,
            "location_filter": location,
            "total_candidates_found": len(all_candidates),
            "candidates_after_ranking": len(ranked_candidates),
            "candidates_after_filtering": len(filtered_candidates),
            "candidates_saved": saved_count,
            "average_score": sum(c.score for c in filtered_candidates) / len(filtered_candidates) if filtered_candidates else 0,
            "score_range": {
                "min": min(c.score for c in filtered_candidates) if filtered_candidates else 0,
                "max": max(c.score for c in filtered_candidates) if filtered_candidates else 0
            }
        }
        
        logger.info(
            "app/routers/candidates.py: Candidate search completed successfully",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "total_found": len(all_candidates),
                "final_candidates": len(filtered_candidates),
                "search_duration": search_duration,
                "platform_results": platform_results
            }
        )
        
        return CandidateSearchOut(
            candidates=filtered_candidates,
            total_found=len(all_candidates),
            search_metadata=search_metadata,
            platform_results=platform_results
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/candidates.py: Unexpected error during candidate search",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        
        # Update job status to indicate error
        try:
            job.status = "error"
            await db.commit()
        except:
            pass  # Ignore commit errors during error handling
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Candidate search failed. Please try again."
        )


@router.get(
    "/{job_id}/candidates",
    response_model=List[CandidateProfile],
    summary="Get Job Candidates",
    description="Retrieve previously found candidates for a job"
)
async def get_job_candidates(
    job_id: UUID,
    skip: int = Query(0, ge=0, description="Number of candidates to skip"),
    limit: int = Query(50, ge=1, le=200, description="Maximum candidates to return"),
    min_score: float = Query(0.0, ge=0.0, description="Minimum candidate score"),
    shortlisted_only: bool = Query(False, description="Return only shortlisted candidates"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> List[CandidateProfile]:
    """
    Retrieve candidates found for a specific job.
    
    Args:
        job_id: Job ID to get candidates for
        skip: Number of candidates to skip (pagination)
        limit: Maximum candidates to return
        min_score: Minimum candidate score filter
        shortlisted_only: Whether to return only shortlisted candidates
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        List of candidate profiles
        
    Raises:
        HTTPException: If job not found or access denied
    """
    logger.info(
        "app/routers/candidates.py: Retrieving job candidates",
        extra={
            "job_id": str(job_id),
            "user_id": current_user_id,
            "skip": skip,
            "limit": limit,
            "min_score": min_score,
            "shortlisted_only": shortlisted_only
        }
    )
    
    try:
        # Verify job access
        job_result = await db.execute(
            select(Job).where(and_(Job.id == job_id, Job.created_by == UUID(current_user_id)))
        )
        job = job_result.scalar_one_or_none()
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found or you don't have access to it"
            )
        
        # Build query for candidates
        query = select(Candidate).where(
            and_(
                Candidate.job_id == job_id,
                Candidate.score >= min_score
            )
        )
        
        # Add shortlist filter if requested
        if shortlisted_only:
            query = query.join(Shortlist).where(Shortlist.candidate_id == Candidate.id)
        
        # Add ordering and pagination
        query = query.order_by(Candidate.score.desc()).offset(skip).limit(limit)
        
        # Execute query
        result = await db.execute(query)
        db_candidates = result.scalars().all()
        
        # Convert to response models
        candidates = []
        for db_candidate in db_candidates:
            candidate = CandidateProfile(
                id=db_candidate.id,
                name=db_candidate.name,
                headline=db_candidate.headline,
                location=db_candidate.location,
                email=db_candidate.email,
                skill_matches=db_candidate.skill_matches or [],
                all_skills=db_candidate.all_skills or [],
                score=db_candidate.score,
                sources=db_candidate.sources or [],
                source_urls=db_candidate.source_urls or {},
                extra_data=db_candidate.extra_data or {},
                contacted=db_candidate.contacted,
                contact_method=db_candidate.contact_method,
                created_at=db_candidate.created_at,
                updated_at=db_candidate.updated_at
            )
            candidates.append(candidate)
        
        logger.info(
            "app/routers/candidates.py: Retrieved job candidates successfully",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "candidates_returned": len(candidates)
            }
        )
        
        return candidates
        
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/candidates.py: Error retrieving job candidates",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve candidates"
        )


@router.post(
    "/{job_id}/shortlist",
    response_model=ShortlistOut,
    summary="Shortlist Candidates",
    description="Add candidates to shortlist for further consideration"
)
async def shortlist_candidates(
    job_id: UUID,
    shortlist_input: ShortlistIn,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> ShortlistOut:
    """
    Add candidates to shortlist for a job.
    
    Args:
        job_id: Job ID
        shortlist_input: Shortlist parameters
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        Shortlist operation results
        
    Raises:
        HTTPException: If job not found, candidates invalid, or operation fails
    """
    logger.info(
        "app/routers/candidates.py: Shortlisting candidates",
        extra={
            "job_id": str(job_id),
            "user_id": current_user_id,
            "candidate_count": len(shortlist_input.candidate_ids)
        }
    )
    
    try:
        # Verify job access
        job_result = await db.execute(
            select(Job).where(and_(Job.id == job_id, Job.created_by == UUID(current_user_id)))
        )
        job = job_result.scalar_one_or_none()
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found or you don't have access to it"
            )
        
        # Verify all candidates exist and belong to this job
        candidates_result = await db.execute(
            select(Candidate).where(
                and_(
                    Candidate.job_id == job_id,
                    Candidate.id.in_(shortlist_input.candidate_ids)
                )
            )
        )
        candidates = candidates_result.scalars().all()
        
        if len(candidates) != len(shortlist_input.candidate_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more candidates not found for this job"
            )
        
        # Create shortlist entries
        shortlisted_count = 0
        shortlisted_ids = []
        
        for candidate_id in shortlist_input.candidate_ids:
            # Check if already shortlisted
            existing_result = await db.execute(
                select(Shortlist).where(
                    and_(
                        Shortlist.job_id == job_id,
                        Shortlist.candidate_id == candidate_id
                    )
                )
            )
            existing = existing_result.scalar_one_or_none()
            
            if existing:
                # Update existing shortlist entry
                existing.priority = shortlist_input.priority
                existing.notes = shortlist_input.notes
                existing.recruiter_score = shortlist_input.recruiter_score
                existing.created_by = UUID(current_user_id)
            else:
                # Create new shortlist entry
                shortlist_entry = Shortlist(
                    job_id=job_id,
                    candidate_id=candidate_id,
                    priority=shortlist_input.priority,
                    notes=shortlist_input.notes,
                    recruiter_score=shortlist_input.recruiter_score,
                    created_by=UUID(current_user_id)
                )
                db.add(shortlist_entry)
            
            shortlisted_count += 1
            shortlisted_ids.append(candidate_id)
        
        await db.commit()
        
        logger.info(
            "app/routers/candidates.py: Candidates shortlisted successfully",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "shortlisted_count": shortlisted_count
            }
        )
        
        return ShortlistOut(
            shortlisted_count=shortlisted_count,
            candidate_ids=shortlisted_ids
        )
        
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/candidates.py: Error shortlisting candidates",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to shortlist candidates"
        )