import sys
import asyncio
import json
import socket
import threading
import numpy as np
import websockets
from config import DEEPGRAM_API_KEY

SAMPLE_RATE = 16000
FRAME_SAMPLES = 1600  # 100ms chunks


def build_dg_url(lang_code: str) -> str:
    lang_param = "multi" if lang_code == "auto" else lang_code
    return (
        "wss://api.deepgram.com/v1/listen"
        "?model=nova-3"
        f"&language={lang_param}"
        "&encoding=linear16"
        "&sample_rate=16000"
        "&channels=1"
        "&interim_results=true"
        "&endpointing=300"
        "&smart_format=true"
    )


def stream_device_to_deepgram(
    device,
    speaker: str,
    stop_event: threading.Event,
    mute_event: threading.Event,
    pause_event: threading.Event,
    lang_state: dict,
    on_interim,
    on_final=None,
):
    async def _run():
        while not stop_event.is_set():
            current_lang = lang_state.get("source", "en")
            url = build_dg_url(current_lang)
            try:
                async with websockets.connect(
                    url,
                    subprotocols=["token", DEEPGRAM_API_KEY],
                    family=socket.AF_INET,
                    open_timeout=30,
                    ping_interval=20,
                    ping_timeout=20,
                ) as ws:
                    print(f"[Deepgram {speaker}] Connected (lang={current_lang})", flush=True)

                    async def sender():
                        loop = asyncio.get_running_loop()
                        with device.recorder(samplerate=SAMPLE_RATE, channels=(2 if sys.platform == "win32" else 1)) as rec:
                            while not stop_event.is_set():
                                if lang_state.get("source", "en") != current_lang:
                                    await ws.close()
                                    return
                                data = await loop.run_in_executor(
                                    None, rec.record, FRAME_SAMPLES
                                )
                                if mute_event.is_set() or pause_event.is_set():
                                    pcm = np.zeros(FRAME_SAMPLES, dtype=np.int16)
                                else:
                                    pcm = (np.clip(data.flatten(), -1.0, 1.0) * 32767).astype(np.int16)
                                await ws.send(pcm.tobytes())

                    async def receiver():
                        async for raw in ws:
                            if stop_event.is_set() or lang_state.get("source", "en") != current_lang:
                                break
                            msg = json.loads(raw)
                            if msg.get("type") != "Results":
                                continue
                            alt = msg.get("channel", {}).get("alternatives", [{}])[0]
                            transcript = alt.get("transcript", "").strip()
                            if not transcript:
                                continue
                            if msg.get("is_final"):
                                on_final(speaker, transcript)
                            else:
                                on_interim(speaker, transcript)

                    await asyncio.gather(sender(), receiver())
            except Exception as e:
                if not stop_event.is_set():
                    print(f"[Deepgram {speaker}] Reconnecting: {e}", flush=True)
                    await asyncio.sleep(1.5)

    asyncio.run(_run())
