"""
Job-related schemas for Fair Hiring Network.

Defines Pydantic models for job postings, job criteria,
candidate matching scores, and matching results.
"""

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from .credentials import VerifiableCredential


class JobCriteria(BaseModel):
    """
    Criteria for matching candidates to a job posting.
    """
    
    required_skills: list[str] = Field(
        ...,
        description="List of required skills for the position",
        min_length=1,
    )
    
    minimum_years_experience: Optional[int] = Field(
        default=None,
        description="Minimum years of experience required",
        ge=0,
    )
    
    preferred_roles: Optional[list[str]] = Field(
        default=None,
        description="Preferred job roles or titles",
    )
    
    additional_filters: Optional[dict[str, str]] = Field(
        default=None,
        description="Additional filtering criteria",
    )
    
    @field_validator("required_skills", mode="before")
    @classmethod
    def normalize_skills(cls, v: list[str]) -> list[str]:
        """Normalize skill names to title case."""
        if isinstance(v, list):
            return [skill.strip().title() for skill in v if skill.strip()]
        return v
    
    def to_searchable_text(self) -> str:
        """Convert criteria to searchable text for embedding."""
        parts = [
            f"Required skills: {', '.join(self.required_skills)}",
        ]
        if self.minimum_years_experience is not None:
            parts.append(f"Minimum experience: {self.minimum_years_experience} years")
        if self.preferred_roles:
            parts.append(f"Preferred roles: {', '.join(self.preferred_roles)}")
        return ". ".join(parts)


class JobPosting(BaseModel):
    """
    A job posting from an employer.
    """
    
    job_id: str = Field(
        default_factory=lambda: f"job_{uuid.uuid4().hex[:12]}",
        description="Unique identifier for the job posting",
    )
    
    employer_did: str = Field(
        ...,
        description="DID of the employer posting the job",
    )
    
    title: str = Field(
        ...,
        description="Job title",
        min_length=1,
        max_length=200,
    )
    
    description: str = Field(
        ...,
        description="Detailed job description",
        min_length=10,
    )
    
    criteria: JobCriteria = Field(
        ...,
        description="Job matching criteria",
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the job was posted",
    )
    
    status: Literal["open", "closed"] = Field(
        default="open",
        description="Current status of the job posting",
    )
    
    # Optional metadata
    location: Optional[str] = Field(
        default=None,
        description="Job location (can be 'Remote')",
    )
    
    salary_range: Optional[str] = Field(
        default=None,
        description="Salary range for the position",
    )
    
    def to_searchable_text(self) -> str:
        """Convert job posting to searchable text for embedding."""
        parts = [
            f"Title: {self.title}",
            f"Description: {self.description}",
            self.criteria.to_searchable_text(),
        ]
        if self.location:
            parts.append(f"Location: {self.location}")
        return ". ".join(parts)
    
    def is_open(self) -> bool:
        """Check if the job is still accepting applications."""
        return self.status == "open"


class CandidateMatchScore(BaseModel):
    """
    A candidate's match score for a specific job.
    """
    
    developer_did: str = Field(
        ...,
        description="DID of the candidate developer",
    )
    
    job_id: str = Field(
        ...,
        description="ID of the job being matched",
    )
    
    score: float = Field(
        ...,
        description="Match score between 0.0 and 1.0",
        ge=0.0,
        le=1.0,
    )
    
    reasoning: str = Field(
        ...,
        description="Natural language explanation of the match score",
    )
    
    credential: VerifiableCredential = Field(
        ...,
        description="The candidate's verified credential",
    )
    
    # Detailed scoring breakdown
    skill_match_score: Optional[float] = Field(
        default=None,
        description="Score for skill matching (0.0-1.0)",
        ge=0.0,
        le=1.0,
    )
    
    experience_match_score: Optional[float] = Field(
        default=None,
        description="Score for experience matching (0.0-1.0)",
        ge=0.0,
        le=1.0,
    )
    
    role_match_score: Optional[float] = Field(
        default=None,
        description="Score for role matching (0.0-1.0)",
        ge=0.0,
        le=1.0,
    )
    
    matched_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the match was computed",
    )
    
    def is_strong_match(self, threshold: float = 0.7) -> bool:
        """Check if this is a strong match based on threshold."""
        return self.score >= threshold


class MatchingResult(BaseModel):
    """
    Complete result of a job matching operation.
    """
    
    job: JobPosting = Field(
        ...,
        description="The job posting being matched",
    )
    
    candidates: list[CandidateMatchScore] = Field(
        default_factory=list,
        description="List of candidate matches, sorted by score descending",
    )
    
    total_candidates: int = Field(
        default=0,
        description="Total number of candidates considered",
    )
    
    matching_performed_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when matching was performed",
    )
    
    matching_parameters: Optional[dict] = Field(
        default=None,
        description="Parameters used for the matching algorithm",
    )
    
    def model_post_init(self, __context) -> None:
        """Ensure candidates are sorted by score descending."""
        self.candidates = sorted(
            self.candidates,
            key=lambda c: c.score,
            reverse=True,
        )
        if self.total_candidates == 0:
            self.total_candidates = len(self.candidates)
    
    def get_top_candidates(self, n: int = 5) -> list[CandidateMatchScore]:
        """Get the top N candidates."""
        return self.candidates[:n]
    
    def get_qualified_candidates(self, threshold: float = 0.5) -> list[CandidateMatchScore]:
        """Get candidates with score above threshold."""
        return [c for c in self.candidates if c.score >= threshold]
    
    def to_summary_dict(self) -> dict:
        """Get a summary of the matching result."""
        return {
            "job_id": self.job.job_id,
            "job_title": self.job.title,
            "total_candidates": self.total_candidates,
            "top_score": self.candidates[0].score if self.candidates else 0.0,
            "average_score": (
                sum(c.score for c in self.candidates) / len(self.candidates)
                if self.candidates
                else 0.0
            ),
            "qualified_count": len(self.get_qualified_candidates()),
            "matched_at": self.matching_performed_at.isoformat(),
        }
