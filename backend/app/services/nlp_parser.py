"""
NLP-based job description parsing using spaCy.
Extracts skills, requirements, and metadata from raw job descriptions.
"""

import re
import spacy
from spacy.matcher import PhraseMatcher
from typing import List, Dict, Tuple, Optional, Set
from uuid import uuid4
from loguru import logger

from ..db.schemas import JDParseOut, ExperienceLevel
from ..config import settings


# Global spaCy model and matcher instances
nlp = None
skill_matcher = None
requirement_patterns = None


# Comprehensive skill database with categories
SKILL_DATABASE = {
    # Programming Languages
    "programming_languages": [
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust", 
        "php", "ruby", "swift", "kotlin", "scala", "r", "matlab", "perl", "bash",
        "powershell", "sql", "html", "css", "sass", "less"
    ],
    
    # Frameworks and Libraries
    "frameworks": [
        "react", "angular", "vue", "svelte", "next.js", "nuxt.js", "express", "fastapi",
        "django", "flask", "spring", "laravel", "rails", "asp.net", "blazor", "xamarin",
        "react native", "flutter", "ionic", "electron", "pytorch", "tensorflow", 
        "keras", "scikit-learn", "pandas", "numpy", "opencv"
    ],
    
    # Databases
    "databases": [
        "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra",
        "dynamodb", "firebase", "supabase", "sqlite", "oracle", "sql server",
        "neo4j", "influxdb", "clickhouse"
    ],
    
    # Cloud and DevOps
    "cloud_devops": [
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
        "jenkins", "gitlab ci", "github actions", "circleci", "helm", "istio",
        "prometheus", "grafana", "elk stack", "datadog", "new relic"
    ],
    
    # Tools and Technologies
    "tools": [
        "git", "jira", "confluence", "slack", "figma", "sketch", "adobe xd",
        "postman", "insomnia", "webpack", "vite", "babel", "eslint", "prettier",
        "jest", "cypress", "selenium", "puppeteer", "swagger", "graphql"
    ],
    
    # Methodologies and Concepts
    "methodologies": [
        "agile", "scrum", "kanban", "devops", "ci/cd", "microservices", "rest api",
        "graphql", "websockets", "oauth", "jwt", "tdd", "bdd", "solid", "mvp",
        "machine learning", "deep learning", "nlp", "computer vision", "blockchain"
    ]
}


# Experience level patterns
EXPERIENCE_PATTERNS = {
    ExperienceLevel.JUNIOR: [
        r"\b(?:junior|entry.?level|0-2\s+years?|fresh\s+graduate)\b",
        r"\b(?:new\s+grad|graduate|intern|trainee)\b"
    ],
    ExperienceLevel.MID: [
        r"\b(?:mid.?level|2-5\s+years?|3-5\s+years?|intermediate)\b",
        r"\b(?:experienced|2\+\s+years?|3\+\s+years?)\b"
    ],
    ExperienceLevel.SENIOR: [
        r"\b(?:senior|5\+\s+years?|5-8\s+years?|lead|principal)\b",
        r"\b(?:expert|advanced|7\+\s+years?|8\+\s+years?)\b"
    ],
    ExperienceLevel.LEAD: [
        r"\b(?:tech\s+lead|team\s+lead|lead\s+developer|architect)\b",
        r"\b(?:staff|principal|director|vp\s+engineering)\b"
    ]
}


# Requirement section patterns
REQUIREMENT_SECTION_PATTERNS = {
    "must_have": [
        r"(?i)(?:required|must.have|essential|mandatory|minimum.requirements)",
        r"(?i)(?:you.must|candidates?.must|requirements?:)",
        r"(?i)(?:what.you.need|qualifications?:)"
    ],
    "nice_to_have": [
        r"(?i)(?:nice.to.have|preferred|bonus|plus|advantageous)",
        r"(?i)(?:would.be.nice|ideal|desirable|additional)",
        r"(?i)(?:preferred.qualifications|nice.if.you)"
    ]
}


def load_spacy_model(model_name: str = "en_core_web_sm") -> None:
    """
    Load spaCy model and initialize skill matcher.
    Should be called during application startup.
    
    Args:
        model_name: spaCy model to load (default: en_core_web_sm)
        
    Raises:
        OSError: If spaCy model is not installed
    """
    global nlp, skill_matcher, requirement_patterns
    
    try:
        # Load spaCy model
        nlp = spacy.load(model_name)
        logger.info(f"app/services/nlp_parser.py: spaCy model '{model_name}' loaded successfully")
        
        # Initialize skill matcher
        skill_matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
        
        # Add all skills to matcher
        all_skills = []
        for category, skills in SKILL_DATABASE.items():
            all_skills.extend(skills)
            # Add patterns for each skill
            patterns = [nlp(skill) for skill in skills]
            skill_matcher.add(f"SKILL_{category.upper()}", patterns)
        
        logger.info(
            f"app/services/nlp_parser.py: Skill matcher initialized with {len(all_skills)} skills",
            extra={"skill_categories": len(SKILL_DATABASE), "total_skills": len(all_skills)}
        )
        
        # Compile requirement patterns
        requirement_patterns = {}
        for req_type, patterns in REQUIREMENT_SECTION_PATTERNS.items():
            requirement_patterns[req_type] = [re.compile(pattern) for pattern in patterns]
        
        logger.info("app/services/nlp_parser.py: NLP parser initialization completed successfully")
        
    except OSError as e:
        logger.error(
            f"app/services/nlp_parser.py: Failed to load spaCy model '{model_name}'",
            extra={"error": str(e), "suggestion": f"Run: python -m spacy download {model_name}"}
        )
        raise
    except Exception as e:
        logger.error(
            f"app/services/nlp_parser.py: Unexpected error during NLP initialization",
            extra={"error": str(e), "error_type": type(e).__name__}
        )
        raise


def extract_skills(doc: spacy.tokens.Doc) -> List[str]:
    """
    Extract technical skills from spaCy document using PhraseMatcher.
    
    Args:
        doc: Processed spaCy document
        
    Returns:
        List of unique skills found in the document
    """
    if not skill_matcher:
        logger.warning("app/services/nlp_parser.py: Skill matcher not initialized")
        return []
    
    # Find skill matches
    matches = skill_matcher(doc)
    skills = set()
    
    for match_id, start, end in matches:
        # Get the matched text
        skill = doc[start:end].text.lower().strip()
        if skill and len(skill) > 1:  # Filter out single characters
            skills.add(skill)
    
    # Additional pattern-based skill extraction
    text_lower = doc.text.lower()
    
    # Look for version-specific skills (e.g., "Python 3.9", "Node.js 16")
    version_patterns = [
        r"\b(python|node\.?js|java|php|go|rust)\s+\d+(?:\.\d+)?\b",
        r"\b(react|angular|vue)\s+\d+(?:\.\d+)?\b",
        r"\b(\.net|net)\s+(?:core\s+)?\d+(?:\.\d+)?\b"
    ]
    
    for pattern in version_patterns:
        matches = re.finditer(pattern, text_lower)
        for match in matches:
            skill = match.group(1).lower()
            skills.add(skill)
    
    # Convert to sorted list for consistency
    skill_list = sorted(list(skills))
    
    logger.debug(
        f"app/services/nlp_parser.py: Extracted {len(skill_list)} skills",
        extra={"skills": skill_list[:10]}  # Log first 10 skills
    )
    
    return skill_list


def extract_experience_level(text: str) -> Optional[ExperienceLevel]:
    """
    Extract experience level from job description text.
    
    Args:
        text: Job description text
        
    Returns:
        Detected experience level or None
    """
    text_lower = text.lower()
    
    # Check patterns in order of specificity
    for level, patterns in EXPERIENCE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                logger.debug(
                    f"app/services/nlp_parser.py: Detected experience level",
                    extra={"level": level.value, "pattern": pattern}
                )
                return level
    
    return None


def extract_location_and_remote(text: str) -> Tuple[Optional[str], bool]:
    """
    Extract location and remote work information.
    
    Args:
        text: Job description text
        
    Returns:
        Tuple of (location, remote_ok)
    """
    text_lower = text.lower()
    
    # Check for remote work indicators
    remote_patterns = [
        r"\b(?:remote|work.from.home|wfh|distributed|anywhere)\b",
        r"\b(?:fully.remote|100%.remote|remote.first)\b",
        r"\b(?:hybrid|flexible.location)\b"
    ]
    
    remote_ok = any(re.search(pattern, text_lower) for pattern in remote_patterns)
    
    # Extract location using named entity recognition
    doc = nlp(text)
    locations = []
    
    for ent in doc.ents:
        if ent.label_ in ["GPE", "LOC"]:  # Geopolitical entity or location
            location = ent.text.strip()
            if len(location) > 2 and not location.lower() in ["usa", "us", "uk"]:
                locations.append(location)
    
    # Use first detected location
    location = locations[0] if locations else None
    
    logger.debug(
        f"app/services/nlp_parser.py: Extracted location info",
        extra={"location": location, "remote_ok": remote_ok, "all_locations": locations[:3]}
    )
    
    return location, remote_ok


def classify_requirements(text: str, skills: List[str]) -> Tuple[List[str], List[str]]:
    """
    Classify skills into must-have and nice-to-have categories.
    
    Args:
        text: Job description text
        skills: List of all detected skills
        
    Returns:
        Tuple of (must_have, nice_to_have) skill lists
    """
    must_have = set()
    nice_to_have = set()
    
    # Split text into sections
    sections = re.split(r'\n\s*\n|\n\s*[-•]\s*', text)
    
    for section in sections:
        section_lower = section.lower()
        
        # Determine section type
        is_must_have = any(
            pattern.search(section_lower) 
            for pattern in requirement_patterns.get("must_have", [])
        )
        is_nice_to_have = any(
            pattern.search(section_lower) 
            for pattern in requirement_patterns.get("nice_to_have", [])
        )
        
        # Find skills in this section
        section_skills = [skill for skill in skills if skill in section_lower]
        
        if is_must_have:
            must_have.update(section_skills)
        elif is_nice_to_have:
            nice_to_have.update(section_skills)
        else:
            # Default: first half goes to must-have, rest to nice-to-have
            if len(must_have) < len(skills) // 2:
                must_have.update(section_skills)
            else:
                nice_to_have.update(section_skills)
    
    # Ensure no overlap (must-have takes precedence)
    nice_to_have -= must_have
    
    # If nothing classified as must-have, use top skills
    if not must_have and skills:
        must_have.update(skills[:max(1, len(skills) // 2)])
        nice_to_have.update(skills[len(skills) // 2:])
    
    must_have_list = sorted(list(must_have))
    nice_to_have_list = sorted(list(nice_to_have))
    
    logger.debug(
        f"app/services/nlp_parser.py: Classified requirements",
        extra={
            "must_have_count": len(must_have_list),
            "nice_to_have_count": len(nice_to_have_list),
            "must_have": must_have_list[:5],
            "nice_to_have": nice_to_have_list[:5]
        }
    )
    
    return must_have_list, nice_to_have_list


def extract_job_title(text: str) -> str:
    """
    Extract or infer job title from job description.
    
    Args:
        text: Job description text
        
    Returns:
        Extracted or inferred job title
    """
    # Look for title patterns at the beginning
    title_patterns = [
        r"(?i)^(.+?)\s*(?:job|position|role|opening)",
        r"(?i)(?:job\s+title|position|role):\s*(.+?)(?:\n|$)",
        r"(?i)we.re\s+(?:looking\s+for|seeking|hiring)\s+(?:an?\s+)?(.+?)(?:\n|\.|,)",
        r"(?i)join\s+(?:us\s+as|our\s+team\s+as)\s+(?:an?\s+)?(.+?)(?:\n|\.|,)"
    ]
    
    for pattern in title_patterns:
        match = re.search(pattern, text[:500])  # Look in first 500 chars
        if match:
            title = match.group(1).strip()
            # Clean up the title
            title = re.sub(r'\s+', ' ', title)
            title = title.replace('\n', ' ').strip()
            if 5 <= len(title) <= 100:  # Reasonable title length
                logger.debug(
                    f"app/services/nlp_parser.py: Extracted job title",
                    extra={"title": title, "pattern": pattern}
                )
                return title
    
    # Fallback: use common job title patterns from skills
    doc = nlp(text[:1000])  # Process first 1000 chars
    
    # Look for job title keywords
    title_keywords = [
        "developer", "engineer", "architect", "manager", "lead", "director",
        "analyst", "consultant", "specialist", "coordinator", "designer"
    ]
    
    for token in doc:
        if token.text.lower() in title_keywords:
            # Try to build title from surrounding context
            start = max(0, token.i - 2)
            end = min(len(doc), token.i + 3)
            potential_title = " ".join([t.text for t in doc[start:end] if not t.is_stop])
            if 10 <= len(potential_title) <= 50:
                logger.debug(
                    f"app/services/nlp_parser.py: Inferred job title from context",
                    extra={"title": potential_title}
                )
                return potential_title
    
    # Final fallback
    default_title = "Software Developer"
    logger.warning(
        f"app/services/nlp_parser.py: Could not extract job title, using default",
        extra={"default_title": default_title}
    )
    return default_title


def extract_company_name(text: str) -> Optional[str]:
    """
    Extract company name from job description.
    
    Args:
        text: Job description text
        
    Returns:
        Extracted company name or None
    """
    # Look for company name patterns
    company_patterns = [
        r"(?i)(?:company|organization):\s*(.+?)(?:\n|$)",
        r"(?i)(?:at|join|about)\s+(.+?)\s+(?:we|our|the\s+company)",
        r"(?i)(.+?)\s+is\s+(?:a|an|the)\s+(?:leading|growing|innovative)"
    ]
    
    for pattern in company_patterns:
        match = re.search(pattern, text[:1000])
        if match:
            company = match.group(1).strip()
            # Clean up company name
            company = re.sub(r'\s+', ' ', company)
            if 2 <= len(company) <= 100:
                logger.debug(
                    f"app/services/nlp_parser.py: Extracted company name",
                    extra={"company": company}
                )
                return company
    
    return None


def calculate_confidence_score(
    skills: List[str], 
    must_have: List[str], 
    nice_to_have: List[str],
    title: str,
    text: str
) -> float:
    """
    Calculate confidence score for the parsing results.
    
    Args:
        skills: Extracted skills
        must_have: Must-have requirements
        nice_to_have: Nice-to-have requirements
        title: Extracted job title
        text: Original job description
        
    Returns:
        Confidence score between 0.0 and 1.0
    """
    score = 0.0
    
    # Base score from skill extraction
    if skills:
        score += 0.3
        if len(skills) >= 5:
            score += 0.1
    
    # Score from requirement classification
    if must_have:
        score += 0.2
    if nice_to_have:
        score += 0.1
    
    # Score from job title extraction
    if title and title != "Software Developer":
        score += 0.2
    
    # Score from text quality
    word_count = len(text.split())
    if word_count >= 100:
        score += 0.1
    if word_count >= 300:
        score += 0.1
    
    return min(1.0, score)


def extract_requirements(job_description: str, company_override: Optional[str] = None) -> JDParseOut:
    """
    Main function to extract all requirements and metadata from job description.
    
    Args:
        job_description: Raw job description text
        company_override: Optional company name override
        
    Returns:
        Parsed job requirements and metadata
        
    Raises:
        ValueError: If job description is too short or invalid
        RuntimeError: If NLP model is not initialized
    """
    if not nlp:
        raise RuntimeError("NLP model not initialized. Call load_spacy_model() first.")
    
    if len(job_description.strip()) < 50:
        raise ValueError("Job description must be at least 50 characters long")
    
    logger.info(
        f"app/services/nlp_parser.py: Starting job description parsing",
        extra={"text_length": len(job_description)}
    )
    
    # Process text with spaCy
    doc = nlp(job_description)
    
    # Extract all components
    skills = extract_skills(doc)
    title = extract_job_title(job_description)
    company_name = company_override or extract_company_name(job_description)
    location, remote_ok = extract_location_and_remote(job_description)
    experience_level = extract_experience_level(job_description)
    must_have, nice_to_have = classify_requirements(job_description, skills)
    
    # Calculate confidence score
    confidence_score = calculate_confidence_score(
        skills, must_have, nice_to_have, title, job_description
    )
    
    # Create result object
    result = JDParseOut(
        job_id=uuid4(),
        title=title,
        company_name=company_name,
        location=location,
        skills=skills,
        must_have=must_have,
        nice_to_have=nice_to_have,
        experience_level=experience_level,
        remote_ok=remote_ok,
        confidence_score=confidence_score
    )
    
    logger.info(
        f"app/services/nlp_parser.py: Job description parsed successfully",
        extra={
            "job_id": str(result.job_id),
            "title": result.title,
            "skills_count": len(result.skills),
            "must_have_count": len(result.must_have),
            "nice_to_have_count": len(result.nice_to_have),
            "confidence_score": result.confidence_score,
            "experience_level": result.experience_level.value if result.experience_level else None,
            "remote_ok": result.remote_ok
        }
    )
    
    return result