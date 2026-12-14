import uuid
import logging
import hashlib
import json
from typing import Dict, Any, Optional, List
from pasl.context.model import ContextRequest, CompiledContext
from pasl.context.compiler import ContextCompiler
from pasl.llm.interface import LLMRequest, LLMResponse, LLMProvider
from pasl.llm.factory import LLMServiceFactory
from pasl.memory.manager import MemoryManager
from pasl.memory.extractor import MemoryExtractor
from pasl.events.bus import EventBus
from pasl.events.models import Event, EventType
from pasl.llm.cache import ResponseCache
from pasl.llm.router import LLMRouter
from pasl.llm.analytics import CostTracker
from pasl.core.security import SecurityManager

logger = logging.getLogger(__name__)

class PASLController:
    """
    The central orchestrator of the PASL system.
    Connects Context, LLM, and Memory layers.
    """
    def __init__(
        self, 
        context_compiler: ContextCompiler, 
        memory_manager: MemoryManager,
        memory_extractor: MemoryExtractor,
        event_bus: EventBus,
        cache: Optional[ResponseCache] = None,
        router: Optional[LLMRouter] = None,
        cost_tracker: Optional[CostTracker] = None
    ):
        self.context_compiler = context_compiler
        self.memory_manager = memory_manager
        self.memory_extractor = memory_extractor
        self.event_bus = event_bus
        self.cache = cache
        self.router = router or LLMRouter()
        self.cost_tracker = cost_tracker or CostTracker()

    def _get_context_hash(self, context: CompiledContext) -> str:
        """Creates a stable hash of the compiled context for caching"""
        context_data = context.model_dump_json(by_alias=True)
        return hashlib.sha256(context_data.encode()).hexdigest()

    async def handle_request(
        self, 
        user_id: str, 
        session_id: str, 
        query: str, 
        provider: Optional[LLMProvider] = None,
        model: str = "llama3",
        **kwargs
    ) -> LLMResponse:
        """
        Processes a user request through the full PASL pipeline.
        """
        # Sanitize input
        sanitized_query = SecurityManager.sanitize_input(query)
        
        request_id = str(uuid.uuid4())
        logger.info(f"Processing request {request_id} for user {user_id}")

        # --- Event: REQUEST_RECEIVED ---
        self.event_bus.publish(Event(
            event_type=EventType.REQUEST_RECEIVED,
            request_id=request_id,
            session_id=session_id,
            user_id=user_id,
            payload={"query": sanitized_query}
        ))

        # --- Pre-processing: Extract memory from user query ---
        query_candidates = self.memory_extractor.extract(sanitized_query)
        for candidate in query_candidates:
            self.memory_manager.store_memory(candidate)
            self.event_bus.publish(Event(
                event_type=EventType.MEMORY_CREATED,
                request_id=request_id,
                session_id=session_id,
                user_id=user_id,
                payload={"content": candidate.content, "type": candidate.type}
            ))
            logger.info(f"Stored new memory from query: {candidate.content[:50]}...")

        # 1. Compile Context
        context_req = ContextRequest(
            query=sanitized_query,
            session_id=session_id,
            user_id=user_id,
            **kwargs
        )
        compiled_context = self.context_compiler.compile(context_req)
        
        # --- Event: CONTEXT_COMPILED ---
        self.event_bus.publish(Event(
            event_type=EventType.CONTEXT_COMPILED,
            request_id=request_id,
            session_id=session_id,
            user_id=user_id,
            payload={"preference_count": len(compiled_context.preferences)}
        ))

        # Determine provider (Routing)
        if provider is None:
            provider = self.router.route(sanitized_query, len(compiled_context.relevant_memories))
            logger.info(f"Router selected provider: {provider.value}")

        # --- Cache Check ---
        if self.cache:
            context_hash = self._get_context_hash(compiled_context)
            cache_key = self.cache.generate_key(sanitized_query, context_hash, provider, model)
            cached_response = self.cache.get(cache_key)
            if cached_response:
                logger.info(f"Cache hit for request {request_id}")
                self.cost_tracker.track_cache_hit(cached_response)
                
                self.event_bus.publish(Event(
                    event_type=EventType.LLM_REQUEST_COMPLETED,
                    request_id=request_id,
                    session_id=session_id,
                    user_id=user_id,
                    payload={"cached": True, "content_length": len(cached_response.content)}
                ))
                return cached_response

        # 2. Normalize for LLM
        system_message = {
            "role": "system", 
            "content": f"You are a personal AI assistant. Context:\n{str(compiled_context)}"
        }
        user_message = {"role": "user", "content": sanitized_query}
        
        llm_request = LLMRequest(
            request_id=request_id,
            session_id=session_id,
            provider=provider,
            model=model,
            messages=[system_message, user_message]
        )
        
        # 3. Get LLM Service and Process
        # --- Event: LLM_REQUEST_STARTED ---
        self.event_bus.publish(Event(
            event_type=EventType.LLM_REQUEST_STARTED,
            request_id=request_id,
            session_id=session_id,
            user_id=user_id,
            payload={"provider": provider.value, "model": model}
        ))

        service = LLMServiceFactory.get_service(provider)
        response = await service.process_request(llm_request)
        
        # --- Cache Store ---
        if self.cache:
            context_hash = self._get_context_hash(compiled_context)
            cache_key = self.cache.generate_key(sanitized_query, context_hash, provider, model)
            self.cache.set(cache_key, response)
        
        # --- Track Cost ---
        self.cost_tracker.track_usage(response)

        # --- Event: LLM_REQUEST_COMPLETED ---
        self.event_bus.publish(Event(
            event_type=EventType.LLM_REQUEST_COMPLETED,
            request_id=request_id,
            session_id=session_id,
            user_id=user_id,
            payload={"cached": False, "content_length": len(response.content)}
        ))

        # 4. Memory Decision (Post-processing)
        response_candidates = self.memory_extractor.extract(response.content)
        for candidate in response_candidates:
            self.memory_manager.store_memory(candidate)
            self.event_bus.publish(Event(
                event_type=EventType.MEMORY_CREATED,
                request_id=request_id,
                session_id=session_id,
                user_id=user_id,
                payload={"content": candidate.content, "type": candidate.type}
            ))
            logger.info(f"Stored new memory from response: {candidate.content[:50]}...")
            
        return response
