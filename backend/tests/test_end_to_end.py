"""
End-to-end integration tests for Fair Hiring Network.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch

from fair_hiring.schemas.credentials import SkillProfile, SkillCredential, VerifiableCredential
from fair_hiring.schemas.jobs import JobPosting, JobCriteria
from fair_hiring.schemas.fairness import BiasStatus
from fair_hiring.matching.engine import MatchingEngine
from fair_hiring.matching.workflow import MatchingWorkflow
from fair_hiring.fairness.bias_detector import BiasDetector
from fair_hiring.audit.logger import EventLogger


class TestEndToEndFlow:
    """End-to-end tests simulating the complete hiring flow."""
    
    @pytest.fixture
    def event_logger(self):
        """Create a temporary event logger."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield EventLogger(
                log_path=Path(tmpdir) / "test_events.jsonl",
                include_hash_chain=True,
            )
    
    @pytest.fixture
    def matching_engine(self):
        """Create a matching engine."""
        return MatchingEngine(
            skill_weight=0.5,
            experience_weight=0.3,
            role_weight=0.2,
            use_embeddings=False,
        )
    
    @pytest.fixture
    def bias_detector(self):
        """Create a bias detector."""
        return BiasDetector(
            disparate_impact_threshold=0.8,
            selection_top_k=3,
        )
    
    @pytest.fixture
    def matching_workflow(self, matching_engine, bias_detector, event_logger):
        """Create a matching workflow."""
        return MatchingWorkflow(
            matching_engine=matching_engine,
            bias_detector=bias_detector,
            event_logger=event_logger,
        )
    
    def create_verified_credential(
        self,
        developer_did: str,
        skills: list[str],
        years_experience: int,
        primary_role: str,
        verifier_did: str = "did:verifier:test",
    ) -> VerifiableCredential:
        """Create a verified credential for testing."""
        profile = SkillProfile(
            skills=skills,
            years_experience=years_experience,
            primary_role=primary_role,
        )
        skill_cred = SkillCredential(
            developer_did=developer_did,
            profile=profile,
        )
        return VerifiableCredential.create_from_skill_credential(
            skill_credential=skill_cred,
            issuer_did=verifier_did,
        )
    
    def test_complete_hiring_flow(self, matching_workflow, event_logger):
        """Test the complete hiring flow from job posting to matching."""
        # Step 1: Create job posting
        job = JobPosting(
            employer_did="did:employer:acme",
            title="Senior Backend Developer",
            description="Build scalable Python microservices",
            criteria=JobCriteria(
                required_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
                minimum_years_experience=5,
                preferred_roles=["Backend Developer", "Software Engineer"],
            ),
        )
        
        # Step 2: Create developer credentials (simulating verified credentials)
        developers = [
            # Excellent match
            self.create_verified_credential(
                developer_did="did:dev:alice",
                skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes"],
                years_experience=8,
                primary_role="Senior Backend Developer",
            ),
            # Good match
            self.create_verified_credential(
                developer_did="did:dev:bob",
                skills=["Python", "Django", "PostgreSQL"],
                years_experience=5,
                primary_role="Backend Developer",
            ),
            # Partial match
            self.create_verified_credential(
                developer_did="did:dev:charlie",
                skills=["Python", "Flask"],
                years_experience=3,
                primary_role="Junior Developer",
            ),
            # Poor match
            self.create_verified_credential(
                developer_did="did:dev:diana",
                skills=["JavaScript", "React", "Node.js"],
                years_experience=6,
                primary_role="Frontend Developer",
            ),
        ]
        
        # Step 3: Run matching workflow
        matching_result, bias_report = matching_workflow.execute(
            job=job,
            credentials=developers,
            actor_did="did:employer:acme",
        )
        
        # Step 4: Verify results
        assert len(matching_result.candidates) == 4
        assert matching_result.candidates[0].developer_did == "did:dev:alice"
        assert matching_result.candidates[0].score > 0.7
        
        # Verify ranking order makes sense
        scores = [c.score for c in matching_result.candidates]
        assert scores == sorted(scores, reverse=True)
        
        # Step 5: Verify audit events were logged
        events = event_logger.read_events()
        event_types = [e.event_type.value for e in events]
        
        assert "matching_performed" in event_types
        assert "bias_report_generated" in event_types
    
    def test_bias_detection_in_flow(self, matching_workflow):
        """Test that bias detection works correctly in the full flow."""
        job = JobPosting(
            employer_did="did:employer:test",
            title="Developer",
            description="Software development",
            criteria=JobCriteria(
                required_skills=["Python"],
                minimum_years_experience=2,
            ),
        )
        
        # Create candidates with known group assignments
        developers = [
            self.create_verified_credential(
                developer_did="did:dev:a1",
                skills=["Python", "Django"],
                years_experience=5,
                primary_role="Developer",
            ),
            self.create_verified_credential(
                developer_did="did:dev:a2",
                skills=["Python"],
                years_experience=4,
                primary_role="Developer",
            ),
            self.create_verified_credential(
                developer_did="did:dev:b1",
                skills=["Python"],
                years_experience=3,
                primary_role="Developer",
            ),
            self.create_verified_credential(
                developer_did="did:dev:b2",
                skills=["Python"],
                years_experience=2,
                primary_role="Developer",
            ),
        ]
        
        # Define sensitive attributes
        sensitive_attributes = {
            "did:dev:a1": {"demographic_group": "Group_A"},
            "did:dev:a2": {"demographic_group": "Group_A"},
            "did:dev:b1": {"demographic_group": "Group_B"},
            "did:dev:b2": {"demographic_group": "Group_B"},
        }
        
        matching_result, bias_report = matching_workflow.execute(
            job=job,
            credentials=developers,
            actor_did="did:employer:test",
            sensitive_attributes=sensitive_attributes,
            generate_synthetic_groups=False,
        )
        
        # Verify bias report was generated
        assert bias_report.job_id == job.job_id
        assert bias_report.candidates_analyzed == 4
        assert bias_report.metrics is not None
    
    def test_credential_verification_flow(self):
        """Test the credential verification flow."""
        from fair_hiring.agents.verifier_agent import VerifierAgent
        
        with patch('fair_hiring.agents.base_agent.P3AIAgent') as mock:
            instance = mock.return_value
            instance.get_identity_document.return_value = {"id": "did:verifier:test"}
            instance.get_connection_status.return_value = {"connected": True}
            
            with patch('fair_hiring.agents.base_agent.AgentConfig'):
                verifier = VerifierAgent(
                    registry_url="https://test",
                    mqtt_broker_url="mqtts://test:8883",
                    identity_credential_path="./test.json",
                    secret_seed="test",
                )
        
        # Create a skill credential
        profile = SkillProfile(
            skills=["Python", "Machine Learning"],
            years_experience=5,
            primary_role="Data Scientist",
        )
        skill_cred = SkillCredential(
            developer_did="did:dev:test",
            profile=profile,
            source="self_reported",
        )
        
        # Issue verifiable credential
        vc = verifier.issue_verifiable_credential(skill_cred)
        
        # Verify the credential
        assert verifier.verify_credential(vc) is True
        assert vc.issuer_did == verifier.did
        assert vc.subject_did == "did:dev:test"
        assert vc.verified is True
    
    def test_multiple_jobs_multiple_candidates(self, matching_workflow):
        """Test matching with multiple jobs and candidates."""
        jobs = [
            JobPosting(
                job_id="job:backend",
                employer_did="did:employer:test",
                title="Backend Developer",
                description="Python backend work",
                criteria=JobCriteria(
                    required_skills=["Python", "FastAPI"],
                    minimum_years_experience=3,
                ),
            ),
            JobPosting(
                job_id="job:frontend",
                employer_did="did:employer:test",
                title="Frontend Developer",
                description="React frontend work",
                criteria=JobCriteria(
                    required_skills=["JavaScript", "React"],
                    minimum_years_experience=2,
                ),
            ),
        ]
        
        developers = [
            self.create_verified_credential(
                developer_did="did:dev:fullstack",
                skills=["Python", "FastAPI", "JavaScript", "React"],
                years_experience=5,
                primary_role="Full Stack Developer",
            ),
            self.create_verified_credential(
                developer_did="did:dev:backend",
                skills=["Python", "FastAPI", "PostgreSQL"],
                years_experience=4,
                primary_role="Backend Developer",
            ),
            self.create_verified_credential(
                developer_did="did:dev:frontend",
                skills=["JavaScript", "React", "TypeScript"],
                years_experience=3,
                primary_role="Frontend Developer",
            ),
        ]
        
        # Match for each job
        for job in jobs:
            result, report = matching_workflow.execute(
                job=job,
                credentials=developers,
                actor_did="did:employer:test",
            )
            
            assert len(result.candidates) == 3
            
            # Best candidate should depend on job
            if job.job_id == "job:backend":
                # Backend or fullstack should be top
                top_did = result.candidates[0].developer_did
                assert top_did in ["did:dev:backend", "did:dev:fullstack"]
            else:
                # Frontend or fullstack should be top
                top_did = result.candidates[0].developer_did
                assert top_did in ["did:dev:frontend", "did:dev:fullstack"]
