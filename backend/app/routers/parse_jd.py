"""
Job Description parsing API endpoints.
Handles JD upload, parsing, and requirement extraction using NLP.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any
from uuid import UUID
from loguru import logger

from ..db.database import get_database_session
from ..db.schemas import JDParseIn, JDParseOut
from ..db.models import Job
from ..services.nlp_parser import extract_requirements
from ..routers.auth_dep import get_current_user_id


# Create router
router = APIRouter(
    prefix="/parse_jd",
    tags=["Job Description Parsing"],
    responses={404: {"description": "Not found"}}
)


@router.post(
    "/",
    response_model=JDParseOut,
    summary="Parse Job Description",
    description="Extract skills, requirements, and metadata from raw job description text"
)
async def parse_job_description(
    jd_input: JDParseIn,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> JDParseOut:
    """
    Parse a job description and extract structured requirements.
    
    This endpoint uses NLP to analyze job descriptions and extract:
    - Job title and company information
    - Technical skills and requirements
    - Must-have vs nice-to-have qualifications
    - Experience level and location requirements
    - Remote work availability
    
    Args:
        jd_input: Job description parsing input
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        Parsed job requirements and metadata
        
    Raises:
        HTTPException: If parsing fails or input is invalid
    """
    logger.info(
        "app/routers/parse_jd.py: Starting job description parsing",
        extra={
            "user_id": current_user_id,
            "jd_length": len(jd_input.job_description),
            "company_override": jd_input.company_override
        }
    )
    
    try:
        # Extract requirements using NLP parser
        parsed_result = extract_requirements(
            job_description=jd_input.job_description,
            company_override=jd_input.company_override
        )
        
        # Create job record in database
        job_data = {
            "id": parsed_result.job_id,
            "title": parsed_result.title,
            "company_name": parsed_result.company_name,
            "raw_description": jd_input.job_description,
            "skills": parsed_result.skills,
            "must_have": parsed_result.must_have,
            "nice_to_have": parsed_result.nice_to_have,
            "location": parsed_result.location,
            "remote_ok": parsed_result.remote_ok,
            "experience_level": parsed_result.experience_level.value if parsed_result.experience_level else None,
            "created_by": UUID(current_user_id),
            "status": "parsed"
        }
        
        # Save to database
        job = Job(**job_data)
        db.add(job)
        await db.commit()
        await db.refresh(job)
        
        logger.info(
            "app/routers/parse_jd.py: Job description parsed and saved successfully",
            extra={
                "job_id": str(parsed_result.job_id),
                "user_id": current_user_id,
                "title": parsed_result.title,
                "skills_count": len(parsed_result.skills),
                "must_have_count": len(parsed_result.must_have),
                "nice_to_have_count": len(parsed_result.nice_to_have),
                "confidence_score": parsed_result.confidence_score
            }
        )
        
        return parsed_result
        
    except ValueError as e:
        logger.warning(
            "app/routers/parse_jd.py: Invalid job description input",
            extra={"user_id": current_user_id, "error": str(e)}
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid job description: {str(e)}"
        )
    
    except Exception as e:
        logger.error(
            "app/routers/parse_jd.py: Unexpected error during JD parsing",
            extra={
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to parse job description. Please try again."
        )


@router.get(
    "/{job_id}",
    response_model=JDParseOut,
    summary="Get Parsed Job Details",
    description="Retrieve previously parsed job description details"
)
async def get_parsed_job(
    job_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> JDParseOut:
    """
    Retrieve details of a previously parsed job description.
    
    Args:
        job_id: Job ID from previous parsing
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        Parsed job requirements and metadata
        
    Raises:
        HTTPException: If job not found or access denied
    """
    logger.info(
        "app/routers/parse_jd.py: Retrieving parsed job details",
        extra={"job_id": str(job_id), "user_id": current_user_id}
    )
    
    try:
        # Query job from database
        result = await db.execute(
            f"SELECT * FROM jobs WHERE id = '{job_id}' AND created_by = '{current_user_id}'"
        )
        job = result.fetchone()
        
        if not job:
            logger.warning(
                "app/routers/parse_jd.py: Job not found or access denied",
                extra={"job_id": str(job_id), "user_id": current_user_id}
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found or you don't have access to it"
            )
        
        # Convert to response model
        response = JDParseOut(
            job_id=job.id,
            title=job.title,
            company_name=job.company_name,
            location=job.location,
            skills=job.skills or [],
            must_have=job.must_have or [],
            nice_to_have=job.nice_to_have or [],
            experience_level=job.experience_level,
            remote_ok=job.remote_ok or False,
            confidence_score=0.8,  # Default confidence for stored jobs
            created_at=job.created_at
        )
        
        logger.info(
            "app/routers/parse_jd.py: Retrieved parsed job details successfully",
            extra={"job_id": str(job_id), "user_id": current_user_id, "title": job.title}
        )
        
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/parse_jd.py: Error retrieving parsed job",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve job details"
        )


@router.put(
    "/{job_id}",
    response_model=JDParseOut,
    summary="Update Job Requirements",
    description="Update extracted job requirements after manual review"
)
async def update_job_requirements(
    job_id: UUID,
    updates: Dict[str, Any],
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> JDParseOut:
    """
    Update job requirements after manual review by recruiter.
    
    Allows recruiters to refine the automatically extracted requirements:
    - Modify skills lists
    - Update must-have vs nice-to-have classifications
    - Correct job title or company information
    - Adjust location and remote work settings
    
    Args:
        job_id: Job ID to update
        updates: Dictionary of fields to update
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        Updated job requirements
        
    Raises:
        HTTPException: If job not found, access denied, or update fails
    """
    logger.info(
        "app/routers/parse_jd.py: Updating job requirements",
        extra={
            "job_id": str(job_id),
            "user_id": current_user_id,
            "update_fields": list(updates.keys())
        }
    )
    
    try:
        # Find and verify job ownership
        result = await db.execute(
            f"SELECT * FROM jobs WHERE id = '{job_id}' AND created_by = '{current_user_id}'"
        )
        job = result.fetchone()
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found or you don't have access to it"
            )
        
        # Validate and apply updates
        allowed_fields = {
            "title", "company_name", "location", "skills", "must_have", 
            "nice_to_have", "experience_level", "remote_ok"
        }
        
        update_data = {}
        for field, value in updates.items():
            if field in allowed_fields:
                update_data[field] = value
            else:
                logger.warning(
                    f"app/routers/parse_jd.py: Ignoring invalid update field: {field}",
                    extra={"job_id": str(job_id), "user_id": current_user_id}
                )
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid fields provided for update"
            )
        
        # Update job in database
        update_query = f"UPDATE jobs SET {', '.join(f'{k} = %s' for k in update_data.keys())} WHERE id = %s"
        await db.execute(update_query, list(update_data.values()) + [str(job_id)])
        await db.commit()
        
        # Fetch updated job
        result = await db.execute(f"SELECT * FROM jobs WHERE id = '{job_id}'")
        updated_job = result.fetchone()
        
        # Convert to response model
        response = JDParseOut(
            job_id=updated_job.id,
            title=updated_job.title,
            company_name=updated_job.company_name,
            location=updated_job.location,
            skills=updated_job.skills or [],
            must_have=updated_job.must_have or [],
            nice_to_have=updated_job.nice_to_have or [],
            experience_level=updated_job.experience_level,
            remote_ok=updated_job.remote_ok or False,
            confidence_score=0.9,  # Higher confidence after manual review
            created_at=updated_job.created_at
        )
        
        logger.info(
            "app/routers/parse_jd.py: Job requirements updated successfully",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "updated_fields": list(update_data.keys())
            }
        )
        
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/parse_jd.py: Error updating job requirements",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update job requirements"
        )