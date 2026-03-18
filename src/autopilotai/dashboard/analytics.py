import asyncio
import logging
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box
from autopilotai.schemas import DashboardData

logger = logging.getLogger(__name__)
console = Console()


class Dashboard:
    def __init__(self, analytics_repo, refresh_rate: float = 2.0):
        self.analytics_repo = analytics_repo
        self.refresh_rate = refresh_rate
        self._running = False

    async def get_data(self) -> DashboardData:
        stats = await self.analytics_repo.get_stats()
        daily = await self.analytics_repo.get_daily_counts(7)
        return DashboardData(stats=stats, daily_counts=daily)

    def render(self, data: DashboardData) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3),
        )
        layout["main"].split_row(
            Layout(name="stats"),
            Layout(name="daily"),
        )

        # Header
        layout["header"].update(
            Panel(
                f"[bold cyan]AutoPilotAI Dashboard[/] | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                style="bold",
            )
        )

        # Stats panel
        stats = data.stats
        stats_table = Table(box=box.ROUNDED, show_header=False)
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="bold white")
        stats_table.add_row("Jobs Found", str(stats.total_found))
        stats_table.add_row("Applied", str(stats.total_applied))
        stats_table.add_row("Successful", f"[green]{stats.successful}[/]")
        stats_table.add_row("Failed", f"[red]{stats.failed}[/]")
        stats_table.add_row("Pending", f"[yellow]{stats.pending}[/]")
        stats_table.add_row("Success Rate", f"[bold green]{stats.success_rate:.1f}%[/]")
        stats_table.add_row("Duplicates Avoided", str(stats.duplicates_avoided))

        layout["stats"].update(Panel(stats_table, title="Application Stats", border_style="cyan"))

        # Daily counts panel
        daily_table = Table(box=box.ROUNDED)
        daily_table.add_column("Date", style="cyan")
        daily_table.add_column("Applied", justify="right")
        daily_table.add_column("Success", justify="right", style="green")
        daily_table.add_column("Failed", justify="right", style="red")

        for day in data.daily_counts[:7]:
            daily_table.add_row(day.date, str(day.applied), str(day.successful), str(day.failed))

        layout["daily"].update(Panel(daily_table, title="Last 7 Days", border_style="blue"))

        # Footer
        layout["footer"].update(Panel("[dim]Press Ctrl+C to exit[/]"))

        return layout

    async def run_live(self) -> None:
        self._running = True
        with Live(console=console, refresh_per_second=0.5, screen=True) as live:
            while self._running:
                try:
                    data = await self.get_data()
                    live.update(self.render(data))
                    await asyncio.sleep(self.refresh_rate)
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    logger.error(f"Dashboard error: {e}")
                    await asyncio.sleep(5)

    def stop(self) -> None:
        self._running = False

    async def print_stats(self) -> None:
        data = await self.get_data()
        console.print(self.render(data))
