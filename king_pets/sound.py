"""Click-to-speak: speaks an object's name (or, for the Alphabet/Numbers
tiles, the current letter/number) aloud using the OS's own offline
text-to-speech voice (SAPI5 on Windows) - see actors.PetActor.mousePressEvent
and .step(). Gated by the single global "Sound" setting (cfg["sound_enabled"],
checked by the caller, not here) plus the "Click-through" setting being off.

speak() never raises - a TTS backend problem must never crash a click - but
it no longer swallows failures silently. Every attempt (success or failure)
is recorded in last_error()/last_ok() so the Settings window's "Test sound"
button (see ui.py) can tell the user *why* nothing was heard instead of
leaving them guessing, which is exactly what used to happen here: construction
and .say() failures were caught and discarded with no trace at all.
"""
_tts = None
_QTS = None             # the QTextToSpeech class itself, cached once imported (see _is_speaking)
_tried = False
_last_error = None     # None while untested; "" after a successful attempt; a message on failure
_last_text = None


def last_error():
    """None if speak() hasn't been tried yet, "" if the last attempt succeeded,
    or a short human-readable reason if it failed."""
    return _last_error


def last_ok():
    return _last_error == ""


def _is_speaking(tts, qts_cls):
    """True only if the backend is actually mid-utterance right now. Used to
    avoid an unconditional .stop() before every .say() - see the comment in
    speak() below for why that mattered."""
    try:
        state = tts.state()
    except Exception:
        return False
    speaking = getattr(getattr(qts_cls, "State", qts_cls), "Speaking", None)
    return speaking is not None and state == speaking


def speak(text):
    global _tts, _QTS, _tried, _last_error, _last_text
    if not text:
        return
    _last_text = text
    if not _tried:
        _tried = True
        try:
            from PySide6.QtTextToSpeech import QTextToSpeech
            _QTS = QTextToSpeech
            _tts = QTextToSpeech()
            try:
                # Construction can "succeed" with zero usable voices (e.g. no
                # SAPI5 voices installed on Windows, or the engine plugin not
                # bundled in a PyInstaller build) - that's the exact kind of
                # failure the old code masked completely. Catch it here too.
                if not _tts.availableVoices():
                    _last_error = "text-to-speech engine has no voices installed"
            except Exception:
                pass    # availableVoices() itself failing isn't fatal - say() below still gets tried
            try:
                # Best-effort: if the backend reports an async error later
                # (common - TTS speaks on its own timer, not inline with
                # .say()), capture it instead of leaving last_error() stuck
                # on a stale "" from an earlier, actually-successful call.
                _tts.errorOccurred.connect(
                    lambda reason, msg: globals().__setitem__("_last_error", msg or str(reason)))
            except Exception:
                pass
        except Exception as e:
            _tts = None
            _last_error = f"no text-to-speech engine available ({e})"
            return
    if _tts is None:
        _last_error = "no text-to-speech engine available"
        return
    try:
        # Only interrupt an utterance that's actually still playing.
        # Unconditionally calling .stop() right before every .say() - even
        # when nothing was speaking - was adding a real, audible delay before
        # the next name started playing (every single time, not just the
        # first), which is what Random Showcase's "audio delay for each
        # character" turned out to be.
        if _is_speaking(_tts, _QTS):
            _tts.stop()
        _tts.say(text)
        if _last_error is None:
            _last_error = ""
    except Exception as e:
        _last_error = f"text-to-speech failed ({e})"
