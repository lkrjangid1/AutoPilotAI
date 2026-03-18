from crewai import Agent
from autopilotai.llm.base import BaseLLM


def create_agent(
    role: str,
    goal: str,
    backstory: str,
    tools: list,
    llm: BaseLLM,
    verbose: bool = False,
    max_iter: int = 15,
    allow_delegation: bool = False,
) -> Agent:
    from crewai import LLM
    # Wrap our BaseLLM in a way CrewAI can use
    # CrewAI accepts LangChain-compatible LLMs or its own LLM wrapper
    # We use Ollama via CrewAI's built-in LLM class
    from autopilotai.config import get_settings
    settings = get_settings()

    crewai_llm = LLM(
        model=f"ollama/{settings.ollama_model}",
        base_url=settings.ollama_base_url,
    )

    return Agent(
        role=role,
        goal=goal,
        backstory=backstory,
        tools=tools,
        llm=crewai_llm,
        verbose=verbose,
        max_iter=max_iter,
        allow_delegation=allow_delegation,
    )
