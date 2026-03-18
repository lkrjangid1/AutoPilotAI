import pytest
from autopilotai.schemas import (
    UserProfile, Skill, Experience, JobPreferences,
    Job, JobScore, ApplicationState, FormField,
    AnswerRequest, CachedAnswer,
)
from autopilotai.config.constants import ApplicationStatus, ApplicationFlowState


def test_user_profile_skill_names(sample_profile):
    assert "python" in sample_profile.skill_names
    assert "fastapi" in sample_profile.skill_names


def test_user_profile_total_experience(sample_profile):
    assert sample_profile.total_experience_years > 0


def test_user_profile_summary_text(sample_profile):
    text = sample_profile.to_summary_text()
    assert "Jane Doe" in text
    assert "Python" in text


def test_job_score_above_threshold(sample_job):
    score = JobScore(job_id=sample_job.id, score=85.0, reasoning="Good match")
    assert score.is_above_threshold


def test_job_score_below_threshold(sample_job):
    score = JobScore(job_id=sample_job.id, score=40.0, reasoning="Poor match")
    assert not score.is_above_threshold


def test_application_state_advance_step():
    state = ApplicationState(job_id="test", platform="linkedin")
    state.advance_step()
    assert state.current_step == 1
    assert 0 in state.steps_completed


def test_application_state_mark_complete():
    state = ApplicationState(job_id="test", platform="linkedin")
    state.mark_complete()
    assert state.status == ApplicationStatus.COMPLETED
    assert state.flow_state == ApplicationFlowState.COMPLETE
    assert state.completed_at is not None


def test_application_state_mark_failed():
    state = ApplicationState(job_id="test", platform="linkedin")
    state.mark_failed("test error")
    assert state.status == ApplicationStatus.FAILED
    assert state.notes == "test error"


def test_cached_answer_update_score():
    answer = CachedAnswer(
        question_hash="abc123",
        normalized_question="test question",
        answer="test answer",
    )
    initial_score = answer.success_score
    answer.update_score(True)
    assert answer.success_score > initial_score
    answer.update_score(False)
    answer.update_score(False)
    assert answer.usage_count == 3
