"""
Matching engine for Fair Hiring Network.

Implements skill-based matching between job postings and
candidate credentials using embeddings and similarity scoring.
"""

import logging
from datetime import datetime
from typing import Optional

from ..schemas.credentials import VerifiableCredential
from ..schemas.jobs import CandidateMatchScore, JobPosting, MatchingResult
from ..utils.langchain_utils import compute_cosine_similarity, embed_text


logger = logging.getLogger(__name__)


class MatchingEngine:
    """
    Engine for matching candidates to job postings.
    
    Uses text embeddings to compute semantic similarity between
    job requirements and candidate skills.
    """
    
    def __init__(
        self,
        skill_weight: float = 0.5,
        experience_weight: float = 0.3,
        role_weight: float = 0.2,
        use_embeddings: bool = True,
    ) -> None:
        """
        Initialize the matching engine.
        
        Args:
            skill_weight: Weight for skill matching (0-1)
            experience_weight: Weight for experience matching (0-1)
            role_weight: Weight for role matching (0-1)
            use_embeddings: Whether to use semantic embeddings
        """
        self.skill_weight = skill_weight
        self.experience_weight = experience_weight
        self.role_weight = role_weight
        self.use_embeddings = use_embeddings
        
        # Normalize weights
        total_weight = skill_weight + experience_weight + role_weight
        if total_weight > 0:
            self.skill_weight /= total_weight
            self.experience_weight /= total_weight
            self.role_weight /= total_weight
        
        logger.info(
            f"MatchingEngine initialized: skill={self.skill_weight:.2f}, "
            f"experience={self.experience_weight:.2f}, role={self.role_weight:.2f}"
        )
    
    def compute_skill_match(
        self,
        required_skills: list[str],
        candidate_skills: list[str],
    ) -> tuple[float, list[str]]:
        """
        Compute skill matching score.
        
        Args:
            required_skills: Skills required by the job
            candidate_skills: Skills the candidate has
            
        Returns:
            Tuple of (score, matched_skills)
        """
        if not required_skills:
            return 1.0, []
        
        # Normalize skills for comparison
        required_normalized = {s.lower().strip() for s in required_skills}
        candidate_normalized = {s.lower().strip() for s in candidate_skills}
        
        # Find exact matches
        matched = required_normalized.intersection(candidate_normalized)
        exact_match_score = len(matched) / len(required_normalized)
        
        # If using embeddings, also compute semantic similarity
        if self.use_embeddings and exact_match_score < 1.0:
            try:
                req_text = ", ".join(required_skills)
                cand_text = ", ".join(candidate_skills)
                
                req_embedding = embed_text(req_text)
                cand_embedding = embed_text(cand_text)
                
                semantic_score = compute_cosine_similarity(req_embedding, cand_embedding)
                
                # Combine exact and semantic scores
                final_score = max(exact_match_score, 0.7 * exact_match_score + 0.3 * semantic_score)
            except Exception as e:
                logger.warning(f"Failed to compute semantic similarity: {e}")
                final_score = exact_match_score
        else:
            final_score = exact_match_score
        
        # Get the original case matched skills
        matched_original = [
            s for s in candidate_skills
            if s.lower().strip() in matched
        ]
        
        return final_score, matched_original
    
    def compute_experience_match(
        self,
        required_years: Optional[int],
        candidate_years: Optional[int],
    ) -> float:
        """
        Compute experience matching score.
        
        Args:
            required_years: Minimum years required
            candidate_years: Years the candidate has
            
        Returns:
            Score between 0 and 1
        """
        if required_years is None:
            return 1.0
        
        if candidate_years is None:
            return 0.5  # Unknown experience gets neutral score
        
        if candidate_years >= required_years:
            # Full score if meets requirement, slight bonus for exceeding
            excess = min(candidate_years - required_years, 5)
            return min(1.0, 1.0 + 0.02 * excess)
        else:
            # Partial score based on how close they are
            ratio = candidate_years / required_years
            return max(0.0, ratio)
    
    def compute_role_match(
        self,
        preferred_roles: Optional[list[str]],
        candidate_role: Optional[str],
    ) -> float:
        """
        Compute role matching score.
        
        Args:
            preferred_roles: Preferred job roles
            candidate_role: Candidate's primary role
            
        Returns:
            Score between 0 and 1
        """
        if not preferred_roles:
            return 1.0
        
        if not candidate_role:
            return 0.5  # Unknown role gets neutral score
        
        candidate_role_lower = candidate_role.lower().strip()
        
        # Check for exact or partial matches
        for role in preferred_roles:
            role_lower = role.lower().strip()
            if role_lower == candidate_role_lower:
                return 1.0
            if role_lower in candidate_role_lower or candidate_role_lower in role_lower:
                return 0.8
        
        # If using embeddings, compute semantic similarity
        if self.use_embeddings:
            try:
                roles_text = ", ".join(preferred_roles)
                roles_embedding = embed_text(roles_text)
                candidate_embedding = embed_text(candidate_role)
                
                return compute_cosine_similarity(roles_embedding, candidate_embedding)
            except Exception as e:
                logger.warning(f"Failed to compute role similarity: {e}")
                return 0.3
        
        return 0.3
    
    def generate_reasoning(
        self,
        job: JobPosting,
        credential: VerifiableCredential,
        skill_score: float,
        experience_score: float,
        role_score: float,
        matched_skills: list[str],
    ) -> str:
        """
        Generate a natural language explanation of the match.
        
        Args:
            job: The job posting
            credential: The candidate's credential
            skill_score: Skill matching score
            experience_score: Experience matching score
            role_score: Role matching score
            matched_skills: List of matched skills
            
        Returns:
            Human-readable explanation
        """
        parts = []
        
        # Skill matching explanation
        if skill_score >= 0.8:
            parts.append(f"Strong skill match with {', '.join(matched_skills[:3])}.")
        elif skill_score >= 0.5:
            parts.append(f"Partial skill match with {', '.join(matched_skills[:3]) if matched_skills else 'some relevant skills'}.")
        else:
            parts.append("Limited skill overlap with requirements.")
        
        # Experience explanation
        if credential.claims.years_experience is not None:
            years = credential.claims.years_experience
            if experience_score >= 0.9:
                parts.append(f"Meets experience requirement with {years} years.")
            elif experience_score >= 0.5:
                parts.append(f"Has {years} years of experience.")
            else:
                parts.append(f"Below minimum experience ({years} years).")
        
        # Role explanation
        if role_score >= 0.8 and credential.claims.primary_role:
            parts.append(f"Role ({credential.claims.primary_role}) aligns well.")
        elif role_score < 0.5 and credential.claims.primary_role:
            parts.append(f"Different primary role ({credential.claims.primary_role}).")
        
        return " ".join(parts)
    
    def compute_similarity(
        self,
        job: JobPosting,
        credential: VerifiableCredential,
    ) -> CandidateMatchScore:
        """
        Compute the overall match score for a candidate.
        
        Args:
            job: The job posting
            credential: The candidate's credential
            
        Returns:
            CandidateMatchScore with all details
        """
        claims = credential.claims
        criteria = job.criteria
        
        # Compute individual scores
        skill_score, matched_skills = self.compute_skill_match(
            required_skills=criteria.required_skills,
            candidate_skills=claims.skills,
        )
        
        experience_score = self.compute_experience_match(
            required_years=criteria.minimum_years_experience,
            candidate_years=claims.years_experience,
        )
        
        role_score = self.compute_role_match(
            preferred_roles=criteria.preferred_roles,
            candidate_role=claims.primary_role,
        )
        
        # Compute weighted overall score
        overall_score = (
            self.skill_weight * skill_score +
            self.experience_weight * experience_score +
            self.role_weight * role_score
        )
        
        # Generate reasoning
        reasoning = self.generate_reasoning(
            job=job,
            credential=credential,
            skill_score=skill_score,
            experience_score=experience_score,
            role_score=role_score,
            matched_skills=matched_skills,
        )
        
        return CandidateMatchScore(
            developer_did=credential.subject_did,
            job_id=job.job_id,
            score=min(1.0, max(0.0, overall_score)),
            reasoning=reasoning,
            credential=credential,
            skill_match_score=skill_score,
            experience_match_score=experience_score,
            role_match_score=role_score,
        )
    
    def rank_candidates(
        self,
        job: JobPosting,
        credentials: list[VerifiableCredential],
    ) -> MatchingResult:
        """
        Rank all candidates for a job posting.
        
        Args:
            job: The job posting
            credentials: List of candidate credentials
            
        Returns:
            MatchingResult with sorted candidates
        """
        logger.info(
            f"Ranking {len(credentials)} candidates for job {job.job_id}"
        )
        
        # Compute scores for all candidates
        candidate_scores = []
        for credential in credentials:
            try:
                score = self.compute_similarity(job, credential)
                candidate_scores.append(score)
            except Exception as e:
                logger.error(
                    f"Failed to compute score for {credential.subject_did}: {e}"
                )
                continue
        
        # Create matching result (constructor sorts by score)
        result = MatchingResult(
            job=job,
            candidates=candidate_scores,
            total_candidates=len(credentials),
            matching_parameters={
                "skill_weight": self.skill_weight,
                "experience_weight": self.experience_weight,
                "role_weight": self.role_weight,
                "use_embeddings": self.use_embeddings,
            },
        )
        
        top_score = result.candidates[0].score if result.candidates else 0
        logger.info(f"Ranking complete: top score = {top_score:.3f}")
        
        return result
