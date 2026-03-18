from __future__ import annotations
import importlib
import logging
from pathlib import Path
from .base import BaseJobPlugin

logger = logging.getLogger(__name__)

_registry: dict[str, type[BaseJobPlugin]] = {}


def register_plugin(plugin_class: type[BaseJobPlugin]) -> None:
    _registry[plugin_class.domain] = plugin_class
    logger.debug(f"Plugin registered: {plugin_class.name} ({plugin_class.domain})")


def get_plugin(domain: str) -> BaseJobPlugin | None:
    cls = _registry.get(domain)
    return cls() if cls else None


def list_plugins() -> list[str]:
    return list(_registry.keys())


def load_builtin_plugins() -> None:
    plugin_modules = ["autopilotai.plugins.linkedin", "autopilotai.plugins.indeed", "autopilotai.plugins.naukri"]
    for module_path in plugin_modules:
        try:
            mod = importlib.import_module(module_path)
            for name in dir(mod):
                obj = getattr(mod, name)
                if (
                    isinstance(obj, type)
                    and issubclass(obj, BaseJobPlugin)
                    and obj is not BaseJobPlugin
                    and obj.domain
                ):
                    register_plugin(obj)
        except Exception as e:
            logger.warning(f"Failed to load plugin {module_path}: {e}")


class PluginLoader:
    def __init__(self):
        load_builtin_plugins()

    def get(self, domain: str) -> BaseJobPlugin | None:
        return get_plugin(domain)

    def list(self) -> list[str]:
        return list_plugins()

    def get_all_enabled(self) -> list[BaseJobPlugin]:
        return [cls() for cls in _registry.values() if cls.enabled]
