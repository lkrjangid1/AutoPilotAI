from __future__ import annotations
import logging
from pathlib import Path
from autopilotai.schemas import FormField
from autopilotai.config.constants import FieldType

logger = logging.getLogger(__name__)

FIELD_EXTRACTION_SCRIPT = """
() => {
    const fields = [];
    const inputs = document.querySelectorAll('input:not([type="hidden"]):not([type="submit"]):not([type="button"]), textarea, select');
    inputs.forEach((el, idx) => {
        const label = (
            document.querySelector(`label[for="${el.id}"]`)?.textContent ||
            el.closest('label')?.textContent ||
            el.getAttribute('aria-label') ||
            el.getAttribute('placeholder') ||
            el.getAttribute('name') ||
            ''
        ).trim().replace(/\\s+/g, ' ');

        const options = [];
        if (el.tagName === 'SELECT') {
            el.querySelectorAll('option').forEach(opt => {
                if (opt.value) options.push(opt.text);
            });
        }

        let selector = '';
        if (el.id) selector = `#${el.id}`;
        else if (el.name) selector = `[name="${el.name}"]`;
        else selector = `${el.tagName.toLowerCase()}:nth-of-type(${idx + 1})`;

        fields.push({
            label: label,
            html_type: el.tagName.toLowerCase(),
            type: el.getAttribute('type') || el.tagName.toLowerCase(),
            placeholder: el.getAttribute('placeholder') || '',
            name: el.getAttribute('name') || '',
            required: el.required,
            options: options,
            selector: selector,
            visible: el.offsetParent !== null
        });
    });
    return fields.filter(f => f.visible);
}
"""

CONFIRMATION_CHECK_SCRIPT = """
() => {
    const text = document.body.innerText.toLowerCase();
    const patterns = [
        'application submitted',
        'thank you for applying',
        'successfully applied',
        'application received',
        "we'll be in touch",
        'application complete',
        'you have applied',
    ];
    return patterns.some(p => text.includes(p));
}
"""


async def get_visible_fields(page) -> list[FormField]:
    try:
        raw_fields = await page.evaluate(FIELD_EXTRACTION_SCRIPT)
        fields = []
        for f in raw_fields:
            field = FormField(
                name=f.get("name", ""),
                label=f.get("label", ""),
                html_type=f.get("html_type", "input"),
                placeholder=f.get("placeholder", ""),
                required=f.get("required", False),
                options=f.get("options", []),
                selector=f.get("selector", ""),
            )
            fields.append(field)
        return fields
    except Exception as e:
        logger.error(f"Field extraction error: {e}")
        return []


async def get_page_text(page) -> str:
    try:
        return await page.evaluate("() => document.body.innerText")
    except Exception:
        return ""


async def get_page_html(page) -> str:
    try:
        return await page.content()
    except Exception:
        return ""


async def take_screenshot(page, path: str | Path) -> None:
    try:
        await page.screenshot(path=str(path), full_page=False)
    except Exception as e:
        logger.warning(f"Screenshot failed: {e}")


async def check_confirmation(page) -> bool:
    try:
        return await page.evaluate(CONFIRMATION_CHECK_SCRIPT)
    except Exception:
        return False


async def find_button(page, patterns: list[str]) -> str | None:
    for pattern in patterns:
        selectors = [
            f"button:has-text('{pattern}')",
            f"[type='submit']:has-text('{pattern}')",
            f"[role='button']:has-text('{pattern}')",
            f"a:has-text('{pattern}')",
        ]
        for sel in selectors:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    return sel
            except Exception:
                continue
    return None


async def wait_for_navigation(page, timeout: int = 10000) -> None:
    try:
        await page.wait_for_load_state("domcontentloaded", timeout=timeout)
    except Exception as e:
        logger.warning(f"Navigation wait timeout: {e}")


async def check_login_required(page) -> bool:
    url = page.url.lower()
    login_indicators = ["login", "signin", "sign-in", "auth", "session"]
    return any(indicator in url for indicator in login_indicators)
