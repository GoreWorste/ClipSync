"""Плагины ClipSync: форматирование кода, сокращение ссылок, перевод."""

from .base import ClipPlugin, PluginResult

__all__ = ["ClipPlugin", "PluginResult", "register_plugin", "get_plugins"]

_plugins: list[type[ClipPlugin]] = []


def register_plugin(cls: type[ClipPlugin]) -> type[ClipPlugin]:
    _plugins.append(cls)
    return cls


def get_plugins() -> list[type[ClipPlugin]]:
    return list(_plugins)


# Регистрация встроенных плагинов (импорт после определения register_plugin)
from . import code_format  # noqa: F401, E402
from . import shorten_url  # noqa: F401, E402
from . import translate    # noqa: F401, E402
