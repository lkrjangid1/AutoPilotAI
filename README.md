# AutoPilotAI

**Local Autonomous Multi-Agent Job Search, Matching, and Application System**

AutoPilotAI autonomously searches job platforms, scores listings with AI, fills multi-step application forms, and learns from every interaction — all running locally on your machine.

---

## Architecture

```
CLI (typer + rich)
      ↓
Agents (CrewAI) — Planner, Scraper, Apply, QA, Memory, Optimizer
      ↓
Tool Layer (execution boundary)
      ↓
Core Engines — Browser (Playwright), LLM (Ollama), Field Mapper, Job Scorer, Answer Engine
      ↓
Storage — SQLite + encrypted JSON (local)
```

---

## Quick Start

### 1. Prerequisites

- Python 3.11+
- [Ollama](https://ollama.ai) running locally
- Playwright browsers

```bash
# Install Ollama and pull models
ollama pull llama3
ollama pull nomic-embed-text

# Install Python dependencies
pip install -e ".[dev]"

# Install Playwright browsers
playwright install chromium
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your preferences
```

### 3. Setup Profile

```bash
autopilotai setup
```

### 4. Log In to Job Platforms

```bash
autopilotai login linkedin
# Browser opens → log in manually → press Enter
```

### 5. Start Applying

```bash
# Search + apply (smart mode)
autopilotai apply --role "Python Developer" --location "Remote"

# Dry run (search only)
autopilotai apply --role "Backend Engineer" --dry-run

# View stats
autopilotai status

# Live dashboard
autopilotai dashboard
```

---

## Configuration (.env)

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `ollama` | `ollama`, `claude`, or `openai` |
| `OLLAMA_MODEL` | `llama3` | Ollama model name |
| `SCORE_THRESHOLD` | `70` | Min score (0-100) to apply |
| `MAX_WORKERS` | `3` | Concurrent application workers |
| `STEALTH_MODE` | `balanced` | `fast`, `balanced`, or `safe` |
| `STRATEGY_MODE` | `smart` | `aggressive`, `smart`, or `custom` |

---

## Plugin Development

Add a new job platform by creating `src/autopilotai/plugins/yourplatform.py`:

```python
from autopilotai.plugins.base import BaseJobPlugin
from autopilotai.schemas import Job, JobSearchFilter

class YourPlatformPlugin(BaseJobPlugin):
    name = "YourPlatform"
    domain = "yourplatform.com"

    async def search_jobs(self, filters: JobSearchFilter, page) -> list[Job]:
        # Navigate and scrape jobs
        ...

    async def open_job(self, job: Job, page) -> bool:
        # Navigate to apply page
        ...
```

The plugin is auto-discovered on startup.

---

## Testing

```bash
# Unit tests
pytest tests/unit/ -v

# All tests
pytest tests/ -v
```

---

## Features

- **Multi-Agent**: CrewAI orchestration (Planner, Scraper, Apply, QA, Memory, Optimizer)
- **AI-Powered**: Ollama (default), Claude, or OpenAI for field mapping, scoring, answers
- **Human Simulation**: Random delays, typing patterns, mouse movement
- **Adaptive Memory**: Learns selectors, answers, and strategies over time
- **Fault Tolerant**: State machine with retry and recovery
- **Concurrent**: 3-5 parallel application workers
- **Secure**: Encrypted profile and session storage
- **CLI Dashboard**: Real-time stats via Rich

---

## Security

- Profile and cookies are encrypted at rest (Fernet)
- API keys stored in `.env` only
- No data sent to external services (Ollama runs locally)
