"""
Bias detector for Fair Hiring Network.

Implements fairness metrics and bias detection for
hiring processes, including disparate impact analysis.
"""

import logging
from datetime import datetime
from typing import Optional

from ..schemas.jobs import CandidateMatchScore, JobPosting
from ..schemas.fairness import BiasMetrics, BiasReport, BiasStatus


logger = logging.getLogger(__name__)


class BiasDetector:
    """
    Detector for bias and fairness issues in hiring processes.
    
    Implements disparate impact analysis and other fairness metrics.
    """
    
    def __init__(
        self,
        disparate_impact_threshold: float = 0.8,
        selection_top_k: int = 5,
        min_group_size: int = 2,
    ) -> None:
        """
        Initialize the bias detector.
        
        Args:
            disparate_impact_threshold: Threshold for DI ratio (4/5ths rule = 0.8)
            selection_top_k: Number of top candidates to consider "selected"
            min_group_size: Minimum group size for valid analysis
        """
        self.disparate_impact_threshold = disparate_impact_threshold
        self.selection_top_k = selection_top_k
        self.min_group_size = min_group_size
        
        logger.info(
            f"BiasDetector initialized: DI threshold={disparate_impact_threshold}, "
            f"top_k={selection_top_k}"
        )
    
    def evaluate(
        self,
        job: JobPosting,
        candidates: list[CandidateMatchScore],
        sensitive_attributes: Optional[dict[str, dict[str, str]]] = None,
        selection_threshold: Optional[float] = None,
    ) -> BiasReport:
        """
        Evaluate bias in a candidate ranking.
        
        Args:
            job: The job posting
            candidates: Ranked list of candidates
            sensitive_attributes: Mapping of DID to sensitive attributes
            selection_threshold: Score threshold for selection (uses top_k if None)
            
        Returns:
            BiasReport with analysis results
        """
        logger.info(f"Evaluating bias for job {job.job_id}")
        
        if not candidates:
            return self._create_empty_report(job.job_id)
        
        # Generate synthetic groups if not provided
        if sensitive_attributes is None:
            sensitive_attributes = self._generate_synthetic_groups(candidates)
        
        # Determine selected candidates
        if selection_threshold is not None:
            selected = [c for c in candidates if c.score >= selection_threshold]
        else:
            selected = candidates[:self.selection_top_k]
        
        # Group candidates by demographic group
        group_attribute = "demographic_group"
        groups = self._group_by_attribute(candidates, sensitive_attributes, group_attribute)
        
        if len(groups) < 2:
            logger.warning("Not enough groups for bias analysis")
            return self._create_insufficient_groups_report(job.job_id, len(candidates))
        
        # Calculate selection rates per group
        selection_rates = self._calculate_selection_rates(
            groups=groups,
            selected_dids={c.developer_did for c in selected},
        )
        
        # Calculate disparate impact ratio
        di_ratio = self._calculate_disparate_impact(selection_rates)
        
        # Calculate statistical parity difference
        sp_diff = self._calculate_statistical_parity_difference(selection_rates)
        
        # Determine status
        status, affected_groups = self._determine_status(selection_rates, di_ratio)
        
        # Build metrics
        metrics = BiasMetrics(
            selection_rate_by_group=selection_rates,
            disparate_impact_ratio=di_ratio,
            four_fifths_rule_satisfied=di_ratio >= self.disparate_impact_threshold if di_ratio else None,
            statistical_parity_difference=sp_diff,
            group_sizes={group: len(dids) for group, dids in groups.items()},
        )
        
        # Create report
        if status == BiasStatus.PASS:
            report = BiasReport.create_passing_report(
                job_id=job.job_id,
                metrics=metrics,
                candidates_analyzed=len(candidates),
            )
        elif status == BiasStatus.WARN:
            report = BiasReport.create_warning_report(
                job_id=job.job_id,
                metrics=metrics,
                candidates_analyzed=len(candidates),
                affected_groups=affected_groups,
            )
        else:
            report = BiasReport.create_failing_report(
                job_id=job.job_id,
                metrics=metrics,
                candidates_analyzed=len(candidates),
                affected_groups=affected_groups,
            )
        
        report.selection_threshold = selection_threshold or 0.0
        
        di_str = f"{di_ratio:.3f}" if di_ratio else "N/A"
        logger.info(f"Bias evaluation complete: DI={di_str}, status={status.value}")
        
        return report
    
    def _generate_synthetic_groups(
        self,
        candidates: list[CandidateMatchScore],
    ) -> dict[str, dict[str, str]]:
        """Generate synthetic demographic groups for demo."""
        import hashlib
        
        groups = {}
        for candidate in candidates:
            # Use hash for deterministic assignment
            hash_val = int(hashlib.md5(candidate.developer_did.encode()).hexdigest(), 16)
            group = "Group_A" if hash_val % 2 == 0 else "Group_B"
            groups[candidate.developer_did] = {"demographic_group": group}
        
        return groups
    
    def _group_by_attribute(
        self,
        candidates: list[CandidateMatchScore],
        sensitive_attributes: dict[str, dict[str, str]],
        attribute_name: str,
    ) -> dict[str, list[str]]:
        """Group candidate DIDs by a sensitive attribute."""
        groups: dict[str, list[str]] = {}
        
        for candidate in candidates:
            attrs = sensitive_attributes.get(candidate.developer_did, {})
            group_value = attrs.get(attribute_name, "Unknown")
            
            if group_value not in groups:
                groups[group_value] = []
            groups[group_value].append(candidate.developer_did)
        
        return groups
    
    def _calculate_selection_rates(
        self,
        groups: dict[str, list[str]],
        selected_dids: set[str],
    ) -> dict[str, float]:
        """Calculate selection rate for each group."""
        rates = {}
        
        for group_name, group_dids in groups.items():
            if not group_dids:
                rates[group_name] = 0.0
                continue
            
            selected_in_group = sum(1 for did in group_dids if did in selected_dids)
            rates[group_name] = selected_in_group / len(group_dids)
        
        return rates
    
    def _calculate_disparate_impact(
        self,
        selection_rates: dict[str, float],
    ) -> Optional[float]:
        """Calculate the disparate impact ratio."""
        if not selection_rates:
            return None
        
        rates = list(selection_rates.values())
        if not rates:
            return None
        
        max_rate = max(rates)
        min_rate = min(rates)
        
        if max_rate == 0:
            return 1.0  # No selections, no disparity
        
        return min_rate / max_rate
    
    def _calculate_statistical_parity_difference(
        self,
        selection_rates: dict[str, float],
    ) -> Optional[float]:
        """Calculate the statistical parity difference."""
        if not selection_rates:
            return None
        
        rates = list(selection_rates.values())
        if not rates:
            return None
        
        return max(rates) - min(rates)
    
    def _determine_status(
        self,
        selection_rates: dict[str, float],
        di_ratio: Optional[float],
    ) -> tuple[BiasStatus, list[str]]:
        """Determine the bias status and affected groups."""
        if di_ratio is None:
            return BiasStatus.PASS, []
        
        # Find the groups with lowest selection rates
        if not selection_rates:
            return BiasStatus.PASS, []
        
        max_rate = max(selection_rates.values())
        affected = [
            group for group, rate in selection_rates.items()
            if max_rate > 0 and rate < max_rate * self.disparate_impact_threshold
        ]
        
        if di_ratio >= self.disparate_impact_threshold:
            return BiasStatus.PASS, []
        elif di_ratio >= 0.6:  # Moderate concern
            return BiasStatus.WARN, affected
        else:  # Significant concern
            return BiasStatus.FAIL, affected
    
    def _create_empty_report(self, job_id: str) -> BiasReport:
        """Create a report for when there are no candidates."""
        return BiasReport(
            job_id=job_id,
            status=BiasStatus.PASS,
            metrics=BiasMetrics(
                selection_rate_by_group={},
                disparate_impact_ratio=None,
            ),
            explanation="No candidates to analyze.",
            candidates_analyzed=0,
        )
    
    def _create_insufficient_groups_report(
        self,
        job_id: str,
        candidate_count: int,
    ) -> BiasReport:
        """Create a report when there aren't enough groups for analysis."""
        return BiasReport(
            job_id=job_id,
            status=BiasStatus.PASS,
            metrics=BiasMetrics(
                selection_rate_by_group={},
                disparate_impact_ratio=None,
                notes="Insufficient demographic groups for bias analysis",
            ),
            explanation=(
                "Unable to perform bias analysis due to insufficient "
                "demographic group diversity in the candidate pool."
            ),
            candidates_analyzed=candidate_count,
        )
    
    def compute_individual_fairness(
        self,
        candidates: list[CandidateMatchScore],
    ) -> dict[str, float]:
        """
        Compute individual fairness metrics.
        
        Similar candidates should have similar scores.
        
        Args:
            candidates: List of candidate scores
            
        Returns:
            Dictionary of individual fairness metrics
        """
        if len(candidates) < 2:
            return {"individual_fairness": 1.0}
        
        # Compute variance in scores for similar skill sets
        score_variance = 0.0
        comparisons = 0
        
        for i, c1 in enumerate(candidates):
            for c2 in candidates[i+1:]:
                # Check if candidates have similar skills
                skills1 = set(c1.credential.claims.skills)
                skills2 = set(c2.credential.claims.skills)
                
                if not skills1 or not skills2:
                    continue
                
                # Jaccard similarity
                jaccard = len(skills1 & skills2) / len(skills1 | skills2)
                
                if jaccard > 0.7:  # Similar candidates
                    score_diff = abs(c1.score - c2.score)
                    score_variance += score_diff ** 2
                    comparisons += 1
        
        if comparisons == 0:
            return {"individual_fairness": 1.0}
        
        avg_variance = score_variance / comparisons
        fairness_score = 1.0 / (1.0 + avg_variance)
        
        return {"individual_fairness": fairness_score}
