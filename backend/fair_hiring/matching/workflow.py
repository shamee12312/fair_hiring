"""
Matching workflow orchestration for Fair Hiring Network.

Combines matching engine with bias detection and audit logging
for a complete fair hiring workflow.
"""

import logging
from datetime import datetime
from typing import Any, Optional

from ..schemas.credentials import VerifiableCredential
from ..schemas.jobs import JobPosting, MatchingResult
from ..schemas.fairness import BiasReport
from ..schemas.audit import AuditEventType
from ..audit.logger import EventLogger
from ..fairness.bias_detector import BiasDetector
from .engine import MatchingEngine


logger = logging.getLogger(__name__)


class MatchingWorkflow:
    """
    Orchestrates the complete matching workflow including:
    - Candidate ranking
    - Bias detection
    - Audit logging
    """
    
    def __init__(
        self,
        matching_engine: MatchingEngine,
        bias_detector: BiasDetector,
        event_logger: Optional[EventLogger] = None,
    ) -> None:
        """
        Initialize the matching workflow.
        
        Args:
            matching_engine: Engine for computing match scores
            bias_detector: Detector for fairness analysis
            event_logger: Optional logger for audit events
        """
        self.matching_engine = matching_engine
        self.bias_detector = bias_detector
        self.event_logger = event_logger
        
        logger.info("MatchingWorkflow initialized")
    
    def execute(
        self,
        job: JobPosting,
        credentials: list[VerifiableCredential],
        actor_did: str,
        sensitive_attributes: Optional[dict[str, dict[str, str]]] = None,
        generate_synthetic_groups: bool = True,
    ) -> tuple[MatchingResult, BiasReport]:
        """
        Execute the complete matching workflow.
        
        Args:
            job: The job posting to match
            credentials: List of candidate credentials
            actor_did: DID of the actor running the workflow
            sensitive_attributes: Optional sensitive attributes for bias detection
            generate_synthetic_groups: Whether to generate synthetic groups if none provided
            
        Returns:
            Tuple of (MatchingResult, BiasReport)
        """
        logger.info(
            f"Executing matching workflow for job {job.job_id} "
            f"with {len(credentials)} candidates"
        )
        
        # Step 1: Rank candidates
        matching_result = self.matching_engine.rank_candidates(job, credentials)
        
        # Log matching event
        if self.event_logger:
            self._log_matching_event(actor_did, matching_result)
        
        # Step 2: Prepare sensitive attributes
        if sensitive_attributes is None and generate_synthetic_groups:
            sensitive_attributes = self._generate_synthetic_groups(credentials)
        
        # Step 3: Run bias detection
        bias_report = self.bias_detector.evaluate(
            job=job,
            candidates=matching_result.candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        # Log bias report event
        if self.event_logger:
            self._log_bias_report_event(actor_did, bias_report)
        
        logger.info(
            f"Workflow complete: {len(matching_result.candidates)} candidates ranked, "
            f"bias status = {bias_report.status}"
        )
        
        return matching_result, bias_report
    
    def _log_matching_event(
        self,
        actor_did: str,
        result: MatchingResult,
    ) -> None:
        """Log a matching performed event."""
        if not self.event_logger:
            return
        
        event = self.event_logger.create_event(
            event_type=AuditEventType.MATCHING_PERFORMED,
            actor_did=actor_did,
            payload={
                "job_id": result.job.job_id,
                "job_title": result.job.title,
                "total_candidates": result.total_candidates,
                "top_score": result.candidates[0].score if result.candidates else 0.0,
                "matching_parameters": result.matching_parameters,
                "performed_at": result.matching_performed_at.isoformat(),
            },
        )
        self.event_logger.append_event(event)
    
    def _log_bias_report_event(
        self,
        actor_did: str,
        report: BiasReport,
    ) -> None:
        """Log a bias report generated event."""
        if not self.event_logger:
            return
        
        event = self.event_logger.create_event(
            event_type=AuditEventType.BIAS_REPORT_GENERATED,
            actor_did=actor_did,
            payload={
                "job_id": report.job_id,
                "status": report.status.value if hasattr(report.status, 'value') else str(report.status),
                "disparate_impact_ratio": report.metrics.disparate_impact_ratio,
                "four_fifths_rule_satisfied": report.metrics.four_fifths_rule_satisfied,
                "affected_groups": report.affected_groups,
                "candidates_analyzed": report.candidates_analyzed,
                "generated_at": report.generated_at.isoformat(),
            },
        )
        self.event_logger.append_event(event)
    
    def _generate_synthetic_groups(
        self,
        credentials: list[VerifiableCredential],
    ) -> dict[str, dict[str, str]]:
        """
        Generate synthetic demographic groups for demo purposes.
        
        In production, this would be replaced with actual (privacy-preserving)
        demographic data.
        
        Args:
            credentials: List of credentials to assign groups to
            
        Returns:
            Dictionary mapping DID to group attributes
        """
        import hashlib
        
        groups = {}
        for credential in credentials:
            # Use hash of DID to deterministically assign group
            hash_val = int(hashlib.md5(credential.subject_did.encode()).hexdigest(), 16)
            
            # Simple binary group assignment
            group = "Group_A" if hash_val % 2 == 0 else "Group_B"
            
            groups[credential.subject_did] = {"demographic_group": group}
        
        return groups
    
    def execute_with_feedback(
        self,
        job: JobPosting,
        credentials: list[VerifiableCredential],
        actor_did: str,
        sensitive_attributes: Optional[dict[str, dict[str, str]]] = None,
        max_iterations: int = 3,
        target_di_ratio: float = 0.8,
    ) -> tuple[MatchingResult, BiasReport, list[dict[str, Any]]]:
        """
        Execute matching with iterative feedback to improve fairness.
        
        Args:
            job: The job posting to match
            credentials: List of candidate credentials
            actor_did: DID of the actor running the workflow
            sensitive_attributes: Optional sensitive attributes
            max_iterations: Maximum iterations for adjustment
            target_di_ratio: Target disparate impact ratio
            
        Returns:
            Tuple of (MatchingResult, BiasReport, iteration_history)
        """
        history = []
        current_weights = {
            "skill": self.matching_engine.skill_weight,
            "experience": self.matching_engine.experience_weight,
            "role": self.matching_engine.role_weight,
        }
        
        for iteration in range(max_iterations):
            logger.info(f"Matching iteration {iteration + 1}/{max_iterations}")
            
            # Run matching
            result, report = self.execute(
                job=job,
                credentials=credentials,
                actor_did=actor_did,
                sensitive_attributes=sensitive_attributes,
            )
            
            # Record iteration
            history.append({
                "iteration": iteration + 1,
                "weights": current_weights.copy(),
                "di_ratio": report.metrics.disparate_impact_ratio,
                "status": report.status.value if hasattr(report.status, 'value') else str(report.status),
            })
            
            # Check if we've achieved target
            if report.metrics.disparate_impact_ratio and report.metrics.disparate_impact_ratio >= target_di_ratio:
                logger.info(f"Target DI ratio achieved at iteration {iteration + 1}")
                return result, report, history
            
            # Adjust weights for next iteration (simple heuristic)
            # Reduce experience weight slightly as it may correlate with demographics
            current_weights["experience"] *= 0.9
            current_weights["skill"] = 1 - current_weights["experience"] - current_weights["role"]
            
            # Update engine weights
            total = sum(current_weights.values())
            self.matching_engine.skill_weight = current_weights["skill"] / total
            self.matching_engine.experience_weight = current_weights["experience"] / total
            self.matching_engine.role_weight = current_weights["role"] / total
        
        logger.warning(f"Max iterations reached without achieving target DI ratio")
        return result, report, history
