import asyncio
import logging
import subprocess
import platform
from .base import AutopilotTool

logger = logging.getLogger(__name__)


class AskUserTool(AutopilotTool):
    name: str = "ask_user"
    description: str = "Pause execution and ask the user a question via CLI"

    async def _async_run(self, question: str, timeout_seconds: int = 300) -> str:
        # Send notification
        await _send_notification("AutoPilotAI needs your input", question)

        # Wait for CLI input
        logger.info(f"\n[AutoPilotAI] Human Input Required:\n{question}\n")
        try:
            loop = asyncio.get_event_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(None, lambda: input("[Your Answer]: ")),
                timeout=timeout_seconds,
            )
            return response.strip()
        except asyncio.TimeoutError:
            return "TIMEOUT: No response received"
        except Exception as e:
            return f"ERROR: {e}"


class NotifyUserTool(AutopilotTool):
    name: str = "notify_user"
    description: str = "Send a non-blocking notification to the user"

    async def _async_run(self, title: str = "AutoPilotAI", message: str = "") -> str:
        await _send_notification(title, message)
        return f"Notification sent: {message}"


async def _send_notification(title: str, message: str) -> None:
    system = platform.system()
    try:
        if system == "Darwin":
            script = f'display notification "{message}" with title "{title}"'
            subprocess.Popen(
                ["osascript", "-e", script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Linux":
            subprocess.Popen(
                ["notify-send", title, message],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Windows":
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(title, message, duration=5, threaded=True)
    except Exception as e:
        logger.debug(f"Notification failed (non-critical): {e}")
