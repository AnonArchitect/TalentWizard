"""
SQLAlchemy ORM models for AI Sourcer MVP.
Defines database tables for jobs, candidates, skills, shortlists, and messages.
"""

from sqlalchemy import Column, String, Text, DateTime, Float, Integer, Boolean, ForeignKey, JSON, UUID as SQLUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from uuid import uuid4
import uuid

from .database import Base


class Job(Base):
    """
    Represents a job posting with extracted requirements and metadata.
    Central entity that links to candidates and outreach messages.
    """
    __tablename__ = "jobs"
    
    # Primary key and basic info
    id = Column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    title = Column(String(255), nullable=False, index=True)
    company_name = Column(String(255), nullable=True)
    company_summary = Column(Text, nullable=True)
    
    # Original and processed job description
    raw_description = Column(Text, nullable=False)
    processed_description = Column(Text, nullable=True)
    
    # Extracted requirements (JSON arrays)
    skills = Column(JSON, nullable=False, default=list)  # list[str]
    must_have = Column(JSON, nullable=False, default=list)  # list[str]
    nice_to_have = Column(JSON, nullable=False, default=list)  # list[str]
    
    # Search and filtering metadata
    location = Column(String(255), nullable=True)
    remote_ok = Column(Boolean, default=False)
    experience_level = Column(String(50), nullable=True)  # junior, mid, senior, lead
    
    # Tracking and audit fields
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(SQLUUID(as_uuid=True), nullable=True)  # Supabase user ID
    
    # Status tracking
    status = Column(String(50), default="parsed", nullable=False)  # parsed, searching, completed
    
    # Relationships
    candidates = relationship("Candidate", back_populates="job", cascade="all, delete-orphan")
    shortlists = relationship("Shortlist", back_populates="job", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="job", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Job(id={self.id}, title='{self.title}', company='{self.company_name}')>"


class Candidate(Base):
    """
    Represents a candidate profile aggregated from multiple sources.
    Stores skills, contact info, and platform-specific metadata.
    """
    __tablename__ = "candidates"
    
    # Primary key and job association
    id = Column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    job_id = Column(SQLUUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True)
    
    # Basic profile information
    name = Column(String(255), nullable=False)
    headline = Column(Text, nullable=True)
    location = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    
    # Skills and matching
    skill_matches = Column(JSON, nullable=False, default=list)  # list[str]
    all_skills = Column(JSON, nullable=True, default=list)  # list[str] - all detected skills
    
    # Scoring and ranking
    score = Column(Float, nullable=False, default=0.0, index=True)
    relevance_score = Column(Float, nullable=True)  # AI-computed relevance
    
    # Source platforms and metadata
    sources = Column(JSON, nullable=False, default=list)  # list[str] - github, stackoverflow, etc.
    source_urls = Column(JSON, nullable=True, default=dict)  # dict[str, str] - platform -> URL
    extra_data = Column(JSON, nullable=True, default=dict)  # Platform-specific stats and info
    
    # Contact and outreach tracking
    contacted = Column(Boolean, default=False)
    contact_method = Column(String(50), nullable=True)  # email, linkedin, github
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="candidates")
    shortlists = relationship("Shortlist", back_populates="candidate", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="candidate", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Candidate(id={self.id}, name='{self.name}', score={self.score})>"


class Shortlist(Base):
    """
    Tracks which candidates have been shortlisted by recruiters.
    Many-to-many relationship between jobs and candidates with metadata.
    """
    __tablename__ = "shortlists"
    
    # Composite primary key
    id = Column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id = Column(SQLUUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True)
    candidate_id = Column(SQLUUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False, index=True)
    
    # Shortlist metadata
    priority = Column(Integer, default=1)  # 1=high, 2=medium, 3=low
    notes = Column(Text, nullable=True)
    recruiter_score = Column(Float, nullable=True)  # Manual recruiter rating
    
    # Status tracking
    status = Column(String(50), default="shortlisted", nullable=False)  # shortlisted, contacted, responded, rejected
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(SQLUUID(as_uuid=True), nullable=True)  # Recruiter user ID
    
    # Relationships
    job = relationship("Job", back_populates="shortlists")
    candidate = relationship("Candidate", back_populates="shortlists")
    
    def __repr__(self):
        return f"<Shortlist(job_id={self.job_id}, candidate_id={self.candidate_id}, priority={self.priority})>"


class Message(Base):
    """
    Stores AI-generated outreach messages and their metadata.
    Tracks message generation, customization, and sending status.
    """
    __tablename__ = "messages"
    
    # Primary key and associations
    id = Column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    job_id = Column(SQLUUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True)
    candidate_id = Column(SQLUUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False, index=True)
    
    # Message content and metadata
    subject = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    tone = Column(String(50), nullable=False, default="friendly")  # friendly, formal, casual
    
    # Generation parameters
    template_used = Column(String(100), nullable=True)
    ai_model = Column(String(50), nullable=True, default="gpt-4o-mini")
    generation_prompt = Column(Text, nullable=True)
    
    # Customization and approval
    is_customized = Column(Boolean, default=False)
    original_content = Column(Text, nullable=True)  # Store original before edits
    approved_by = Column(SQLUUID(as_uuid=True), nullable=True)  # Recruiter user ID
    
    # Sending and tracking
    status = Column(String(50), default="draft", nullable=False)  # draft, approved, sent, bounced
    sent_at = Column(DateTime(timezone=True), nullable=True)
    sent_via = Column(String(50), nullable=True)  # email, linkedin, etc.
    
    # Response tracking
    response_received = Column(Boolean, default=False)
    response_at = Column(DateTime(timezone=True), nullable=True)
    response_type = Column(String(50), nullable=True)  # interested, not_interested, no_response
    
    # Additional metadata
    extra_notes = Column(Text, nullable=True)
    metadata = Column(JSON, nullable=True, default=dict)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="messages")
    candidate = relationship("Candidate", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, candidate_id={self.candidate_id}, status='{self.status}')>"


class Skill(Base):
    """
    Master skill taxonomy for consistent skill matching and normalization.
    Helps standardize skills across different platforms and sources.
    """
    __tablename__ = "skills"
    
    # Primary key and basic info
    id = Column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    normalized_name = Column(String(100), nullable=False, index=True)
    
    # Skill metadata
    category = Column(String(50), nullable=True, index=True)  # programming, framework, tool, soft_skill
    aliases = Column(JSON, nullable=True, default=list)  # list[str] - alternative names
    
    # Usage and popularity metrics
    usage_count = Column(Integer, default=0)
    popularity_score = Column(Float, default=0.0)
    
    # Skill relationships and hierarchy
    parent_skill_id = Column(SQLUUID(as_uuid=True), ForeignKey("skills.id"), nullable=True)
    is_deprecated = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Self-referential relationship for skill hierarchy
    parent_skill = relationship("Skill", remote_side=[id], backref="child_skills")
    
    def __repr__(self):
        return f"<Skill(id={self.id}, name='{self.name}', category='{self.category}')>"