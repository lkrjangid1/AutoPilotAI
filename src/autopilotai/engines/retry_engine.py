import asyncio
import logging
from autopilotai.config.constants import FailureType, ApplicationFlowState
from autopilotai.schemas import ApplicationState

logger = logging.getLogger(__name__)


class RetryEngine:
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries

    def classify_failure(self, state: ApplicationState) -> FailureType:
        if not state.error_log:
            return FailureType.UNKNOWN
        last_error = state.error_log[-1]
        error_type = last_error.error_type.lower()

        if "captcha" in error_type or "captcha" in last_error.message.lower():
            return FailureType.CAPTCHA
        elif "selector" in error_type or "not found" in last_error.message.lower():
            return FailureType.SELECTOR_FAILURE
        elif "timeout" in error_type or "timeout" in last_error.message.lower():
            return FailureType.TIMEOUT
        elif "network" in error_type or "connection" in last_error.message.lower():
            return FailureType.NETWORK
        elif "login" in last_error.message.lower():
            return FailureType.LOGIN_REQUIRED
        return FailureType.UNKNOWN

    def can_retry(self, state: ApplicationState) -> bool:
        return state.retry_count < self.max_retries

    def get_retry_state(self, state: ApplicationState, failure_type: FailureType) -> ApplicationFlowState:
        if failure_type == FailureType.SELECTOR_FAILURE:
            # Go back to field detection
            return ApplicationFlowState.DETECT_FIELDS
        elif failure_type == FailureType.TIMEOUT:
            # Reload the page
            return ApplicationFlowState.LOAD_PAGE
        elif failure_type in (FailureType.CAPTCHA, FailureType.LOGIN_REQUIRED):
            # Requires human intervention
            return ApplicationFlowState.PAUSED
        else:
            # Retry from last step
            if state.current_step > 0:
                return ApplicationFlowState.DETECT_FIELDS
            return ApplicationFlowState.LOAD_PAGE

    async def backoff_delay(self, retry_count: int) -> None:
        delay = min(30, 2 ** retry_count)
        logger.info(f"Retry backoff: {delay}s (attempt {retry_count})")
        await asyncio.sleep(delay)
