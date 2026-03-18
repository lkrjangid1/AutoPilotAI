import asyncio
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_profile():
    from autopilotai.schemas import UserProfile, Skill, Experience, JobPreferences
    return UserProfile(
        name="Jane Doe",
        email="jane@example.com",
        phone="+1-555-0100",
        location="San Francisco, CA",
        summary="Senior Python developer with 5 years of experience",
        skills=[
            Skill(name="Python", level="expert", years=5),
            Skill(name="FastAPI", level="advanced", years=3),
            Skill(name="PostgreSQL", level="intermediate", years=3),
            Skill(name="Docker", level="intermediate", years=2),
        ],
        experiences=[
            Experience(
                company="Tech Corp",
                title="Senior Backend Engineer",
                start_date="2020-01",
                end_date="2024-01",
                bullets=["Built scalable APIs", "Led team of 3 engineers"],
            )
        ],
        preferences=JobPreferences(
            roles=["Backend Engineer", "Python Developer"],
            locations=["San Francisco", "Remote"],
            remote_ok=True,
            salary_min=120000,
        ),
        resume_path="/tmp/test_resume.pdf",
    )


@pytest.fixture
def sample_job():
    from autopilotai.schemas import Job
    from datetime import datetime
    return Job(
        id="test123",
        title="Senior Python Developer",
        company="Acme Inc",
        location="Remote",
        url="https://example.com/jobs/123",
        platform="linkedin",
        description="Looking for Python dev with FastAPI and PostgreSQL experience. 3+ years required.",
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        is_remote=True,
        salary_min=110000,
        salary_max=150000,
        scraped_at=datetime.utcnow(),
    )


@pytest.fixture
def mock_llm():
    llm = AsyncMock()
    llm.generate = AsyncMock(return_value="This is a mock LLM response.")
    llm.embed = AsyncMock(return_value=[0.1] * 768)
    llm.generate_structured = AsyncMock()
    return llm


@pytest.fixture
async def test_db(tmp_path):
    from autopilotai.db import init_database, run_migrations
    db = await init_database(tmp_path / "test.db")
    await run_migrations(db)
    yield db
    await db.close()


@pytest.fixture
def sample_form_fields():
    from autopilotai.schemas import FormField
    from autopilotai.config.constants import FieldType
    return [
        FormField(label="Full Name", html_type="input", required=True, selector="#name"),
        FormField(label="Email", html_type="input", required=True, selector="#email"),
        FormField(label="Phone", html_type="input", required=False, selector="#phone"),
        FormField(label="Cover Letter", html_type="textarea", required=False, selector="#cover"),
    ]
