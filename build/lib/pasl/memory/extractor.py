from typing import List, Optional, Dict, Any
from pasl.memory.model import Memory

class MemoryExtractor:
    """
    Identifies memory candidates from a conversation.
    In a production system, this would be powered by an LLM.
    """
    def extract(self, text: str, context: Optional[Dict[str, Any]] = None) -> List[Memory]:
        """
        Analyzes text to see if it contains information worth remembering.
        """
        candidates = []
        
        # Minimal rule-based extractor for TDD verification
        # Look for keywords that indicate preferences or facts
        preferences_keywords = ["prefer", "like", "hate", "dislike", "want", "always"]
        
        text_lower = text.lower()
        if any(kw in text_lower for kw in preferences_keywords):
            candidates.append(Memory(
                type="preference",
                content=text,
                confidence=0.8,
                importance=0.7,
                source="conversation"
            ))
            
        return candidates
