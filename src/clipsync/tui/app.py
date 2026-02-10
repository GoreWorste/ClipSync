"""TUI ClipSync (Textual)."""

import asyncio
from typing import Optional

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, ScrollableContainer
from textual.widgets import Footer, Header, Static, Button, Input, Select
from textual.message import Message

from clipsync.config import Settings
from clipsync.models import ContentType
from clipsync.service import ClipSyncService


class ClipWidget(Static):
    """Один элемент списка клипов."""

    def __init__(self, clip_id: int, preview: str, pinned: bool, **kwargs):
        super().__init__(**kwargs)
        self.clip_id = clip_id
        self.preview = preview
        self.pinned = pinned

    def render(self):
        p = "📌 " if self.pinned else ""
        text = (self.preview or "").replace("\n", " ")[:70]
        if len(self.preview or "") > 70:
            text += "…"
        return f"{p}{text}"


class ClipList(ScrollableContainer):
    """Список клипов."""

    def __init__(self, service: ClipSyncService, **kwargs):
        super().__init__(**kwargs)
        self.service = service
        self.clips = []
        self._select: Optional[Select] = None

    async def load(self, search: Optional[str] = None, content_type: Optional[ContentType] = None, pinned_only: bool = False):
        self.clips = await self.service.get_history(
            limit=80,
            search=search,
            content_type=content_type,
            pinned_only=pinned_only,
        )
        await self._refresh_children()

    async def _refresh_children(self):
        self.remove_children()
        for clip in self.clips:
            w = ClipWidget(clip.id, clip.content_preview or "", clip.pinned)
            w.add_class("clip-item")
            await self.mount(w)

    def get_selected_clip_id(self) -> Optional[int]:
        """ID выбранного клипа (по фокусу или первому)."""
        focused = self.focused_child
        if focused and isinstance(focused, ClipWidget):
            return focused.clip_id
        if self.clips:
            return self.clips[0].id
        return None


class ClipSyncTUI(App):
    CSS = """
    Screen {
        layout: vertical;
    }
    #search {
        width: 1fr;
        margin: 1;
    }
    ClipList {
        height: 1fr;
        padding: 1;
        border: solid gray;
    }
    ClipWidget {
        padding: 0 1;
        height: auto;
    }
    ClipWidget:hover {
        background: $surface-darken-1;
    }
    .clip-item {
        margin: 0 0 1 0;
    }
    Footer {
        background: $primary;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Выход"),
        Binding("c", "copy", "Копировать"),
        Binding("r", "refresh", "Обновить"),
        Binding("p", "pin", "Закрепить"),
    ]

    TITLE = "ClipSync"

    def __init__(self):
        super().__init__()
        self.settings = Settings()
        from clipsync.logging_config import setup_logging
        setup_logging(level=self.settings.log_level, log_file=self.settings.log_file)
        self.service: Optional[ClipSyncService] = None
        self.clip_list: Optional[ClipList] = None

    async def on_mount(self) -> None:
        self.service = ClipSyncService(self.settings)
        await self.service.start()
        container = self.query_one("#clip-list-container", ScrollableContainer)
        self.clip_list = ClipList(self.service)
        await container.mount(self.clip_list)
        await self.clip_list.load()
        self.set_timer(2, self._auto_refresh)

    async def _auto_refresh(self):
        if self.clip_list and self.clip_list.clips is not None:
            search = self.query_one("#search", Input).value or None
            await self.clip_list.load(search=search)
        self.set_timer(5, self._auto_refresh)

    def compose(self) -> ComposeResult:
        yield Header()
        search = Input(placeholder="Поиск...", id="search")
        yield search
        yield ScrollableContainer(id="clip-list-container")
        yield Footer()

    async def _get_clip_list_widget(self) -> Optional[ClipList]:
        return self.clip_list

    async def action_refresh(self) -> None:
        lst = await self._get_clip_list_widget()
        if lst:
            search = self.query_one("#search", Input).value or None
            await lst.load(search=search)
            self.notify("Обновлено")

    async def action_copy(self) -> None:
        lst = await self._get_clip_list_widget()
        if not lst or not self.service:
            return
        clip_id = lst.get_selected_clip_id()
        if clip_id is None:
            self.notify("Нет выбранного клипа")
            return
        ok = await self.service.copy_to_clipboard(clip_id)
        self.notify("Скопировано в буфер" if ok else "Ошибка")

    async def action_pin(self) -> None:
        lst = await self._get_clip_list_widget()
        if not lst or not self.service:
            return
        clip_id = lst.get_selected_clip_id()
        if clip_id is None:
            return
        await self.service.pin_toggle(clip_id)
        await lst.load()
        self.notify("Закрепление переключено")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search":
            asyncio.create_task(self.action_refresh())


def main():
    app = ClipSyncTUI()
    app.run()


if __name__ == "__main__":
    main()
