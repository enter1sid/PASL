from typing import Dict, Any
from pasl.llm.interface import LLMProvider, LLMResponse

class CostTracker:
    """Tracks token usage and estimates costs per provider"""
    
    # Estimated costs per 1k tokens (placeholder values)
    # Structure: {provider: {prompt_cost, completion_cost}}
    COST_TABLE = {
        LLMProvider.OLLAMA: {"prompt": 0.0, "completion": 0.0},
        LLMProvider.OPENAI: {"prompt": 0.0005, "completion": 0.0015},
        LLMProvider.ANTHROPIC: {"prompt": 0.003, "completion": 0.015},
        LLMProvider.GEMINI: {"prompt": 0.000125, "completion": 0.000375},
    }

    def __init__(self):
        self.total_cost = 0.0
        self.total_tokens_saved = 0

    def track_usage(self, response: LLMResponse):
        """Calculates cost for a given response and adds to total"""
        provider = response.provider
        usage = response.usage
        
        rates = self.COST_TABLE.get(provider, {"prompt": 0.0, "completion": 0.0})
        
        prompt_cost = (usage.get("prompt_tokens", 0) / 1000) * rates["prompt"]
        completion_cost = (usage.get("completion_tokens", 0) / 1000) * rates["completion"]
        
        self.total_cost += (prompt_cost + completion_cost)

    def track_cache_hit(self, response: LLMResponse):
        """Tracks tokens saved by a cache hit"""
        self.total_tokens_saved += (
            response.usage.get("prompt_tokens", 0) + 
            response.usage.get("completion_tokens", 0)
        )

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_cost": self.total_cost,
            "total_tokens_saved": self.total_tokens_saved
        }
