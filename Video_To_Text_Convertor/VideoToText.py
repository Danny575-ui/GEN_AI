import os
import sys
import tempfile
from pathlib import Path
from pydub import AudioSegment
import whisper
from tqdm import tqdm

CHUNK_LENGTH_MS = 5 * 60 * 1000
WHISPER_MODEL = "medium"
SRT_SEGMENT_SECONDS = 10

def extract_audio(video_path, out_audio_path):
    audio = AudioSegment.from_file(video_path)
    audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
    audio.export(out_audio_path, format="wav")
    return out_audio_path

def split_audio(wav_path, chunk_length_ms, out_dir):
    audio = AudioSegment.from_wav(wav_path)
    duration_ms = len(audio)
    os.makedirs(out_dir, exist_ok=True)
    chunks = []
    start = 0
    idx = 0
    while start < duration_ms:
        end = min(start + chunk_length_ms, duration_ms)
        chunk = audio[start:end]
        chunk_path = os.path.join(out_dir, f"chunk_{idx:03d}.wav")
        chunk.export(chunk_path, format="wav")
        chunks.append((chunk_path, start/1000.0, end/1000.0))
        idx += 1
        start = end
    return chunks

def transcribe_chunks(model, chunks):
    results = []
    for wav_path, start_sec, end_sec in tqdm(chunks):
        res = model.transcribe(wav_path, language=None)
        if "segments" in res:
            for seg in res["segments"]:
                results.append({
                    "start": seg["start"] + start_sec,
                    "end": seg["end"] + start_sec,
                    "text": seg["text"].strip()
                })
        else:
            results.append({
                "start": start_sec,
                "end": end_sec,
                "text": res.get("text", "").strip()
            })
    results.sort(key=lambda x: x["start"])
    return results

def merge_text(segments):
    return "\n\n".join([seg["text"] for seg in segments])

def write_srt(segments, out_srt_path):
    def fmt(t):
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = int(t % 60)
        ms = int((t - int(t)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    srt_items = []
    idx = 1
    i = 0
    n = len(segments)
    while i < n:
        start = segments[i]["start"]
        text_acc = [segments[i]["text"]]
        end = segments[i]["end"]
        j = i + 1
        while j < n and (end - start) < SRT_SEGMENT_SECONDS:
            end = segments[j]["end"]
            text_acc.append(segments[j]["text"])
            j += 1
        srt_items.append({
            "index": idx,
            "start": start,
            "end": end,
            "text": " ".join(text_acc)
        })
        idx += 1
        i = j

    with open(out_srt_path, "w", encoding="utf-8") as f:
        for item in srt_items:
            f.write(f"{item['index']}\n")
            f.write(f"{fmt(item['start'])} --> {fmt(item['end'])}\n")
            f.write(f"{item['text']}\n\n")

def safe_filename(p):
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in p)

def main(video_path):
    base = Path(video_path).stem
    base_safe = safe_filename(base)
    out_txt = base_safe + ".txt"
    out_srt = base_safe + ".srt"

    with tempfile.TemporaryDirectory() as tmp:
        audio_path = os.path.join(tmp, base_safe + ".wav")
        extract_audio(video_path, audio_path)
        audio = AudioSegment.from_wav(audio_path)
        dur_ms = len(audio)

        if dur_ms > CHUNK_LENGTH_MS:
            chunks = split_audio(audio_path, CHUNK_LENGTH_MS, os.path.join(tmp, "chunks"))
        else:
            chunks = [(audio_path, 0.0, dur_ms/1000.0)]

        model = whisper.load_model(WHISPER_MODEL)
        segments = transcribe_chunks(model, chunks)
        transcript_text = merge_text(segments)

        with open(out_txt, "w", encoding="utf-8") as f:
            f.write(transcript_text)

        write_srt(segments, out_srt)

        print("Saved transcript:", out_txt)
        print("Saved subtitles:", out_srt)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python video_to_text.py input_video.mp4")
        sys.exit(1)
    main(sys.argv[1])
