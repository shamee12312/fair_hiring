"""Pydantic schemas for Fair Hiring Network."""

from .credentials import SkillProfile, SkillCredential, VerifiableCredential
from .jobs import JobCriteria, JobPosting, CandidateMatchScore, MatchingResult
from .messages import MessageType, MessageEnvelope, serialize_pydantic_to_payload, parse_payload_to_model
from .fairness import BiasMetrics, BiasStatus, BiasReport
from .audit import AuditEvent, AuditEventType

__all__ = [
    # Credentials
    "SkillProfile",
    "SkillCredential", 
    "VerifiableCredential",
    # Jobs
    "JobCriteria",
    "JobPosting",
    "CandidateMatchScore",
    "MatchingResult",
    # Messages
    "MessageType",
    "MessageEnvelope",
    "serialize_pydantic_to_payload",
    "parse_payload_to_model",
    # Fairness
    "BiasMetrics",
    "BiasStatus",
    "BiasReport",
    # Audit
    "AuditEvent",
    "AuditEventType",
]
