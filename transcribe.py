"""Turn an MP3 into timestamped text with Whisper on an ordinary processor. Works in pieces so it can be resumed."""
import shutil
import time

import numpy as np

from common import CONFIG, DATA, read, write
from feeds import get

RATE, PIECE, SEARCH = 16000, 600, 20  # samples a second; seconds per piece; seconds searched for a quiet cut
_model = None


def download(name, url):
    path = DATA / "audio" / f"{name}.mp3"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        for attempt in (1, 2):
            try:
                with get(url, 120) as response, part.open("wb") as f:
                    shutil.copyfileobj(response, f)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(5)
        part.replace(path)
    return path


def load(path):
    import miniaudio
    sound = miniaudio.decode_file(str(path), output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1, sample_rate=RATE)
    return np.array(sound.samples, dtype=np.float32)


def cuts(audio):
    """Piece edges in samples, each moved to the quietest half second nearby so no word is split."""
    edges, half = [0], RATE // 2
    while len(audio) - edges[-1] > (PIECE + SEARCH) * RATE:
        end = edges[-1] + PIECE * RATE
        zone = audio[end - SEARCH * RATE:end]
        loud = np.square(zone[:len(zone) // half * half]).reshape(-1, half).mean(axis=1)
        edges.append(end - SEARCH * RATE + int(loud.argmin()) * half + half // 2)
    return edges + [len(audio)]


def model():
    global _model
    if _model is None:
        from faster_whisper import BatchedInferencePipeline, WhisperModel
        _model = BatchedInferencePipeline(WhisperModel(CONFIG["whisper_model"], device="cpu", compute_type="int8"))
    return _model


def transcribe(name, path, deadline):
    """Return True when the transcript is finished, False if time ran out first."""
    if (DATA / "transcripts" / f"{name}.json").exists():
        return True
    audio = load(path)
    edges = cuts(audio)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        piece = f"{name}.{i}"
        if (DATA / "pieces" / f"{piece}.json").exists():
            continue
        if time.time() > deadline:
            return False
        began = time.time()
        found, _ = model().transcribe(audio[a:b], language="en", batch_size=8, without_timestamps=False)
        write("pieces", piece, [[round(s.start + a / RATE, 2), round(s.end + a / RATE, 2), s.text.strip()] for s in found])
        print(f"{name}: part {i + 1} of {len(edges) - 1}, {(b - a) / RATE / 60:.0f} min in {time.time() - began:.0f}s", flush=True)
    rows = [r for i in range(len(edges) - 1) for r in read("pieces", f"{name}.{i}")]
    if not rows:
        raise ValueError("no speech found")
    write("transcripts", name, {"duration": len(audio) / RATE, "segments": [
        {"id": i, "start": s, "end": e, "text": t} for i, (s, e, t) in enumerate(rows)]})
    return True
