import pytest
from unittest.mock import AsyncMock
from autopilotai.engines.answer_engine import AnswerEngine
from autopilotai.schemas import AnswerRequest, CachedAnswer


@pytest.mark.asyncio
async def test_answer_cache_miss_generates_new(mock_llm, test_db):
    from autopilotai.db.repositories import AnswerRepository
    repo = AnswerRepository(test_db)
    engine = AnswerEngine(mock_llm, repo)

    request = AnswerRequest(question="Why do you want this job?", company="Acme")
    result = await engine.generate_answer(request)

    assert result.answer == "This is a mock LLM response."
    assert not result.from_cache


@pytest.mark.asyncio
async def test_answer_cache_hit_returns_cached(mock_llm, test_db):
    from autopilotai.db.repositories import AnswerRepository
    repo = AnswerRepository(test_db)
    engine = AnswerEngine(mock_llm, repo)

    # Seed cache
    import hashlib
    q = "Tell me about yourself"
    q_hash = hashlib.sha256(q.lower().strip().encode()).hexdigest()[:16]
    cached = CachedAnswer(
        question_hash=q_hash,
        normalized_question=q.lower(),
        answer="I am a software engineer with 5 years experience",
        success_score=0.8,
    )
    await repo.save_answer(cached)

    # Disable embedding for this test
    mock_llm.embed = AsyncMock(side_effect=Exception("Should not be called"))

    request = AnswerRequest(question=q)
    result = await engine.generate_answer(request)

    assert result.from_cache
    assert "software engineer" in result.answer


@pytest.mark.asyncio
async def test_feedback_updates_score(mock_llm, test_db):
    from autopilotai.db.repositories import AnswerRepository
    import hashlib
    repo = AnswerRepository(test_db)
    q_hash = hashlib.sha256("test question".encode()).hexdigest()[:16]
    cached = CachedAnswer(
        question_hash=q_hash,
        normalized_question="test question",
        answer="test answer",
        success_score=0.5,
    )
    await repo.save_answer(cached)

    engine = AnswerEngine(mock_llm, repo)
    await engine.update_feedback(q_hash, success=True)

    updated = await repo.find_by_hash(q_hash)
    assert updated.success_score > 0.5
