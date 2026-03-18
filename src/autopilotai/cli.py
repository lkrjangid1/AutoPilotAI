import asyncio
import logging
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich import print as rprint

app = typer.Typer(
    name="autopilotai",
    help=(
        "AutoPilotAI — Local Autonomous Multi-Agent Job Search & Application System.\n\n"
        "Searches job platforms, scores listings against your profile using AI,\n"
        "and automatically fills and submits applications using browser automation.\n\n"
        "Typical workflow:\n\n"
        "  1. autopilotai setup          — create your profile (one time)\n\n"
        "  2. autopilotai login linkedin — save your login session (one time per platform)\n\n"
        "  3. autopilotai apply          — run the full pipeline\n\n"
        "  4. autopilotai status         — review results\n\n"
        "Supported platforms: linkedin, indeed, naukri, glassdoor, monster, dice"
    ),
    no_args_is_help=True,
)
console = Console()

PLATFORM_DOMAIN_MAP = {
    "linkedin": "linkedin.com",
    "indeed": "indeed.com",
    "naukri": "naukri.com",
    "glassdoor": "glassdoor.com",
    "monster": "monster.com",
    "dice": "dice.com",
}

logger = logging.getLogger(__name__)


def _setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


@app.command()
def setup(
    name: Optional[str] = typer.Option(None, "--name", "-n", help="Your full name (skips the prompt if provided)"),
    email: Optional[str] = typer.Option(None, "--email", "-e", help="Your email address (skips the prompt if provided)"),
):
    """Create or update your candidate profile.

    Walks you through an interactive questionnaire to collect:

    \b
      • Personal info  — name, email, phone, location
      • Online presence — LinkedIn URL, GitHub URL
      • Skills         — comma-separated list (e.g. "Python, AWS, Docker")
      • Experience     — target roles and preferred locations
      • Preferences    — remote ok, minimum salary
      • Resume         — path to your existing PDF resume

    The profile is stored in the local SQLite database and used by every
    subsequent 'apply' run.  Re-run at any time to update your information.

    Examples:

    \b
      autopilotai setup
      autopilotai setup --name "Jane Doe" --email jane@example.com
    """
    asyncio.run(_setup(name, email))


async def _setup(name: Optional[str], email: Optional[str]) -> None:
    _setup_logging()
    console.print(Panel("[bold cyan]AutoPilotAI Profile Setup[/]", expand=False))

    from autopilotai.schemas import UserProfile, Skill, Experience, Education, JobPreferences
    from autopilotai.services import ServiceRegistry

    registry = ServiceRegistry()
    await registry.initialize()

    # Collect profile info
    name = name or Prompt.ask("Full Name")
    email = email or Prompt.ask("Email")
    phone = Prompt.ask("Phone")
    location = Prompt.ask("Location (city/country)", default="Remote")
    linkedin = Prompt.ask("LinkedIn URL (optional)", default="")
    github = Prompt.ask("GitHub URL (optional)", default="")
    summary = Prompt.ask("Professional Summary (brief)", default="")

    # Skills
    skills_input = Prompt.ask("Skills (comma-separated)")
    skills = [Skill(name=s.strip()) for s in skills_input.split(",") if s.strip()]

    # Job preferences
    roles_input = Prompt.ask("Target Roles (comma-separated)")
    roles = [r.strip() for r in roles_input.split(",") if r.strip()]
    locations_input = Prompt.ask("Preferred Locations (comma-separated, or 'Remote')")
    locations = [l.strip() for l in locations_input.split(",") if l.strip()]
    remote_ok = Confirm.ask("Open to remote work?", default=True)
    salary_min = Prompt.ask("Minimum salary (optional, press Enter to skip)", default="")

    # Resume
    resume_path = Prompt.ask("Path to your resume PDF (optional)", default="")

    profile = UserProfile(
        name=name,
        email=email,
        phone=phone,
        location=location,
        linkedin_url=linkedin or None,
        github_url=github or None,
        summary=summary or None,
        skills=skills,
        preferences=JobPreferences(
            roles=roles,
            locations=locations,
            remote_ok=remote_ok,
            salary_min=int(salary_min) if salary_min.isdigit() else None,
        ),
        resume_path=resume_path or None,
    )

    await registry.profile_repo.save_profile(profile)
    console.print("[green]Profile saved successfully![/]")
    await registry.shutdown()


@app.command()
def login(
    platform: str = typer.Argument(
        "linkedin",
        help="Platform to log in to. Supported: linkedin, indeed, naukri, glassdoor, monster, dice",
    ),
):
    """Save a login session for a job platform.

    Opens a real Chromium browser window and navigates to the platform's login
    page.  Log in manually (including any 2FA), then press Enter in this
    terminal.  AutoPilotAI will encrypt and save your cookies so future 'apply'
    runs do not ask you to log in again.

    \b
    Sessions are stored in:  data/cookies/<platform>_state.json  (encrypted)
    Re-run this command any time your session expires.

    Examples:

    \b
      autopilotai login                  # defaults to linkedin
      autopilotai login indeed
      autopilotai login naukri
    """
    asyncio.run(_login(platform))


async def _login(platform: str) -> None:
    _setup_logging()
    login_urls = {
        "linkedin": "https://www.linkedin.com/login",
        "indeed": "https://secure.indeed.com/auth",
        "naukri": "https://www.naukri.com/nlogin/login",
        "glassdoor": "https://www.glassdoor.com/profile/login_input.htm",
        "monster": "https://www.monster.com/login",
        "dice": "https://www.dice.com/dashboard/login",
    }

    domain = PLATFORM_DOMAIN_MAP.get(platform)
    if not domain:
        console.print(f"[red]Unknown platform: {platform}[/]")
        raise typer.Exit(1)

    from autopilotai.services import ServiceRegistry
    registry = ServiceRegistry()
    await registry.initialize()

    page = await registry.browser_engine.get_page(f"login_{platform}")
    url = login_urls.get(platform, f"https://www.{domain}/login")
    await page.goto(url)

    console.print(f"\n[yellow]Browser opened. Please log in to {platform}.[/]")
    console.print("[dim]Press Enter here when done...[/]")
    input()

    # Save session
    context = registry.browser_engine._contexts.get(f"login_{platform}")
    if context:
        await registry.session_manager.store_session(domain, context)
        console.print(f"[green]Session saved for {platform}![/]")

    await registry.shutdown()


@app.command()
def apply(
    role: str = typer.Option(
        "", "--role", "-r",
        help="Job title / role to search for (e.g. 'Senior Python Developer'). "
             "Falls back to roles saved in your profile.",
    ),
    location: str = typer.Option(
        "", "--location", "-l",
        help="City, country, or region to search in (e.g. 'London', 'India'). "
             "Falls back to the first location saved in your profile.",
    ),
    remote: bool = typer.Option(
        False, "--remote",
        help="Include remote positions in the search. "
             "Automatically enabled if your profile has remote_ok=true.",
    ),
    platform: str = typer.Option(
        "linkedin", "--platform", "-p",
        help="Job platform to search and apply on. "
             "Supported: linkedin, indeed, naukri, glassdoor, monster, dice.",
    ),
    limit: int = typer.Option(
        20, "--limit",
        help="Maximum number of job listings to process. "
             "Only jobs scoring above your threshold will actually be applied to.",
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run",
        help="Search and score jobs but do NOT submit any applications. "
             "Prints a table of matched listings and exits.",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable DEBUG-level logging output."),
):
    """Search for jobs and automatically apply to the best matches.

    Full pipeline (in order):

    \b
      1. Load saved login session for the platform (run 'login' first)
      2. Search job listings using your profile filters
      3. Score each listing with AI (skills 40 %, experience 30 %, location 20 %, keywords 10 %)
      4. Filter to jobs above the score threshold (default 70 %)
      5. Fill and submit applications concurrently (3–5 workers)
      6. Cache all answers and patterns for faster future runs
      7. Print a summary of results

    Prerequisites:

    \b
      • Run 'autopilotai setup' to create your profile
      • Run 'autopilotai login <platform>' to save a session

    Examples:

    \b
      autopilotai apply
      autopilotai apply --role "Data Engineer" --location "Remote" --remote
      autopilotai apply --platform indeed --limit 50
      autopilotai apply --dry-run --role "ML Engineer"
      autopilotai apply --verbose
    """
    asyncio.run(_apply(role, location, remote, platform, limit, dry_run, verbose))


async def _apply(
    role: str,
    location: str,
    remote: bool,
    platform: str,
    limit: int,
    dry_run: bool,
    verbose: bool,
) -> None:
    _setup_logging("DEBUG" if verbose else "INFO")

    from autopilotai.services import ServiceRegistry
    from autopilotai.schemas import JobSearchFilter
    from autopilotai.config.constants import ApplicationStatus

    registry = ServiceRegistry()
    try:
        await registry.initialize()

        profile = await registry.profile_repo.get_profile()
        if not profile:
            console.print("[red]No profile found. Run 'autopilotai setup' first.[/]")
            raise typer.Exit(1)

        console.print(f"\n[cyan]Starting job search for: {role or ', '.join(profile.preferences.roles)}[/]")

        filters = JobSearchFilter(
            roles=[role] if role else profile.preferences.roles,
            location=location or (profile.preferences.locations[0] if profile.preferences.locations else ""),
            remote=remote or profile.preferences.remote_ok,
            max_results=limit,
            platforms=[platform],
        )

        # Search
        plugin = registry.plugin_loader.get(PLATFORM_DOMAIN_MAP.get(platform, f"{platform}.com"))
        if not plugin:
            console.print(f"[red]Platform not supported: {platform}[/]")
            raise typer.Exit(1)

        domain = PLATFORM_DOMAIN_MAP.get(platform, f"{platform}.com")
        if registry.session_manager.has_session(domain):
            session_state = registry.session_manager._load_session_state(domain)
            if session_state:
                page = await registry.browser_engine.get_page_with_session(
                    f"search_{platform}", session_state
                )
            else:
                page = await registry.browser_engine.get_page(f"search_{platform}")
        else:
            page = await registry.browser_engine.get_page(f"search_{platform}")
        jobs = await plugin.search_jobs(filters, page)
        console.print(f"[green]Found {len(jobs)} jobs[/]")

        if dry_run:
            _print_jobs_table(jobs)
            return

        # Score and filter
        scored = []
        for job in jobs:
            score = await registry.job_scorer.score(job, profile)
            if score.is_above_threshold:
                scored.append((job, score.score))
                await registry.job_repo.save_job(job)
                await registry.job_repo.save_score(score)

        scored.sort(key=lambda x: x[1], reverse=True)
        console.print(f"[green]{len(scored)} jobs above threshold ({registry.settings.score_threshold}%)[/]")

        # Apply concurrently
        registry.worker_pool.enqueue_batch(scored)

        async def apply_one(job, profile):
            is_dup = await registry.job_repo.check_duplicate(job.url)
            if is_dup:
                return None
            from autopilotai.schemas import ApplicationState
            state = ApplicationState(job_id=job.id, platform=platform)
            ctx_id = f"apply_{job.id[:8]}"
            _domain = PLATFORM_DOMAIN_MAP.get(platform, f"{platform}.com")
            if registry.session_manager.has_session(_domain):
                _session = registry.session_manager._load_session_state(_domain)
                app_page = await registry.browser_engine.get_page_with_session(ctx_id, _session) if _session else await registry.browser_engine.get_page(ctx_id)
            else:
                app_page = await registry.browser_engine.get_page(ctx_id)
            return await registry.flow_engine.run(app_page, job, profile, state, profile.resume_path)

        results = await registry.worker_pool.run(profile, apply_one)
        successful = sum(1 for r in results if r and r.get("status") == "success")
        console.print(f"\n[bold green]Done! Applied to {successful}/{len(scored)} jobs[/]")

    finally:
        await registry.shutdown()


def _print_jobs_table(jobs) -> None:
    from rich.table import Table
    table = Table(title="Jobs Found")
    table.add_column("Title", style="cyan")
    table.add_column("Company")
    table.add_column("Location")
    table.add_column("Platform")
    for job in jobs[:20]:
        table.add_row(job.title, job.company, job.location or "N/A", job.platform)
    console.print(table)


@app.command()
def status():
    """Show a summary of all past application activity.

    Prints a snapshot of your job search history including:

    \b
      • Total applications submitted
      • Breakdown by status  (success / failed / skipped / pending)
      • Per-platform counts
      • AI cache hit rate  (answers & selectors reused vs. generated)
      • Top-scoring jobs applied to

    Data is read from the local SQLite database — no network calls are made.

    Examples:

    \b
      autopilotai status
    """
    asyncio.run(_status())


async def _status() -> None:
    _setup_logging()
    from autopilotai.services import ServiceRegistry
    registry = ServiceRegistry()
    await registry.initialize()
    await registry.dashboard.print_stats()
    await registry.shutdown()


@app.command()
def dashboard():
    """Live auto-refreshing analytics dashboard.

    Opens a full-terminal Rich dashboard that updates in real time while
    'apply' is running (or to review completed runs).  Panels include:

    \b
      • Applications today vs. all time
      • Success / failure rate chart
      • Active worker status
      • Recent application log (last 20 entries)
      • LLM usage & token counts
      • Cache efficiency (hits / misses)

    Press Ctrl+C to exit the dashboard.

    Examples:

    \b
      autopilotai dashboard
    """
    asyncio.run(_dashboard())


async def _dashboard() -> None:
    _setup_logging()
    from autopilotai.services import ServiceRegistry
    registry = ServiceRegistry()
    await registry.initialize()
    try:
        await registry.dashboard.run_live()
    finally:
        await registry.shutdown()


if __name__ == "__main__":
    app()
