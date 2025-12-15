"""
Tests for audit logging.
"""

import json
import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from fair_hiring.schemas.audit import AuditEvent, AuditEventType
from fair_hiring.audit.logger import EventLogger


class TestEventLogger:
    """Tests for EventLogger."""
    
    @pytest.fixture
    def temp_log_path(self):
        """Create a temporary log file path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir) / "test_audit.jsonl"
    
    @pytest.fixture
    def logger(self, temp_log_path):
        """Create an event logger for testing."""
        return EventLogger(
            log_path=temp_log_path,
            include_hash_chain=True,
        )
    
    def test_create_event(self, logger):
        """Test event creation."""
        event = logger.create_event(
            event_type=AuditEventType.JOB_POSTED,
            actor_did="did:employer:test",
            payload={"job_id": "job123", "title": "Developer"},
        )
        
        assert event.event_id.startswith("evt_")
        assert event.event_type == AuditEventType.JOB_POSTED
        assert event.actor_did == "did:employer:test"
        assert event.payload["job_id"] == "job123"
    
    def test_append_event(self, logger, temp_log_path):
        """Test appending events to the log."""
        event = logger.create_event(
            event_type=AuditEventType.CREDENTIAL_REQUEST,
            actor_did="did:dev:test",
            payload={"skills": ["Python"]},
        )
        
        logger.append_event(event)
        
        # Verify file was created and contains the event
        assert temp_log_path.exists()
        
        with open(temp_log_path, "r") as f:
            line = f.readline()
            data = json.loads(line)
            assert data["event_id"] == event.event_id
    
    def test_read_events(self, logger):
        """Test reading events from the log."""
        # Append multiple events
        events = []
        for i in range(5):
            event = logger.create_event(
                event_type=AuditEventType.MESSAGE_SENT,
                actor_did=f"did:agent:{i}",
                payload={"index": i},
            )
            logger.append_event(event)
            events.append(event)
        
        # Read back
        read_events = logger.read_events()
        
        assert len(read_events) == 5
        for i, event in enumerate(read_events):
            assert event.payload["index"] == i
    
    def test_read_events_with_limit(self, logger):
        """Test reading events with a limit."""
        for i in range(10):
            event = logger.create_event(
                event_type=AuditEventType.MESSAGE_RECEIVED,
                actor_did="did:test",
                payload={"index": i},
            )
            logger.append_event(event)
        
        # Read last 3
        read_events = logger.read_events(limit=3)
        
        assert len(read_events) == 3
        # Should be the last 3 events
        indices = [e.payload["index"] for e in read_events]
        assert indices == [7, 8, 9]
    
    def test_read_events_by_type(self, logger):
        """Test filtering events by type."""
        # Create mixed events
        logger.append_event(logger.create_event(
            event_type=AuditEventType.JOB_POSTED,
            actor_did="did:test",
            payload={},
        ))
        logger.append_event(logger.create_event(
            event_type=AuditEventType.CREDENTIAL_ISSUED,
            actor_did="did:test",
            payload={},
        ))
        logger.append_event(logger.create_event(
            event_type=AuditEventType.JOB_POSTED,
            actor_did="did:test",
            payload={},
        ))
        
        # Filter by type
        job_events = logger.read_events(event_type=AuditEventType.JOB_POSTED)
        
        assert len(job_events) == 2
        assert all(e.event_type == AuditEventType.JOB_POSTED for e in job_events)
    
    def test_read_events_by_actor(self, logger):
        """Test filtering events by actor."""
        logger.append_event(logger.create_event(
            event_type=AuditEventType.MESSAGE_SENT,
            actor_did="did:alice",
            payload={},
        ))
        logger.append_event(logger.create_event(
            event_type=AuditEventType.MESSAGE_SENT,
            actor_did="did:bob",
            payload={},
        ))
        logger.append_event(logger.create_event(
            event_type=AuditEventType.MESSAGE_SENT,
            actor_did="did:alice",
            payload={},
        ))
        
        alice_events = logger.read_events(actor_did="did:alice")
        
        assert len(alice_events) == 2
        assert all(e.actor_did == "did:alice" for e in alice_events)
    
    def test_hash_chain(self, logger):
        """Test that hash chain is properly maintained."""
        event1 = logger.create_event(
            event_type=AuditEventType.AGENT_REGISTERED,
            actor_did="did:test",
            payload={},
        )
        logger.append_event(event1)
        
        # Second event should reference first
        event2 = logger.create_event(
            event_type=AuditEventType.AGENT_REGISTERED,
            actor_did="did:test2",
            payload={},
        )
        logger.append_event(event2)
        
        # Verify chain
        is_valid, error = logger.verify_chain_integrity()
        assert is_valid is True
        assert error is None
    
    def test_get_event_count(self, logger):
        """Test event counting."""
        assert logger.get_event_count() == 0
        
        for i in range(5):
            logger.append_event(logger.create_event(
                event_type=AuditEventType.MESSAGE_SENT,
                actor_did="did:test",
                payload={},
            ))
        
        assert logger.get_event_count() == 5
    
    def test_get_summary(self, logger):
        """Test getting log summary."""
        logger.append_event(logger.create_event(
            event_type=AuditEventType.JOB_POSTED,
            actor_did="did:employer1",
            payload={},
        ))
        logger.append_event(logger.create_event(
            event_type=AuditEventType.CREDENTIAL_ISSUED,
            actor_did="did:verifier",
            payload={},
        ))
        logger.append_event(logger.create_event(
            event_type=AuditEventType.JOB_POSTED,
            actor_did="did:employer2",
            payload={},
        ))
        
        summary = logger.get_summary()
        
        assert summary["total_events"] == 3
        assert summary["event_types"]["job_posted"] == 2
        assert summary["event_types"]["credential_issued"] == 1
        assert len(summary["actors"]) == 3
    
    def test_empty_log_operations(self, logger):
        """Test operations on empty log."""
        assert logger.read_events() == []
        assert logger.get_event_count() == 0
        
        is_valid, error = logger.verify_chain_integrity()
        assert is_valid is True
    
    def test_export_for_ledger(self, logger):
        """Test exporting events for ledger submission."""
        logger.append_event(logger.create_event(
            event_type=AuditEventType.MATCHING_PERFORMED,
            actor_did="did:test",
            payload={"job_id": "job123"},
        ))
        
        export = logger.export_for_ledger()
        
        assert len(export) == 1
        assert "event_id" in export[0]
        assert "timestamp" in export[0]
        assert export[0]["event_type"] == "matching_performed"
