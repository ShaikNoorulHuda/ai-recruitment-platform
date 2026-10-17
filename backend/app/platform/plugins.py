"""Plugin architecture.

Integrations (Slack, Teams, LinkedIn, Workday, Greenhouse, Zoom, calendars, …)
are drop-in modules under `app/plugins/`. Adding a file there is the whole
installation — no core code changes.

A plugin subclasses `TalentOSPlugin`, declares metadata, and overrides the
lifecycle hooks it cares about. Core code publishes events through
`emit(event, payload)`; the registry fans them out to every *enabled* plugin.
A failing plugin never breaks the calling request — errors are logged and
swallowed.

Events currently published by core:
    candidate.created, application.stage_changed, interview.scheduled,
    email.sent, offer.approved
(emit() accepts any event name, so plugins and future core code can extend
this list freely.)
"""

import importlib
import logging
import pkgutil

logger = logging.getLogger("talentos.plugins")


class TalentOSPlugin:
    """Base class for all integrations."""

    key: str = ""            # unique slug, e.g. "slack"
    name: str = ""           # human name, e.g. "Slack"
    vendor: str = ""         # e.g. "Slack Technologies"
    category: str = "other"  # messaging | calendar | job_board | ats | video | other
    version: str = "1.0.0"
    enabled_by_default: bool = False

    def __init__(self) -> None:
        self.enabled = self.enabled_by_default

    # ---- lifecycle ----
    def on_install(self) -> None:  # called once at discovery
        pass

    def on_enable(self) -> None:
        pass

    def on_disable(self) -> None:
        pass

    # ---- event hook: override and dispatch on `event` ----
    def on_event(self, event: str, payload: dict) -> None:
        pass


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, TalentOSPlugin] = {}

    def discover(self) -> None:
        """Import every module in app.plugins and register its plugin classes."""
        try:
            import app.plugins as pkg
        except ImportError:
            return
        for mod_info in pkgutil.iter_modules(pkg.__path__):
            try:
                module = importlib.import_module(f"app.plugins.{mod_info.name}")
            except Exception:
                logger.exception("Failed to import plugin module %s", mod_info.name)
                continue
            for obj in vars(module).values():
                if (isinstance(obj, type) and issubclass(obj, TalentOSPlugin)
                        and obj is not TalentOSPlugin and obj.key):
                    self.register(obj())

    def register(self, plugin: TalentOSPlugin) -> None:
        if plugin.key in self._plugins:
            return
        self._plugins[plugin.key] = plugin
        try:
            plugin.on_install()
        except Exception:
            logger.exception("Plugin %s failed on_install", plugin.key)

    def get(self, key: str) -> TalentOSPlugin | None:
        return self._plugins.get(key)

    def all(self) -> list[TalentOSPlugin]:
        return sorted(self._plugins.values(), key=lambda p: p.name)

    def set_enabled(self, key: str, enabled: bool) -> TalentOSPlugin:
        plugin = self._plugins.get(key)
        if plugin is None:
            raise KeyError(key)
        if plugin.enabled != enabled:
            plugin.enabled = enabled
            try:
                (plugin.on_enable if enabled else plugin.on_disable)()
            except Exception:
                logger.exception("Plugin %s failed state change", key)
        return plugin

    def emit(self, event: str, payload: dict) -> None:
        """Fan an event out to enabled plugins. Never raises."""
        for plugin in self._plugins.values():
            if not plugin.enabled:
                continue
            try:
                plugin.on_event(event, payload)
            except Exception:
                logger.exception("Plugin %s failed handling %s", plugin.key, event)


registry = PluginRegistry()
emit = registry.emit
