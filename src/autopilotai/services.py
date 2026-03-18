import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_instance: Optional["ServiceRegistry"] = None


class ServiceRegistry:
    """Central dependency injection container. Initialize once at startup."""

    def __init__(self):
        self.settings = None
        self.db = None
        self.job_repo = None
        self.answer_repo = None
        self.pattern_repo = None
        self.app_repo = None
        self.profile_repo = None
        self.analytics_repo = None
        self.encryption = None
        self.llm = None
        self.llm_cache = None
        self.browser_engine = None
        self.session_manager = None
        self.humanizer = None
        self.field_mapper = None
        self.job_scorer = None
        self.answer_engine = None
        self.flow_engine = None
        self.resume_generator = None
        self.retry_engine = None
        self.pattern_learner = None
        self.worker_pool = None
        self.plugin_loader = None
        self.tools: dict = {}
        self.dashboard = None
        self.crew = None

    @classmethod
    def instance(cls) -> "ServiceRegistry":
        global _instance
        if _instance is None:
            raise RuntimeError("ServiceRegistry not initialized. Call initialize() first.")
        return _instance

    async def initialize(self) -> None:
        global _instance
        _instance = self

        # Phase 1: Config
        from autopilotai.config import get_settings
        self.settings = get_settings()
        self.settings.ensure_dirs()

        # Phase 2: Security
        from autopilotai.security import get_encryption_manager
        self.encryption = get_encryption_manager(self.settings.encryption_key)

        # Phase 3: Database
        from autopilotai.db import init_database, run_migrations
        from autopilotai.db.repositories import (
            JobRepository, AnswerRepository, PatternRepository,
            ApplicationRepository, ProfileRepository, AnalyticsRepository,
        )
        self.db = await init_database(self.settings.db_path)
        await run_migrations(self.db)
        self.job_repo = JobRepository(self.db)
        self.answer_repo = AnswerRepository(self.db)
        self.pattern_repo = PatternRepository(self.db)
        self.app_repo = ApplicationRepository(self.db)
        self.profile_repo = ProfileRepository(self.db)
        self.analytics_repo = AnalyticsRepository(self.db)
        logger.info("Database initialized")

        # Phase 4: LLM
        from autopilotai.llm import create_llm_from_settings, LLMCache
        self.llm = create_llm_from_settings()
        self.llm_cache = LLMCache(self.db)
        logger.info(f"LLM initialized: {self.settings.llm_provider}")

        # Phase 5: Browser
        from autopilotai.browser import BrowserEngine, Humanizer, SessionManager
        self.browser_engine = BrowserEngine(headless=False)
        await self.browser_engine.start()
        self.session_manager = SessionManager(self.settings.cookies_dir, self.encryption)
        self.humanizer = Humanizer(self.settings.stealth_mode)
        logger.info("Browser engine started")

        # Phase 6: Engines
        from autopilotai.engines import (
            FieldMapper, JobScorer, AnswerEngine,
            ApplicationFlowEngine, ResumeGenerator,
            RetryEngine, PatternLearner, ApplicationWorkerPool,
        )
        self.field_mapper = FieldMapper(self.llm)
        self.job_scorer = JobScorer(self.llm)
        self.answer_engine = AnswerEngine(
            self.llm,
            self.answer_repo,
            self.settings.similarity_threshold,
        )
        self.flow_engine = ApplicationFlowEngine(
            self.field_mapper,
            self.humanizer,
            self.settings.screenshots_dir,
        )
        self.resume_generator = ResumeGenerator(self.llm, self.settings.resumes_dir)
        self.retry_engine = RetryEngine(self.settings.max_retries)
        self.pattern_learner = PatternLearner(self.llm, self.pattern_repo)
        self.worker_pool = ApplicationWorkerPool(self.settings.max_workers)
        logger.info("Engines initialized")

        # Phase 7: Tools
        self._init_tools()
        logger.info(f"Tools initialized: {len(self.tools)}")

        # Phase 8: Plugins
        from autopilotai.plugins import PluginLoader
        self.plugin_loader = PluginLoader()
        logger.info(f"Plugins loaded: {self.plugin_loader.list()}")

        # Phase 9: Dashboard
        from autopilotai.dashboard import Dashboard
        self.dashboard = Dashboard(self.analytics_repo)

        logger.info("ServiceRegistry initialization complete")

    def _init_tools(self) -> None:
        from autopilotai.tools.browser_tools import (
            OpenJobTool, DetectFieldsTool, FillFormTool,
            UploadResumeTool, ClickNextTool, SubmitApplicationTool, DetectActionTool,
        )
        from autopilotai.tools.ai_tools import (
            GenerateAnswerTool, ScoreJobTool, GenerateResumeTool, ImproveAnswerTool,
        )
        from autopilotai.tools.memory_tools import (
            SavePatternTool, GetPatternTool, SaveAnswerTool,
            GetAnswerTool, SaveJobHistoryTool, CheckDuplicateTool,
        )
        from autopilotai.tools.user_tools import AskUserTool, NotifyUserTool
        from autopilotai.tools.utility_tools import HumanDelayTool, ScrollTool, ScreenshotTool, RetryTool

        self.tools = {
            "open_job": OpenJobTool(browser_engine=self.browser_engine),
            "detect_fields": DetectFieldsTool(browser_engine=self.browser_engine),
            "fill_form": FillFormTool(browser_engine=self.browser_engine, humanizer=self.humanizer),
            "upload_resume": UploadResumeTool(browser_engine=self.browser_engine),
            "click_next": ClickNextTool(browser_engine=self.browser_engine, humanizer=self.humanizer),
            "submit_application": SubmitApplicationTool(browser_engine=self.browser_engine, humanizer=self.humanizer),
            "detect_action": DetectActionTool(browser_engine=self.browser_engine),
            "generate_answer": GenerateAnswerTool(answer_engine=self.answer_engine),
            "score_job": ScoreJobTool(job_scorer=self.job_scorer),
            "generate_resume": GenerateResumeTool(resume_generator=self.resume_generator),
            "improve_answer": ImproveAnswerTool(llm=self.llm),
            "save_pattern": SavePatternTool(pattern_repo=self.pattern_repo),
            "get_pattern": GetPatternTool(pattern_repo=self.pattern_repo),
            "save_answer": SaveAnswerTool(answer_repo=self.answer_repo),
            "get_answer": GetAnswerTool(answer_repo=self.answer_repo),
            "save_job_history": SaveJobHistoryTool(job_repo=self.job_repo, app_repo=self.app_repo),
            "check_duplicate": CheckDuplicateTool(job_repo=self.job_repo),
            "ask_user": AskUserTool(),
            "notify_user": NotifyUserTool(),
            "human_delay": HumanDelayTool(humanizer=self.humanizer),
            "scroll_page": ScrollTool(browser_engine=self.browser_engine, humanizer=self.humanizer),
            "take_screenshot": ScreenshotTool(
                browser_engine=self.browser_engine,
                screenshots_dir=str(self.settings.screenshots_dir),
            ),
            "retry_application": RetryTool(retry_engine=self.retry_engine),
        }

    async def shutdown(self) -> None:
        if self.browser_engine:
            await self.browser_engine.close()
        if self.db:
            await self.db.close()
        logger.info("ServiceRegistry shutdown complete")
