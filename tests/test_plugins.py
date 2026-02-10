"""Тесты плагинов."""

import pytest
from clipsync.plugins import get_plugins
from clipsync.plugins.code_format import CodeFormatPlugin
from clipsync.plugins.base import PluginResult


def test_plugins_registered():
    plugins = get_plugins()
    assert len(plugins) >= 1
    names = [p.name for p in (cls() for cls in plugins)]
    assert "code_format" in names


@pytest.mark.asyncio
async def test_code_format_plugin():
    plugin = CodeFormatPlugin()
    result = await plugin.process("def foo(): pass")
    assert result.success is True
    assert "```python" in result.text
    assert "def foo(): pass" in result.text
