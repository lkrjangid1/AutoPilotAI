import logging
from .base import BaseLLM
from .ollama import OllamaLLM
from .claude_llm import ClaudeLLM
from .openai_llm import OpenAILLM
from autopilotai.config.constants import LLMProvider

logger = logging.getLogger(__name__)


def create_llm(
    provider: LLMProvider,
    ollama_base_url: str = "http://localhost:11434",
    ollama_model: str = "llama3",
    ollama_embedding_model: str = "nomic-embed-text",
    anthropic_api_key: str = "",
    openai_api_key: str = "",
    openai_model: str = "gpt-4o",
) -> BaseLLM:
    if provider == LLMProvider.OLLAMA:
        logger.info(f"Using Ollama LLM: {ollama_model}")
        return OllamaLLM(
            base_url=ollama_base_url,
            model=ollama_model,
            embedding_model=ollama_embedding_model,
        )
    elif provider == LLMProvider.CLAUDE:
        if not anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for Claude provider")
        logger.info("Using Claude LLM")
        return ClaudeLLM(api_key=anthropic_api_key)
    elif provider == LLMProvider.OPENAI:
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for OpenAI provider")
        logger.info(f"Using OpenAI LLM: {openai_model}")
        return OpenAILLM(api_key=openai_api_key, model=openai_model)
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")


def create_llm_from_settings() -> BaseLLM:
    from autopilotai.config import get_settings
    settings = get_settings()
    return create_llm(
        provider=settings.llm_provider,
        ollama_base_url=settings.ollama_base_url,
        ollama_model=settings.ollama_model,
        ollama_embedding_model=settings.ollama_embedding_model,
        anthropic_api_key=settings.anthropic_api_key,
        openai_api_key=settings.openai_api_key,
        openai_model=settings.openai_model,
    )
