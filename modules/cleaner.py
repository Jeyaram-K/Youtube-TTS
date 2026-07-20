import re
from typing import List
from modules.parser import SubtitleSegment

class TextCleaner:
    @staticmethod
    def clean_text(text: str) -> str:
        """
        Cleans subtitle text:
        - Removes XML/HTML tags (like <v Speaker>, <c>, etc.)
        - Removes inline VTT timestamps (like <00:00:10.000>)
        - Removes layout/formatting details
        - Normalizes whitespaces
        """
        if not text:
            return ""

        # 1. Remove XML/HTML tags and inline timestamps (e.g. <c> or <00:00:08.480>)
        cleaned = re.sub(r'<[^>]+>', '', text)

        # 2. Remove VTT formatting options (like align:start position:0%)
        # Though these are usually on the timestamp line, sometimes they leak into text in custom parsers
        cleaned = re.sub(r'align:\S+|position:\S+|size:\S+|line:\S+', '', cleaned)

        # 3. Replace multiple spaces and newlines with a single space
        cleaned = re.sub(r'\s+', ' ', cleaned)

        # 4. Strip leading/trailing spaces
        cleaned = cleaned.strip()

        return cleaned

    @classmethod
    def clean_segments(cls, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """
        Cleans the text of all segments and filters out empty ones.
        """
        cleaned_segments = []
        for seg in segments:
            cleaned_text = cls.clean_text(seg.text)
            if cleaned_text:
                cleaned_segments.append(SubtitleSegment(
                    start_sec=seg.start_sec,
                    end_sec=seg.end_sec,
                    text=cleaned_text
                ))
        return cleaned_segments
