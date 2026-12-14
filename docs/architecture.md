# PASL Architecture

## Core Principle
PASL is a local-first, LLM-independent intelligence layer. It sits between the user/client and the LLM providers.

## High-Level Components
- **Controller**: Orchestrates the flow of requests.
- **Memory**: Manages user knowledge (Profile, Preferences, etc.).
- **Context Engine**: Compiles retrieved knowledge into a provider-independent `CompiledContext`.
- **LLM Service Factory**: Provides normalized `LLMService` implementations for different providers.
- **Storage**: 
    - **SQLite**: Canonical structured source of truth.
    - **LanceDB**: Semantic retrieval index.
- **MCP Interface**: Integration protocol for tools and resources.
- **Event Bus**: Decoupled communication for analytics, logging, and UI.
- **Analytics**: Metrics derived from runtime events.

## Dependency Flow
`User/Client` -> `Controller` -> `Context Engine` -> `LLM Service Factory` -> `LLM Provider`

`Context Engine` depends on `Memory` -> `Storage`.

`Controller` publishes events to `Event Bus`.

## Data Ownership
- PASL owns the canonical user knowledge.
- LLMs are consumers of this knowledge.

## Boundary Rules
- The Core must not contain provider-specific prompt logic.
- LLMs must never directly query Storage (SQLite/LanceDB).
- The Controller must not instantiate provider services directly; it must use the Factory.
