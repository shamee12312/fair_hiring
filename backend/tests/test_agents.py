"""
Tests for agent implementations.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch

from fair_hiring.schemas.credentials import SkillProfile, SkillCredential, VerifiableCredential
from fair_hiring.schemas.messages import MessageEnvelope, MessageType
from fair_hiring.schemas.jobs import JobPosting, JobCriteria


class TestMockedAgents:
    """Tests for agents with mocked P3AIAgent."""
    
    @pytest.fixture
    def mock_p3_agent(self):
        """Create a mock P3AIAgent."""
        with patch('fair_hiring.agents.base_agent.P3AIAgent') as mock:
            instance = mock.return_value
            instance.get_identity_document.return_value = {"id": "did:mock:test123"}
            instance.get_connection_status.return_value = {"connected": True}
            instance.search_agents_by_capabilities.return_value = []
            instance.connect_agent.return_value = None
            instance.send_message.return_value = None
            instance.read_messages.return_value = None
            yield instance
    
    @pytest.fixture
    def mock_agent_config(self):
        """Create mock agent configuration."""
        with patch('fair_hiring.agents.base_agent.AgentConfig') as mock:
            yield mock
    
    def test_developer_agent_submit_skills(self, mock_p3_agent, mock_agent_config):
        """Test developer agent skill submission."""
        from fair_hiring.agents.developer_agent import DeveloperAgent
        
        agent = DeveloperAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        # Test skill extraction (will use fallback method)
        profile = agent.submit_skills_free_text(
            "I'm a Python developer with 5 years of experience in Django and FastAPI."
        )
        
        assert isinstance(profile, SkillProfile)
        assert len(profile.skills) > 0
    
    def test_developer_agent_create_credential(self, mock_p3_agent, mock_agent_config):
        """Test developer agent credential creation."""
        from fair_hiring.agents.developer_agent import DeveloperAgent
        
        agent = DeveloperAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        profile = SkillProfile(skills=["Python", "Django"])
        credential = agent.create_skill_credential(profile=profile)
        
        assert isinstance(credential, SkillCredential)
        assert credential.developer_did == agent.did
        assert credential.profile == profile
    
    def test_verifier_agent_issue_credential(self, mock_p3_agent, mock_agent_config):
        """Test verifier agent credential issuance."""
        from fair_hiring.agents.verifier_agent import VerifierAgent
        
        agent = VerifierAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        profile = SkillProfile(skills=["Python"])
        skill_cred = SkillCredential(
            developer_did="did:test:dev",
            profile=profile,
        )
        
        vc = agent.issue_verifiable_credential(skill_cred)
        
        assert isinstance(vc, VerifiableCredential)
        assert vc.issuer_did == agent.did
        assert vc.subject_did == "did:test:dev"
        assert vc.verified is True
    
    def test_verifier_agent_verify_credential(self, mock_p3_agent, mock_agent_config):
        """Test verifier agent credential verification."""
        from fair_hiring.agents.verifier_agent import VerifierAgent
        
        agent = VerifierAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        profile = SkillProfile(skills=["Python"])
        skill_cred = SkillCredential(
            developer_did="did:test:dev",
            profile=profile,
        )
        
        vc = agent.issue_verifiable_credential(skill_cred)
        
        # Verify our own credential
        assert agent.verify_credential(vc) is True
    
    def test_employer_agent_create_job(self, mock_p3_agent, mock_agent_config):
        """Test employer agent job creation."""
        from fair_hiring.agents.employer_agent import EmployerAgent
        
        agent = EmployerAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        job = agent.create_job_posting(
            title="Backend Developer",
            description="Build APIs and services",
            required_skills=["Python", "FastAPI"],
            minimum_years_experience=3,
        )
        
        assert isinstance(job, JobPosting)
        assert job.employer_did == agent.did
        assert job.title == "Backend Developer"
        assert job.criteria.required_skills == ["Python", "Fastapi"]
    
    def test_employer_agent_add_candidate(self, mock_p3_agent, mock_agent_config):
        """Test employer agent candidate management."""
        from fair_hiring.agents.employer_agent import EmployerAgent
        
        agent = EmployerAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        # Create and post job
        job = agent.create_job_posting(
            title="Backend Developer",
            description="Build APIs",
            required_skills=["Python"],
        )
        agent._job_postings[job.job_id] = job
        agent._candidates[job.job_id] = []
        
        # Create credential
        profile = SkillProfile(skills=["Python"])
        vc = VerifiableCredential(
            credential_id="vc:test",
            subject_did="did:test:candidate",
            issuer_did="did:test:verifier",
            claims=profile,
            verified=True,
            signature="sig:test",
        )
        
        # Add candidate
        success = agent.add_candidate_credential(job.job_id, vc)
        
        assert success is True
        assert len(agent.get_candidates_for_job(job.job_id)) == 1


class TestMessageHandling:
    """Tests for agent message handling."""
    
    @pytest.fixture
    def mock_p3_agent(self):
        """Create a mock P3AIAgent."""
        with patch('fair_hiring.agents.base_agent.P3AIAgent') as mock:
            instance = mock.return_value
            instance.get_identity_document.return_value = {"id": "did:mock:test123"}
            instance.get_connection_status.return_value = {"connected": True}
            yield instance
    
    @pytest.fixture
    def mock_agent_config(self):
        """Create mock agent configuration."""
        with patch('fair_hiring.agents.base_agent.AgentConfig') as mock:
            yield mock
    
    def test_developer_handles_credential_issued(self, mock_p3_agent, mock_agent_config):
        """Test developer agent handles credential_issued message."""
        from fair_hiring.agents.developer_agent import DeveloperAgent
        
        agent = DeveloperAgent(
            registry_url="https://test.registry",
            mqtt_broker_url="mqtts://test.mqtt:8883",
            identity_credential_path="./test_cred.json",
            secret_seed="test_seed",
        )
        
        profile = SkillProfile(skills=["Python"])
        vc = VerifiableCredential(
            credential_id="vc:test",
            subject_did=agent.did,
            issuer_did="did:verifier",
            claims=profile,
            verified=True,
            signature="sig:test",
        )
        
        envelope = MessageEnvelope(
            sender_did="did:verifier",
            receiver_did=agent.did,
            message_type=MessageType.CREDENTIAL_ISSUED,
            payload=vc.model_dump(mode="json"),
        )
        
        agent.handle_message(envelope)
        
        # Check credential was stored
        assert len(agent.get_credentials()) == 1
        assert agent.get_credentials()[0].credential_id == "vc:test"
