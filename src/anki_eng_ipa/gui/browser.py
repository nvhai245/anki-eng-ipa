"""Browser bulk action: fill many notes at once (one undo step)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from aqt import gui_hooks, mw
from aqt.browser import Browser
from aqt.operations import CollectionOp
from aqt.qt import QAction, QMenu, qconnect
from aqt.utils import askUser, showInfo

from .. import config, fill
from .common import no_sources_message, note_fields, note_type_name, notify, summarize_errors, sources

ACTION_LABEL = "Generate English Pronunciation"
UNDO_LABEL = "English IPA: generate pronunciation"
ONLINE_DELAY = 0.05  # seconds between online lookups, to be polite to kaikki.org


@dataclass
class Stats:
    total: int = 0
    updated: int = 0
    skipped_no_profile: int = 0
    skipped_full: int = 0
    not_found: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    cancelled: bool = False


def run_bulk(browser: Browser, overwrite: bool) -> None:
    nids = list(browser.selected_notes())
    if not nids:
        notify("No notes selected.", parent=browser)
        return
    cfg = config.load()
    srcs = sources(cfg)
    if not srcs:
        showInfo(no_sources_message(), parent=browser)
        return
    online = any(getattr(s, "name", "").endswith("(online)") for s in srcs)
    stats = Stats(total=len(nids))

    def progress(i: int, word: str) -> None:
        mw.taskman.run_on_main(
            lambda: mw.progress.update(label=f"{i}/{len(nids)}: {word}", value=i, max=len(nids))
        )

    def op(col):
        pos = col.add_custom_undo_entry(UNDO_LABEL)
        changed = []
        for i, nid in enumerate(nids, 1):
            if mw.progress.want_cancel():
                stats.cancelled = True
                break
            note = col.get_note(nid)
            profile = cfg.find_profile(note_type_name(note), note.keys())
            if profile is None:
                stats.skipped_no_profile += 1
                continue
            fields = note_fields(note)
            word = fill.source_word(fields, profile)
            needed = fill.needed_targets(fields, profile, overwrite=overwrite, cfg=cfg)
            if not word or not needed:
                stats.skipped_full += 1
                continue
            progress(i, word)
            try:
                res = fill.prepare(word, needed, cfg, srcs, col.media.have)
            except Exception as exc:  # noqa: BLE001
                stats.errors.append(f"{word}: {exc}")
                continue
            stats.errors.extend(res.errors)
            if not res.found:
                stats.not_found.append(word)
                continue
            changes = fill.apply(fields, profile, res, col.media.write_data)
            if changes:
                for fname, value in changes.items():
                    note[fname] = value
                changed.append(note)
            if online:
                time.sleep(ONLINE_DELAY)
        stats.updated = len(changed)
        if changed:
            col.update_notes(changed)
        return col.merge_undo_entries(pos)

    def on_success(_changes) -> None:
        lines = [f"Updated {stats.updated} of {stats.total} selected notes."]
        if stats.cancelled:
            lines.append("Stopped early (cancelled).")
        if stats.skipped_full:
            lines.append(f"Skipped {stats.skipped_full} with nothing to fill.")
        if stats.skipped_no_profile:
            lines.append(f"Skipped {stats.skipped_no_profile} whose note type has no profile.")
        if stats.not_found:
            shown = ", ".join(stats.not_found[:20]) + (" …" if len(stats.not_found) > 20 else "")
            lines.append(f"Not found ({len(stats.not_found)}): {shown}")
        if stats.errors:
            lines.append(f"Errors ({len(stats.errors)}):<br>{summarize_errors(stats.errors, 10)}")
        showInfo("<br>".join(lines), parent=browser, textFormat="rich")

    CollectionOp(parent=browser, op=op).success(on_success).run_in_background()


def _ask_and_run(browser: Browser) -> None:
    cfg = config.load()
    overwrite = cfg.overwrite_existing
    if not overwrite and askUser(
        "Regenerate fields that already have content?\n\n"
        "Yes: overwrite IPA/audio/syllables/POS/definition fields.\n"
        "No: only fill empty fields.\n\n"
        "(Your Notes field is never touched. You can undo with Ctrl+Z.)",
        parent=browser, defaultno=True, title="English IPA",
    ):
        overwrite = True
    run_bulk(browser, overwrite)


def _add_action(browser: Browser, menu: QMenu) -> None:
    action = QAction(ACTION_LABEL, menu)
    qconnect(action.triggered, lambda: _ask_and_run(browser))
    menu.addAction(action)


def on_browser_menus_did_init(browser: Browser) -> None:
    menu = browser.form.menu_Notes
    menu.addSeparator()
    _add_action(browser, menu)


def on_context_menu(browser: Browser, menu: QMenu) -> None:
    menu.addSeparator()
    _add_action(browser, menu)


def init() -> None:
    gui_hooks.browser_menus_did_init.append(on_browser_menus_did_init)
    gui_hooks.browser_will_show_context_menu.append(on_context_menu)
