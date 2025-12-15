"""
Audit event logger for Fair Hiring Network.

Implements an append-only audit log for transparent and
tamper-evident record keeping of all significant events.
"""

import hashlib
import json
import logging
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, Optional

from ..schemas.audit import AuditEvent, AuditEventType


logger = logging.getLogger(__name__)


class EventLogger:
    """
    Append-only audit event logger.
    
    Writes events to a JSONL (JSON Lines) file format for easy
    processing and potential future integration with decentralized ledgers.
    """
    
    def __init__(
        self,
        log_path: Path | str,
        include_hash_chain: bool = True,
    ) -> None:
        """
        Initialize the event logger.
        
        Args:
            log_path: Path to the JSONL log file
            include_hash_chain: Whether to include hash chain for integrity
        """
        self.log_path = Path(log_path)
        self.include_hash_chain = include_hash_chain
        self._lock = threading.Lock()
        self._last_event_hash: Optional[str] = None
        
        # Ensure the directory exists
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize the hash chain from existing events
        if include_hash_chain and self.log_path.exists():
            self._initialize_hash_chain()
        
        logger.info(f"EventLogger initialized: {self.log_path}")
    
    def _initialize_hash_chain(self) -> None:
        """Initialize the hash chain from existing log entries."""
        try:
            last_line = None
            with open(self.log_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        last_line = line
            
            if last_line:
                event_data = json.loads(last_line)
                self._last_event_hash = self._compute_event_hash(event_data)
                
        except Exception as e:
            logger.warning(f"Failed to initialize hash chain: {e}")
            self._last_event_hash = None
    
    def _compute_event_hash(self, event_data: dict[str, Any]) -> str:
        """
        Compute the hash of an event for the hash chain.
        
        Args:
            event_data: The event data dictionary
            
        Returns:
            SHA-256 hash of the event
        """
        # Create a canonical JSON representation
        canonical = json.dumps(event_data, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode()).hexdigest()
    
    def create_event(
        self,
        event_type: AuditEventType | str,
        actor_did: str,
        payload: dict[str, Any],
    ) -> AuditEvent:
        """
        Create a new audit event.
        
        Args:
            event_type: Type of the event
            actor_did: DID of the actor that triggered the event
            payload: Event-specific payload data
            
        Returns:
            A new AuditEvent
        """
        # Convert string to enum if needed
        if isinstance(event_type, str):
            event_type = AuditEventType(event_type)
        
        event = AuditEvent(
            event_type=event_type,
            actor_did=actor_did,
            payload=payload,
            previous_event_hash=self._last_event_hash if self.include_hash_chain else None,
        )
        
        return event
    
    def append_event(self, event: AuditEvent) -> None:
        """
        Append an event to the audit log.
        
        This operation is thread-safe and atomic.
        
        Args:
            event: The event to append
        """
        with self._lock:
            try:
                # Convert event to JSON line
                event_json = event.to_log_line()
                
                # Append to file
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(event_json + "\n")
                
                # Update hash chain
                if self.include_hash_chain:
                    event_data = json.loads(event_json)
                    self._last_event_hash = self._compute_event_hash(event_data)
                
                logger.debug(
                    f"Appended event {event.event_id}: {event.event_type.value}"
                )
                
            except Exception as e:
                logger.error(f"Failed to append event: {e}")
                raise
    
    def read_events(
        self,
        limit: Optional[int] = None,
        event_type: Optional[AuditEventType | str] = None,
        actor_did: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> list[AuditEvent]:
        """
        Read events from the audit log with optional filtering.
        
        Args:
            limit: Maximum number of events to return (from end)
            event_type: Filter by event type
            actor_did: Filter by actor DID
            start_time: Filter events after this time
            end_time: Filter events before this time
            
        Returns:
            List of matching AuditEvents (most recent last)
        """
        if not self.log_path.exists():
            return []
        
        # Convert string event type to enum
        if isinstance(event_type, str):
            event_type = AuditEventType(event_type)
        
        events = []
        
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    
                    try:
                        event = AuditEvent.from_log_line(line.strip())
                        
                        # Apply filters
                        if event_type and event.event_type != event_type:
                            continue
                        if actor_did and event.actor_did != actor_did:
                            continue
                        if start_time and event.timestamp < start_time:
                            continue
                        if end_time and event.timestamp > end_time:
                            continue
                        
                        events.append(event)
                        
                    except Exception as e:
                        logger.warning(f"Failed to parse log line: {e}")
                        continue
            
            # Apply limit (from the end)
            if limit and len(events) > limit:
                events = events[-limit:]
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to read events: {e}")
            return []
    
    def read_events_iterator(self) -> Iterator[AuditEvent]:
        """
        Read events as an iterator for memory-efficient processing.
        
        Yields:
            AuditEvent objects one at a time
        """
        if not self.log_path.exists():
            return
        
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        yield AuditEvent.from_log_line(line.strip())
                    except Exception as e:
                        logger.warning(f"Failed to parse log line: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Failed to read events: {e}")
    
    def read_last_n_events(self, n: int) -> list[AuditEvent]:
        """
        Read the last N events efficiently.
        
        Args:
            n: Number of events to read
            
        Returns:
            List of the last N events
        """
        return self.read_events(limit=n)
    
    def get_event_count(self) -> int:
        """
        Get the total number of events in the log.
        
        Returns:
            Total event count
        """
        if not self.log_path.exists():
            return 0
        
        count = 0
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        count += 1
            return count
        except Exception as e:
            logger.error(f"Failed to count events: {e}")
            return 0
    
    def get_events_by_actor(self, actor_did: str) -> list[AuditEvent]:
        """
        Get all events triggered by a specific actor.
        
        Args:
            actor_did: The actor's DID
            
        Returns:
            List of events from the actor
        """
        return self.read_events(actor_did=actor_did)
    
    def get_events_by_type(self, event_type: AuditEventType | str) -> list[AuditEvent]:
        """
        Get all events of a specific type.
        
        Args:
            event_type: The event type to filter by
            
        Returns:
            List of matching events
        """
        return self.read_events(event_type=event_type)
    
    def verify_chain_integrity(self) -> tuple[bool, Optional[str]]:
        """
        Verify the integrity of the hash chain.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not self.include_hash_chain:
            return True, None
        
        if not self.log_path.exists():
            return True, None
        
        previous_hash: Optional[str] = None
        line_number = 0
        
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                for line in f:
                    line_number += 1
                    if not line.strip():
                        continue
                    
                    try:
                        event_data = json.loads(line.strip())
                        
                        # Check if previous_event_hash matches
                        stored_prev_hash = event_data.get("previous_event_hash")
                        
                        if stored_prev_hash != previous_hash:
                            return False, f"Hash chain broken at line {line_number}"
                        
                        # Compute hash for next iteration
                        previous_hash = self._compute_event_hash(event_data)
                        
                    except Exception as e:
                        return False, f"Failed to parse line {line_number}: {e}"
            
            return True, None
            
        except Exception as e:
            return False, f"Failed to verify chain: {e}"
    
    def export_for_ledger(self) -> list[dict[str, Any]]:
        """
        Export all events in a format suitable for ledger submission.
        
        Returns:
            List of event dictionaries
        """
        events = self.read_events()
        return [event.to_ledger_format() for event in events]
    
    def get_summary(self) -> dict[str, Any]:
        """
        Get a summary of the audit log.
        
        Returns:
            Summary dictionary
        """
        events = self.read_events()
        
        if not events:
            return {
                "total_events": 0,
                "event_types": {},
                "actors": [],
                "first_event": None,
                "last_event": None,
            }
        
        event_types: dict[str, int] = {}
        actors: set[str] = set()
        
        for event in events:
            event_type_value = event.event_type.value
            event_types[event_type_value] = event_types.get(event_type_value, 0) + 1
            actors.add(event.actor_did)
        
        return {
            "total_events": len(events),
            "event_types": event_types,
            "actors": list(actors),
            "first_event": events[0].timestamp.isoformat() if events else None,
            "last_event": events[-1].timestamp.isoformat() if events else None,
        }
