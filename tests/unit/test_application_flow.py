import pytest
from unittest.mock import AsyncMock, MagicMock
from autopilotai.engines.application_flow import ApplicationFlowEngine
from autopilotai.schemas import ApplicationState
from autopilotai.config.constants import ApplicationFlowState, ApplicationStatus


@pytest.fixture
def mock_field_mapper():
    mapper = AsyncMock()
    mapper.map_field = AsyncMock(return_value=("test value", 0.9))
    return mapper


@pytest.fixture
def mock_humanizer():
    h = AsyncMock()
    h.delay = AsyncMock()
    h.short_delay = AsyncMock()
    h.human_type = AsyncMock()
    h.human_click = AsyncMock()
    h.random_scroll = AsyncMock()
    h.pre_submit_pause = AsyncMock()
    return h


@pytest.mark.asyncio
async def test_application_state_starts_in_init(sample_job, sample_profile):
    state = ApplicationState(job_id=sample_job.id, platform="linkedin")
    assert state.flow_state == ApplicationFlowState.INIT
    assert state.status == ApplicationStatus.PENDING


def test_application_state_add_error():
    state = ApplicationState(job_id="test", platform="linkedin")
    state.add_error("fill_fields", "selector_failure", "Element not found")
    assert len(state.error_log) == 1
    assert state.error_log[0].step == "fill_fields"


def test_application_state_advance_step():
    state = ApplicationState(job_id="test", platform="linkedin")
    state.advance_step()
    state.advance_step()
    assert state.current_step == 2
    assert state.steps_completed == [0, 1]
