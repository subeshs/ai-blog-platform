from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseAIProvider(ABC):
    """Abstract interface for multi-tier AI synthesis providers."""

    @abstractmethod
    async def extract_facts(
        self,
        reference_texts: List[str],
        topic_title: str,
    ) -> Dict[str, Any]:
        """Tier 1: Fast fact and metric extraction from reference content."""
        pass

    @abstractmethod
    async def synthesize_markdown(
        self,
        topic_title: str,
        extracted_facts: Dict[str, Any],
        tone_preset: str,
        references: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Tier 2: Deep Markdown technical synthesis adhering to BlogApp schema."""
        pass
