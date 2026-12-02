"""English IPA & pronunciation add-on for Anki."""

try:
    from aqt import mw
except ImportError:  # imported outside Anki (tests, build tools)
    mw = None

if mw is not None:
    from . import main

    main.init()
