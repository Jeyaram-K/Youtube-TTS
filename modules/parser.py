from dataclasses import dataclass
from pathlib import Path
from typing import List
import pysrt
import webvtt
from loguru import logger

@dataclass
class SubtitleSegment:
    start_sec: float
    end_sec: float
    text: str

def parse_time_to_seconds(time_str: str) -> float:
    """Converts HH:MM:SS.mmm or MM:SS.mmm to seconds."""
    time_str = time_str.replace(',', '.')  # Handle comma as decimal separator in SRT
    parts = time_str.split(':')
    if len(parts) == 3:
        h, m, s = parts
        return float(h) * 3600 + float(m) * 60 + float(s)
    elif len(parts) == 2:
        m, s = parts
        return float(m) * 60 + float(s)
    else:
        return float(time_str)

class SubtitleParser:
    @staticmethod
    def parse(file_path: Path, latency_shift: float = 0.0) -> List[SubtitleSegment]:
        """
        Parses subtitle file (SRT or VTT) and extracts segments.
        """
        if not file_path or not file_path.exists():
            raise FileNotFoundError(f"Subtitle file not found: {file_path}")

        suffix = file_path.suffix.lower()
        segments = []

        if suffix == '.srt':
            logger.info(f"Parsing SRT subtitle file: {file_path.name}")
            try:
                subs = pysrt.open(str(file_path), encoding='utf-8')
            except UnicodeDecodeError:
                # Try fallback encoding
                subs = pysrt.open(str(file_path), encoding='latin-1')
                
            for sub in subs:
                start_sec = sub.start.hours * 3600 + sub.start.minutes * 60 + sub.start.seconds + sub.start.milliseconds / 1000.0
                end_sec = sub.end.hours * 3600 + sub.end.minutes * 60 + sub.end.seconds + sub.end.milliseconds / 1000.0
                segments.append(SubtitleSegment(
                    start_sec=start_sec,
                    end_sec=end_sec,
                    text=sub.text
                ))
                
        elif suffix == '.vtt':
            logger.info(f"Parsing VTT subtitle file: {file_path.name}")
            vtt = webvtt.read(str(file_path))
            for caption in vtt:
                start_sec = parse_time_to_seconds(caption.start)
                end_sec = parse_time_to_seconds(caption.end)
                segments.append(SubtitleSegment(
                    start_sec=start_sec,
                    end_sec=end_sec,
                    text=caption.text
                ))
        else:
            raise ValueError(f"Unsupported subtitle format: {suffix}")

        logger.info(f"Successfully parsed {len(segments)} raw subtitle segments. Re-grouping into sentence boundaries (period-to-period)...")
        
        # Re-grouping by sentence boundaries
        words_with_timing = []
        for i, seg in enumerate(segments):
            text = seg.text.strip()
            if not text:
                continue
            
            raw_words = text.split()
            if not raw_words:
                continue
                
            # If there is a next segment, use its start time as the upper bound to prevent overlap
            if i < len(segments) - 1:
                next_start = segments[i+1].start_sec
                anchor_end = next_start if next_start > seg.start_sec else seg.end_sec
            else:
                anchor_end = seg.end_sec
                
            duration = anchor_end - seg.start_sec
            if duration <= 0:
                duration = seg.end_sec - seg.start_sec
                
            total_chars = sum(len(w) for w in raw_words)
            current_time = seg.start_sec
            
            for w in raw_words:
                w_len = len(w)
                w_dur = (w_len / total_chars) * duration if total_chars > 0 else (duration / len(raw_words))
                words_with_timing.append({
                    'word': w,
                    'start_sec': current_time,
                    'end_sec': current_time + w_dur
                })
                current_time += w_dur

        sentence_segments = []
        current_sentence_words = []
        sentence_start = None
        sentence_endings = ('.', '?', '!')

        for item in words_with_timing:
            word = item['word']
            if len(current_sentence_words) == 0:
                sentence_start = item['start_sec']
            current_sentence_words.append(word)
            
            if word.endswith(sentence_endings) or any(p in word for p in sentence_endings):
                sentence_text = " ".join(current_sentence_words)
                shifted_start = max(0.0, sentence_start - latency_shift)
                shifted_end = max(0.0, item['end_sec'] - latency_shift)
                sentence_segments.append(SubtitleSegment(
                    start_sec=shifted_start,
                    end_sec=shifted_end,
                    text=sentence_text
                ))
                current_sentence_words = []

        if current_sentence_words:
            sentence_text = " ".join(current_sentence_words)
            shifted_start = max(0.0, sentence_start - latency_shift)
            shifted_end = max(0.0, words_with_timing[-1]['end_sec'] - latency_shift)
            sentence_segments.append(SubtitleSegment(
                start_sec=shifted_start,
                end_sec=shifted_end,
                text=sentence_text
            ))

        logger.info(f"Grouped into {len(sentence_segments)} sentence segments.")
        return sentence_segments
