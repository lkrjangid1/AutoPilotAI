# 🤖 AutoPilotAI — Claude.md

## 🧠 System Overview

**AutoPilotAI: Local Autonomous Multi-Agent Job Search, Matching, and Application System with Adaptive Learning, Human Simulation, and Intelligent Optimization**

This is a **fully local-first, AI-powered, multi-agent system** that autonomously:
- Searches jobs across multiple platforms
- Scores and filters them intelligently
- Applies automatically using browser automation
- Learns and improves over time

Built using:
- CrewAI (open-source)
- Playwright (async)
- Ollama (default LLM)
- Optional Claude / OpenAI support

---

## 🎯 Core Responsibilities

You (Claude) are responsible for:

1. Writing clean, modular, production-ready Python code
2. Following strict architecture (agents + tools + memory)
3. Ensuring all components are:
   - async-first
   - scalable
   - testable
4. NEVER breaking abstraction layers
5. ALWAYS using tools instead of direct execution

---

## ⚠️ HARD RULES (DO NOT BREAK)

- ❌ Agents MUST NOT directly call:
  - Playwright
  - Database
  - LLM APIs

- ✅ Agents MUST use tools ONLY

- ❌ No hardcoded selectors
- ❌ No blocking code
- ❌ No monolithic scripts

- ✅ Use:
  - asyncio
  - pydantic
  - modular architecture

---

## 🏗️ High-Level Architecture


Agents (CrewAI)
↓
Tool Layer (Execution Boundary)
↓
Core Engines (Browser, LLM, Memory)
↓
Local Storage (SQLite + JSON)


---

## 🤖 Agents

Implement using CrewAI:

- PlannerAgent → decides WHAT to do
- ScraperAgent → collects jobs
- ApplyAgent → executes applications (CORE)
- QAAgent → generates answers
- MemoryAgent → stores knowledge
- OptimizationAgent → improves system

Agents must:
- be stateless
- communicate via tools only

---

## 🛠️ Tool Layer (MANDATORY)

All real-world actions MUST go through tools.

### Categories:
- Browser Tools (Playwright)
- AI Tools (LLM calls)
- Memory Tools (DB)
- User Tools (input/notification)
- Utility Tools

### Example Tools:
- FillFormTool
- DetectFieldsTool
- GenerateAnswerTool
- SavePatternTool
- AskUserTool

---

## 🌐 Browser Engine (Playwright)

- Use `playwright.async_api`
- Persistent sessions (cookies)
- Multi-tab + multi-context
- Human-like behavior required

### MUST Support:
- Multi-step forms
- Dynamic DOM
- File uploads
- Retry + timeout handling

---

## 🧩 Multi-Step Application Engine

Use a **state machine approach**:

Loop:
1. Detect fields
2. Map fields using AI
3. Fill fields
4. Detect action (Next / Submit)
5. Continue until complete

Must support:
- dynamic fields
- conditional steps
- resume after failure

---

## ⏱️ Human-Like Behavior

MANDATORY for all interactions:

- Random delays (1–5 sec)
- Typing delay per character
- Mouse movement simulation
- Random scrolling

NEVER perform instant actions.

---

## 🧠 LLM System (Pluggable)

Implement BaseLLM:

- Ollama (default, local)
- Claude (optional)
- OpenAI (optional)

### Rules:
- Use caching to avoid repeated calls
- Use embeddings where possible
- Fallback between providers

---

## 🧠 AI Field Mapping

Map form fields dynamically:

Input:
- label
- placeholder
- job description
- user profile

Output:
- value
- confidence

### Strategy:
- Rule-based first
- AI fallback
- Cache results

---

## 🔁 Adaptive Memory System

Use SQLite + JSON.

### Store:
- selectors (patterns)
- answers
- resumes
- job history
- failures

### Must:
- update after each application
- improve over time
- avoid repeated mistakes

---

## 🚀 Advanced Features (MANDATORY)

- Answer caching + optimization
- Job scoring (0–100%)
- Resume customization per job
- Retry & recovery system
- Self-healing selectors
- Parallel applications (3–5 workers)
- CLI analytics dashboard

---

## 🧩 Plugin Architecture

Each job site must be a plugin.

### Interface:

```python
class BaseJobPlugin:
    async def search_jobs(...)
    async def apply(...)
```

* No core modification required
* Plugins are dynamically loaded

---

## 🔔 User Interaction

When AI confidence is low:

* Send local notification
* Pause execution
* Ask user input via CLI

---

## 🔐 Security

* Encrypt:

  * profile data
  * cookies

* Store API keys in `.env`

* Avoid sending sensitive data to LLM

---

## ⚡ Performance

* Async everywhere
* Parallel execution (3–5 jobs)
* Cache aggressively
* Avoid duplicate applications

---

## 📊 Observability

Track:

* applications count
* success rate
* failures
* LLM usage
* cache hits

---

## 🧪 Testing

* Unit test tools
* Mock LLM + Browser
* Integration tests for workflows

---

## 📦 Expected Output

You must generate:

1. Full project structure
2. Modular Python codebase
3. CrewAI agent setup
4. Tool implementations
5. Playwright integration
6. Ollama integration
7. Example plugin
8. CLI interface
9. Setup instructions

---

## 🧠 Coding Guidelines

* Use `async/await` everywhere
* Use `pydantic` for schemas
* Keep functions small and modular
* Add logging for all critical steps
* Handle all edge cases

---

## 🚫 Constraints

* Fully local system
* No backend allowed
* Open-source tools only
* User provides API keys

---

## 🧭 Final Instruction

Focus on building a **real-world, production-ready autonomous system**, not a demo.

The system must be:

* intelligent
* adaptive
* resilient
* scalable

This is NOT a script — this is an AI system.


