from __future__ import annotations
import asyncio
import logging
from datetime import datetime
from autopilotai.config.constants import (
    ApplicationFlowState,
    ApplicationStatus,
    ActionType,
    NEXT_BUTTON_PATTERNS,
    SUBMIT_BUTTON_PATTERNS,
    CONFIRMATION_PATTERNS,
    FailureType,
)
from autopilotai.schemas import ApplicationState, FormField, UserProfile, Job
from autopilotai.browser.dom_utils import (
    get_visible_fields,
    check_confirmation,
    find_button,
    wait_for_navigation,
    take_screenshot,
)
from autopilotai.browser.humanizer import Humanizer
from .field_mapper import FieldMapper

logger = logging.getLogger(__name__)

MAX_STEPS = 20


class ApplicationFlowEngine:
    def __init__(
        self,
        field_mapper: FieldMapper,
        humanizer: Humanizer,
        screenshots_dir=None,
    ):
        self.field_mapper = field_mapper
        self.humanizer = humanizer
        self.screenshots_dir = screenshots_dir

    async def run(
        self,
        page,
        job: Job,
        profile: UserProfile,
        state: ApplicationState,
        resume_path: str | None = None,
    ) -> ApplicationState:
        state.flow_state = ApplicationFlowState.LOAD_PAGE
        state.resume_path = resume_path or profile.resume_path
        step_count = 0

        while state.flow_state not in (ApplicationFlowState.COMPLETE, ApplicationFlowState.ERROR):
            if step_count >= MAX_STEPS:
                state.mark_failed("Max steps exceeded")
                break

            step_count += 1
            state.flow_state = await self._execute_step(page, job, profile, state)

        return state

    async def _execute_step(
        self,
        page,
        job: Job,
        profile: UserProfile,
        state: ApplicationState,
    ) -> ApplicationFlowState:
        current = state.flow_state

        try:
            if current == ApplicationFlowState.LOAD_PAGE:
                return await self._load_page(page, job, state)

            elif current == ApplicationFlowState.DETECT_FIELDS:
                return await self._detect_fields(page, state)

            elif current == ApplicationFlowState.MAP_FIELDS:
                return await self._map_fields(page, job, profile, state)

            elif current == ApplicationFlowState.FILL_FIELDS:
                return await self._fill_fields(page, state)

            elif current == ApplicationFlowState.VALIDATE:
                return await self._validate(page, state)

            elif current == ApplicationFlowState.DETECT_ACTION:
                return await self._detect_action(page, state)

            elif current == ApplicationFlowState.NEXT_STEP:
                return await self._click_next(page, state)

            elif current == ApplicationFlowState.SUBMIT:
                return await self._submit(page, state)

            else:
                state.add_error("unknown_state", "logic_error", f"Unknown state: {current}")
                return ApplicationFlowState.ERROR

        except Exception as e:
            logger.error(f"Step {current} failed: {e}")
            state.add_error(current.value, FailureType.UNKNOWN.value, str(e))
            if self.screenshots_dir:
                await take_screenshot(page, self.screenshots_dir / f"error_{state.job_id}.png")
            return ApplicationFlowState.ERROR

    async def _load_page(self, page, job: Job, state: ApplicationState) -> ApplicationFlowState:
        apply_url = job.apply_url or job.url
        await page.goto(apply_url, wait_until="domcontentloaded", timeout=30000)
        await self.humanizer.delay(2.0, 4.0)
        await self.humanizer.random_scroll(page)
        state.notes = f"Loaded: {apply_url}"
        return ApplicationFlowState.DETECT_FIELDS

    async def _detect_fields(self, page, state: ApplicationState) -> ApplicationFlowState:
        fields = await get_visible_fields(page)
        state.notes = f"Detected {len(fields)} fields"
        # Store fields in state for next step
        state._detected_fields = fields  # transient attribute
        if not fields:
            # Check if already on confirmation page
            if await check_confirmation(page):
                return ApplicationFlowState.COMPLETE
        return ApplicationFlowState.MAP_FIELDS

    async def _map_fields(self, page, job: Job, profile: UserProfile, state: ApplicationState) -> ApplicationFlowState:
        fields = getattr(state, "_detected_fields", [])
        mapped = []
        for field in fields:
            value, confidence = await self.field_mapper.map_field(field, profile, job)
            field.value = value
            field.confidence = confidence
            mapped.append(field)
        state._mapped_fields = mapped
        return ApplicationFlowState.FILL_FIELDS

    async def _fill_fields(self, page, state: ApplicationState) -> ApplicationFlowState:
        fields = getattr(state, "_mapped_fields", [])
        for field in fields:
            if not field.value or field.is_filled:
                continue
            try:
                await self._fill_single_field(page, field)
                field.is_filled = True
            except Exception as e:
                logger.warning(f"Failed to fill '{field.label}': {e}")
                state.add_error("fill_fields", "selector_failure", f"Field '{field.label}': {e}")
        state.advance_step()
        return ApplicationFlowState.VALIDATE

    async def _fill_single_field(self, page, field: FormField) -> None:
        if field.html_type == "file":
            if field.value:
                await page.set_input_files(field.selector, field.value)
        elif field.html_type == "select":
            if field.value:
                await self.humanizer.short_delay()
                await page.select_option(field.selector, label=field.value)
        elif field.html_type in ("input", "textarea"):
            await self.humanizer.human_type(page, field.selector, field.value)
        elif field.html_type == "checkbox":
            current = await page.is_checked(field.selector)
            if not current:
                await self.humanizer.human_click(page, field.selector)

    async def _validate(self, page, state: ApplicationState) -> ApplicationFlowState:
        # Check for visible errors on page
        error_text = await page.evaluate(
            "() => document.body.innerText.toLowerCase()"
        )
        error_indicators = ["required field", "please fill", "this field is required"]
        has_error = any(e in error_text for e in error_indicators)
        if has_error:
            logger.warning("Form validation errors detected")
        return ApplicationFlowState.DETECT_ACTION

    async def _detect_action(self, page, state: ApplicationState) -> ApplicationFlowState:
        # Check for submit button first
        submit_btn = await find_button(page, SUBMIT_BUTTON_PATTERNS)
        if submit_btn:
            state._action_selector = submit_btn
            return ApplicationFlowState.SUBMIT

        next_btn = await find_button(page, NEXT_BUTTON_PATTERNS)
        if next_btn:
            state._action_selector = next_btn
            return ApplicationFlowState.NEXT_STEP

        # Check if already complete
        if await check_confirmation(page):
            return ApplicationFlowState.COMPLETE

        logger.warning("No action button detected")
        state.add_error("detect_action", "unknown", "No Next/Submit button found")
        return ApplicationFlowState.ERROR

    async def _click_next(self, page, state: ApplicationState) -> ApplicationFlowState:
        selector = getattr(state, "_action_selector", None)
        if selector:
            await self.humanizer.human_click(page, selector)
        else:
            await page.keyboard.press("Tab")
        await wait_for_navigation(page)
        await self.humanizer.delay(2.0, 4.0)
        return ApplicationFlowState.DETECT_FIELDS

    async def _submit(self, page, state: ApplicationState) -> ApplicationFlowState:
        selector = getattr(state, "_action_selector", None)
        await self.humanizer.pre_submit_pause()
        if selector:
            await self.humanizer.human_click(page, selector)
        await wait_for_navigation(page)
        await self.humanizer.delay(2.0, 5.0)

        if await check_confirmation(page):
            state.mark_complete()
            return ApplicationFlowState.COMPLETE

        # May have navigated to another step
        return ApplicationFlowState.DETECT_FIELDS
