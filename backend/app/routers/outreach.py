"""
Outreach message generation API endpoints.
Handles AI-powered message creation and management for candidate outreach.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional
from uuid import UUID
from loguru import logger

from ..db.database import get_database_session
from ..db.schemas import OutreachIn, OutreachOut, CandidateProfile
from ..db.models import Job, Candidate, Message
from ..services.messaging import generate_outreach, generate_bulk_outreach
from ..routers.auth_dep import get_current_user_id


# Create router
router = APIRouter(
    prefix="/jobs",
    tags=["Outreach Messages"],
    responses={404: {"description": "Not found"}}
)


@router.post(
    "/{job_id}/candidates/{candidate_id}/outreach",
    response_model=OutreachOut,
    summary="Generate Outreach Message",
    description="Generate AI-powered personalized outreach message for a candidate"
)
async def generate_candidate_outreach(
    job_id: UUID,
    candidate_id: UUID,
    outreach_input: OutreachIn,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> OutreachOut:
    """
    Generate a personalized outreach message for a specific candidate.
    
    This endpoint:
    1. Validates job and candidate ownership/access
    2. Retrieves job and candidate details for context
    3. Uses AI to generate personalized message content
    4. Saves the generated message to database
    5. Returns the message with metadata
    
    Args:
        job_id: Job ID
        candidate_id: Candidate ID to generate message for
        outreach_input: Message generation parameters
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        Generated outreach message with metadata
        
    Raises:
        HTTPException: If job/candidate not found, access denied, or generation fails
    """
    logger.info(
        "app/routers/outreach.py: Generating outreach message",
        extra={
            "job_id": str(job_id),
            "candidate_id": str(candidate_id),
            "user_id": current_user_id,
            "tone": outreach_input.tone.value,
            "personalization": outreach_input.personalization_level
        }
    )
    
    try:
        # Verify job access
        job_result = await db.execute(
            select(Job).where(and_(Job.id == job_id, Job.created_by == UUID(current_user_id)))
        )
        job = job_result.scalar_one_or_none()
        
        if not job:
            logger.warning(
                "app/routers/outreach.py: Job not found or access denied",
                extra={"job_id": str(job_id), "user_id": current_user_id}
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found or you don't have access to it"
            )
        
        # Verify candidate exists for this job
        candidate_result = await db.execute(
            select(Candidate).where(
                and_(Candidate.id == candidate_id, Candidate.job_id == job_id)
            )
        )
        db_candidate = candidate_result.scalar_one_or_none()
        
        if not db_candidate:
            logger.warning(
                "app/routers/outreach.py: Candidate not found for this job",
                extra={
                    "job_id": str(job_id),
                    "candidate_id": str(candidate_id),
                    "user_id": current_user_id
                }
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidate not found for this job"
            )
        
        # Convert database candidate to CandidateProfile
        candidate_profile = CandidateProfile(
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
        
        # Generate outreach message
        outreach_result = await generate_outreach(
            job=job,
            candidate=candidate_profile,
            tone=outreach_input.tone,
            extra_notes=outreach_input.extra_notes,
            personalization_level=outreach_input.personalization_level,
            include_subject=True
        )
        
        # Save message to database
        message = Message(
            id=outreach_result.message_id,
            job_id=job_id,
            candidate_id=candidate_id,
            subject=outreach_result.subject,
            content=outreach_result.content,
            tone=outreach_result.tone_used.value,
            ai_model=outreach_result.ai_model,
            generation_prompt=outreach_input.extra_notes,
            approved_by=UUID(current_user_id),
            extra_notes=outreach_input.extra_notes,
            metadata={
                "generation_time": outreach_result.generation_time,
                "confidence_score": outreach_result.confidence_score,
                "personalization_level": outreach_input.personalization_level,
                "include_company_info": outreach_input.include_company_info,
                "include_role_details": outreach_input.include_role_details,
                "include_skill_matches": outreach_input.include_skill_matches
            }
        )
        
        db.add(message)
        await db.commit()
        await db.refresh(message)
        
        logger.info(
            "app/routers/outreach.py: Outreach message generated and saved successfully",
            extra={
                "message_id": str(outreach_result.message_id),
                "job_id": str(job_id),
                "candidate_id": str(candidate_id),
                "user_id": current_user_id,
                "generation_time": outreach_result.generation_time,
                "confidence_score": outreach_result.confidence_score
            }
        )
        
        return outreach_result
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/outreach.py: Error generating outreach message",
            extra={
                "job_id": str(job_id),
                "candidate_id": str(candidate_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate outreach message. Please try again."
        )


@router.post(
    "/{job_id}/outreach/bulk",
    response_model=List[OutreachOut],
    summary="Generate Bulk Outreach Messages",
    description="Generate outreach messages for multiple candidates at once"
)
async def generate_bulk_candidate_outreach(
    job_id: UUID,
    candidate_ids: List[UUID],
    outreach_input: OutreachIn,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> List[OutreachOut]:
    """
    Generate outreach messages for multiple candidates simultaneously.
    
    This endpoint is optimized for bulk operations and processes candidates
    concurrently while respecting API rate limits.
    
    Args:
        job_id: Job ID
        candidate_ids: List of candidate IDs to generate messages for
        outreach_input: Message generation parameters
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        List of generated outreach messages
        
    Raises:
        HTTPException: If job not found, candidates invalid, or generation fails
    """
    logger.info(
        "app/routers/outreach.py: Generating bulk outreach messages",
        extra={
            "job_id": str(job_id),
            "user_id": current_user_id,
            "candidate_count": len(candidate_ids),
            "tone": outreach_input.tone.value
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
        
        # Verify all candidates exist for this job
        candidates_result = await db.execute(
            select(Candidate).where(
                and_(
                    Candidate.job_id == job_id,
                    Candidate.id.in_(candidate_ids)
                )
            )
        )
        db_candidates = candidates_result.scalars().all()
        
        if len(db_candidates) != len(candidate_ids):
            missing_count = len(candidate_ids) - len(db_candidates)
            logger.warning(
                f"app/routers/outreach.py: {missing_count} candidates not found for bulk outreach",
                extra={"job_id": str(job_id), "user_id": current_user_id}
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{missing_count} candidates not found for this job"
            )
        
        # Convert database candidates to CandidateProfile objects
        candidate_profiles = []
        for db_candidate in db_candidates:
            profile = CandidateProfile(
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
            candidate_profiles.append(profile)
        
        # Generate bulk outreach messages
        outreach_results = await generate_bulk_outreach(
            job=job,
            candidates=candidate_profiles,
            tone=outreach_input.tone,
            extra_notes=outreach_input.extra_notes,
            personalization_level=outreach_input.personalization_level,
            max_concurrent=3  # Conservative concurrency for OpenAI API
        )
        
        # Save messages to database
        saved_messages = []
        for outreach_result in outreach_results:
            try:
                message = Message(
                    id=outreach_result.message_id,
                    job_id=job_id,
                    candidate_id=outreach_result.candidate_id,
                    subject=outreach_result.subject,
                    content=outreach_result.content,
                    tone=outreach_result.tone_used.value,
                    ai_model=outreach_result.ai_model,
                    generation_prompt=outreach_input.extra_notes,
                    approved_by=UUID(current_user_id),
                    extra_notes=outreach_input.extra_notes,
                    metadata={
                        "generation_time": outreach_result.generation_time,
                        "confidence_score": outreach_result.confidence_score,
                        "personalization_level": outreach_input.personalization_level,
                        "bulk_generation": True
                    }
                )
                
                db.add(message)
                saved_messages.append(outreach_result)
                
            except Exception as e:
                logger.error(
                    "app/routers/outreach.py: Error saving bulk message to database",
                    extra={
                        "message_id": str(outreach_result.message_id),
                        "candidate_id": str(outreach_result.candidate_id),
                        "error": str(e)
                    }
                )
        
        await db.commit()
        
        logger.info(
            "app/routers/outreach.py: Bulk outreach messages generated successfully",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "requested_count": len(candidate_ids),
                "generated_count": len(outreach_results),
                "saved_count": len(saved_messages),
                "success_rate": len(saved_messages) / len(candidate_ids) if candidate_ids else 0
            }
        )
        
        return saved_messages
        
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/outreach.py: Error generating bulk outreach messages",
            extra={
                "job_id": str(job_id),
                "user_id": current_user_id,
                "candidate_count": len(candidate_ids),
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate bulk outreach messages"
        )


@router.get(
    "/{job_id}/candidates/{candidate_id}/messages",
    response_model=List[OutreachOut],
    summary="Get Candidate Messages",
    description="Retrieve all outreach messages for a specific candidate"
)
async def get_candidate_messages(
    job_id: UUID,
    candidate_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_database_session)
) -> List[OutreachOut]:
    """
    Retrieve all outreach messages for a specific candidate.
    
    Args:
        job_id: Job ID
        candidate_id: Candidate ID
        current_user_id: Authenticated user ID
        db: Database session
        
    Returns:
        List of outreach messages for the candidate
        
    Raises:
        HTTPException: If job/candidate not found or access denied
    """
    logger.info(
        "app/routers/outreach.py: Retrieving candidate messages",
        extra={
            "job_id": str(job_id),
            "candidate_id": str(candidate_id),
            "user_id": current_user_id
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
        
        # Verify candidate exists
        candidate_result = await db.execute(
            select(Candidate).where(
                and_(Candidate.id == candidate_id, Candidate.job_id == job_id)
            )
        )
        candidate = candidate_result.scalar_one_or_none()
        
        if not candidate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidate not found for this job"
            )
        
        # Get all messages for this candidate
        messages_result = await db.execute(
            select(Message).where(
                and_(
                    Message.job_id == job_id,
                    Message.candidate_id == candidate_id
                )
            ).order_by(Message.created_at.desc())
        )
        db_messages = messages_result.scalars().all()
        
        # Convert to response models
        messages = []
        for db_message in db_messages:
            message = OutreachOut(
                message_id=db_message.id,
                candidate_id=db_message.candidate_id,
                subject=db_message.subject,
                content=db_message.content,
                tone_used=db_message.tone,
                ai_model=db_message.ai_model or "gpt-4o-mini",
                generation_time=db_message.metadata.get("generation_time", 0.0) if db_message.metadata else 0.0,
                is_customized=db_message.is_customized,
                confidence_score=db_message.metadata.get("confidence_score", 0.0) if db_message.metadata else 0.0,
                status=db_message.status,
                created_at=db_message.created_at
            )
            messages.append(message)
        
        logger.info(
            "app/routers/outreach.py: Retrieved candidate messages successfully",
            extra={
                "job_id": str(job_id),
                "candidate_id": str(candidate_id),
                "user_id": current_user_id,
                "message_count": len(messages)
            }
        )
        
        return messages
        
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(
            "app/routers/outreach.py: Error retrieving candidate messages",
            extra={
                "job_id": str(job_id),
                "candidate_id": str(candidate_id),
                "user_id": current_user_id,
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve messages"
        )