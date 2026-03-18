from __future__ import annotations
import logging
from crewai import Crew, Task, Process
from autopilotai.schemas import JobSearchFilter, UserProfile
from .planner import create_planner_agent
from .scraper import create_scraper_agent
from .applier import create_apply_agent
from .qa import create_qa_agent
from .memory_agent import create_memory_agent
from .optimizer import create_optimizer_agent

logger = logging.getLogger(__name__)


class AutopilotCrew:
    def __init__(self, service_registry):
        self.registry = service_registry
        self._setup_agents()
        self._setup_tasks()

    def _setup_agents(self) -> None:
        r = self.registry
        llm = r.llm
        verbose = r.settings.log_level == "DEBUG"

        self.scraper_agent = create_scraper_agent(
            tools=[r.tools["open_job"], r.tools["detect_fields"], r.tools["check_duplicate"]],
            llm=llm,
            verbose=verbose,
        )
        self.planner_agent = create_planner_agent(
            tools=[r.tools["score_job"], r.tools["check_duplicate"], r.tools["save_job_history"]],
            llm=llm,
            verbose=verbose,
        )
        self.qa_agent = create_qa_agent(
            tools=[r.tools["generate_answer"], r.tools["improve_answer"], r.tools["save_answer"], r.tools["get_answer"]],
            llm=llm,
            verbose=verbose,
        )
        self.memory_agent = create_memory_agent(
            tools=[r.tools["save_pattern"], r.tools["get_pattern"], r.tools["save_answer"],
                   r.tools["get_answer"], r.tools["save_job_history"]],
            llm=llm,
            verbose=verbose,
        )
        self.apply_agent = create_apply_agent(
            tools=[
                r.tools["open_job"], r.tools["detect_fields"], r.tools["fill_form"],
                r.tools["upload_resume"], r.tools["click_next"], r.tools["submit_application"],
                r.tools["detect_action"], r.tools["human_delay"], r.tools["scroll_page"],
                r.tools["take_screenshot"], r.tools["ask_user"],
            ],
            llm=llm,
            verbose=verbose,
        )
        self.optimizer_agent = create_optimizer_agent(
            tools=[r.tools["improve_answer"], r.tools["generate_resume"], r.tools["score_job"]],
            llm=llm,
            verbose=verbose,
        )

    def _setup_tasks(self) -> None:
        self.search_task = Task(
            description=(
                "Search for jobs matching the user's profile using configured platforms. "
                "Extract job title, company, URL, and description for each listing. "
                "Avoid duplicate applications. Return a list of jobs found."
            ),
            expected_output="A list of job opportunities with their details",
            agent=self.scraper_agent,
        )

        self.score_task = Task(
            description=(
                "Score and prioritize the discovered jobs based on relevance to the user's profile. "
                "Only select jobs with score >= threshold for application."
            ),
            expected_output="A prioritized list of jobs above the score threshold",
            agent=self.planner_agent,
            context=[self.search_task],
        )

        self.apply_task = Task(
            description=(
                "Apply to the top-scoring jobs by opening each job page, "
                "detecting form fields, filling them with appropriate values, "
                "and submitting the application. Handle multi-step forms."
            ),
            expected_output="Application status (success/failure) for each job",
            agent=self.apply_agent,
            context=[self.score_task],
        )

        self.memory_task = Task(
            description=(
                "Store all application results, patterns, and outcomes in the database. "
                "Update answer scores based on application success/failure."
            ),
            expected_output="Confirmation that all data has been stored",
            agent=self.memory_agent,
            context=[self.apply_task],
        )

    def create_crew(self) -> Crew:
        return Crew(
            agents=[
                self.scraper_agent,
                self.planner_agent,
                self.apply_agent,
                self.memory_agent,
            ],
            tasks=[
                self.search_task,
                self.score_task,
                self.apply_task,
                self.memory_task,
            ],
            process=Process.sequential,
            verbose=False,
        )

    def run(self, inputs: dict | None = None) -> str:
        crew = self.create_crew()
        return crew.kickoff(inputs=inputs or {})
