"""
LangChain utilities for Fair Hiring Network.

Provides helpers for skill extraction, text embedding,
and similarity computation using LangChain and LLMs.
"""

import json
import logging
import re
from typing import Any, Optional

import numpy as np

from ..schemas.credentials import SkillProfile


logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# LLM Client Factory
# ─────────────────────────────────────────────────────────────────────────────

def _get_llm_client(settings):
    """
    Get the appropriate LLM client based on settings.
    
    Tries Gemini first (if configured), falls back to OpenAI.
    
    Args:
        settings: AppSettings instance
        
    Returns:
        LangChain chat model instance
    """
    # Try Gemini first
    if settings.GOOGLE_API_KEY:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            logger.info(f"Using Gemini LLM: {settings.LLM_MODEL}")
            return ChatGoogleGenerativeAI(
                model=settings.LLM_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                google_api_key=settings.GOOGLE_API_KEY,
            )
        except ImportError:
            logger.warning("langchain-google-genai not installed, trying OpenAI")
    
    # Fall back to OpenAI
    if settings.OPENAI_API_KEY:
        try:
            from langchain_openai import ChatOpenAI
            
            logger.info(f"Using OpenAI LLM: {settings.LLM_MODEL}")
            return ChatOpenAI(
                model=settings.LLM_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                api_key=settings.OPENAI_API_KEY,
            )
        except ImportError:
            logger.warning("langchain-openai not installed")
    
    raise ValueError("No LLM provider configured. Set GOOGLE_API_KEY or OPENAI_API_KEY.")


# ─────────────────────────────────────────────────────────────────────────────
# Skill Extraction
# ─────────────────────────────────────────────────────────────────────────────

def extract_skills_from_text(
    text: str,
    use_llm: bool = True,
) -> SkillProfile:
    """
    Extract structured skill profile from free-form text.
    
    Uses LLM for intelligent extraction when available,
    falls back to keyword matching otherwise.
    
    Args:
        text: Free-form text describing skills
        use_llm: Whether to use LLM for extraction
        
    Returns:
        Extracted SkillProfile
    """
    if use_llm:
        try:
            return _extract_skills_with_llm(text)
        except Exception as e:
            logger.warning(f"LLM extraction failed, using fallback: {e}")
    
    return _extract_skills_fallback(text)


def _extract_skills_with_llm(text: str) -> SkillProfile:
    """
    Extract skills using LangChain and an LLM.
    
    Supports both Google Gemini (primary) and OpenAI (fallback).
    
    Args:
        text: Free-form text describing skills
        
    Returns:
        Extracted SkillProfile
    """
    try:
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import JsonOutputParser
        
        from ..config.settings import get_settings
        
        settings = get_settings()
        
        # Try Gemini first, then OpenAI
        llm = _get_llm_client(settings)
        
        # Create the prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a skill extraction expert. Extract structured information from the provided text about a developer's skills.

Return a JSON object with the following structure:
{{
    "skills": ["skill1", "skill2", ...],  // List of technical skills
    "years_experience": <number or null>,  // Total years of experience
    "primary_role": "<role or null>",  // Primary job role/title
    "additional_details": {{}}  // Any other relevant details
}}

Focus on extracting:
- Programming languages (Python, JavaScript, etc.)
- Frameworks (FastAPI, React, Django, etc.)
- Tools and platforms (Docker, AWS, PostgreSQL, etc.)
- Methodologies (Agile, CI/CD, etc.)

Return ONLY the JSON object, no additional text."""),
            ("user", "{text}")
        ])
        
        # Create the chain
        chain = prompt | llm | JsonOutputParser()
        
        # Run extraction
        result = chain.invoke({"text": text})
        
        # Handle case where result might be a string
        if isinstance(result, str):
            result = json.loads(result)
        
        # Convert to SkillProfile
        return SkillProfile(
            skills=result.get("skills", ["Unknown"]),
            years_experience=result.get("years_experience"),
            primary_role=result.get("primary_role"),
            additional_details=result.get("additional_details"),
        )
        
    except ImportError as e:
        logger.warning(f"LangChain not available: {e}")
        raise
    except Exception as e:
        logger.error(f"LLM skill extraction failed: {e}")
        raise


def _extract_skills_fallback(text: str) -> SkillProfile:
    """
    Extract skills using keyword matching (fallback method).
    
    Args:
        text: Free-form text describing skills
        
    Returns:
        Extracted SkillProfile
    """
    text_lower = text.lower()
    
    # Common technical skills to look for
    skill_keywords = [
        # Programming Languages
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
        "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
        # Web Frameworks
        "react", "angular", "vue", "svelte", "next.js", "nuxt", "django",
        "flask", "fastapi", "express", "nestjs", "spring", "rails",
        # Data/ML
        "tensorflow", "pytorch", "keras", "scikit-learn", "pandas", "numpy",
        "spark", "hadoop", "airflow", "mlflow", "langchain",
        # Databases
        "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
        "cassandra", "dynamodb", "sqlite", "oracle", "sql server",
        # Cloud/DevOps
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
        "jenkins", "github actions", "gitlab ci", "ansible", "prometheus",
        # Other
        "git", "linux", "rest api", "graphql", "microservices",
        "agile", "scrum", "ci/cd", "tdd", "machine learning", "deep learning",
    ]
    
    # Extract skills
    found_skills = []
    for skill in skill_keywords:
        if skill in text_lower:
            # Preserve proper casing
            found_skills.append(skill.title() if len(skill) > 3 else skill.upper())
    
    # Extract years of experience
    years_experience = None
    year_patterns = [
        r"(\d+)\+?\s*years?\s*(?:of\s*)?experience",
        r"(\d+)\+?\s*yrs?\s*(?:of\s*)?experience",
        r"experience\s*:\s*(\d+)",
        r"(\d+)\s*years?\s*in\s*(?:the\s*)?(?:industry|field)",
    ]
    
    for pattern in year_patterns:
        match = re.search(pattern, text_lower)
        if match:
            years_experience = int(match.group(1))
            break
    
    # Extract role
    primary_role = None
    role_patterns = [
        r"(senior|junior|lead|principal|staff)?\s*(software|backend|frontend|full[- ]?stack|devops|data|ml|machine learning)\s*(engineer|developer|scientist)",
        r"(tech lead|engineering manager|architect|consultant)",
    ]
    
    for pattern in role_patterns:
        match = re.search(pattern, text_lower)
        if match:
            primary_role = " ".join(g for g in match.groups() if g).title()
            break
    
    return SkillProfile(
        skills=found_skills if found_skills else ["General Programming"],
        years_experience=years_experience,
        primary_role=primary_role,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Text Embedding
# ─────────────────────────────────────────────────────────────────────────────

# Simple cache for embeddings
_embedding_cache: dict[str, list[float]] = {}


def embed_text(text: str, use_cache: bool = True) -> list[float]:
    """
    Generate text embeddings.
    
    Uses Gemini embeddings when available, falls back to OpenAI,
    then to simple hash-based embeddings.
    
    Args:
        text: Text to embed
        use_cache: Whether to use cached embeddings
        
    Returns:
        List of floats representing the embedding
    """
    # Check cache
    if use_cache and text in _embedding_cache:
        return _embedding_cache[text]
    
    embedding = None
    
    # Try Gemini first
    try:
        embedding = _embed_with_gemini(text)
    except Exception as e:
        logger.warning(f"Gemini embedding failed: {e}")
    
    # Try OpenAI as fallback
    if embedding is None:
        try:
            embedding = _embed_with_openai(text)
        except Exception as e:
            logger.warning(f"OpenAI embedding failed: {e}")
    
    # Final fallback to hash-based embedding
    if embedding is None:
        logger.info("Using fallback hash-based embeddings")
        embedding = _embed_fallback(text)
    
    # Cache the result
    if use_cache:
        _embedding_cache[text] = embedding
    
    return embedding


def _embed_with_openai(text: str) -> list[float]:
    """
    Generate embeddings using OpenAI (fallback).
    
    Args:
        text: Text to embed
        
    Returns:
        Embedding vector
    """
    try:
        from langchain_openai import OpenAIEmbeddings
        
        from ..config.settings import get_settings
        
        settings = get_settings()
        
        if not settings.OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured")
        
        embeddings = OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY,
        )
        
        result = embeddings.embed_query(text)
        return result
        
    except ImportError:
        raise ValueError("LangChain OpenAI not available")


def _embed_with_gemini(text: str) -> list[float]:
    """
    Generate embeddings using Google Gemini.
    
    Args:
        text: Text to embed
        
    Returns:
        Embedding vector
    """
    try:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        
        from ..config.settings import get_settings
        
        settings = get_settings()
        
        if not settings.GOOGLE_API_KEY:
            raise ValueError("Google API key not configured")
        
        embeddings = GoogleGenerativeAIEmbeddings(
            model=f"models/{settings.EMBEDDING_MODEL}",
            google_api_key=settings.GOOGLE_API_KEY,
        )
        
        result = embeddings.embed_query(text)
        return result
        
    except ImportError:
        raise ValueError("LangChain Google GenAI not available")


def _embed_fallback(text: str, dim: int = 128) -> list[float]:
    """
    Generate simple embeddings using a hash-based approach.
    
    This is a fallback for when OpenAI is not available.
    
    Args:
        text: Text to embed
        dim: Dimension of the embedding
        
    Returns:
        Embedding vector
    """
    import hashlib
    
    # Normalize text
    text = text.lower().strip()
    words = text.split()
    
    # Initialize embedding
    embedding = [0.0] * dim
    
    # Simple bag-of-words with hash-based dimension mapping
    for word in words:
        # Hash word to get dimension indices
        word_hash = hashlib.md5(word.encode()).hexdigest()
        
        for i in range(0, min(len(word_hash), dim), 2):
            idx = int(word_hash[i:i+2], 16) % dim
            embedding[idx] += 1.0
    
    # Normalize
    norm = sum(x ** 2 for x in embedding) ** 0.5
    if norm > 0:
        embedding = [x / norm for x in embedding]
    
    return embedding


def compute_cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.
    
    Args:
        vec1: First vector
        vec2: Second vector
        
    Returns:
        Cosine similarity (0-1)
    """
    if len(vec1) != len(vec2):
        raise ValueError("Vectors must have the same dimension")
    
    # Use numpy if available for efficiency
    try:
        arr1 = np.array(vec1)
        arr2 = np.array(vec2)
        
        dot_product = np.dot(arr1, arr2)
        norm1 = np.linalg.norm(arr1)
        norm2 = np.linalg.norm(arr2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return float(max(0.0, min(1.0, similarity)))
        
    except ImportError:
        # Fallback to pure Python
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(x ** 2 for x in vec1) ** 0.5
        norm2 = sum(x ** 2 for x in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return max(0.0, min(1.0, similarity))


def batch_embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for multiple texts.
    
    Args:
        texts: List of texts to embed
        
    Returns:
        List of embedding vectors
    """
    return [embed_text(text) for text in texts]


def compute_similarity_matrix(
    texts1: list[str],
    texts2: list[str],
) -> list[list[float]]:
    """
    Compute similarity matrix between two sets of texts.
    
    Args:
        texts1: First set of texts
        texts2: Second set of texts
        
    Returns:
        Matrix of similarities (texts1 x texts2)
    """
    embeddings1 = batch_embed_texts(texts1)
    embeddings2 = batch_embed_texts(texts2)
    
    matrix = []
    for emb1 in embeddings1:
        row = [compute_cosine_similarity(emb1, emb2) for emb2 in embeddings2]
        matrix.append(row)
    
    return matrix


def clear_embedding_cache() -> None:
    """Clear the embedding cache."""
    global _embedding_cache
    _embedding_cache = {}
    logger.info("Embedding cache cleared")
