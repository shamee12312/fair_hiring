"""
Tests for matching engine.
"""

import pytest

from fair_hiring.schemas.credentials import SkillProfile, VerifiableCredential
from fair_hiring.schemas.jobs import JobPosting, JobCriteria
from fair_hiring.matching.engine import MatchingEngine


class TestMatchingEngine:
    """Tests for MatchingEngine."""
    
    @pytest.fixture
    def engine(self):
        """Create a matching engine for testing."""
        return MatchingEngine(
            skill_weight=0.5,
            experience_weight=0.3,
            role_weight=0.2,
            use_embeddings=False,  # Use fallback for tests
        )
    
    @pytest.fixture
    def sample_job(self):
        """Create a sample job posting."""
        return JobPosting(
            employer_did="did:employer:test",
            title="Senior Python Developer",
            description="Build scalable backend services",
            criteria=JobCriteria(
                required_skills=["Python", "FastAPI", "PostgreSQL"],
                minimum_years_experience=5,
                preferred_roles=["Backend Developer", "Software Engineer"],
            ),
        )
    
    def create_credential(
        self,
        skills: list[str],
        years: int = None,
        role: str = None,
        did_suffix: str = "1",
    ) -> VerifiableCredential:
        """Helper to create a test credential."""
        profile = SkillProfile(
            skills=skills,
            years_experience=years,
            primary_role=role,
        )
        return VerifiableCredential(
            credential_id=f"vc:test{did_suffix}",
            subject_did=f"did:dev:{did_suffix}",
            issuer_did="did:verifier:test",
            claims=profile,
            verified=True,
            signature=f"sig:test{did_suffix}",
        )
    
    def test_perfect_match(self, engine, sample_job):
        """Test matching a perfect candidate."""
        credential = self.create_credential(
            skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
            years=7,
            role="Backend Developer",
        )
        
        score = engine.compute_similarity(sample_job, credential)
        
        assert score.score > 0.9
        assert score.skill_match_score == 1.0
        assert score.experience_match_score >= 1.0
        assert score.role_match_score >= 0.8
    
    def test_partial_skill_match(self, engine, sample_job):
        """Test matching with partial skill overlap."""
        credential = self.create_credential(
            skills=["Python", "Django"],  # Only Python matches
            years=5,
            role="Backend Developer",
        )
        
        score = engine.compute_similarity(sample_job, credential)
        
        assert 0.3 < score.skill_match_score < 0.7
        assert 0 < score.score < 0.9
    
    def test_no_skill_match(self, engine, sample_job):
        """Test matching with no skill overlap."""
        credential = self.create_credential(
            skills=["Java", "Spring Boot", "MySQL"],
            years=10,
            role="Backend Developer",
        )
        
        score = engine.compute_similarity(sample_job, credential)
        
        # Even with no skill match, experience and role give some score
        assert score.skill_match_score < 0.3
        assert score.score < 0.5
    
    def test_experience_below_minimum(self, engine, sample_job):
        """Test matching with experience below minimum."""
        credential = self.create_credential(
            skills=["Python", "FastAPI", "PostgreSQL"],
            years=2,  # Below 5 year minimum
            role="Backend Developer",
        )
        
        score = engine.compute_similarity(sample_job, credential)
        
        assert score.experience_match_score < 0.5
    
    def test_experience_above_minimum(self, engine, sample_job):
        """Test matching with experience above minimum."""
        credential = self.create_credential(
            skills=["Python", "FastAPI", "PostgreSQL"],
            years=10,  # Well above 5 year minimum
            role="Backend Developer",
        )
        
        score = engine.compute_similarity(sample_job, credential)
        
        assert score.experience_match_score >= 1.0
    
    def test_rank_candidates(self, engine, sample_job):
        """Test ranking multiple candidates."""
        candidates = [
            self.create_credential(
                skills=["Python", "FastAPI", "PostgreSQL"],
                years=7,
                role="Backend Developer",
                did_suffix="best",
            ),
            self.create_credential(
                skills=["Python"],
                years=2,
                role="Junior Developer",
                did_suffix="mid",
            ),
            self.create_credential(
                skills=["Java", "Spring"],
                years=10,
                role="Backend Developer",
                did_suffix="low",
            ),
        ]
        
        result = engine.rank_candidates(sample_job, candidates)
        
        # Best candidate should be first
        assert result.candidates[0].developer_did == "did:dev:best"
        
        # Candidates should be sorted by score descending
        scores = [c.score for c in result.candidates]
        assert scores == sorted(scores, reverse=True)
    
    def test_empty_candidates(self, engine, sample_job):
        """Test ranking with no candidates."""
        result = engine.rank_candidates(sample_job, [])
        
        assert len(result.candidates) == 0
        assert result.total_candidates == 0
    
    def test_reasoning_generation(self, engine, sample_job):
        """Test that reasoning is generated."""
        credential = self.create_credential(
            skills=["Python", "FastAPI"],
            years=5,
            role="Backend Developer",
        )
        
        score = engine.compute_similarity(sample_job, credential)
        
        assert score.reasoning
        assert isinstance(score.reasoning, str)
        assert len(score.reasoning) > 10
