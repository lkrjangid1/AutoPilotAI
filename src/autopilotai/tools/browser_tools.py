import json
import logging
from typing import TYPE_CHECKING
from .base import AutopilotTool

if TYPE_CHECKING:
    from autopilotai.browser import BrowserEngine, Humanizer
    from autopilotai.engines import FieldMapper, ApplicationFlowEngine

logger = logging.getLogger(__name__)


class OpenJobTool(AutopilotTool):
    name: str = "open_job"
    description: str = "Open a job posting URL in the browser and return page summary"
    browser_engine: object = None
    context_id: str = "default"

    async def _async_run(self, url: str, context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        from autopilotai.browser.dom_utils import get_page_text, wait_for_navigation
        await wait_for_navigation(page)
        text = await get_page_text(page)
        return f"Opened {url}. Page content (excerpt): {text[:500]}"


class DetectFieldsTool(AutopilotTool):
    name: str = "detect_fields"
    description: str = "Detect and return all visible form fields on the current page"
    browser_engine: object = None
    context_id: str = "default"

    async def _async_run(self, context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        from autopilotai.browser.dom_utils import get_visible_fields
        fields = await get_visible_fields(page)
        fields_data = [{"label": f.label, "type": f.html_type, "selector": f.selector, "required": f.required}
                       for f in fields]
        return json.dumps(fields_data)


class FillFormTool(AutopilotTool):
    name: str = "fill_form"
    description: str = "Fill form fields with provided values"
    browser_engine: object = None
    humanizer: object = None
    context_id: str = "default"

    async def _async_run(self, fields: list[dict], context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        humanizer = self.humanizer
        results = []
        for f in fields:
            try:
                selector = f.get("selector", "")
                value = f.get("value", "")
                html_type = f.get("html_type", "input")
                if not selector or not value:
                    continue
                if html_type == "select":
                    await page.select_option(selector, label=str(value))
                elif html_type == "file":
                    await page.set_input_files(selector, value)
                elif html_type == "checkbox":
                    if not await page.is_checked(selector):
                        await humanizer.human_click(page, selector)
                else:
                    await humanizer.human_type(page, selector, str(value))
                results.append(f"Filled: {f.get('label', selector)}")
            except Exception as e:
                results.append(f"Failed: {f.get('label', '')}: {e}")
        return "\n".join(results)


class UploadResumeTool(AutopilotTool):
    name: str = "upload_resume"
    description: str = "Upload resume file to a file input field"
    browser_engine: object = None
    context_id: str = "default"

    async def _async_run(self, file_path: str, selector: str = "", context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        if not selector:
            selector = "input[type='file']"
        try:
            await page.set_input_files(selector, file_path)
            return f"Resume uploaded: {file_path}"
        except Exception as e:
            return f"Upload failed: {e}"


class ClickNextTool(AutopilotTool):
    name: str = "click_next"
    description: str = "Click the Next/Continue button on the current form page"
    browser_engine: object = None
    humanizer: object = None
    context_id: str = "default"

    async def _async_run(self, context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        from autopilotai.browser.dom_utils import find_button, wait_for_navigation
        from autopilotai.config.constants import NEXT_BUTTON_PATTERNS
        btn = await find_button(page, NEXT_BUTTON_PATTERNS)
        if btn:
            await self.humanizer.human_click(page, btn)
            await wait_for_navigation(page)
            return "Clicked next button"
        return "No next button found"


class SubmitApplicationTool(AutopilotTool):
    name: str = "submit_application"
    description: str = "Submit the job application form"
    browser_engine: object = None
    humanizer: object = None
    context_id: str = "default"

    async def _async_run(self, context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        from autopilotai.browser.dom_utils import find_button, check_confirmation, wait_for_navigation
        from autopilotai.config.constants import SUBMIT_BUTTON_PATTERNS
        btn = await find_button(page, SUBMIT_BUTTON_PATTERNS)
        if btn:
            await self.humanizer.pre_submit_pause()
            await self.humanizer.human_click(page, btn)
            await wait_for_navigation(page)
            if await check_confirmation(page):
                return "Application submitted successfully"
            return "Submitted but no confirmation detected"
        return "No submit button found"


class DetectActionTool(AutopilotTool):
    name: str = "detect_action"
    description: str = "Detect whether the current page has a Next or Submit button"
    browser_engine: object = None
    context_id: str = "default"

    async def _async_run(self, context_id: str = "default") -> str:
        engine = self.browser_engine
        page = await engine.get_page(context_id)
        from autopilotai.browser.dom_utils import find_button, check_confirmation
        from autopilotai.config.constants import SUBMIT_BUTTON_PATTERNS, NEXT_BUTTON_PATTERNS
        if await check_confirmation(page):
            return "complete"
        if await find_button(page, SUBMIT_BUTTON_PATTERNS):
            return "submit"
        if await find_button(page, NEXT_BUTTON_PATTERNS):
            return "next"
        return "unknown"
