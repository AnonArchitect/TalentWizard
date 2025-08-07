"""
Pydantic schemas for API request/response validation and serialization.
Defines the input/output contracts for all AI Sourcer MVP endpoints.
"""

from pydantic import BaseModel, Field, validator, EmailStr
from typing import List, Optional, Dict, Any, Literal
from uuid import UUID
from datetime import datetime
from enum import Enum


# ========================= ENUMS AND CONSTANTS =========================

class ToneType(str, Enum):
    """Available tone options for outreach message generation."""
    FRIENDLY = "friendly"
    FORMAL = "formal"
    CASUAL = "casual"


class ExperienceLevel(str, Enum):
    """Experience level classifications for job requirements."""
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    EXECUTIVE = "executive"


class CandidateStatus(str, Enum):
    """Status tracking for candidate outreach process."""
    SHORTLISTED = "shortlisted"
    CONTACTED = "contacted"
    RESPONDED = "responded"
    REJECTED = "rejected"
    HIRED = "hired"


# ========================= JOB DESCRIPTION PARSING =========================

class JDParseIn(BaseModel):
    """Input schema for job description parsing endpoint."""
    job_description: str = Field(..., min_length=50, description="Raw job description text")
    company_override: Optional[str] = Field(None, max_length=255, description="Override company name if not detected")
    location_override: Optional[str] = Field(None, max_length=255, description="Override location if not detected")
    
    @validator("job_description")
    def validate_job_description(cls, v):
        """Ensure job description contains meaningful content."""
        if len(v.strip()) < 50:
            raise ValueError("Job description must be at least 50 characters long")
        return v.strip()


class JDParseOut(BaseModel):
    """Output schema for parsed job description with extracted requirements."""
    job_id: UUID = Field(..., description="Unique identifier for the created job")
    title: str = Field(..., description="Extracted or inferred job title")
    company_name: Optional[str] = Field(None, description="Extracted company name")
    location: Optional[str] = Field(None, description="Extracted job location")
    
    # Extracted skills and requirements
    skills: List[str] = Field(default_factory=list, description="All detected technical skills")
    must_have: List[str] = Field(default_factory=list, description="Required skills and qualifications")
    nice_to_have: List[str] = Field(default_factory=list, description="Preferred skills and qualifications")
    
    # Additional metadata
    experience_level: Optional[ExperienceLevel] = Field(None, description="Required experience level")
    remote_ok: bool = Field(default=False, description="Whether remote work is allowed")
    
    # Processing metadata
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Parsing confidence score")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="When the job was parsed")
    
    class Config:
        from_attributes = True


# ========================= CANDIDATE SEARCH =========================

class CandidateSearchIn(BaseModel):
    """Input schema for candidate search across multiple platforms."""
    skills: List[str] = Field(..., min_items=1, max_items=10, description="Required skills to search for")
    location: Optional[str] = Field(None, max_length=255, description="Preferred candidate location")
    experience_level: Optional[ExperienceLevel] = Field(None, description="Minimum experience level")
    
    # Search parameters
    max_results: int = Field(default=50, ge=1, le=200, description="Maximum number of candidates to return")
    platforms: List[str] = Field(
        default=["github", "stackoverflow", "kaggle"], 
        description="Platforms to search (github, stackoverflow, kaggle, xray)"
    )
    
    # Filtering options
    min_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Minimum candidate score threshold")
    exclude_contacted: bool = Field(default=True, description="Exclude previously contacted candidates")
    
    @validator("skills")
    def validate_skills(cls, v):
        """Ensure skills list is clean and normalized."""
        if not v:
            raise ValueError("At least one skill is required")
        # Remove duplicates and normalize
        normalized = list(set(skill.strip().lower() for skill in v if skill.strip()))
        if not normalized:
            raise ValueError("At least one valid skill is required")
        return normalized
    
    @validator("platforms")
    def validate_platforms(cls, v):
        """Ensure only supported platforms are specified."""
        supported_platforms = {"github", "stackoverflow", "kaggle", "xray"}
        invalid_platforms = set(v) - supported_platforms
        if invalid_platforms:
            raise ValueError(f"Unsupported platforms: {', '.join(invalid_platforms)}")
        return v


class CandidateProfile(BaseModel):
    """Comprehensive candidate profile aggregated from multiple sources."""
    id: UUID = Field(..., description="Unique candidate identifier")
    name: str = Field(..., description="Candidate's full name")
    headline: Optional[str] = Field(None, description="Professional headline or bio")
    location: Optional[str] = Field(None, description="Candidate location")
    email: Optional[EmailStr] = Field(None, description="Contact email if available")
    
    # Skills and matching
    skill_matches: List[str] = Field(default_factory=list, description="Skills that match job requirements")
    all_skills: List[str] = Field(default_factory=list, description="All detected candidate skills")
    
    # Scoring and ranking
    score: float = Field(default=0.0, ge=0.0, description="Overall candidate score")
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="AI-computed relevance score")
    
    # Source information
    sources: List[str] = Field(default_factory=list, description="Platforms where candidate was found")
    source_urls: Dict[str, str] = Field(default_factory=dict, description="Profile URLs by platform")
    
    # Platform-specific metadata
    extra_data: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Platform-specific stats (followers, repos, reputation, etc.)"
    )
    
    # Status and contact tracking
    contacted: bool = Field(default=False, description="Whether candidate has been contacted")
    contact_method: Optional[str] = Field(None, description="How candidate was contacted")
    shortlisted: bool = Field(default=False, description="Whether candidate is shortlisted")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="When candidate was discovered")
    updated_at: Optional[datetime] = Field(None, description="Last profile update")
    
    class Config:
        from_attributes = True


class CandidateSearchOut(BaseModel):
    """Output schema for candidate search results."""
    candidates: List[CandidateProfile] = Field(default_factory=list, description="Found candidates")
    total_found: int = Field(default=0, description="Total candidates found across all platforms")
    search_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Search execution metadata (timing, platform results, etc.)"
    )
    
    # Platform-specific result counts
    platform_results: Dict[str, int] = Field(
        default_factory=dict,
        description="Number of results per platform"
    )


# ========================= OUTREACH MESSAGE GENERATION =========================

class OutreachIn(BaseModel):
    """Input schema for AI-generated outreach message creation."""
    tone: ToneType = Field(default=ToneType.FRIENDLY, description="Message tone and style")
    extra_notes: Optional[str] = Field(
        None, 
        max_length=500, 
        description="Additional context or specific points to include"
    )
    
    # Message customization
    include_company_info: bool = Field(default=True, description="Include company information in message")
    include_role_details: bool = Field(default=True, description="Include specific role details")
    include_skill_matches: bool = Field(default=True, description="Highlight matching skills")
    
    # Template and personalization
    template_preference: Optional[str] = Field(None, description="Preferred message template")
    personalization_level: Literal["low", "medium", "high"] = Field(
        default="medium", 
        description="How personalized the message should be"
    )
    
    @validator("extra_notes")
    def validate_extra_notes(cls, v):
        """Clean and validate additional notes."""
        if v:
            v = v.strip()
            if len(v) > 500:
                raise ValueError("Extra notes must be 500 characters or less")
        return v


class OutreachOut(BaseModel):
    """Output schema for generated outreach message."""
    message_id: UUID = Field(..., description="Unique message identifier")
    candidate_id: UUID = Field(..., description="Target candidate identifier")
    
    # Message content
    subject: Optional[str] = Field(None, description="Suggested email subject line")
    content: str = Field(..., description="Generated message content")
    
    # Generation metadata
    tone_used: ToneType = Field(..., description="Tone applied to the message")
    ai_model: str = Field(default="gpt-4o-mini", description="AI model used for generation")
    generation_time: float = Field(default=0.0, description="Time taken to generate message (seconds)")
    
    # Customization tracking
    is_customized: bool = Field(default=False, description="Whether message has been manually edited")
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Generation confidence score")
    
    # Status and approval
    status: Literal["draft", "approved", "sent"] = Field(default="draft", description="Message status")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="When message was generated")
    
    class Config:
        from_attributes = True


# ========================= SHORTLIST MANAGEMENT =========================

class ShortlistIn(BaseModel):
    """Input schema for adding candidates to shortlist."""
    candidate_ids: List[UUID] = Field(..., min_items=1, description="Candidate IDs to shortlist")
    priority: int = Field(default=1, ge=1, le=3, description="Priority level (1=high, 2=medium, 3=low)")
    notes: Optional[str] = Field(None, max_length=1000, description="Recruiter notes about the candidates")
    recruiter_score: Optional[float] = Field(None, ge=0.0, le=10.0, description="Manual recruiter rating")


class ShortlistOut(BaseModel):
    """Output schema for shortlist operations."""
    shortlisted_count: int = Field(..., description="Number of candidates successfully shortlisted")
    candidate_ids: List[UUID] = Field(..., description="IDs of shortlisted candidates")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="When shortlist was created")


# ========================= ERROR RESPONSES =========================

class ErrorDetail(BaseModel):
    """Detailed error information for API responses."""
    code: str = Field(..., description="Error code identifier")
    message: str = Field(..., description="Human-readable error message")
    field: Optional[str] = Field(None, description="Field that caused the error (for validation errors)")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error context")


class ErrorResponse(BaseModel):
    """Standard error response format."""
    error: str = Field(..., description="Error type or category")
    message: str = Field(..., description="Main error message")
    details: Optional[List[ErrorDetail]] = Field(None, description="Detailed error information")
    request_id: Optional[str] = Field(None, description="Request identifier for tracking")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="When error occurred")


# ========================= HEALTH AND STATUS =========================

class HealthCheck(BaseModel):
    """Health check response schema."""
    status: Literal["healthy", "degraded", "unhealthy"] = Field(..., description="Service health status")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Health check timestamp")
    
    # Service status details
    database: bool = Field(default=False, description="Database connectivity status")
    external_apis: Dict[str, bool] = Field(default_factory=dict, description="External API availability")
    
    # Performance metrics
    response_time_ms: Optional[float] = Field(None, description="Average response time in milliseconds")
    uptime_seconds: Optional[int] = Field(None, description="Service uptime in seconds")