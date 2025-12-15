"""
Base agent wrapper for Fair Hiring Network.

Provides an abstract base class that wraps the P3AIAgent SDK
and provides common functionality for all agent types.
"""

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

# P3 AI Agent SDK - optional import for environments without the SDK
try:
    from p3ai_agent.agent import AgentConfig, P3AIAgent
    P3_SDK_AVAILABLE = True
except ImportError:
    P3AIAgent = None
    AgentConfig = None
    P3_SDK_AVAILABLE = False

from ..schemas.messages import MessageEnvelope, serialize_pydantic_to_payload


logger = logging.getLogger(__name__)


class BaseFairAgent(ABC):
    """
    Abstract base class for Fair Hiring Network agents.
    
    Wraps the P3AIAgent SDK and provides common functionality for
    discovery, messaging, and identity management.
    """
    
    def __init__(
        self,
        registry_url: str,
        mqtt_broker_url: str,
        identity_credential_path: str,
        secret_seed: str,
        capabilities: list[str],
        name: str = "FairHiringAgent",
        auto_reconnect: bool = True,
        message_history_limit: int = 100,
        default_outbox_topic: Optional[str] = None,
    ) -> None:
        """
        Initialize the base fair hiring agent.
        
        Args:
            registry_url: URL for the P3 AI Agent registry
            mqtt_broker_url: URL for the P3 MQTT broker
            identity_credential_path: Path to the identity credential file
            secret_seed: Secret seed for cryptographic operations
            capabilities: List of capabilities this agent provides
            name: Human-readable name for the agent
            auto_reconnect: Whether to automatically reconnect on connection loss
            message_history_limit: Maximum messages to keep in history
            default_outbox_topic: Default topic for outgoing messages
        """
        self.name = name
        self.capabilities = capabilities
        self._did: Optional[str] = None
        self._connected: bool = False
        self._secret_seed = secret_seed
        
        # Store config values for mock mode
        self._registry_url = registry_url
        self._mqtt_broker_url = mqtt_broker_url
        
        if P3_SDK_AVAILABLE:
            # Create the P3 Agent configuration
            self.config = AgentConfig(
                registry_url=registry_url,
                mqtt_broker_url=mqtt_broker_url,
                identity_credential_path=identity_credential_path,
                secret_seed=secret_seed,
                auto_reconnect=auto_reconnect,
                message_history_limit=message_history_limit,
                default_outbox_topic=default_outbox_topic,
            )
            
            # Initialize the P3 Agent
            self.p3_agent = P3AIAgent(self.config)
        else:
            # Mock mode - P3 SDK not available
            self.config = None
            self.p3_agent = None
            logger.warning(f"P3 AI Agent SDK not available. Running {name} in mock mode.")
        
        # Initialize DID from identity document
        self._initialize_identity()
        
        logger.info(f"Initialized {self.name} with DID: {self._did}")
    
    def _initialize_identity(self) -> None:
        """Initialize the agent's DID from the identity document."""
        if self.p3_agent is not None:
            try:
                identity_doc = self.p3_agent.get_identity_document()
                if identity_doc and isinstance(identity_doc, dict):
                    self._did = identity_doc.get("id") or identity_doc.get("did")
                elif identity_doc and isinstance(identity_doc, str):
                    self._did = identity_doc
                else:
                    self._generate_placeholder_did()
            except Exception as e:
                logger.warning(f"Failed to get identity document: {e}")
                self._generate_placeholder_did()
        else:
            # Mock mode - generate placeholder DID
            self._generate_placeholder_did()
    
    def _generate_placeholder_did(self) -> None:
        """Generate a placeholder DID for mock mode."""
        import hashlib
        hash_input = f"{self.name}:{self._secret_seed}"
        did_suffix = hashlib.sha256(hash_input.encode()).hexdigest()[:32]
        self._did = f"did:p3ai:{did_suffix}"
        logger.info(f"Generated placeholder DID: {self._did}")
    
    @property
    def did(self) -> str:
        """Get the agent's Decentralized Identifier."""
        if self._did is None:
            raise RuntimeError("Agent DID not initialized")
        return self._did
    
    @property
    def is_connected(self) -> bool:
        """Check if the agent is connected to the network."""
        if self.p3_agent is None:
            return self._connected
        try:
            status = self.p3_agent.get_connection_status()
            return status.get("connected", False) if isinstance(status, dict) else bool(status)
        except Exception:
            return self._connected
    
    def register_capabilities(self, description: str = "") -> None:
        """
        Register the agent's capabilities with the P3 network.
        
        Args:
            description: Human-readable description of the agent
        """
        agent_metadata = {
            "did": self.did,
            "name": self.name,
            "description": description or f"Fair Hiring Network - {self.name}",
            "capabilities": self.capabilities,
            "version": "1.0",
        }
        
        if self.p3_agent is None:
            # Mock mode
            self._connected = True
            logger.info(f"[MOCK] Registered {self.name} with capabilities: {self.capabilities}")
            return
        
        try:
            self.p3_agent.connect_agent(agent_metadata)
            self._connected = True
            logger.info(f"Registered {self.name} with capabilities: {self.capabilities}")
        except Exception as e:
            logger.error(f"Failed to register agent: {e}")
            raise
    
    def search_agents_by_capability(
        self,
        capability: str,
        top_k: int = 5,
        match_score_gte: float = 0.5,
    ) -> list[dict[str, Any]]:
        """
        Search for agents with a specific capability.
        
        Args:
            capability: The capability to search for
            top_k: Maximum number of results to return
            match_score_gte: Minimum match score threshold
            
        Returns:
            List of agent metadata dictionaries
        """
        if self.p3_agent is None:
            # Mock mode - return empty list
            logger.info(f"[MOCK] Search for capability '{capability}' - no results")
            return []
        
        try:
            results = self.p3_agent.search_agents_by_capabilities(
                capabilities=[capability],
                match_score_gte=match_score_gte,
                top_k=top_k,
            )
            
            if isinstance(results, list):
                return results
            elif isinstance(results, dict):
                return results.get("agents", [])
            else:
                return []
                
        except Exception as e:
            logger.error(f"Failed to search agents by capability '{capability}': {e}")
            return []
    
    def connect_to_agent(self, agent_meta: dict[str, Any]) -> None:
        """
        Establish a connection to another agent.
        
        Args:
            agent_meta: Metadata of the agent to connect to
        """
        if self.p3_agent is None:
            logger.info(f"[MOCK] Connected to agent: {agent_meta.get('did', 'unknown')}")
            return
        
        try:
            self.p3_agent.connect_agent(agent_meta)
            logger.info(f"Connected to agent: {agent_meta.get('did', 'unknown')}")
        except Exception as e:
            logger.error(f"Failed to connect to agent: {e}")
            raise
    
    def send_enveloped_message(
        self,
        target_agent_meta: dict[str, Any],
        envelope: MessageEnvelope,
    ) -> Any:
        """
        Send an enveloped message to another agent.
        
        Args:
            target_agent_meta: Metadata of the target agent
            envelope: The message envelope to send
            
        Returns:
            Response from the P3 agent SDK
        """
        if self.p3_agent is None:
            # Mock mode
            logger.info(
                f"[MOCK] Sent {envelope.message_type.value} message to "
                f"{envelope.receiver_did or 'broadcast'}"
            )
            return {"status": "mock_sent", "message_id": f"mock_{envelope.message_id}"}
        
        try:
            # Ensure we're connected to the target
            self.connect_to_agent(target_agent_meta)
            
            # Serialize the envelope to JSON
            message_json = envelope.model_dump_json()
            
            # Send via P3 agent
            response = self.p3_agent.send_message(
                message_content=message_json,
                message_type=envelope.message_type.value,
            )
            
            logger.info(
                f"Sent {envelope.message_type.value} message to "
                f"{envelope.receiver_did or 'broadcast'}"
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            raise
    
    def read_raw_messages(self) -> str | dict | list | None:
        """
        Read raw messages from the P3 agent.
        
        Returns:
            Raw message data from the SDK
        """
        if self.p3_agent is None:
            return []
        
        try:
            messages = self.p3_agent.read_messages()
            return messages
        except Exception as e:
            logger.error(f"Failed to read messages: {e}")
            return None
    
    def get_message_history(
        self,
        limit: Optional[int] = None,
        message_type: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """
        Get message history from the agent.
        
        Args:
            limit: Maximum number of messages to return
            message_type: Filter by message type
            
        Returns:
            List of message dictionaries
        """
        try:
            history = self.p3_agent.get_message_history(
                limit=limit,
                message_type=message_type,
            )
            return history if isinstance(history, list) else []
        except Exception as e:
            logger.error(f"Failed to get message history: {e}")
            return []
    
    def verify_agent_identity(self, agent_credential: dict[str, Any]) -> bool:
        """
        Verify another agent's identity credential.
        
        Args:
            agent_credential: The agent's credential to verify
            
        Returns:
            True if the credential is valid
        """
        try:
            result = self.p3_agent.verify_agent_identity(agent_credential)
            return bool(result)
        except Exception as e:
            logger.error(f"Failed to verify agent identity: {e}")
            return False
    
    def get_identity_document(self) -> dict[str, Any]:
        """
        Get the agent's identity document.
        
        Returns:
            The identity document dictionary
        """
        try:
            doc = self.p3_agent.get_identity_document()
            if isinstance(doc, dict):
                return doc
            elif isinstance(doc, str):
                return {"id": doc}
            else:
                return {"id": self.did}
        except Exception as e:
            logger.error(f"Failed to get identity document: {e}")
            return {"id": self.did}
    
    def get_agent_metadata(self) -> dict[str, Any]:
        """
        Get the agent's metadata for registration/discovery.
        
        Returns:
            Agent metadata dictionary
        """
        return {
            "did": self.did,
            "name": self.name,
            "capabilities": self.capabilities,
            "connected": self.is_connected,
        }
    
    @abstractmethod
    def handle_message(self, envelope: MessageEnvelope) -> None:
        """
        Handle an incoming message envelope.
        
        Each subclass must implement this to process messages
        relevant to their role.
        
        Args:
            envelope: The received message envelope
        """
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r}, did={self.did!r})"
