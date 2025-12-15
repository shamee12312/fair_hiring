"""
Fairness and bias detection schemas for Fair Hiring Network.

Defines Pydantic models for bias metrics, status, and reports
used in fair hiring evaluations.
"""

from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, computed_field


class BiasStatus(str, Enum):
    """
    Status of a bias evaluation.
    """
    PASS = "PASS"      # No significant bias detected
    WARN = "WARN"      # Potential bias detected, review recommended
    FAIL = "FAIL"      # Significant bias detected, intervention required


class BiasMetrics(BaseModel):
    """
    Quantitative metrics for bias evaluation.
    """
    
    selection_rate_by_group: dict[str, float] = Field(
        default_factory=dict,
        description="Selection rate for each demographic group (0.0-1.0)",
    )
    
    disparate_impact_ratio: Optional[float] = Field(
        default=None,
        description="Ratio of selection rates between groups (ideally > 0.8)",
        ge=0.0,
    )
    
    four_fifths_rule_satisfied: Optional[bool] = Field(
        default=None,
        description="Whether the 4/5ths rule is satisfied (DI >= 0.8)",
    )
    
    statistical_parity_difference: Optional[float] = Field(
        default=None,
        description="Difference in selection rates between groups",
    )
    
    group_sizes: Optional[dict[str, int]] = Field(
        default=None,
        description="Number of candidates in each group",
    )
    
    notes: Optional[str] = Field(
        default=None,
        description="Additional notes about the metrics",
    )
    
    @computed_field
    @property
    def privileged_group(self) -> Optional[str]:
        """Identify the group with highest selection rate."""
        if not self.selection_rate_by_group:
            return None
        return max(
            self.selection_rate_by_group.items(),
            key=lambda x: x[1]
        )[0]
    
    @computed_field
    @property
    def unprivileged_group(self) -> Optional[str]:
        """Identify the group with lowest selection rate."""
        if not self.selection_rate_by_group:
            return None
        return min(
            self.selection_rate_by_group.items(),
            key=lambda x: x[1]
        )[0]


class BiasReport(BaseModel):
    """
    Complete bias analysis report for a job matching operation.
    """
    
    job_id: str = Field(
        ...,
        description="ID of the job posting being analyzed",
    )
    
    generated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the report was generated",
    )
    
    status: BiasStatus = Field(
        ...,
        description="Overall bias status of the matching",
    )
    
    metrics: BiasMetrics = Field(
        ...,
        description="Quantitative bias metrics",
    )
    
    explanation: str = Field(
        ...,
        description="Human-readable explanation of the bias analysis",
    )
    
    affected_groups: Optional[list[str]] = Field(
        default=None,
        description="List of groups that may be adversely affected",
    )
    
    recommendations: Optional[list[str]] = Field(
        default=None,
        description="Recommended actions to address bias",
    )
    
    methodology: str = Field(
        default="disparate_impact_analysis",
        description="Methodology used for bias detection",
    )
    
    threshold_used: float = Field(
        default=0.8,
        description="Threshold used for disparate impact evaluation",
    )
    
    candidates_analyzed: int = Field(
        default=0,
        description="Number of candidates included in the analysis",
    )
    
    selection_threshold: Optional[float] = Field(
        default=None,
        description="Score threshold used to determine selection",
    )
    
    def is_fair(self) -> bool:
        """Check if the matching process passed fairness checks."""
        return self.status == BiasStatus.PASS
    
    def needs_review(self) -> bool:
        """Check if the matching process needs human review."""
        return self.status in (BiasStatus.WARN, BiasStatus.FAIL)
    
    def to_summary_dict(self) -> dict:
        """Get a summary of the bias report."""
        return {
            "job_id": self.job_id,
            "status": self.status.value,
            "disparate_impact_ratio": self.metrics.disparate_impact_ratio,
            "four_fifths_rule_satisfied": self.metrics.four_fifths_rule_satisfied,
            "affected_groups": self.affected_groups,
            "generated_at": self.generated_at.isoformat(),
        }
    
    @classmethod
    def create_passing_report(
        cls,
        job_id: str,
        metrics: BiasMetrics,
        candidates_analyzed: int,
    ) -> "BiasReport":
        """Create a report indicating no significant bias detected."""
        return cls(
            job_id=job_id,
            status=BiasStatus.PASS,
            metrics=metrics,
            explanation=(
                "No significant bias detected in the matching process. "
                "The disparate impact ratio meets the 4/5ths rule threshold."
            ),
            candidates_analyzed=candidates_analyzed,
            recommendations=None,
        )
    
    @classmethod
    def create_warning_report(
        cls,
        job_id: str,
        metrics: BiasMetrics,
        candidates_analyzed: int,
        affected_groups: list[str],
    ) -> "BiasReport":
        """Create a report indicating potential bias detected."""
        return cls(
            job_id=job_id,
            status=BiasStatus.WARN,
            metrics=metrics,
            explanation=(
                "Potential bias detected in the matching process. "
                f"The disparate impact ratio ({metrics.disparate_impact_ratio:.2f}) "
                "is below the 4/5ths rule threshold (0.8). "
                "Human review is recommended."
            ),
            affected_groups=affected_groups,
            candidates_analyzed=candidates_analyzed,
            recommendations=[
                "Review the matching criteria for potentially biased factors",
                "Consider expanding the candidate pool",
                "Consult with HR or legal for guidance",
            ],
        )
    
    @classmethod
    def create_failing_report(
        cls,
        job_id: str,
        metrics: BiasMetrics,
        candidates_analyzed: int,
        affected_groups: list[str],
    ) -> "BiasReport":
        """Create a report indicating significant bias detected."""
        return cls(
            job_id=job_id,
            status=BiasStatus.FAIL,
            metrics=metrics,
            explanation=(
                "Significant bias detected in the matching process. "
                f"The disparate impact ratio ({metrics.disparate_impact_ratio:.2f}) "
                "indicates potential discrimination. "
                "Immediate review and intervention required."
            ),
            affected_groups=affected_groups,
            candidates_analyzed=candidates_analyzed,
            recommendations=[
                "Halt the current matching process",
                "Conduct a thorough review of matching criteria",
                "Engage HR and legal teams",
                "Consider alternative matching approaches",
                "Document all decisions and rationale",
            ],
        )
