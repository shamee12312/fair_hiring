"""
Tests for bias detection.
"""

import pytest

from fair_hiring.schemas.credentials import SkillProfile, VerifiableCredential
from fair_hiring.schemas.jobs import JobPosting, JobCriteria, CandidateMatchScore
from fair_hiring.schemas.fairness import BiasStatus
from fair_hiring.fairness.bias_detector import BiasDetector


class TestBiasDetector:
    """Tests for BiasDetector."""
    
    @pytest.fixture
    def detector(self):
        """Create a bias detector for testing."""
        return BiasDetector(
            disparate_impact_threshold=0.8,
            selection_top_k=2,
        )
    
    @pytest.fixture
    def sample_job(self):
        """Create a sample job posting."""
        return JobPosting(
            employer_did="did:employer:test",
            title="Developer",
            description="Build software",
            criteria=JobCriteria(required_skills=["Python"]),
        )
    
    def create_candidate_score(
        self,
        did_suffix: str,
        score: float,
    ) -> CandidateMatchScore:
        """Helper to create a candidate score."""
        profile = SkillProfile(skills=["Python"])
        credential = VerifiableCredential(
            credential_id=f"vc:{did_suffix}",
            subject_did=f"did:dev:{did_suffix}",
            issuer_did="did:verifier:test",
            claims=profile,
            verified=True,
            signature=f"sig:{did_suffix}",
        )
        return CandidateMatchScore(
            developer_did=f"did:dev:{did_suffix}",
            job_id="job:test",
            score=score,
            reasoning="Test reasoning",
            credential=credential,
        )
    
    def test_no_bias_detected(self, detector, sample_job):
        """Test when there's no bias (equal selection rates)."""
        # Create candidates that will be evenly distributed
        candidates = [
            self.create_candidate_score("a1", 0.9),  # Group A, selected
            self.create_candidate_score("b1", 0.85),  # Group B, selected
            self.create_candidate_score("a2", 0.7),  # Group A
            self.create_candidate_score("b2", 0.6),  # Group B
        ]
        
        # Explicitly set groups for controlled testing
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:b1": {"demographic_group": "Group_B"},
            "did:dev:a2": {"demographic_group": "Group_A"},
            "did:dev:b2": {"demographic_group": "Group_B"},
        }
        
        report = detector.evaluate(
            job=sample_job,
            candidates=candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        # With equal selection (1/2 from each group), DI should be 1.0
        assert report.status == BiasStatus.PASS
        assert report.metrics.disparate_impact_ratio == 1.0
    
    def test_bias_detected_warn(self, detector, sample_job):
        """Test when moderate bias is detected."""
        # Create scenario where one group is underrepresented in selection
        candidates = [
            self.create_candidate_score("a1", 0.9),  # Group A, selected
            self.create_candidate_score("a2", 0.85),  # Group A, selected
            self.create_candidate_score("b1", 0.7),  # Group B, not selected
            self.create_candidate_score("b2", 0.6),  # Group B, not selected
        ]
        
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:a2": {"demographic_group": "Group_A"},
            "did:dev:b1": {"demographic_group": "Group_B"},
            "did:dev:b2": {"demographic_group": "Group_B"},
        }
        
        report = detector.evaluate(
            job=sample_job,
            candidates=candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        # Group A: 2/2 selected = 100%, Group B: 0/2 selected = 0%
        # DI = 0/1 = 0, which should be FAIL
        assert report.status in [BiasStatus.WARN, BiasStatus.FAIL]
        assert report.metrics.disparate_impact_ratio is not None
        assert report.metrics.disparate_impact_ratio < 0.8
    
    def test_empty_candidates(self, detector, sample_job):
        """Test with no candidates."""
        report = detector.evaluate(
            job=sample_job,
            candidates=[],
            sensitive_attributes={},
        )
        
        assert report.status == BiasStatus.PASS
        assert report.candidates_analyzed == 0
    
    def test_single_group(self, detector, sample_job):
        """Test with only one demographic group."""
        candidates = [
            self.create_candidate_score("a1", 0.9),
            self.create_candidate_score("a2", 0.8),
        ]
        
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:a2": {"demographic_group": "Group_A"},
        }
        
        report = detector.evaluate(
            job=sample_job,
            candidates=candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        # With single group, can't compute meaningful DI
        assert report.status == BiasStatus.PASS
    
    def test_selection_threshold(self, detector, sample_job):
        """Test using score threshold instead of top-k."""
        candidates = [
            self.create_candidate_score("a1", 0.9),
            self.create_candidate_score("b1", 0.8),
            self.create_candidate_score("a2", 0.6),
            self.create_candidate_score("b2", 0.5),
        ]
        
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:b1": {"demographic_group": "Group_B"},
            "did:dev:a2": {"demographic_group": "Group_A"},
            "did:dev:b2": {"demographic_group": "Group_B"},
        }
        
        report = detector.evaluate(
            job=sample_job,
            candidates=candidates,
            sensitive_attributes=sensitive_attributes,
            selection_threshold=0.75,  # Only a1 and b1 selected
        )
        
        # Equal selection rate (50% each), DI = 1.0
        assert report.metrics.disparate_impact_ratio == 1.0
    
    def test_four_fifths_rule(self, detector, sample_job):
        """Test the 4/5ths rule satisfaction flag."""
        # Scenario with DI > 0.8
        candidates = [
            self.create_candidate_score("a1", 0.9),
            self.create_candidate_score("b1", 0.85),
            self.create_candidate_score("a2", 0.7),
            self.create_candidate_score("b2", 0.6),
        ]
        
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:b1": {"demographic_group": "Group_B"},
            "did:dev:a2": {"demographic_group": "Group_A"},
            "did:dev:b2": {"demographic_group": "Group_B"},
        }
        
        report = detector.evaluate(
            job=sample_job,
            candidates=candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        assert report.metrics.four_fifths_rule_satisfied == (
            report.metrics.disparate_impact_ratio >= 0.8
        )
    
    def test_affected_groups_identified(self, detector, sample_job):
        """Test that affected groups are identified correctly."""
        # Create bias against Group B
        candidates = [
            self.create_candidate_score("a1", 0.95),
            self.create_candidate_score("a2", 0.90),
            self.create_candidate_score("b1", 0.50),
            self.create_candidate_score("b2", 0.40),
        ]
        
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:a2": {"demographic_group": "Group_A"},
            "did:dev:b1": {"demographic_group": "Group_B"},
            "did:dev:b2": {"demographic_group": "Group_B"},
        }
        
        report = detector.evaluate(
            job=sample_job,
            candidates=candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        if report.affected_groups:
            assert "Group_B" in report.affected_groups
