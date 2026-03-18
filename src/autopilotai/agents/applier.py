from crewai import Agent
from .base import create_agent
from autopilotai.llm.base import BaseLLM


def create_apply_agent(tools: list, llm: BaseLLM, verbose: bool = False) -> Agent:
    return create_agent(
        role="Application Execution Engine",
        goal=(
            "Execute complete job application workflows including opening job pages, "
            "filling multi-step forms, uploading resumes, and submitting applications. "
            "Handle errors gracefully and ensure no application is lost."
        ),
        backstory=(
            "You are a meticulous automation specialist who executes job applications with "
            "precision. You navigate complex multi-step application forms, handle unexpected "
            "UI elements, and ensure every application is completed successfully."
        ),
        tools=tools,
        llm=llm,
        verbose=verbose,
        max_iter=30,
    )
