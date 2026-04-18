"""Enum definitions shared across schema modules."""

from enum import Enum


class ReviewMode(str, Enum):
    """Supported execution modes for a review request."""

    SYNC = "SYNC"
    ASYNC = "ASYNC"


class TaskStatus(str, Enum):
    """Possible lifecycle states for a review task."""

    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    NEED_REVIEW = "NEED_REVIEW"


class Tier(str, Enum):
    RULE_ONLY = "RULE_ONLY"
    LLM_ENHANCED = "LLM_ENHANCED"


class RAGStatus(str, Enum):
    """Tracks the health of RAG retrieval during a run."""

    NORMAL = "NORMAL"
    DEGRADED = "DEGRADED"


class HandoffDecision(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
