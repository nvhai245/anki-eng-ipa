"""Wire everything into Anki."""

from __future__ import annotations

from aqt import mw
from aqt.qt import QAction, QMenu, qconnect

from .gui import browser, database, editor, notetype, settings


def _setup_menu() -> None:
    menu = QMenu("English IPA", mw)
    for label, fn in (
        ("Create “English Vocab (IPA)” note type", notetype.create_note_type),
        (None, None),
        ("Install offline database from file…", database.install_from_file),
        ("Download offline database", database.download),
        (None, None),
        ("Settings…", settings.open_settings),
    ):
        if label is None:
            menu.addSeparator()
            continue
        action = QAction(label, menu)
        qconnect(action.triggered, lambda _=False, fn=fn: fn())
        menu.addAction(action)
    mw.form.menuTools.addMenu(menu)


def _on_profile_open() -> None:
    # Delay so the prompt appears after the main window has finished loading.
    mw.progress.single_shot(1500, database.offer_on_first_run)


def init() -> None:
    from aqt import gui_hooks

    editor.init()
    browser.init()
    _setup_menu()
    mw.addonManager.setConfigAction(__name__, settings.open_settings)
    gui_hooks.profile_did_open.append(_on_profile_open)
