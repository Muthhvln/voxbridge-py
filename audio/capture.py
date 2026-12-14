import io
import queue
import threading
import wave
import numpy as np
import soundcard as sc

SAMPLE_RATE = 16000
FRAME_MS = 100
FRAME_SAMPLES = int(SAMPLE_RATE * FRAME_MS / 1000)
SPEECH_THRESHOLD = 0.015      # Voice vs background noise threshold
SILENCE_FRAMES_TO_END = 5     # 0.5s silence = end of phrase
MAX_SPEECH_FRAMES = 25        # Max 2.5s per chunk for fast word-by-word feel
MIN_SPEECH_FRAMES = 4         # Ignore <0.4s clicks/pops


def to_wav_bytes(data: np.ndarray) -> bytes:
    pcm = (np.clip(data, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def get_devices():
    mic = sc.default_microphone()
    speaker = sc.default_speaker()
    loopback = sc.get_microphone(id=speaker.name, include_loopback=True)
    return mic, loopback


def record_loop(device, label: str, out_queue: queue.Queue, stop_event: threading.Event, mute_event: threading.Event):
    with device.recorder(samplerate=SAMPLE_RATE, channels=1) as rec:
        speech_frames = []
        silence_count = 0

        while not stop_event.is_set():
            frame = rec.record(numframes=FRAME_SAMPLES).flatten()

            if mute_event.is_set():
                speech_frames.clear()
                silence_count = 0
                continue

            rms = float(np.sqrt(np.mean(frame ** 2)))

            if rms >= SPEECH_THRESHOLD:
                speech_frames.append(frame)
                silence_count = 0
            elif speech_frames:
                speech_frames.append(frame)
                silence_count += 1

            should_flush = (
                (len(speech_frames) >= MAX_SPEECH_FRAMES) or
                (len(speech_frames) >= MIN_SPEECH_FRAMES and silence_count >= SILENCE_FRAMES_TO_END)
            )

            if should_flush:
                audio_chunk = np.concatenate(speech_frames)
                speech_frames.clear()
                silence_count = 0
                wav_bytes = to_wav_bytes(audio_chunk)
                out_queue.put((label, wav_bytes))
            elif silence_count >= SILENCE_FRAMES_TO_END:
                speech_frames.clear()
                silence_count = 0
