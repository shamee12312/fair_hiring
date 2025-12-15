"""
Message router for Fair Hiring Network.

Handles parsing, routing, and dispatching of messages
between agents.
"""

import asyncio
import json
import logging
from typing import Any, Callable, Optional

from ..schemas.messages import MessageEnvelope, MessageType
from ..agents.base_agent import BaseFairAgent


logger = logging.getLogger(__name__)


class MessageRouter:
    """
    Routes incoming messages to appropriate handlers.
    """
    
    def __init__(self) -> None:
        """Initialize the message router."""
        self._handlers: dict[MessageType, list[Callable]] = {}
        self._default_handler: Optional[Callable] = None
        
        logger.info("MessageRouter initialized")
    
    def register_handler(
        self,
        message_type: MessageType,
        handler: Callable[[MessageEnvelope], None],
    ) -> None:
        """
        Register a handler for a specific message type.
        
        Args:
            message_type: The type of message to handle
            handler: The handler function
        """
        if message_type not in self._handlers:
            self._handlers[message_type] = []
        self._handlers[message_type].append(handler)
        
        logger.debug(f"Registered handler for {message_type.value}")
    
    def set_default_handler(
        self,
        handler: Callable[[MessageEnvelope], None],
    ) -> None:
        """
        Set a default handler for unrecognized message types.
        
        Args:
            handler: The default handler function
        """
        self._default_handler = handler
    
    def route(self, envelope: MessageEnvelope) -> bool:
        """
        Route a message to its registered handlers.
        
        Args:
            envelope: The message envelope to route
            
        Returns:
            True if at least one handler was called
        """
        handlers = self._handlers.get(envelope.message_type, [])
        
        if not handlers:
            if self._default_handler:
                try:
                    self._default_handler(envelope)
                    return True
                except Exception as e:
                    logger.error(f"Default handler error: {e}")
                    return False
            else:
                logger.warning(f"No handler for message type: {envelope.message_type.value}")
                return False
        
        success = False
        for handler in handlers:
            try:
                handler(envelope)
                success = True
            except Exception as e:
                logger.error(f"Handler error for {envelope.message_type.value}: {e}")
        
        return success


def parse_raw_messages(raw: str | dict | list | None) -> list[MessageEnvelope]:
    """
    Parse raw messages from the P3 SDK into MessageEnvelope objects.
    
    Args:
        raw: Raw message data from p3_agent.read_messages()
        
    Returns:
        List of parsed MessageEnvelope objects
    """
    if raw is None:
        return []
    
    envelopes = []
    
    try:
        # Handle string input (JSON)
        if isinstance(raw, str):
            if not raw.strip():
                return []
            
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse message JSON: {raw[:100]}...")
                return []
        else:
            data = raw
        
        # Handle list of messages
        if isinstance(data, list):
            for item in data:
                envelope = _parse_single_message(item)
                if envelope:
                    envelopes.append(envelope)
        
        # Handle single message
        elif isinstance(data, dict):
            envelope = _parse_single_message(data)
            if envelope:
                envelopes.append(envelope)
        
        else:
            logger.warning(f"Unexpected message format: {type(data)}")
    
    except Exception as e:
        logger.error(f"Failed to parse raw messages: {e}")
    
    return envelopes


def _parse_single_message(data: dict[str, Any]) -> Optional[MessageEnvelope]:
    """
    Parse a single message dictionary into a MessageEnvelope.
    
    Args:
        data: Message dictionary
        
    Returns:
        MessageEnvelope or None if parsing fails
    """
    try:
        # Try to parse directly if it's already in envelope format
        if "message_type" in data and "sender_did" in data:
            return MessageEnvelope.model_validate(data)
        
        # Try to extract envelope from nested structure
        if "envelope" in data:
            return MessageEnvelope.model_validate(data["envelope"])
        
        # Try to extract from P3 message format
        if "content" in data:
            content = data["content"]
            if isinstance(content, str):
                try:
                    content = json.loads(content)
                except json.JSONDecodeError:
                    pass
            
            if isinstance(content, dict) and "message_type" in content:
                return MessageEnvelope.model_validate(content)
        
        logger.warning(f"Could not parse message format: {list(data.keys())}")
        return None
        
    except Exception as e:
        logger.error(f"Failed to parse message: {e}")
        return None


def route_message(agent: BaseFairAgent, envelope: MessageEnvelope) -> None:
    """
    Route a message to an agent's handler.
    
    Args:
        agent: The agent to handle the message
        envelope: The message envelope
    """
    try:
        agent.handle_message(envelope)
    except Exception as e:
        logger.error(f"Failed to route message to {agent.name}: {e}")
        raise


def run_agent_loop(
    agent: BaseFairAgent,
    poll_interval: float = 1.0,
    max_iterations: Optional[int] = None,
    stop_event: Optional[asyncio.Event] = None,
) -> None:
    """
    Run a synchronous polling loop for an agent.
    
    Args:
        agent: The agent to run the loop for
        poll_interval: Seconds between polls
        max_iterations: Maximum number of iterations (None for infinite)
        stop_event: Optional asyncio Event to signal stop
    """
    import time
    
    logger.info(f"Starting agent loop for {agent.name}")
    
    iteration = 0
    
    while True:
        # Check iteration limit
        if max_iterations is not None and iteration >= max_iterations:
            logger.info(f"Agent loop reached max iterations: {max_iterations}")
            break
        
        # Check stop event
        if stop_event is not None and stop_event.is_set():
            logger.info("Agent loop stopped by event")
            break
        
        try:
            # Read messages
            raw = agent.read_raw_messages()
            
            if raw:
                # Parse messages
                envelopes = parse_raw_messages(raw)
                
                # Route each message
                for envelope in envelopes:
                    try:
                        route_message(agent, envelope)
                    except Exception as e:
                        logger.error(f"Error routing message: {e}")
            
        except Exception as e:
            logger.error(f"Error in agent loop: {e}")
        
        iteration += 1
        time.sleep(poll_interval)
    
    logger.info(f"Agent loop ended for {agent.name}")


async def run_agent_loop_async(
    agent: BaseFairAgent,
    poll_interval: float = 1.0,
    max_iterations: Optional[int] = None,
    stop_event: Optional[asyncio.Event] = None,
) -> None:
    """
    Run an asynchronous polling loop for an agent.
    
    Args:
        agent: The agent to run the loop for
        poll_interval: Seconds between polls
        max_iterations: Maximum number of iterations (None for infinite)
        stop_event: Optional asyncio Event to signal stop
    """
    logger.info(f"Starting async agent loop for {agent.name}")
    
    iteration = 0
    
    while True:
        # Check iteration limit
        if max_iterations is not None and iteration >= max_iterations:
            logger.info(f"Async agent loop reached max iterations: {max_iterations}")
            break
        
        # Check stop event
        if stop_event is not None and stop_event.is_set():
            logger.info("Async agent loop stopped by event")
            break
        
        try:
            # Read messages
            raw = agent.read_raw_messages()
            
            if raw:
                # Parse messages
                envelopes = parse_raw_messages(raw)
                
                # Route each message
                for envelope in envelopes:
                    try:
                        route_message(agent, envelope)
                    except Exception as e:
                        logger.error(f"Error routing message: {e}")
            
        except Exception as e:
            logger.error(f"Error in async agent loop: {e}")
        
        iteration += 1
        await asyncio.sleep(poll_interval)
    
    logger.info(f"Async agent loop ended for {agent.name}")


class AgentLoopManager:
    """
    Manages multiple agent loops.
    """
    
    def __init__(self) -> None:
        """Initialize the loop manager."""
        self._loops: dict[str, asyncio.Task] = {}
        self._stop_events: dict[str, asyncio.Event] = {}
    
    async def start_agent(
        self,
        agent: BaseFairAgent,
        poll_interval: float = 1.0,
    ) -> None:
        """
        Start a loop for an agent.
        
        Args:
            agent: The agent to start
            poll_interval: Seconds between polls
        """
        if agent.did in self._loops:
            logger.warning(f"Agent {agent.name} already running")
            return
        
        stop_event = asyncio.Event()
        self._stop_events[agent.did] = stop_event
        
        task = asyncio.create_task(
            run_agent_loop_async(
                agent=agent,
                poll_interval=poll_interval,
                stop_event=stop_event,
            )
        )
        self._loops[agent.did] = task
        
        logger.info(f"Started loop for agent {agent.name}")
    
    async def stop_agent(self, agent_did: str) -> None:
        """
        Stop a running agent loop.
        
        Args:
            agent_did: DID of the agent to stop
        """
        if agent_did not in self._loops:
            logger.warning(f"No running loop for agent {agent_did}")
            return
        
        # Signal stop
        if agent_did in self._stop_events:
            self._stop_events[agent_did].set()
        
        # Wait for task to complete
        task = self._loops[agent_did]
        try:
            await asyncio.wait_for(task, timeout=5.0)
        except asyncio.TimeoutError:
            task.cancel()
        
        del self._loops[agent_did]
        del self._stop_events[agent_did]
        
        logger.info(f"Stopped loop for agent {agent_did}")
    
    async def stop_all(self) -> None:
        """Stop all running agent loops."""
        dids = list(self._loops.keys())
        for did in dids:
            await self.stop_agent(did)
    
    def is_running(self, agent_did: str) -> bool:
        """Check if an agent loop is running."""
        return agent_did in self._loops
