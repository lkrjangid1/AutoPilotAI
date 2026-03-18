from crewai import Agent
from .base import create_agent
from autopilotai.llm.base import BaseLLM


def create_qa_agent(tools: list, llm: BaseLLM, verbose: bool = False) -> Agent:
    return create_agent(
        role="Answer Generation Specialist",
        goal=(
            "Generate high-quality, personalized answers for job application questions. "
            "Create compelling cover letters and improve answer quality over time using feedback."
        ),
        backstory=(
            "You are an expert technical writer and career counselor with 15+ years of experience "
            "crafting winning job applications. You understand what hiring managers look for and "
            "can articulate a candidate's value proposition compellingly."
        ),
        tools=tools,
        llm=llm,
        verbose=verbose,
        max_iter=15,
    )
