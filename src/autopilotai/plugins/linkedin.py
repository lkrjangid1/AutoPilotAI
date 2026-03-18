from __future__ import annotations
import asyncio
import hashlib
import logging
from datetime import datetime
from urllib.parse import urlencode
from .base import BaseJobPlugin
from autopilotai.schemas import Job, JobSearchFilter, ApplicationState, UserProfile

logger = logging.getLogger(__name__)

LINKEDIN_SEARCH_URL = "https://www.linkedin.com/jobs/search"

# LinkedIn DOM changes frequently. This script tries selectors in priority order
# so at least one strategy works regardless of the current DOM version.
JOB_CARD_SCRIPT = """
() => {
    // Strategy 1: data-occludable-job-id has been stable since 2022
    let cards = Array.from(document.querySelectorAll('li[data-occludable-job-id]'));

    // Strategy 2: classic class-based list items
    if (cards.length === 0) {
        cards = Array.from(document.querySelectorAll(
            '.jobs-search-results__list-item, .job-card-container--clickable'
        ));
    }

    // Strategy 3: any li that contains a jobs/view link
    if (cards.length === 0) {
        cards = Array.from(document.querySelectorAll('li')).filter(
            li => li.querySelector('a[href*="/jobs/view/"]')
        );
    }

    return cards.map(card => {
        // ID from data attribute (most reliable)
        const jobId = card.getAttribute('data-occludable-job-id') ||
                      card.getAttribute('data-job-id') || '';

        // Title: try variants in priority order
        const titleEl =
            card.querySelector('.job-card-list__title--link') ||
            card.querySelector('a[class*="job-card-list__title"]') ||
            card.querySelector('.job-card-list__title') ||
            card.querySelector('a[href*="/jobs/view/"]') ||
            card.querySelector('strong') ||
            card.querySelector('h3') ||
            card.querySelector('h4');

        // Company
        const companyEl =
            card.querySelector('.job-card-container__primary-description') ||
            card.querySelector('.job-card-container__company-name') ||
            card.querySelector('[class*="company-name"]') ||
            card.querySelector('[class*="primary-description"]');

        // Location
        const locationEl =
            card.querySelector('.job-card-container__metadata-item') ||
            card.querySelector('[class*="metadata-item"]') ||
            card.querySelector('[class*="job-card-container__metadata"] li');

        // URL: prefer title anchor, fall back to any jobs/view link
        const linkEl =
            card.querySelector('a.job-card-list__title--link') ||
            card.querySelector('a[href*="/jobs/view/"]') ||
            card.querySelector('a[href*="linkedin.com/jobs"]');

        const href = linkEl ? (linkEl.href || '') : '';
        const urlId = href.match(/\/jobs\/view\/(\d+)/)?.[1];
        const resolvedId = jobId || urlId || '';

        return {
            id: resolvedId,
            title: (titleEl?.innerText || titleEl?.textContent || '').trim(),
            company: (companyEl?.innerText || companyEl?.textContent || '').trim(),
            location: (locationEl?.innerText || locationEl?.textContent || '').trim(),
            url: href,
        };
    }).filter(j => j.title && j.url);
}
"""

# Selector used to confirm the jobs list has loaded before scraping
JOBS_LIST_LOADED_SELECTOR = (
    "li[data-occludable-job-id], "
    ".jobs-search-results__list-item, "
    ".job-card-container--clickable"
)

# Easy Apply button selectors in priority order
EASY_APPLY_SELECTORS = [
    ".jobs-apply-button--top-card",
    ".jobs-apply-button",
    "button.jobs-apply-button",
    "[data-control-name='jobdetails_topcard_inapply']",
    "button[aria-label*='Easy Apply']",
    "button:has-text('Easy Apply')",
]


class LinkedInPlugin(BaseJobPlugin):
    name = "LinkedIn"
    domain = "linkedin.com"
    version = "1.1.0"

    async def search_jobs(self, filters: JobSearchFilter, page) -> list[Job]:
        # Abort early if not logged in — scraping a login wall returns 0 jobs
        if not await self.check_login(page):
            logger.warning(
                "LinkedIn: not logged in. Run 'autopilotai login linkedin' first."
            )
            return []

        jobs: list[Job] = []
        seen: set[str] = set()

        for role in filters.roles[:3]:  # cap at 3 roles to avoid rate limits
            role_jobs = await self._search_role(role, filters, page)
            for j in role_jobs:
                if j.id not in seen:
                    seen.add(j.id)
                    jobs.append(j)

        return jobs[:filters.max_results]

    async def _search_role(self, role: str, filters: JobSearchFilter, page) -> list[Job]:
        params: dict[str, str] = {"keywords": role}
        if filters.location:
            params["location"] = filters.location
        if filters.remote:
            params["f_WT"] = "2"  # LinkedIn remote work filter

        url = f"{LINKEDIN_SEARCH_URL}?{urlencode(params)}"
        logger.debug(f"LinkedIn search URL: {url}")

        await page.goto(url, wait_until="domcontentloaded", timeout=30000)

        # Wait for job cards to actually render (React async load)
        try:
            await page.wait_for_selector(JOBS_LIST_LOADED_SELECTOR, timeout=15000)
        except Exception:
            logger.warning(
                f"LinkedIn: job cards did not appear for role '{role}' — "
                "page may be showing a CAPTCHA or login wall."
            )
            current_url = page.url
            logger.debug(f"Current URL after navigation: {current_url}")
            return []

        # Small human-like pause after cards load
        await asyncio.sleep(1.5)

        raw_jobs = await page.evaluate(JOB_CARD_SCRIPT)
        logger.debug(f"LinkedIn: raw JS returned {len(raw_jobs)} items for '{role}'")

        jobs: list[Job] = []
        for raw in raw_jobs:
            if not raw.get("title") or not raw.get("url"):
                continue
            job_id = raw.get("id") or hashlib.sha256(raw["url"].encode()).hexdigest()[:12]
            jobs.append(
                Job(
                    id=job_id,
                    title=raw["title"],
                    company=raw.get("company") or "Unknown",
                    location=raw.get("location") or None,
                    url=raw["url"],
                    platform="linkedin",
                    apply_url=raw["url"],
                    scraped_at=datetime.utcnow(),
                )
            )

        logger.info(f"LinkedIn: found {len(jobs)} jobs for '{role}'")
        return jobs

    async def open_job(self, job: Job, page) -> bool:
        try:
            await page.goto(
                job.apply_url or job.url,
                wait_until="domcontentloaded",
                timeout=30000,
            )
            # Wait for the job detail panel to load
            try:
                await page.wait_for_selector(".job-view-layout, .jobs-details", timeout=10000)
            except Exception:
                pass
            await asyncio.sleep(1.5)

            for sel in EASY_APPLY_SELECTORS:
                try:
                    btn = await page.query_selector(sel)
                    if btn and await btn.is_visible():
                        await btn.click()
                        await asyncio.sleep(1.5)
                        return True
                except Exception:
                    continue

            return True  # page loaded; may be external apply
        except Exception as e:
            logger.error(f"Failed to open LinkedIn job: {e}")
            return False

    async def check_login(self, page) -> bool:
        """
        Navigate to the LinkedIn feed to confirm the session is active.
        Returns True if logged in, False if redirected to login page.
        """
        try:
            await page.goto(
                "https://www.linkedin.com/feed/",
                wait_until="domcontentloaded",
                timeout=15000,
            )
            await asyncio.sleep(1)
            current_url = page.url
            logged_in = (
                "linkedin.com/feed" in current_url
                or "linkedin.com/jobs" in current_url
                or "linkedin.com/mynetwork" in current_url
            )
            if not logged_in:
                logger.warning(f"LinkedIn login check failed. Redirected to: {current_url}")
            return logged_in
        except Exception as e:
            logger.warning(f"LinkedIn login check error: {e}")
            return False
