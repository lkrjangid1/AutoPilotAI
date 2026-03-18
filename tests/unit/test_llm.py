import pytest
from unittest.mock import AsyncMock, patch
from autopilotai.llm.embeddings import cosine_similarity, EmbeddingService
from autopilotai.llm.factory import create_llm
from autopilotai.config.constants import LLMProvider


def test_cosine_similarity_identical():
    v = [1.0, 2.0, 3.0]
    assert abs(cosine_similarity(v, v) - 1.0) < 1e-6


def test_cosine_similarity_orthogonal():
    a = [1.0, 0.0, 0.0]
    b = [0.0, 1.0, 0.0]
    assert abs(cosine_similarity(a, b)) < 1e-6


def test_cosine_similarity_empty():
    assert cosine_similarity([], []) == 0.0


@pytest.mark.asyncio
async def test_embedding_service_find_similar(mock_llm):
    service = EmbeddingService(mock_llm)
    query_emb = [0.9, 0.1, 0.0]
    candidates = [
        ("hash1", [0.8, 0.2, 0.0]),  # similar
        ("hash2", [0.0, 0.0, 1.0]),  # different
    ]
    result = service.find_most_similar(query_emb, candidates, threshold=0.7)
    assert result is not None
    assert result[0] == "hash1"


def test_llm_factory_ollama():
    llm = create_llm(LLMProvider.OLLAMA)
    from autopilotai.llm.ollama import OllamaLLM
    assert isinstance(llm, OllamaLLM)


def test_llm_factory_claude_requires_key():
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        create_llm(LLMProvider.CLAUDE, anthropic_api_key="")


def test_llm_factory_openai_requires_key():
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        create_llm(LLMProvider.OPENAI, openai_api_key="")
