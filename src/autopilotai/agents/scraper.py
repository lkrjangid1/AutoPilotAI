from crewai import Agent
from .base import create_agent
from autopilotai.llm.base import BaseLLM


def create_scraper_agent(tools: list, llm: BaseLLM, verbose: bool = False) -> Agent:
    return create_agent(
        role="Job Discovery Specialist",
        goal=(
            "Search multiple job platforms to find relevant job listings matching the user's "
            "profile and preferences. Extract complete job details and normalize data."
        ),
        backstory=(
            "You are an expert web researcher specializing in job market data collection. "
            "You know how to navigate job platforms efficiently and extract the most relevant "
            "information for job seekers."
        ),
        tools=tools,
        llm=llm,
        verbose=verbose,
        max_iter=20,
    )
