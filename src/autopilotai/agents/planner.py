from crewai import Agent
from .base import create_agent
from autopilotai.llm.base import BaseLLM


def create_planner_agent(
    tools: list,
    llm: BaseLLM,
    verbose: bool = False,
) -> Agent:
    return create_agent(
        role="Job Application Strategist",
        goal=(
            "Analyze job listings, score them against the user profile, filter out low-quality matches, "
            "and create an optimized application queue sorted by relevance and success probability."
        ),
        backstory=(
            "You are an expert career coach and job search strategist with deep knowledge of ATS systems, "
            "job market trends, and candidate-job matching. You make data-driven decisions about which "
            "jobs are worth pursuing and in what order."
        ),
        tools=tools,
        llm=llm,
        verbose=verbose,
        max_iter=10,
    )
