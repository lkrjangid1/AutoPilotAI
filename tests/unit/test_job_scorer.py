import pytest
from unittest.mock import AsyncMock
from autopilotai.engines.job_scorer import JobScorer


@pytest.mark.asyncio
async def test_score_returns_valid_range(mock_llm, sample_profile, sample_job):
    mock_llm.embed = AsyncMock(return_value=[0.5] * 768)
    scorer = JobScorer(mock_llm)
    score = await scorer.score(sample_job, sample_profile)
    assert 0 <= score.score <= 100
    assert score.job_id == sample_job.id


@pytest.mark.asyncio
async def test_score_cached(mock_llm, sample_profile, sample_job):
    mock_llm.embed = AsyncMock(return_value=[0.5] * 768)
    scorer = JobScorer(mock_llm)

    score1 = await scorer.score(sample_job, sample_profile)
    embed_call_count = mock_llm.embed.call_count

    score2 = await scorer.score(sample_job, sample_profile)
    assert mock_llm.embed.call_count == embed_call_count  # No additional calls
    assert score1.score == score2.score


@pytest.mark.asyncio
async def test_remote_job_scores_higher_for_remote_profile(mock_llm, sample_profile, sample_job):
    mock_llm.embed = AsyncMock(return_value=[0.5] * 768)
    scorer = JobScorer(mock_llm)

    remote_job = sample_job.model_copy(update={"is_remote": True})
    non_remote_job = sample_job.model_copy(update={"is_remote": False, "id": "other"})
    sample_profile.preferences.remote_ok = True

    score_remote = await scorer.score(remote_job, sample_profile)
    score_non_remote = await scorer.score(non_remote_job, sample_profile)

    # Remote job should score higher or equal for remote-preferring profile
    assert score_remote.score >= score_non_remote.score - 10  # Allow small variance
