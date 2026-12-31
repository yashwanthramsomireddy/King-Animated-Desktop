"""Letter/number narration for the Alphabet/Numbers objects: speaks a single
character aloud using the OS's own offline text-to-speech voice (SAPI5 on
Windows) when that object's Play button is on - see actors.PetActor.step().
There is no app-wide "sound" setting: this always just tries, and silently
does nothing if the platform has no TTS voices or the QtTextToSpeech module
isn't available, since narration is a bonus on top of the tile's own
animation, never something the app depends on to work.
"""
_tts = None
_tried = False


def speak(text):
    global _tts, _tried
    if not text:
        return
    if not _tried:
        _tried = True
        try:
            from PySide6.QtTextToSpeech import QTextToSpeech
            _tts = QTextToSpeech()
        except Exception:
            _tts = None
    if _tts is not None:
        try:
            _tts.stop()
            _tts.say(text)
        except Exception:
            pass
