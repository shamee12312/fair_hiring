"""
Messaging schemas for Fair Hiring Network.

Defines Pydantic models for message envelopes and payload
serialization/deserialization for inter-agent communication.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Literal, Type, Union

from pydantic import BaseModel, Field

from .credentials import SkillCredential, VerifiableCredential
from .jobs import CandidateMatchScore, JobPosting, MatchingResult
from .fairness import BiasReport


class MessageType(str, Enum):
    """
    Types of messages exchanged between agents.
    """
    CREDENTIAL_REQUEST = "credential_request"
    CREDENTIAL_ISSUED = "credential_issued"
    JOB_OPENING = "job_opening"
    CANDIDATE_PROFILE = "candidate_profile"
    MATCHING_RESULT = "matching_result"
    BIAS_REPORT = "bias_report"
    PING = "ping"
    PONG = "pong"
    ACK = "ack"
    ERROR = "error"


class MessageEnvelope(BaseModel):
    """
    A message envelope for secure inter-agent communication.
    
    Wraps payload data with metadata for routing and tracking.
    """
    
    message_id: str = Field(
        default_factory=lambda: f"msg_{uuid.uuid4().hex}",
        description="Unique identifier for the message",
    )
    
    sender_did: str = Field(
        ...,
        description="DID of the sending agent",
    )
    
    receiver_did: str | None = Field(
        default=None,
        description="DID of the receiving agent (None for broadcast)",
    )
    
    message_type: MessageType = Field(
        ...,
        description="Type of the message",
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the message was created",
    )
    
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Raw serialized payload data",
    )
    
    # Optional metadata
    correlation_id: str | None = Field(
        default=None,
        description="ID for correlating request/response pairs",
    )
    
    reply_to: str | None = Field(
        default=None,
        description="Topic or address for replies",
    )
    
    ttl_seconds: int | None = Field(
        default=None,
        description="Time-to-live in seconds",
    )
    
    version: str = Field(
        default="1.0",
        description="Message schema version",
    )
    
    def is_broadcast(self) -> bool:
        """Check if this is a broadcast message."""
        return self.receiver_did is None
    
    def is_expired(self) -> bool:
        """Check if the message has expired based on TTL."""
        if self.ttl_seconds is None:
            return False
        elapsed = (datetime.utcnow() - self.created_at).total_seconds()
        return elapsed > self.ttl_seconds
    
    def create_reply(
        self,
        sender_did: str,
        message_type: MessageType,
        payload: dict[str, Any],
    ) -> "MessageEnvelope":
        """
        Create a reply message to this message.
        
        Args:
            sender_did: DID of the replying agent
            message_type: Type of the reply message
            payload: Reply payload
            
        Returns:
            New MessageEnvelope configured as a reply
        """
        return MessageEnvelope(
            sender_did=sender_did,
            receiver_did=self.sender_did,
            message_type=message_type,
            payload=payload,
            correlation_id=self.message_id,
        )


# ─────────────────────────────────────────────────────────────────────────────
# Payload Serialization Helpers
# ─────────────────────────────────────────────────────────────────────────────

def serialize_pydantic_to_payload(model: BaseModel) -> dict[str, Any]:
    """
    Serialize a Pydantic model to a payload dictionary.
    
    Args:
        model: Any Pydantic model instance
        
    Returns:
        Dictionary representation suitable for JSON serialization
    """
    return model.model_dump(mode="json")


# Mapping from message type to expected payload model
MESSAGE_TYPE_TO_MODEL: dict[MessageType, Type[BaseModel]] = {
    MessageType.CREDENTIAL_REQUEST: SkillCredential,
    MessageType.CREDENTIAL_ISSUED: VerifiableCredential,
    MessageType.JOB_OPENING: JobPosting,
    MessageType.CANDIDATE_PROFILE: VerifiableCredential,
    MessageType.MATCHING_RESULT: MatchingResult,
    MessageType.BIAS_REPORT: BiasReport,
}


def parse_payload_to_model(
    message_type: MessageType | str,
    payload: dict[str, Any],
) -> BaseModel:
    """
    Parse a payload dictionary to the appropriate Pydantic model.
    
    Args:
        message_type: The type of message (determines model to use)
        payload: The raw payload dictionary
        
    Returns:
        Parsed Pydantic model instance
        
    Raises:
        ValueError: If the message type is not supported
        ValidationError: If the payload doesn't match the expected schema
    """
    # Convert string to enum if needed
    if isinstance(message_type, str):
        message_type = MessageType(message_type)
    
    model_class = MESSAGE_TYPE_TO_MODEL.get(message_type)
    
    if model_class is None:
        raise ValueError(f"No model mapping for message type: {message_type}")
    
    return model_class.model_validate(payload)


def create_credential_request_envelope(
    sender_did: str,
    receiver_did: str,
    skill_credential: SkillCredential,
) -> MessageEnvelope:
    """
    Create a credential request message envelope.
    
    Args:
        sender_did: DID of the requesting developer
        receiver_did: DID of the verifier agent
        skill_credential: The skill credential to verify
        
    Returns:
        Configured MessageEnvelope
    """
    return MessageEnvelope(
        sender_did=sender_did,
        receiver_did=receiver_did,
        message_type=MessageType.CREDENTIAL_REQUEST,
        payload=serialize_pydantic_to_payload(skill_credential),
    )


def create_credential_issued_envelope(
    sender_did: str,
    receiver_did: str,
    verifiable_credential: VerifiableCredential,
    correlation_id: str | None = None,
) -> MessageEnvelope:
    """
    Create a credential issued message envelope.
    
    Args:
        sender_did: DID of the issuing verifier
        receiver_did: DID of the developer receiving the credential
        verifiable_credential: The issued verifiable credential
        correlation_id: Original request message ID
        
    Returns:
        Configured MessageEnvelope
    """
    return MessageEnvelope(
        sender_did=sender_did,
        receiver_did=receiver_did,
        message_type=MessageType.CREDENTIAL_ISSUED,
        payload=serialize_pydantic_to_payload(verifiable_credential),
        correlation_id=correlation_id,
    )


def create_job_opening_envelope(
    sender_did: str,
    job_posting: JobPosting,
    receiver_did: str | None = None,
) -> MessageEnvelope:
    """
    Create a job opening message envelope.
    
    Args:
        sender_did: DID of the employer
        job_posting: The job posting to broadcast
        receiver_did: Optional specific receiver (None for broadcast)
        
    Returns:
        Configured MessageEnvelope
    """
    return MessageEnvelope(
        sender_did=sender_did,
        receiver_did=receiver_did,
        message_type=MessageType.JOB_OPENING,
        payload=serialize_pydantic_to_payload(job_posting),
    )


def create_candidate_profile_envelope(
    sender_did: str,
    receiver_did: str,
    credential: VerifiableCredential,
    job_id: str,
) -> MessageEnvelope:
    """
    Create a candidate profile message envelope.
    
    Args:
        sender_did: DID of the developer
        receiver_did: DID of the employer
        credential: The developer's verified credential
        job_id: ID of the job being applied to
        
    Returns:
        Configured MessageEnvelope
    """
    payload = serialize_pydantic_to_payload(credential)
    payload["job_id"] = job_id
    
    return MessageEnvelope(
        sender_did=sender_did,
        receiver_did=receiver_did,
        message_type=MessageType.CANDIDATE_PROFILE,
        payload=payload,
    )


def create_matching_result_envelope(
    sender_did: str,
    receiver_did: str,
    matching_result: MatchingResult,
) -> MessageEnvelope:
    """
    Create a matching result message envelope.
    
    Args:
        sender_did: DID of the employer/matching service
        receiver_did: DID of the recipient
        matching_result: The matching result to send
        
    Returns:
        Configured MessageEnvelope
    """
    return MessageEnvelope(
        sender_did=sender_did,
        receiver_did=receiver_did,
        message_type=MessageType.MATCHING_RESULT,
        payload=serialize_pydantic_to_payload(matching_result),
    )


def create_bias_report_envelope(
    sender_did: str,
    receiver_did: str,
    bias_report: BiasReport,
) -> MessageEnvelope:
    """
    Create a bias report message envelope.
    
    Args:
        sender_did: DID of the verifier/auditor
        receiver_did: DID of the employer
        bias_report: The bias analysis report
        
    Returns:
        Configured MessageEnvelope
    """
    return MessageEnvelope(
        sender_did=sender_did,
        receiver_did=receiver_did,
        message_type=MessageType.BIAS_REPORT,
        payload=serialize_pydantic_to_payload(bias_report),
    )
