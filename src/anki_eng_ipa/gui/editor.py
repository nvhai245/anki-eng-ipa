"""Editor integration: toolbar button and auto-fill when the word field loses focus.

Anki 26 ships two editors:
- the legacy ``aqt.editor.Editor`` (default for Add / Edit / Browse), which has
  ``editor.note`` and fires ``editor_did_unfocus_field``;
- the experimental Svelte ``NewEditor`` (opt-in), which has neither. There the
  toolbar button works on saved notes, and new notes are filled when added
  (see ``on_note_will_be_added``).
"""

from __future__ import annotations

import weakref
from typing import Any, Optional

from anki.notes import Note
from aqt import gui_hooks, mw
from aqt.operations import CollectionOp

from .. import config, fill
from .common import (
    no_sources_message,
    note_fields,
    note_type_name,
    notify,
    sources,
    summarize_errors,
)

BUTTON_CMD = "eipa_fill"
SHORTCUT = "Ctrl+Alt+E"

_editors: "weakref.WeakSet[Any]" = weakref.WeakSet()
_in_flight: set[tuple[int, str]] = set()  # (id(note), word) currently being looked up
_audio_pending: set[int] = set()  # id(note) whose recordings are still downloading


def _editor_for(note: Note) -> Optional[Any]:
    for ed in list(_editors):
        if getattr(ed, "note", None) is note:
            return ed
    return None


def fill_in_editor(editor: Any, note: Note, *, force: bool, quiet: bool) -> None:
    """Look up the note's word in the background, then write the results back."""
    cfg = config.load()
    profile = cfg.find_profile(note_type_name(note), note.keys())
    if profile is None:
        if not quiet:
            notify(f"No profile matches note type “{note_type_name(note)}”. "
                   "Set one up in Tools → English IPA → Settings.", period=5000)
        return
    fields = note_fields(note)
    word = fill.source_word(fields, profile)
    if not word:
        if not quiet:
            notify(f"The “{profile.source}” field is empty.")
        return
    needed = fill.needed_targets(fields, profile, overwrite=force or cfg.overwrite_existing, cfg=cfg)
    if not needed:
        if not quiet:
            notify("Nothing to fill: all target fields already have content.")
        return
    srcs = sources(cfg)
    if not srcs:
        notify(no_sources_message(), period=6000)
        return
    key = (id(note), word)
    if key in _in_flight:
        return
    _in_flight.add(key)
    media_have = mw.col.media.have
    audio_needed = fill.download_keys(needed, cfg)

    def word_unchanged() -> bool:
        # The user may have changed the word while we were busy.
        return fill.source_word(note_fields(note), profile) == word

    def write(changes: dict[str, str]) -> None:
        for fname, value in changes.items():
            note[fname] = value

        def reload(_=None) -> None:
            if getattr(editor, "note", None) is note:
                editor.loadNoteKeepingFocus()

        if note.id:
            # Existing note (or one already added): save it, then refresh the editor.
            CollectionOp(parent=editor.widget, op=lambda col: col.update_note(note)) \
                .success(reload).run_in_background(initiator=editor)
        else:
            # Add window: the note is saved when the user clicks Add.
            reload()

    # Step 1: text fields (offline DB: instant) -------------------------------
    def text_task() -> fill.FillResult:
        return fill.prepare(word, needed, cfg, srcs, media_have, audio=False)

    def text_done(fut) -> None:
        try:
            res: fill.FillResult = fut.result()
        except Exception as exc:  # noqa: BLE001
            _in_flight.discard(key)
            notify(f"lookup of “{word}” failed: {exc}", period=5000)
            return
        if not res.found:
            _in_flight.discard(key)
            notify(f"“{word}” was not found.")
            return
        if not word_unchanged():
            _in_flight.discard(key)
            return
        changes = fill.apply(note_fields(note), profile, res, mw.col.media.write_data)
        if changes:
            write(changes)
        if not audio_needed:
            _in_flight.discard(key)
            return
        # Step 2: recordings (network, throttled) ------------------------------
        _audio_pending.add(id(note))
        mw.taskman.run_in_background(
            lambda: fill.fetch_audio(res, audio_needed, cfg, media_have),
            audio_done, uses_collection=False)

    def audio_done(fut) -> None:
        _in_flight.discard(key)
        _audio_pending.discard(id(note))
        try:
            res: fill.FillResult = fut.result()
        except Exception as exc:  # noqa: BLE001
            notify(f"audio for “{word}” failed: {exc}", period=5000)
            return
        if res.errors:
            notify("some audio could not be downloaded:<br>" + summarize_errors(res.errors), period=6000)
        if not word_unchanged():
            return
        # Don't clobber audio the user added by hand in the meantime.
        still_empty = fill.needed_targets(note_fields(note), profile, overwrite=force or cfg.overwrite_existing, cfg=cfg)
        res.text = {}
        res.audio = {k: v for k, v in res.audio.items() if k in still_empty}
        res.tts = {k: v for k, v in res.tts.items() if k in still_empty}
        changes = fill.apply(note_fields(note), profile, res, mw.col.media.write_data)
        if changes:
            write(changes)

    mw.taskman.run_in_background(text_task, text_done)


# ------------------------------------------------------------------ hooks

def on_editor_did_init(editor: Any) -> None:
    _editors.add(editor)


def on_focus_lost(changed: bool, note: Note, field_idx: int) -> bool:
    try:
        cfg = config.load()
        if not cfg.auto_fill_on_focus_lost:
            return changed
        profile = cfg.find_profile(note_type_name(note), note.keys())
        if profile is None or note.keys()[field_idx] != profile.source:
            return changed
        editor = _editor_for(note)
        if editor is not None:
            fill_in_editor(editor, note, force=False, quiet=True)
    except Exception as exc:  # noqa: BLE001 - never let Anki drop our hook
        notify(f"error: {exc}")
    return changed


def _on_button(editor: Any) -> None:
    note = getattr(editor, "note", None)
    if note is not None:  # legacy editor
        fill_in_editor(editor, note, force=True, quiet=False)
        return
    # Experimental NewEditor: work on the saved note, if any.
    if not hasattr(editor, "get_note_info"):
        return

    def on_info(info) -> None:
        if not info.id:
            notify("In the experimental editor, new notes are filled when you click Add.")
            return
        saved = mw.col.get_note(info.id)
        fill_note_in_background(saved, force=True, after=lambda: editor.reload_note())

    editor.get_note_info(on_info)


def on_editor_did_init_buttons(buttons: list[str], editor: Any) -> None:
    buttons.append(
        editor.addButton(
            icon=None,
            cmd=BUTTON_CMD,
            func=_on_button,
            tip=f"Fill English IPA, audio & definitions ({SHORTCUT})",
            label="IPA",
            keys=SHORTCUT,
        )
    )


def fill_note_in_background(note: Note, *, force: bool, after=None) -> None:
    """Fill a saved note without an editor (used by the NewEditor button)."""
    cfg = config.load()
    profile = cfg.find_profile(note_type_name(note), note.keys())
    if profile is None:
        notify(f"No profile matches note type “{note_type_name(note)}”.")
        return
    srcs = sources(cfg)

    def op(col):
        fields = note_fields(note)
        needed = fill.needed_targets(fields, profile, overwrite=force or cfg.overwrite_existing, cfg=cfg)
        word = fill.source_word(fields, profile)
        res = fill.prepare(word, needed, cfg, srcs, col.media.have)
        for fname, value in fill.apply(fields, profile, res, col.media.write_data).items():
            note[fname] = value
        return col.update_note(note)

    CollectionOp(parent=mw, op=op).success(lambda _: after and after()).run_in_background()


def on_note_will_be_added(col, note: Note, deck_id) -> None:
    """Fill new notes on Add if focus-lost didn't (NewEditor, AnkiConnect, ...).

    Runs inside Anki's add operation on a background thread, so it may block
    briefly on the network; it does nothing when the fields are already filled.
    """
    try:
        cfg = config.load()
        if not cfg.fill_on_add:
            return
        profile = cfg.find_profile(note_type_name(note), note.keys())
        if profile is None:
            return
        fields = note_fields(note)
        needed = fill.needed_targets(fields, profile, overwrite=False, cfg=cfg)
        if id(note) in _audio_pending:
            # The editor is still downloading these; it saves them to the
            # note once it has been added. Don't block Add downloading twice.
            needed = [k for k in needed if k not in fill.AUDIO_KEYS]
        word = fill.source_word(fields, profile)
        if not needed or not word:
            return
        res = fill.prepare(word, needed, cfg, sources(cfg), col.media.have)
        for fname, value in fill.apply(fields, profile, res, col.media.write_data).items():
            note[fname] = value
    except Exception as exc:  # noqa: BLE001 - adding the note must still succeed
        print(f"English IPA: fill on add failed: {exc}")


def init() -> None:
    gui_hooks.editor_did_init.append(on_editor_did_init)
    gui_hooks.editor_did_init_buttons.append(on_editor_did_init_buttons)
    gui_hooks.editor_did_unfocus_field.append(on_focus_lost)
    from anki import hooks

    hooks.note_will_be_added.append(on_note_will_be_added)
