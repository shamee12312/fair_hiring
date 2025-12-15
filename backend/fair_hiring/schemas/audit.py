"""
Audit event schemas for Fair Hiring Network.

Defines Pydantic models for audit events and the append-only
audit log structure.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class AuditEventType(str, Enum):
    """
    Types of audit events in the Fair Hiring Network.
    """
    CREDENTIAL_REQUEST = "credential_request"
    CREDENTIAL_ISSUED = "credential_issued"
    JOB_POSTED = "job_posted"
    MATCHING_PERFORMED = "matching_performed"
    BIAS_REPORT_GENERATED = "bias_report_generated"
    AGENT_REGISTERED = "agent_registered"
    CANDIDATE_PROFILE_SHARED = "candidate_profile_shared"
    MESSAGE_SENT = "message_sent"
    MESSAGE_RECEIVED = "message_received"


class AuditEvent(BaseModel):
    """
    An audit event for the append-only audit log.
    
    Designed to be immutable and suitable for later integration
    with a decentralized ledger.
    """
    
    event_id: str = Field(
        default_factory=lambda: f"evt_{uuid.uuid4().hex}",
        description="Unique identifier for the event",
    )
    
    event_type: AuditEventType = Field(
        ...,
        description="Type of the audit event",
    )
    
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="UTC timestamp when the event occurred",
    )
    
    actor_did: str = Field(
        ...,
        description="DID of the agent or entity that triggered the event",
    )
    
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Event-specific payload data",
    )
    
    # Additional metadata for chain integration
    previous_event_hash: str | None = Field(
        default=None,
        description="Hash of the previous event (for chain integrity)",
    )
    
    version: str = Field(
        default="1.0",
        description="Schema version for the event",
    )
    
    def to_log_line(self) -> str:
        """
        Convert the event to a single JSON line for JSONL logging.
        
        Returns:
            JSON string representation of the event
        """
        return self.model_dump_json()
    
    @classmethod
    def from_log_line(cls, line: str) -> "AuditEvent":
        """
        Parse an audit event from a JSONL log line.
        
        Args:
            line: JSON string from the log file
            
        Returns:
            Parsed AuditEvent
        """
        return cls.model_validate_json(line)
    
    def to_ledger_format(self) -> dict[str, Any]:
        """
        Convert to a format suitable for decentralized ledger.
        
        Returns:
            Dictionary with all event data
        """
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "actor_did": self.actor_did,
            "payload": self.payload,
            "previous_event_hash": self.previous_event_hash,
            "version": self.version,
        }


# Type alias for event type literals (for backward compatibility)
AuditEventTypeLiteral = Literal[
    "credential_request",
    "credential_issued",
    "job_posted",
    "matching_performed",
    "bias_report_generated",
    "agent_registered",
    "candidate_profile_shared",
    "message_sent",
    "message_received",
]
