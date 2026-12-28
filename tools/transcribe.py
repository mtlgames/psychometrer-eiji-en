"""Japanese transcript of each movie with timings (faster-whisper large-v3 on CPU, VAD off).

    python -X utf8 tools/transcribe.py work/movies [SHARD COUNT]   # mNN.ja.tsv: start, end, no-speech prob., text

Run SHARD 0..COUNT-1 side by side: each takes every COUNT-th movie and 4 threads.
"""
import sys
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

def main(folder, shard=0, count=1):
    model = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=4)
    for wav in sorted(folder.glob("m??.wav"))[int(shard)::int(count)]:
        out = wav.with_suffix(".ja.tsv")
        if out.exists():
            continue
        with wave.open(str(wav)) as w:  # 16 kHz mono from movies.py
            audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        segments, _ = model.transcribe(audio, language="ja", vad_filter=False, condition_on_previous_text=False,
                                       word_timestamps=True)  # an initial_prompt of names came back as the text
        rows = [f"{s.words[0].start:.2f}\t{s.words[-1].end:.2f}\t{s.no_speech_prob:.2f}\t{s.text.strip()}"
                for s in segments if s.words]
        out.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        print(wav.name, len(rows), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
