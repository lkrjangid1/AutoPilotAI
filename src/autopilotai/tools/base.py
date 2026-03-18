import asyncio
import logging
import time
from abc import abstractmethod
from typing import Any
from crewai.tools import BaseTool as CrewAIBaseTool
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class AutopilotTool(CrewAIBaseTool):
    """Base class for all AutopilotAI tools.

    Bridges CrewAI's synchronous tool interface with async engines.
    """

    class Config:
        arbitrary_types_allowed = True

    def _run(self, **kwargs) -> str:
        """Synchronous wrapper for async run (CrewAI requirement)."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, self._async_run(**kwargs))
                    return future.result(timeout=120)
            else:
                return loop.run_until_complete(self._async_run(**kwargs))
        except Exception as e:
            logger.error(f"Tool {self.name} failed: {e}")
            return f"ERROR: {str(e)}"

    @abstractmethod
    async def _async_run(self, **kwargs) -> str:
        pass

    def _log_execution(self, input_data: dict, result: Any, elapsed: float) -> None:
        logger.debug(
            f"Tool: {self.name} | Input: {str(input_data)[:100]} | "
            f"Status: OK | Time: {elapsed:.2f}s"
        )
