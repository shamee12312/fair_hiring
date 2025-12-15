"""
Credential schemas for Fair Hiring Network.

Defines Pydantic models for skill profiles, skill credentials,
and verifiable credentials used in the hiring process.
"""

import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class SkillProfile(BaseModel):
    """
    A developer's skill profile containing their skills and experience.
    """
    
    skills: list[str] = Field(
        ...,
        description="List of technical skills (e.g., ['Python', 'FastAPI', 'PostgreSQL'])",
        min_length=1,
    )
    
    years_experience: Optional[int] = Field(
        default=None,
        description="Total years of professional experience",
        ge=0,
        le=50,
    )
    
    primary_role: Optional[str] = Field(
        default=None,
        description="Primary job role (e.g., 'Backend Developer', 'Data Scientist')",
    )
    
    additional_details: Optional[dict[str, str]] = Field(
        default=None,
        description="Additional metadata about the developer's profile",
    )
    
    @field_validator("skills", mode="before")
    @classmethod
    def normalize_skills(cls, v: list[str]) -> list[str]:
        """Normalize skill names to title case."""
        if isinstance(v, list):
            return [skill.strip().title() for skill in v if skill.strip()]
        return v
    
    def to_searchable_text(self) -> str:
        """Convert profile to a searchable text representation."""
        parts = [
            f"Skills: {', '.join(self.skills)}",
        ]
        if self.years_experience is not None:
            parts.append(f"Experience: {self.years_experience} years")
        if self.primary_role:
            parts.append(f"Role: {self.primary_role}")
        return ". ".join(parts)


class SkillCredential(BaseModel):
    """
    A skill credential that wraps a developer's skill profile.
    
    This is the raw credential before verification.
    """
    
    developer_did: str = Field(
        ...,
        description="Decentralized Identifier of the developer",
    )
    
    profile: SkillProfile = Field(
        ...,
        description="The developer's skill profile",
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the credential was created",
    )
    
    source: str = Field(
        default="self_reported",
        description="Source of the skill claims",
    )
    
    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        """Validate source is one of the allowed values."""
        allowed_sources = {
            "self_reported",
            "verified_test",
            "portfolio_review",
            "employer_reference",
            "certification",
        }
        if v not in allowed_sources:
            raise ValueError(f"Source must be one of: {allowed_sources}")
        return v


class VerifiableCredential(BaseModel):
    """
    A verifiable credential issued by a trusted verifier.
    
    This simulates W3C Verifiable Credentials structure with
    realistic JSON structure and mock signatures.
    """
    
    credential_id: str = Field(
        ...,
        description="Unique identifier for this credential",
    )
    
    subject_did: str = Field(
        ...,
        description="DID of the credential subject (the developer)",
    )
    
    issuer_did: str = Field(
        ...,
        description="DID of the credential issuer (the verifier)",
    )
    
    claims: SkillProfile = Field(
        ...,
        description="The verified skill claims",
    )
    
    verified: bool = Field(
        default=False,
        description="Whether the credential has been verified",
    )
    
    issued_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the credential was issued",
    )
    
    expires_at: Optional[datetime] = Field(
        default=None,
        description="Expiration timestamp for the credential",
    )
    
    signature: str = Field(
        default="",
        description="Digital signature of the credential",
    )
    
    # Additional metadata
    context: list[str] = Field(
        default=["https://www.w3.org/2018/credentials/v1"],
        description="JSON-LD context for the credential",
    )
    
    credential_type: list[str] = Field(
        default=["VerifiableCredential", "SkillCredential"],
        description="Types of this credential",
    )
    
    @classmethod
    def generate_credential_id(cls, subject_did: str, issued_at: datetime) -> str:
        """
        Generate a deterministic credential ID based on subject and timestamp.
        
        Args:
            subject_did: The subject's DID
            issued_at: The issuance timestamp
            
        Returns:
            A unique credential ID
        """
        content = f"{subject_did}:{issued_at.isoformat()}"
        hash_digest = hashlib.sha256(content.encode()).hexdigest()[:16]
        return f"vc:{hash_digest}"
    
    @classmethod
    def generate_signature(
        cls,
        credential_id: str,
        subject_did: str,
        issuer_did: str,
        claims: SkillProfile,
        issued_at: datetime,
    ) -> str:
        """
        Generate a mock signature for the credential.
        
        In production, this would use proper cryptographic signing.
        
        Args:
            credential_id: The credential ID
            subject_did: The subject's DID
            issuer_did: The issuer's DID
            claims: The skill claims
            issued_at: The issuance timestamp
            
        Returns:
            A mock signature string
        """
        content = (
            f"{credential_id}:{subject_did}:{issuer_did}:"
            f"{claims.model_dump_json()}:{issued_at.isoformat()}"
        )
        # In production, this would be a proper digital signature
        signature_hash = hashlib.sha512(content.encode()).hexdigest()
        return f"sig:{signature_hash[:64]}"
    
    @classmethod
    def create_from_skill_credential(
        cls,
        skill_credential: SkillCredential,
        issuer_did: str,
        validity_days: int = 365,
    ) -> "VerifiableCredential":
        """
        Create a verifiable credential from a skill credential.
        
        Args:
            skill_credential: The raw skill credential to verify
            issuer_did: The DID of the issuing verifier
            validity_days: Number of days until expiration
            
        Returns:
            A new VerifiableCredential
        """
        issued_at = datetime.utcnow()
        expires_at = issued_at + timedelta(days=validity_days)
        credential_id = cls.generate_credential_id(
            skill_credential.developer_did,
            issued_at,
        )
        signature = cls.generate_signature(
            credential_id=credential_id,
            subject_did=skill_credential.developer_did,
            issuer_did=issuer_did,
            claims=skill_credential.profile,
            issued_at=issued_at,
        )
        
        return cls(
            credential_id=credential_id,
            subject_did=skill_credential.developer_did,
            issuer_did=issuer_did,
            claims=skill_credential.profile,
            verified=True,
            issued_at=issued_at,
            expires_at=expires_at,
            signature=signature,
        )
    
    def is_expired(self) -> bool:
        """Check if the credential has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    def verify_signature(self, expected_issuer_did: str) -> bool:
        """
        Verify the credential signature.
        
        In production, this would perform cryptographic verification.
        For now, it recalculates the expected signature and compares.
        
        Args:
            expected_issuer_did: The expected issuer DID
            
        Returns:
            True if the signature is valid
        """
        if self.issuer_did != expected_issuer_did:
            return False
        
        expected_signature = self.generate_signature(
            credential_id=self.credential_id,
            subject_did=self.subject_did,
            issuer_did=self.issuer_did,
            claims=self.claims,
            issued_at=self.issued_at,
        )
        
        return self.signature == expected_signature
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to a W3C VC-like dictionary structure."""
        return {
            "@context": self.context,
            "id": self.credential_id,
            "type": self.credential_type,
            "issuer": self.issuer_did,
            "issuanceDate": self.issued_at.isoformat(),
            "expirationDate": self.expires_at.isoformat() if self.expires_at else None,
            "credentialSubject": {
                "id": self.subject_did,
                "skills": self.claims.skills,
                "yearsExperience": self.claims.years_experience,
                "primaryRole": self.claims.primary_role,
            },
            "proof": {
                "type": "MockSignature2024",
                "created": self.issued_at.isoformat(),
                "verificationMethod": self.issuer_did,
                "proofValue": self.signature,
            },
        }
