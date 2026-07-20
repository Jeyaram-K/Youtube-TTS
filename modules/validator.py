import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
from loguru import logger
from config import Config
from modules.parser import SubtitleSegment

class DatasetValidator:
    def __init__(self, config: Config):
        self.config = config

    def validate_and_filter(
        self, 
        segmented_data: List[Tuple[Path, SubtitleSegment, float]]
    ) -> Tuple[List[Tuple[Path, SubtitleSegment, float]], Dict[str, int]]:
        """
        Validates segmented files and texts.
        Returns:
            - List of valid segments (path, segment_info, duration)
            - Dictionary of rejection reason counts
        """
        valid_segments = []
        stats = {
            "empty_text": 0,
            "too_short": 0,
            "too_long": 0,
            "corrupt_audio": 0,
            "overlaps_logged": 0
        }

        # 1. Overlap Check (does not reject, just warns as per guidelines since conversational/audiobook speech overlaps frequently)
        # We sort by start time to check overlaps
        sorted_data = sorted(segmented_data, key=lambda x: x[1].start_sec)
        for i in range(len(sorted_data) - 1):
            curr_seg = sorted_data[i][1]
            next_seg = sorted_data[i+1][1]
            if curr_seg.end_sec > next_seg.start_sec:
                logger.warning(
                    f"Subtitle timestamp overlap detected: Segment {i+1} "
                    f"({curr_seg.start_sec:.2f}s -> {curr_seg.end_sec:.2f}s) overlaps with "
                    f"Segment {i+2} ({next_seg.start_sec:.2f}s -> {next_seg.end_sec:.2f}s)"
                )
                stats["overlaps_logged"] += 1

        # 2. Individual validation checks
        for path, seg, duration in segmented_data:
            # QC-001: Empty text check
            if not seg.text or not seg.text.strip():
                logger.warning(f"Rejected segment {path.name}: Empty text.")
                stats["empty_text"] += 1
                # Try to clean up empty audio clip
                self._safe_delete(path)
                continue

            # QC-003: Duration checks
            if duration < self.config.min_duration:
                logger.warning(f"Rejected segment {path.name}: Duration {duration:.2f}s is less than min {self.config.min_duration}s.")
                stats["too_short"] += 1
                self._safe_delete(path)
                continue
                
            if duration > self.config.max_duration:
                logger.warning(f"Rejected segment {path.name}: Duration {duration:.2f}s is greater than max {self.config.max_duration}s.")
                stats["too_long"] += 1
                self._safe_delete(path)
                continue

            # QC-002: Audio corruption check (file exists, is not 0 bytes, has standard WAV header size at least)
            if not path.exists():
                logger.error(f"Rejected segment {path.name}: File does not exist.")
                stats["corrupt_audio"] += 1
                continue

            file_size = path.stat().st_size
            if file_size < 44:  # A valid WAV file must be at least 44 bytes (header size)
                logger.error(f"Rejected segment {path.name}: File size ({file_size} bytes) is too small / corrupt.")
                stats["corrupt_audio"] += 1
                self._safe_delete(path)
                continue

            # Valid segment
            valid_segments.append((path, seg, duration))

        logger.info(f"Validation summary: {len(valid_segments)} accepted, {sum(stats.values()) - stats['overlaps_logged']} rejected.")
        return valid_segments, stats

    def _safe_delete(self, path: Path):
        """Helper to delete rejected files."""
        try:
            if path.exists():
                os.remove(path)
        except Exception as e:
            logger.warning(f"Failed to delete rejected file {path}: {str(e)}")
