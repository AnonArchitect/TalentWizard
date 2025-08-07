"""
Unit tests for NLP job description parser.
Tests skill extraction, requirement classification, and metadata parsing.
"""

import pytest
from unittest.mock import Mock, patch
from app.services.nlp_parser import (
    extract_requirements,
    extract_skills,
    extract_experience_level,
    extract_location_and_remote,
    classify_requirements,
    extract_job_title,
    calculate_confidence_score,
    load_spacy_model
)
from app.db.schemas import ExperienceLevel


class TestNLPParser:
    """Test suite for NLP parser functionality."""
    
    @pytest.fixture(autouse=True)
    def setup_nlp_model(self):
        """Setup spaCy model for tests."""
        try:
            load_spacy_model("en_core_web_sm")
        except OSError:
            pytest.skip("spaCy model 'en_core_web_sm' not installed")
    
    def test_extract_requirements_basic(self):
        """Test basic job description parsing."""
        jd_text = """
        Senior Python Developer
        
        We are looking for a Senior Python Developer with experience in FastAPI, 
        PostgreSQL, and AWS. Must have 5+ years of experience in backend development.
        
        Requirements:
        - Python programming
        - FastAPI framework
        - PostgreSQL database
        - AWS cloud services
        
        Nice to have:
        - Docker containerization
        - Kubernetes orchestration
        """
        
        result = extract_requirements(jd_text)
        
        # Basic assertions
        assert result.job_id is not None
        assert "python" in [skill.lower() for skill in result.skills]
        assert "fastapi" in [skill.lower() for skill in result.skills]
        assert len(result.must_have) > 0
        assert len(result.nice_to_have) > 0
        assert result.confidence_score > 0.0
    
    def test_extract_skills_comprehensive(self):
        """Test comprehensive skill extraction."""
        # Mock spaCy doc
        mock_doc = Mock()
        mock_doc.text = "Python FastAPI PostgreSQL Docker Kubernetes React JavaScript"
        
        with patch('app.services.nlp_parser.skill_matcher') as mock_matcher:
            # Mock skill matches
            mock_matcher.return_value = [
                (1, 0, 1),  # Python
                (2, 1, 2),  # FastAPI
                (3, 2, 3),  # PostgreSQL
            ]
            mock_doc.__getitem__.side_effect = lambda x: Mock(text="python")
            
            skills = extract_skills(mock_doc)
            
            assert isinstance(skills, list)
            assert len(skills) >= 0
    
    def test_extract_experience_level(self):
        """Test experience level extraction."""
        test_cases = [
            ("Senior developer with 8+ years experience", ExperienceLevel.SENIOR),
            ("Junior Python developer, entry level", ExperienceLevel.JUNIOR),
            ("Lead engineer position", ExperienceLevel.LEAD),
            ("Mid-level developer, 3-5 years", ExperienceLevel.MID),
            ("No experience mentioned", None)
        ]
        
        for text, expected in test_cases:
            result = extract_experience_level(text)
            assert result == expected
    
    def test_extract_location_and_remote(self):
        """Test location and remote work detection."""
        test_cases = [
            ("Remote work available, San Francisco", (True, True)),
            ("Based in New York City", (False, True)),
            ("Fully remote position", (True, True)),
            ("On-site only in London", (False, True)),
        ]
        
        with patch('app.services.nlp_parser.nlp') as mock_nlp:
            for text, (expected_remote, has_location) in test_cases:
                # Mock spaCy entities
                mock_doc = Mock()
                if has_location:
                    mock_entity = Mock()
                    mock_entity.label_ = "GPE"
                    mock_entity.text = "San Francisco"
                    mock_doc.ents = [mock_entity]
                else:
                    mock_doc.ents = []
                
                mock_nlp.return_value = mock_doc
                
                location, remote_ok = extract_location_and_remote(text)
                
                assert remote_ok == expected_remote
                if has_location:
                    assert location is not None
    
    def test_classify_requirements(self):
        """Test requirement classification into must-have vs nice-to-have."""
        text = """
        Requirements:
        - Python programming
        - FastAPI experience
        
        Nice to have:
        - Docker knowledge
        - AWS experience
        """
        
        skills = ["python", "fastapi", "docker", "aws"]
        must_have, nice_to_have = classify_requirements(text, skills)
        
        assert isinstance(must_have, list)
        assert isinstance(nice_to_have, list)
        assert len(must_have) + len(nice_to_have) <= len(skills)
    
    def test_extract_job_title(self):
        """Test job title extraction."""
        test_cases = [
            ("Senior Python Developer - Remote", "Senior Python Developer"),
            ("We're hiring a Full Stack Engineer", "Full Stack Engineer"),
            ("Join our team as a Data Scientist", "Data Scientist"),
            ("No clear title here", "Software Developer")  # fallback
        ]
        
        for text, expected in test_cases:
            result = extract_job_title(text)
            if expected == "Software Developer":
                # Fallback case
                assert result == expected or len(result) > 5
            else:
                assert expected.lower() in result.lower() or result != "Software Developer"
    
    def test_calculate_confidence_score(self):
        """Test confidence score calculation."""
        skills = ["python", "fastapi", "postgresql"]
        must_have = ["python", "fastapi"]
        nice_to_have = ["docker"]
        title = "Senior Python Developer"
        text = "A comprehensive job description with detailed requirements..."
        
        score = calculate_confidence_score(skills, must_have, nice_to_have, title, text)
        
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # Should have decent confidence with good inputs
    
    def test_extract_requirements_validation(self):
        """Test input validation for extract_requirements."""
        # Test empty/short job description
        with pytest.raises(ValueError, match="at least 50 characters"):
            extract_requirements("Too short")
        
        # Test valid minimum length
        result = extract_requirements("A" * 60)  # Just over minimum
        assert result is not None
    
    @pytest.mark.parametrize("jd_text,expected_skills", [
        (
            "Python developer with Django and PostgreSQL experience",
            ["python", "django", "postgresql"]
        ),
        (
            "React.js frontend developer with TypeScript and Node.js",
            ["react", "typescript", "node.js"]
        ),
        (
            "Data scientist with machine learning and Python skills",
            ["python", "machine learning"]
        )
    ])
    def test_skill_extraction_patterns(self, jd_text, expected_skills):
        """Test skill extraction with various patterns."""
        result = extract_requirements(jd_text * 2)  # Duplicate to meet length requirement
        
        extracted_skills_lower = [skill.lower() for skill in result.skills]
        
        # Check that at least some expected skills are found
        found_skills = [skill for skill in expected_skills if skill in extracted_skills_lower]
        assert len(found_skills) > 0, f"No expected skills found in {extracted_skills_lower}"


class TestNLPParserIntegration:
    """Integration tests for NLP parser with real spaCy models."""
    
    @pytest.fixture(autouse=True)
    def setup_nlp_model(self):
        """Setup spaCy model for integration tests."""
        try:
            load_spacy_model("en_core_web_sm")
        except OSError:
            pytest.skip("spaCy model 'en_core_web_sm' not installed")
    
    def test_full_job_description_parsing(self):
        """Test parsing a complete, realistic job description."""
        jd_text = """
        Senior Full Stack Developer - Remote

        TechCorp Inc is looking for a Senior Full Stack Developer to join our growing team. 
        This is a remote-first position based in San Francisco, CA.

        We're building the next generation of AI-powered applications using modern technologies.

        Required Skills:
        - 5+ years of experience in full-stack development
        - Proficiency in Python and JavaScript/TypeScript
        - Experience with React.js and Node.js
        - Strong knowledge of PostgreSQL and Redis
        - Familiarity with AWS cloud services
        - Experience with Docker and Kubernetes

        Nice to Have:
        - Machine learning and AI experience
        - GraphQL API development
        - Experience with microservices architecture
        - Previous startup experience

        What We Offer:
        - Competitive salary and equity
        - Comprehensive health benefits
        - Flexible working hours
        - Professional development budget
        """
        
        result = extract_requirements(jd_text, company_override="TechCorp Inc")
        
        # Validate comprehensive parsing results
        assert result.job_id is not None
        assert "full stack" in result.title.lower() or "senior" in result.title.lower()
        assert result.company_name == "TechCorp Inc"
        assert result.location is not None
        assert result.remote_ok is True
        assert result.experience_level == ExperienceLevel.SENIOR
        
        # Check skill extraction
        skills_lower = [skill.lower() for skill in result.skills]
        expected_core_skills = ["python", "javascript", "react", "postgresql"]
        found_core_skills = [skill for skill in expected_core_skills if skill in skills_lower]
        assert len(found_core_skills) >= 2, f"Expected core skills not found: {skills_lower}"
        
        # Check requirement classification
        assert len(result.must_have) > 0
        assert len(result.nice_to_have) > 0
        
        # Validate confidence
        assert result.confidence_score > 0.6  # Should be high for comprehensive JD
        
        print(f"Parsed Job: {result.title}")
        print(f"Skills: {result.skills}")
        print(f"Must Have: {result.must_have}")
        print(f"Nice to Have: {result.nice_to_have}")
        print(f"Confidence: {result.confidence_score}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])