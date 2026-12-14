# PASL Roadmap

## Phase 0: Architecture and Contracts (CURRENT)
- Define module boundaries, dependency direction, and core interfaces.
- Create architectural and contract documentation.

## Phase 1: Core Runtime Foundation
- Project structure, configuration, runtime state, lifecycle management, minimal CLI.

## Phase 2: Storage Foundation
- SQLite canonical storage, LanceDB semantic index.

## Phase 3: Memory Engine
- Memory model, Manager, Extractor, Retriever, ranking, and confidence.

## Phase 4: Context Engine
- ContextRequest, CompiledContext, ContextCompiler, policies.

## Phase 5: LLM Factory + Ollama
- LLMProvider, LLMRequest/Response, LLMService, LLMServiceFactory, OllamaService.

## Phase 6: First Complete Vertical Slice
- End-to-end flow from User -> Controller -> Memory -> Context -> LLM -> Response -> Storage.

## Phase 7: MCP
- MCP interface and tool delegation.

## Phase 8: Event Bus and Request Tracing
- Event model, EventBus, and request trace reconstruction.

## Phase 9: Local UI
- FastAPI server, Dashboard, Activity, Memory, Analytics, and Trace views.

## Phase 10: Cloud LLM Providers
- Incremental addition of OpenAI, Anthropic, and Gemini.

## Phase 11: Caching / Routing / Cost Optimization
- Response/Context/Semantic caching, local-vs-cloud routing.

## Phase 12: Complete CLI
- All management commands (llm, memory, ui, logs, etc.).

## Phase 13: Installer
- Platform-specific installation scripts.

## Phase 14: Security Hardening
- Credential protection, secret redaction, localhost binding.

## Phase 15: Productionization
- Performance, reliability, migrations, and packaging.
