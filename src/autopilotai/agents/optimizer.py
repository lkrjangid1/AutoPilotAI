from crewai import Agent
from .base import create_agent
from autopilotai.llm.base import BaseLLM


def create_optimizer_agent(tools: list, llm: BaseLLM, verbose: bool = False) -> Agent:
    return create_agent(
        role="System Optimizer",
        goal=(
            "Analyze application outcomes, identify failure patterns, improve answer quality, "
            "optimize resume variants, and adjust scoring weights to maximize application success rate."
        ),
        backstory=(
            "You are a data-driven performance analyst who continuously improves the system's "
            "effectiveness. You analyze patterns in successful and failed applications and make "
            "strategic adjustments to improve outcomes."
        ),
        tools=tools,
        llm=llm,
        verbose=verbose,
        max_iter=10,
    )
