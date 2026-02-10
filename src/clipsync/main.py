"""Точка входа: выбор режима (GUI/TUI) или демон."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="ClipSync — менеджер буфера обмена с облачной синхронизацией")
    parser.add_argument("--gui", action="store_true", help="Запустить GUI (CustomTkinter)")
    parser.add_argument("--tui", action="store_true", help="Запустить TUI (Textual)")
    parser.add_argument("--version", action="store_true", help="Показать версию")
    parser.add_argument("--log-level", default=None, help="Уровень логов: DEBUG, INFO, WARNING, ERROR")
    args = parser.parse_args()

    from clipsync.config import Settings
    from clipsync.logging_config import setup_logging
    settings = Settings()
    setup_logging(
        level=args.log_level or settings.log_level,
        log_file=settings.log_file,
    )

    if args.version:
        from clipsync import __version__
        print(__version__)
        return

    if args.gui:
        from clipsync.gui.app import main as gui_main
        gui_main()
        return

    if args.tui:
        from clipsync.tui.app import main as tui_main
        tui_main()
        return

    # По умолчанию — GUI
    from clipsync.gui.app import main as gui_main
    gui_main()


if __name__ == "__main__":
    main()
