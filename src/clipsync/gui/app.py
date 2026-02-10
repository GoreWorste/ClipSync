"""Главное окно ClipSync (CustomTkinter)."""

import asyncio
import threading
from typing import Optional

import customtkinter as ctk

from clipsync.config import Settings
from clipsync.models import ContentType
from clipsync.service import ClipSyncService

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AsyncRunner:
    """Запуск asyncio в отдельном потоке и вызов корутин из GUI."""

    def __init__(self):
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        def run():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_forever()
        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        while self._loop is None:
            threading.Event().wait(0.05)

    def run(self, coro, on_result=None):
        if self._loop is None:
            return
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        if on_result:
            def done(f):
                try:
                    result = f.result()
                    on_result(result, None)
                except Exception as e:
                    on_result(None, e)
            future.add_done_callback(done)
        else:
            return future.result(timeout=15)


class ClipSyncApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ClipSync")
        self.geometry("700x500")
        self.minsize(400, 300)

        self.settings = Settings()
        from clipsync.logging_config import setup_logging
        setup_logging(level=self.settings.log_level, log_file=self.settings.log_file)
        self.service: Optional[ClipSyncService] = None
        self.runner = AsyncRunner()
        self._clips_cache = []
        self._pinned_only = False

        self._build_ui()
        self.after(300, self._start_service)

    def _build_ui(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=10)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.after(400, self._refresh_list))
        ctk.CTkEntry(
            top,
            placeholder_text="Поиск по истории...",
            textvariable=self.search_var,
            width=300,
        ).pack(side="left", padx=(0, 10))

        self.filter_type = ctk.CTkComboBox(
            top,
            values=["Все", "Текст", "Изображения", "Файлы"],
            width=120,
            command=lambda _: self._refresh_list(),
        )
        self.filter_type.pack(side="left", padx=(0, 10))

        self.btn_pinned = ctk.CTkButton(
            top,
            text="📌 Закреплённые",
            width=140,
            command=self._toggle_pinned_filter,
        )
        self.btn_pinned.pack(side="left")

        list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        list_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._list_container = list_frame

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(bottom, text="Ctrl+Shift+V — открыть историю", text_color="gray").pack(side="left")
        self.status = ctk.CTkLabel(bottom, text="Загрузка...", text_color="gray")
        self.status.pack(side="right")

    def _start_service(self):
        self.runner.start()

        async def start():
            self.service = ClipSyncService(self.settings)
            await self.service.start()
            return True

        def on_done(result, err=None):
            if err:
                self.status.configure(text=f"Ошибка: {err}")
                return
            self.status.configure(text="Готово • история записывается")
            self._refresh_list()

        self.runner.run(start(), on_result=lambda r, e=None: self.after(0, lambda: on_done(r, e)))

    def _toggle_pinned_filter(self):
        self._pinned_only = not self._pinned_only
        self.btn_pinned.configure(fg_color=("gray65", "gray35") if self._pinned_only else None)
        self._refresh_list()

    def _refresh_list(self):
        if not self.service:
            return
        search = self.search_var.get().strip() or None
        type_map = {"Все": None, "Текст": ContentType.TEXT, "Изображения": ContentType.IMAGE, "Файлы": ContentType.FILES}
        ctype = type_map.get(self.filter_type.get(), None)

        async def fetch():
            return await self.service.get_history(
                limit=100,
                search=search,
                content_type=ctype,
                pinned_only=self._pinned_only,
            )

        def on_done(result, err=None):
            if err:
                self.status.configure(text=str(err))
                return
            self._clips_cache = result or []
            self._render_list()

        self.runner.run(fetch(), on_result=lambda r, e=None: self.after(0, lambda: on_done(r, e)))

    def _render_list(self):
        for w in self._list_container.winfo_children():
            w.destroy()
        for clip in self._clips_cache:
            preview = (clip.content_preview or "").replace("\n", " ")[:80]
            if len((clip.content_preview or "")) > 80:
                preview += "…"
            label = f"{'📌 ' if clip.pinned else ''}{preview}"
            btn = ctk.CTkButton(
                self._list_container,
                text=label,
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                command=lambda c=clip: self._on_clip_click(c),
            )
            btn.pack(fill="x", pady=2)
        self.status.configure(text=f"Клипов: {len(self._clips_cache)}")

    def _on_clip_click(self, clip):
        async def copy():
            await self.service.copy_to_clipboard(clip.id)

        def on_done(_, err=None):
            self.status.configure(text="Скопировано в буфер" if not err else str(err))
            self.after(2500, lambda: self.status.configure(text=f"Клипов: {len(self._clips_cache)}"))

        self.runner.run(copy(), on_result=lambda r, e=None: self.after(0, lambda: on_done(r, e)))


def main():
    app = ClipSyncApp()
    app.mainloop()


if __name__ == "__main__":
    main()
