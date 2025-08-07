"""
AI-powered outreach message generation using OpenAI GPT models.
Creates personalized recruitment messages based on candidate profiles and job requirements.
"""

import asyncio
from typing import Dict, Any, List, Optional
from uuid import uuid4
from datetime import datetime
import openai
from loguru import logger

from ..db.schemas import CandidateProfile, ToneType, OutreachOut
from ..db.models import Job, Message
from ..config import settings


class MessageGenerator:
    """AI-powered message generator for candidate outreach."""
    
    def __init__(self):
        """Initialize the message generator with OpenAI client."""
        # Configure OpenAI client
        openai.api_key = settings.openai_api_key
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Message templates and prompts
        self.system_prompts = {
            ToneType.FRIENDLY: """You are an expert tech recruiter writing friendly, personable outreach emails. 
Your goal is to create warm, authentic messages that feel personal rather than mass-produced. 
Use a conversational tone while maintaining professionalism. Keep messages concise (2-3 short paragraphs).
Always end with a clear, low-pressure call-to-action.""",
            
            ToneType.FORMAL: """You are an experienced executive recruiter writing professional outreach emails.
Your messages should be polished, respectful, and business-appropriate. Use formal language while 
remaining engaging. Structure messages clearly with proper business email etiquette.
Focus on the opportunity's value proposition and career advancement potential.""",
            
            ToneType.CASUAL: """You are a startup recruiter writing casual, direct outreach emails.
Your tone should be relaxed, authentic, and slightly informal while remaining respectful.
Use shorter sentences and a more conversational style. Show genuine interest in the candidate's work.
Keep the energy positive and the message brief."""
        }
        
        # Common message components
        self.message_components = {
            "subject_templates": {
                ToneType.FRIENDLY: [
                    "Quick question about your {skill} experience",
                    "Impressed by your {skill} work - quick chat?",
                    "Your {skill} background caught our attention",
                    "{company} opportunity that might interest you"
                ],
                ToneType.FORMAL: [
                    "{role} Opportunity at {company}",
                    "Senior {skill} Position - {company}",
                    "Career Opportunity: {role} Role",
                    "Exclusive {skill} Position at {company}"
                ],
                ToneType.CASUAL: [
                    "Cool {skill} project at {company}",
                    "Thought you might dig this {skill} role",
                    "{company} is hiring - interested?",
                    "Quick {skill} opportunity"
                ]
            }
        }
        
        logger.info("app/services/messaging.py: Message generator initialized")
    
    def build_candidate_context(self, candidate: CandidateProfile) -> str:
        """
        Build candidate context string for message personalization.
        
        Args:
            candidate: Candidate profile
            
        Returns:
            Formatted candidate context string
        """
        context_parts = []
        
        # Basic info
        context_parts.append(f"Name: {candidate.name}")
        
        if candidate.headline:
            context_parts.append(f"Headline: {candidate.headline}")
        
        if candidate.location:
            context_parts.append(f"Location: {candidate.location}")
        
        # Skills
        if candidate.skill_matches:
            context_parts.append(f"Matching Skills: {', '.join(candidate.skill_matches)}")
        
        if candidate.all_skills:
            other_skills = [s for s in candidate.all_skills if s not in candidate.skill_matches][:5]
            if other_skills:
                context_parts.append(f"Other Skills: {', '.join(other_skills)}")
        
        # Platform-specific context
        for source in candidate.sources:
            source_data = candidate.extra_data.get(source, {})
            
            if source == "github":
                github_info = []
                if source_data.get("public_repos", 0) > 0:
                    github_info.append(f"{source_data['public_repos']} public repositories")
                if source_data.get("followers", 0) > 0:
                    github_info.append(f"{source_data['followers']} followers")
                if source_data.get("total_stars", 0) > 0:
                    github_info.append(f"{source_data['total_stars']} total stars")
                if github_info:
                    context_parts.append(f"GitHub: {', '.join(github_info)}")
            
            elif source == "stackoverflow":
                so_info = []
                if source_data.get("reputation", 0) > 0:
                    so_info.append(f"{source_data['reputation']:,} reputation")
                badges = source_data.get("badges", {})
                if badges.get("gold", 0) > 0:
                    so_info.append(f"{badges['gold']} gold badges")
                if so_info:
                    context_parts.append(f"Stack Overflow: {', '.join(so_info)}")
            
            elif source == "kaggle":
                kaggle_info = []
                if source_data.get("tier"):
                    kaggle_info.append(f"{source_data['tier']} tier")
                comp_stats = source_data.get("competition_stats", {})
                if comp_stats.get("gold_medals", 0) > 0:
                    kaggle_info.append(f"{comp_stats['gold_medals']} gold medals")
                if kaggle_info:
                    context_parts.append(f"Kaggle: {', '.join(kaggle_info)}")
        
        return "\n".join(context_parts)
    
    def build_job_context(self, job: Job) -> str:
        """
        Build job context string for message generation.
        
        Args:
            job: Job model instance
            
        Returns:
            Formatted job context string
        """
        context_parts = []
        
        # Basic job info
        context_parts.append(f"Role: {job.title}")
        
        if job.company_name:
            context_parts.append(f"Company: {job.company_name}")
        
        if job.company_summary:
            context_parts.append(f"About Company: {job.company_summary}")
        
        if job.location:
            context_parts.append(f"Location: {job.location}")
        
        if job.remote_ok:
            context_parts.append("Remote work: Available")
        
        # Skills and requirements
        if job.skills:
            context_parts.append(f"Key Technologies: {', '.join(job.skills[:5])}")
        
        if job.must_have:
            context_parts.append(f"Must-Have Requirements: {', '.join(job.must_have[:3])}")
        
        if job.nice_to_have:
            context_parts.append(f"Nice-to-Have: {', '.join(job.nice_to_have[:3])}")
        
        if job.experience_level:
            context_parts.append(f"Experience Level: {job.experience_level}")
        
        return "\n".join(context_parts)
    
    def generate_subject_line(
        self, 
        job: Job, 
        candidate: CandidateProfile, 
        tone: ToneType
    ) -> str:
        """
        Generate email subject line based on job and candidate.
        
        Args:
            job: Job model instance
            candidate: Candidate profile
            tone: Message tone
            
        Returns:
            Generated subject line
        """
        templates = self.message_components["subject_templates"].get(tone, [])
        
        if not templates:
            return f"{job.title} Opportunity"
        
        # Select template based on candidate's top skill
        template = templates[0]  # Default to first template
        
        # Get primary skill for personalization
        primary_skill = None
        if candidate.skill_matches:
            primary_skill = candidate.skill_matches[0]
        elif candidate.all_skills:
            primary_skill = candidate.all_skills[0]
        
        # Format template
        try:
            subject = template.format(
                role=job.title,
                company=job.company_name or "Our Company",
                skill=primary_skill or "development"
            )
        except (KeyError, ValueError):
            # Fallback if template formatting fails
            subject = f"{job.title} Opportunity at {job.company_name or 'Our Company'}"
        
        return subject
    
    async def generate_message_content(
        self,
        job: Job,
        candidate: CandidateProfile,
        tone: ToneType,
        extra_notes: Optional[str] = None,
        personalization_level: str = "medium"
    ) -> str:
        """
        Generate personalized outreach message content using OpenAI.
        
        Args:
            job: Job model instance
            candidate: Candidate profile
            tone: Message tone
            extra_notes: Additional context from recruiter
            personalization_level: Level of personalization (low/medium/high)
            
        Returns:
            Generated message content
            
        Raises:
            Exception: If OpenAI API call fails
        """
        # Build context strings
        candidate_context = self.build_candidate_context(candidate)
        job_context = self.build_job_context(job)
        
        # Build the prompt
        system_prompt = self.system_prompts[tone]
        
        # Adjust personalization based on level
        personalization_instructions = {
            "low": "Keep personalization minimal. Focus on the role and company.",
            "medium": "Include 1-2 specific mentions of the candidate's background or skills.",
            "high": "Make the message highly personalized with specific references to the candidate's work, achievements, or profile details."
        }
        
        user_prompt = f"""
Write a personalized outreach email for this candidate:

CANDIDATE PROFILE:
{candidate_context}

JOB DETAILS:
{job_context}

PERSONALIZATION LEVEL: {personalization_level}
{personalization_instructions[personalization_level]}

{f"ADDITIONAL CONTEXT FROM RECRUITER: {extra_notes}" if extra_notes else ""}

REQUIREMENTS:
- Write 2-3 short paragraphs maximum
- Start with a personalized hook that references their background
- Clearly mention the role and company
- Highlight why they're a good fit (mention specific matching skills)
- End with a clear, low-pressure call-to-action
- Do not include subject line, greeting, or signature
- Be authentic and avoid overly salesy language
- Match the {tone.value} tone specified
"""
        
        try:
            logger.debug(
                "app/services/messaging.py: Generating message with OpenAI",
                extra={
                    "candidate": candidate.name,
                    "job": job.title,
                    "tone": tone.value,
                    "personalization": personalization_level
                }
            )
            
            start_time = datetime.utcnow()
            
            # Call OpenAI API
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=settings.openai_max_tokens,
                temperature=0.7,
                presence_penalty=0.1,
                frequency_penalty=0.1
            )
            
            generation_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Extract message content
            message_content = response.choices[0].message.content.strip()
            
            logger.info(
                "app/services/messaging.py: Message generated successfully",
                extra={
                    "candidate": candidate.name,
                    "job": job.title,
                    "generation_time_seconds": generation_time,
                    "message_length": len(message_content),
                    "model": "gpt-4o-mini"
                }
            )
            
            return message_content
            
        except Exception as e:
            logger.error(
                "app/services/messaging.py: Failed to generate message",
                extra={
                    "candidate": candidate.name,
                    "job": job.title,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise
    
    def calculate_confidence_score(
        self,
        candidate: CandidateProfile,
        job: Job,
        message_content: str
    ) -> float:
        """
        Calculate confidence score for the generated message.
        
        Args:
            candidate: Candidate profile
            job: Job model instance
            message_content: Generated message content
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        score = 0.0
        
        # Base score for having content
        if message_content and len(message_content) > 50:
            score += 0.3
        
        # Skill match score
        skill_matches = len(candidate.skill_matches)
        if skill_matches >= 3:
            score += 0.3
        elif skill_matches >= 2:
            score += 0.2
        elif skill_matches >= 1:
            score += 0.1
        
        # Personalization score (check for candidate-specific mentions)
        message_lower = message_content.lower()
        personalization_indicators = 0
        
        # Check for skill mentions
        for skill in candidate.skill_matches:
            if skill.lower() in message_lower:
                personalization_indicators += 1
        
        # Check for platform mentions
        platform_terms = {
            "github": ["github", "repository", "repo", "code"],
            "stackoverflow": ["stack overflow", "reputation", "answers"],
            "kaggle": ["kaggle", "competition", "dataset", "notebook"],
            "linkedin": ["linkedin", "profile", "experience"]
        }
        
        for source in candidate.sources:
            terms = platform_terms.get(source, [])
            if any(term in message_lower for term in terms):
                personalization_indicators += 1
        
        # Add personalization score
        score += min(0.3, personalization_indicators * 0.1)
        
        # Contact information bonus
        if candidate.email:
            score += 0.1
        
        return min(1.0, score)


async def generate_outreach(
    job: Job,
    candidate: CandidateProfile,
    tone: ToneType = ToneType.FRIENDLY,
    extra_notes: Optional[str] = None,
    personalization_level: str = "medium",
    include_subject: bool = True
) -> OutreachOut:
    """
    Generate AI-powered outreach message for a candidate.
    
    Args:
        job: Job model instance
        candidate: Candidate profile
        tone: Message tone (friendly, formal, casual)
        extra_notes: Additional context from recruiter
        personalization_level: Level of personalization (low/medium/high)
        include_subject: Whether to generate subject line
        
    Returns:
        Generated outreach message with metadata
        
    Raises:
        Exception: If message generation fails
    """
    logger.info(
        "app/services/messaging.py: Starting outreach message generation",
        extra={
            "job_id": str(job.id),
            "job_title": job.title,
            "candidate_id": str(candidate.id),
            "candidate_name": candidate.name,
            "tone": tone.value,
            "personalization_level": personalization_level
        }
    )
    
    generator = MessageGenerator()
    
    try:
        start_time = datetime.utcnow()
        
        # Generate message content
        message_content = await generator.generate_message_content(
            job=job,
            candidate=candidate,
            tone=tone,
            extra_notes=extra_notes,
            personalization_level=personalization_level
        )
        
        # Generate subject line if requested
        subject_line = None
        if include_subject:
            subject_line = generator.generate_subject_line(job, candidate, tone)
        
        # Calculate confidence score
        confidence_score = generator.calculate_confidence_score(
            candidate, job, message_content
        )
        
        generation_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Create result object
        result = OutreachOut(
            message_id=uuid4(),
            candidate_id=candidate.id,
            subject=subject_line,
            content=message_content,
            tone_used=tone,
            ai_model="gpt-4o-mini",
            generation_time=generation_time,
            confidence_score=confidence_score,
            status="draft"
        )
        
        logger.info(
            "app/services/messaging.py: Outreach message generated successfully",
            extra={
                "message_id": str(result.message_id),
                "candidate_name": candidate.name,
                "generation_time_seconds": generation_time,
                "confidence_score": confidence_score,
                "message_length": len(message_content),
                "has_subject": bool(subject_line)
            }
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "app/services/messaging.py: Failed to generate outreach message",
            extra={
                "job_id": str(job.id),
                "candidate_id": str(candidate.id),
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise


async def generate_bulk_outreach(
    job: Job,
    candidates: List[CandidateProfile],
    tone: ToneType = ToneType.FRIENDLY,
    extra_notes: Optional[str] = None,
    personalization_level: str = "medium",
    max_concurrent: int = 5
) -> List[OutreachOut]:
    """
    Generate outreach messages for multiple candidates concurrently.
    
    Args:
        job: Job model instance
        candidates: List of candidate profiles
        tone: Message tone
        extra_notes: Additional context from recruiter
        personalization_level: Level of personalization
        max_concurrent: Maximum concurrent generations
        
    Returns:
        List of generated outreach messages
    """
    logger.info(
        "app/services/messaging.py: Starting bulk outreach generation",
        extra={
            "job_id": str(job.id),
            "candidate_count": len(candidates),
            "tone": tone.value,
            "max_concurrent": max_concurrent
        }
    )
    
    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def generate_single_outreach(candidate: CandidateProfile) -> Optional[OutreachOut]:
        async with semaphore:
            try:
                return await generate_outreach(
                    job=job,
                    candidate=candidate,
                    tone=tone,
                    extra_notes=extra_notes,
                    personalization_level=personalization_level
                )
            except Exception as e:
                logger.error(
                    f"app/services/messaging.py: Failed to generate message for {candidate.name}",
                    extra={"error": str(e)}
                )
                return None
    
    # Generate messages concurrently
    tasks = [generate_single_outreach(candidate) for candidate in candidates]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter successful results
    successful_messages = []
    failed_count = 0
    
    for result in results:
        if isinstance(result, Exception):
            failed_count += 1
            logger.error(f"app/services/messaging.py: Bulk generation error: {result}")
        elif result is not None:
            successful_messages.append(result)
        else:
            failed_count += 1
    
    logger.info(
        "app/services/messaging.py: Bulk outreach generation completed",
        extra={
            "job_id": str(job.id),
            "successful_messages": len(successful_messages),
            "failed_messages": failed_count,
            "success_rate": len(successful_messages) / len(candidates) if candidates else 0
        }
    )
    
    return successful_messages