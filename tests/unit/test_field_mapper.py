import pytest
from autopilotai.engines.field_mapper import FieldMapper
from autopilotai.schemas import FormField
from autopilotai.config.constants import FieldType


@pytest.mark.asyncio
async def test_rule_based_email(mock_llm, sample_profile, sample_job):
    mapper = FieldMapper(mock_llm)
    field = FormField(label="Email Address", html_type="input", selector="#email")
    value, confidence = await mapper.map_field(field, sample_profile, sample_job)
    assert value == sample_profile.email
    assert confidence >= 0.9


@pytest.mark.asyncio
async def test_rule_based_name(mock_llm, sample_profile, sample_job):
    mapper = FieldMapper(mock_llm)
    field = FormField(label="Full Name", html_type="input", selector="#name")
    value, confidence = await mapper.map_field(field, sample_profile, sample_job)
    assert value == sample_profile.name
    assert confidence >= 0.9


@pytest.mark.asyncio
async def test_rule_based_phone(mock_llm, sample_profile, sample_job):
    mapper = FieldMapper(mock_llm)
    field = FormField(label="Phone Number", html_type="input", selector="#phone")
    value, confidence = await mapper.map_field(field, sample_profile, sample_job)
    assert value == sample_profile.phone


@pytest.mark.asyncio
async def test_unknown_field_calls_llm(mock_llm, sample_profile, sample_job):
    from pydantic import BaseModel
    from autopilotai.engines.field_mapper import FieldMappingResult

    mock_llm.generate_structured = pytest.AsyncMock(
        return_value=FieldMappingResult(field_type="salary", value="$130,000", confidence=0.8)
    )
    mapper = FieldMapper(mock_llm)
    field = FormField(label="Expected CTC in USD", html_type="input", selector="#ctc")
    value, confidence = await mapper.map_field(field, sample_profile, sample_job)
    assert value == "$130,000"
    assert confidence == 0.8
