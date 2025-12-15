"""
Verifier Agent for Fair Hiring Network.

Represents a trusted verifier in the hiring network who can:
- Issue verifiable credentials
- Verify existing credentials
- Assist with bias audits
"""

import logging
from datetime import datetime
from typing import Any, Optional

from ..schemas.credentials import SkillCredential, VerifiableCredential
from ..schemas.messages import (
    MessageEnvelope,
    MessageType,
    create_credential_issued_envelope,
    parse_payload_to_model,
)
from ..schemas.audit import AuditEventType
from .base_agent import BaseFairAgent


logger = logging.getLogger(__name__)


class VerifierAgent(BaseFairAgent):
    """
    Verifier agent for the Fair Hiring Network.
    
    Handles credential verification and issuance.
    """
    
    # Default capabilities for verifier agents
    DEFAULT_CAPABILITIES = [
        "credential_verifier",
        "bias_audit",
        "identity_verification",
    ]
    
    def __init__(
        self,
        registry_url: str,
        mqtt_broker_url: str,
        identity_credential_path: str,
        secret_seed: str,
        name: str = "FairHiring_VerifierAgent",
        capabilities: Optional[list[str]] = None,
        validity_days: int = 365,
        **kwargs,
    ) -> None:
        """
        Initialize the verifier agent.
        
        Args:
            registry_url: URL for the P3 AI Agent registry
            mqtt_broker_url: URL for the P3 MQTT broker
            identity_credential_path: Path to the identity credential file
            secret_seed: Secret seed for cryptographic operations
            name: Human-readable name for the agent
            capabilities: List of capabilities (uses defaults if not provided)
            validity_days: Default validity period for issued credentials
            **kwargs: Additional arguments passed to BaseFairAgent
        """
        super().__init__(
            registry_url=registry_url,
            mqtt_broker_url=mqtt_broker_url,
            identity_credential_path=identity_credential_path,
            secret_seed=secret_seed,
            capabilities=capabilities or self.DEFAULT_CAPABILITIES,
            name=name,
            **kwargs,
        )
        
        self.validity_days = validity_days
        
        # Storage for issued credentials (for verification)
        self._issued_credentials: dict[str, VerifiableCredential] = {}
        
        # Allowed issuers for verification (including self)
        self._trusted_issuers: set[str] = {self.did}
        
        logger.info(f"VerifierAgent initialized: {self.name}")
    
    def issue_verifiable_credential(
        self,
        skill_credential: SkillCredential,
        validity_days: Optional[int] = None,
    ) -> VerifiableCredential:
        """
        Issue a verifiable credential from a skill credential.
        
        Args:
            skill_credential: The skill credential to verify and issue
            validity_days: Override default validity period
            
        Returns:
            A new VerifiableCredential
        """
        days = validity_days or self.validity_days
        
        # Create the verifiable credential
        vc = VerifiableCredential.create_from_skill_credential(
            skill_credential=skill_credential,
            issuer_did=self.did,
            validity_days=days,
        )
        
        # Store for later verification
        self._issued_credentials[vc.credential_id] = vc
        
        logger.info(
            f"Issued credential {vc.credential_id} to {vc.subject_did}, "
            f"expires: {vc.expires_at}"
        )
        
        return vc
    
    def verify_credential(
        self,
        vc: VerifiableCredential,
        check_expiration: bool = True,
    ) -> bool:
        """
        Verify a verifiable credential.
        
        Args:
            vc: The credential to verify
            check_expiration: Whether to check for expiration
            
        Returns:
            True if the credential is valid
        """
        # Check if issuer is trusted
        if vc.issuer_did not in self._trusted_issuers:
            logger.warning(f"Untrusted issuer: {vc.issuer_did}")
            return False
        
        # Check expiration
        if check_expiration and vc.is_expired():
            logger.warning(f"Credential {vc.credential_id} has expired")
            return False
        
        # Check verified flag
        if not vc.verified:
            logger.warning(f"Credential {vc.credential_id} is not marked as verified")
            return False
        
        # Verify signature (simulated)
        if not vc.verify_signature(vc.issuer_did):
            logger.warning(f"Invalid signature for credential {vc.credential_id}")
            return False
        
        logger.info(f"Credential {vc.credential_id} verified successfully")
        return True
    
    def add_trusted_issuer(self, issuer_did: str) -> None:
        """
        Add an issuer to the trusted issuers list.
        
        Args:
            issuer_did: DID of the issuer to trust
        """
        self._trusted_issuers.add(issuer_did)
        logger.info(f"Added trusted issuer: {issuer_did}")
    
    def remove_trusted_issuer(self, issuer_did: str) -> None:
        """
        Remove an issuer from the trusted issuers list.
        
        Args:
            issuer_did: DID of the issuer to remove
        """
        self._trusted_issuers.discard(issuer_did)
        logger.info(f"Removed trusted issuer: {issuer_did}")
    
    def handle_message(self, envelope: MessageEnvelope) -> None:
        """
        Handle incoming messages for the verifier agent.
        
        Args:
            envelope: The received message envelope
        """
        logger.info(
            f"VerifierAgent received {envelope.message_type.value} "
            f"from {envelope.sender_did}"
        )
        
        if envelope.message_type == MessageType.CREDENTIAL_REQUEST:
            self._handle_credential_request(envelope)
        else:
            logger.warning(
                f"Unhandled message type: {envelope.message_type.value}"
            )
    
    def _handle_credential_request(
        self,
        envelope: MessageEnvelope,
        event_logger: Optional[Any] = None,
    ) -> None:
        """
        Handle a credential verification request.
        
        Args:
            envelope: The message envelope containing the request
            event_logger: Optional EventLogger for audit logging
        """
        try:
            # Parse the skill credential from payload
            skill_credential = parse_payload_to_model(
                MessageType.CREDENTIAL_REQUEST,
                envelope.payload,
            )
            
            if not isinstance(skill_credential, SkillCredential):
                logger.error("Invalid skill credential in request")
                return
            
            # Log the request
            if event_logger:
                event = event_logger.create_event(
                    event_type=AuditEventType.CREDENTIAL_REQUEST,
                    actor_did=envelope.sender_did,
                    payload={
                        "developer_did": skill_credential.developer_did,
                        "skills": skill_credential.profile.skills,
                        "source": skill_credential.source,
                    },
                )
                event_logger.append_event(event)
            
            # Issue the verifiable credential
            vc = self.issue_verifiable_credential(skill_credential)
            
            # Log the issuance
            if event_logger:
                event = event_logger.create_event(
                    event_type=AuditEventType.CREDENTIAL_ISSUED,
                    actor_did=self.did,
                    payload={
                        "credential_id": vc.credential_id,
                        "subject_did": vc.subject_did,
                        "issuer_did": vc.issuer_did,
                        "expires_at": vc.expires_at.isoformat() if vc.expires_at else None,
                    },
                )
                event_logger.append_event(event)
            
            # Send the credential back
            response_envelope = create_credential_issued_envelope(
                sender_did=self.did,
                receiver_did=envelope.sender_did,
                verifiable_credential=vc,
                correlation_id=envelope.message_id,
            )
            
            # We need the sender's agent metadata to send the response
            sender_meta = {
                "did": envelope.sender_did,
                "capabilities": [],  # We don't need capabilities for direct messaging
            }
            
            self.send_enveloped_message(sender_meta, response_envelope)
            
            logger.info(
                f"Processed credential request from {envelope.sender_did}, "
                f"issued credential {vc.credential_id}"
            )
            
        except Exception as e:
            logger.error(f"Failed to handle credential_request: {e}")
    
    def process_credential_request_sync(
        self,
        skill_credential: SkillCredential,
        event_logger: Optional[Any] = None,
    ) -> VerifiableCredential:
        """
        Synchronously process a credential request (for API use).
        
        Args:
            skill_credential: The skill credential to verify
            event_logger: Optional EventLogger for audit logging
            
        Returns:
            The issued VerifiableCredential
        """
        # Log the request
        if event_logger:
            event = event_logger.create_event(
                event_type=AuditEventType.CREDENTIAL_REQUEST,
                actor_did=skill_credential.developer_did,
                payload={
                    "developer_did": skill_credential.developer_did,
                    "skills": skill_credential.profile.skills,
                    "source": skill_credential.source,
                },
            )
            event_logger.append_event(event)
        
        # Issue the credential
        vc = self.issue_verifiable_credential(skill_credential)
        
        # Log the issuance
        if event_logger:
            event = event_logger.create_event(
                event_type=AuditEventType.CREDENTIAL_ISSUED,
                actor_did=self.did,
                payload={
                    "credential_id": vc.credential_id,
                    "subject_did": vc.subject_did,
                    "issuer_did": vc.issuer_did,
                    "expires_at": vc.expires_at.isoformat() if vc.expires_at else None,
                },
            )
            event_logger.append_event(event)
        
        return vc
    
    # ─────────────────────────────────────────────────────────────────────────
    # Accessors
    # ─────────────────────────────────────────────────────────────────────────
    
    def get_issued_credential(
        self,
        credential_id: str,
    ) -> Optional[VerifiableCredential]:
        """Get an issued credential by ID."""
        return self._issued_credentials.get(credential_id)
    
    def get_all_issued_credentials(self) -> list[VerifiableCredential]:
        """Get all issued credentials."""
        return list(self._issued_credentials.values())
    
    def get_credentials_for_subject(
        self,
        subject_did: str,
    ) -> list[VerifiableCredential]:
        """Get all credentials issued to a subject."""
        return [
            vc for vc in self._issued_credentials.values()
            if vc.subject_did == subject_did
        ]
    
    def get_trusted_issuers(self) -> list[str]:
        """Get list of trusted issuers."""
        return list(self._trusted_issuers)
    
    def count_issued_credentials(self) -> int:
        """Get the count of issued credentials."""
        return len(self._issued_credentials)
