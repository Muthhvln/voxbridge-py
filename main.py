import queue
import signal
import sys
import threading
from datetime import datetime
from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import QApplication

from audio.capture import get_devices
from config import TARGET_LANG
from pipeline.stt import stream_device_to_deepgram
from pipeline.translate import translate_text
from storage.db import init_db, save_entry
from ui.hud import FloatingHUD


class InterimBridge(QObject):
    interim_ready = Signal(str, str)


class TranslationWorker(QThread):
    caption_ready = Signal(str, str, str, str)

    def __init__(self, text_queue: queue.Queue, stop_event: threading.Event):
        super().__init__()
        self.text_queue = text_queue
        self.stop_event = stop_event
        self.target_lang = TARGET_LANG or "ta"

    def set_target_lang(self, lang_code: str):
        self.target_lang = lang_code

    def run(self):
        while not self.stop_event.is_set():
            try:
                speaker, original = self.text_queue.get(timeout=0.3)
            except queue.Empty:
                continue

            print(f"[STT] {speaker}: {original}", flush=True)
            translated = translate_text(original, target_lang=self.target_lang)
            print(f"[TR]  {translated}", flush=True)

            ts = datetime.now().strftime("%H:%M:%S")
            save_entry(ts, speaker, original, translated)
            self.caption_ready.emit(ts, speaker, original, translated)


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    init_db()

    text_q = queue.Queue()
    stop_event = threading.Event()
    mic_mute_event = threading.Event()
    remote_mute_event = threading.Event()
    pause_event = threading.Event()
    lang_state = {"source": "en"}

    app = QApplication(sys.argv)
    hud = FloatingHUD()
    bridge = InterimBridge()
    worker = TranslationWorker(text_q, stop_event)

    bridge.interim_ready.connect(hud.update_interim)
    worker.caption_ready.connect(hud.append_caption)
    hud.toggle_pause.connect(lambda p: pause_event.set() if p else pause_event.clear())
    hud.toggle_pause.emit(True)
    hud.source_language_changed.connect(lambda code: lang_state.__setitem__("source", code))
    hud.toggle_mic_mute.connect(lambda m: mic_mute_event.set() if m else mic_mute_event.clear())
    hud.toggle_remote_mute.connect(lambda m: remote_mute_event.set() if m else remote_mute_event.clear())
    hud.language_changed.connect(worker.set_target_lang)

    mic, loopback = get_devices()

    on_interim = lambda spk, txt: bridge.interim_ready.emit(spk, txt)
    on_final = lambda spk, txt: text_q.put((spk, txt))

    threading.Thread(
        target=stream_device_to_deepgram,
        args=(mic, "You", stop_event, mic_mute_event, pause_event, lang_state, on_interim, on_final),
        daemon=True,
    ).start()
    threading.Thread(
        target=stream_device_to_deepgram,
        args=(loopback, "Remote", stop_event, remote_mute_event, pause_event, lang_state, on_interim, on_final),
        daemon=True,
    ).start()

    worker.start()
    hud.showMaximized()

    exit_code = app.exec()
    stop_event.set()
    worker.wait(2000)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
