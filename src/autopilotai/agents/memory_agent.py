from crewai import Agent
from .base import create_agent
from autopilotai.llm.base import BaseLLM


def create_memory_agent(tools: list, llm: BaseLLM, verbose: bool = False) -> Agent:
    return create_agent(
        role="Knowledge Manager",
        goal=(
            "Store, retrieve, and maintain all system knowledge including UI patterns, "
            "cached answers, application history, and failure logs. Ensure data consistency "
            "and enable fast retrieval for other agents."
        ),
        backstory=(
            "You are a meticulous data librarian who maintains the system's institutional memory. "
            "You ensure that learned patterns, successful answers, and application history are "
            "properly stored and accessible when needed."
        ),
        tools=tools,
        llm=llm,
        verbose=verbose,
        max_iter=10,
    )
