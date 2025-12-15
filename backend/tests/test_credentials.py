"""
Tests for credential schemas.
"""

import pytest
from datetime import datetime, timedelta

from fair_hiring.schemas.credentials import (
    SkillProfile,
    SkillCredential,
    VerifiableCredential,
)


class TestSkillProfile:
    """Tests for SkillProfile model."""
    
    def test_create_skill_profile(self):
        """Test creating a basic skill profile."""
        profile = SkillProfile(
            skills=["Python", "FastAPI", "PostgreSQL"],
            years_experience=5,
            primary_role="Backend Developer",
        )
        
        assert len(profile.skills) == 3
        assert profile.years_experience == 5
        assert profile.primary_role == "Backend Developer"
    
    def test_skill_normalization(self):
        """Test that skills are normalized to title case."""
        profile = SkillProfile(
            skills=["python", "FASTAPI", "postgreSQL"],
        )
        
        assert profile.skills == ["Python", "Fastapi", "Postgresql"]
    
    def test_empty_skills_rejected(self):
        """Test that empty skills list is rejected."""
        with pytest.raises(ValueError):
            SkillProfile(skills=[])
    
    def test_to_searchable_text(self):
        """Test conversion to searchable text."""
        profile = SkillProfile(
            skills=["Python", "Docker"],
            years_experience=3,
            primary_role="DevOps Engineer",
        )
        
        text = profile.to_searchable_text()
        
        assert "Python" in text
        assert "Docker" in text
        assert "3 years" in text
        assert "DevOps Engineer" in text


class TestSkillCredential:
    """Tests for SkillCredential model."""
    
    def test_create_skill_credential(self):
        """Test creating a skill credential."""
        profile = SkillProfile(skills=["Python"])
        
        credential = SkillCredential(
            developer_did="did:p3ai:test123",
            profile=profile,
            source="self_reported",
        )
        
        assert credential.developer_did == "did:p3ai:test123"
        assert credential.profile == profile
        assert credential.source == "self_reported"
        assert credential.created_at is not None
    
    def test_invalid_source_rejected(self):
        """Test that invalid sources are rejected."""
        profile = SkillProfile(skills=["Python"])
        
        with pytest.raises(ValueError):
            SkillCredential(
                developer_did="did:p3ai:test123",
                profile=profile,
                source="invalid_source",
            )


class TestVerifiableCredential:
    """Tests for VerifiableCredential model."""
    
    def test_create_from_skill_credential(self):
        """Test creating a verifiable credential from skill credential."""
        profile = SkillProfile(
            skills=["Python", "FastAPI"],
            years_experience=5,
        )
        skill_cred = SkillCredential(
            developer_did="did:p3ai:dev123",
            profile=profile,
        )
        
        vc = VerifiableCredential.create_from_skill_credential(
            skill_credential=skill_cred,
            issuer_did="did:p3ai:verifier456",
            validity_days=365,
        )
        
        assert vc.subject_did == "did:p3ai:dev123"
        assert vc.issuer_did == "did:p3ai:verifier456"
        assert vc.verified is True
        assert vc.claims == profile
        assert vc.signature.startswith("sig:")
        assert vc.credential_id.startswith("vc:")
    
    def test_expiration_check(self):
        """Test credential expiration checking."""
        profile = SkillProfile(skills=["Python"])
        skill_cred = SkillCredential(
            developer_did="did:test",
            profile=profile,
        )
        
        # Create credential that expires in 1 day
        vc = VerifiableCredential.create_from_skill_credential(
            skill_credential=skill_cred,
            issuer_did="did:verifier",
            validity_days=1,
        )
        
        assert not vc.is_expired()
        
        # Manually set expired
        vc.expires_at = datetime.utcnow() - timedelta(days=1)
        assert vc.is_expired()
    
    def test_signature_verification(self):
        """Test signature verification."""
        profile = SkillProfile(skills=["Python"])
        skill_cred = SkillCredential(
            developer_did="did:test",
            profile=profile,
        )
        
        vc = VerifiableCredential.create_from_skill_credential(
            skill_credential=skill_cred,
            issuer_did="did:verifier",
        )
        
        # Verify with correct issuer
        assert vc.verify_signature("did:verifier")
        
        # Verify with wrong issuer should fail
        assert not vc.verify_signature("did:wrong_issuer")
    
    def test_to_dict_format(self):
        """Test W3C VC-like dictionary format."""
        profile = SkillProfile(skills=["Python"])
        skill_cred = SkillCredential(
            developer_did="did:test",
            profile=profile,
        )
        
        vc = VerifiableCredential.create_from_skill_credential(
            skill_credential=skill_cred,
            issuer_did="did:verifier",
        )
        
        vc_dict = vc.to_dict()
        
        assert "@context" in vc_dict
        assert "credentialSubject" in vc_dict
        assert "proof" in vc_dict
        assert vc_dict["issuer"] == "did:verifier"
