import subprocess
from pathlib import Path
from typing import List, Tuple
from loguru import logger
from config import Config
from modules.parser import SubtitleSegment

class AudioSegmenter:
    def __init__(self, config: Config):
        self.config = config

    def segment(self, input_audio: Path, segments: List[SubtitleSegment], output_audio_dir: Path) -> List[Tuple[Path, SubtitleSegment, float]]:
        """
        Splits the main audio file into small segments based on the timestamps.
        Only keeps segments that match the duration filters.
        Returns:
            List of Tuples (segment_file_path, original_segment, duration)
        """
        output_audio_dir.mkdir(parents=True, exist_ok=True)
        results = []

        logger.info(f"Starting audio segmentation using ffmpeg. Output dir: {output_audio_dir}")

        for idx, seg in enumerate(segments, 1):
            duration = seg.end_sec - seg.start_sec
            
            # Check duration filter before cutting to save time
            if duration < self.config.min_duration or duration > self.config.max_duration:
                continue

            # Format filename to zero-padded 6 digits
            filename = f"{idx:06d}.{self.config.audio_format}"
            output_file = output_audio_dir / filename

            # Build ffmpeg command
            # -ss and -to before -i enables fast seeking (much faster for large audiobooks)
            # -ar converts sample rate, -ac converts channels
            cmd = [
                'ffmpeg',
                '-y',
                '-loglevel', 'error',
                '-ss', f"{seg.start_sec:.3f}",
                '-to', f"{seg.end_sec:.3f}",
                '-i', str(input_audio),
                '-ar', str(self.config.sample_rate),
                '-ac', str(self.config.channels),
                str(output_file)
            ]

            try:
                # Run ffmpeg command
                subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                
                # Double-check file exists and is not empty
                if output_file.exists() and output_file.stat().st_size > 0:
                    results.append((output_file, seg, duration))
                else:
                    logger.warning(f"Segment file {filename} was created but is empty or does not exist.")
            except subprocess.CalledProcessError as e:
                stderr = e.stderr.decode().strip()
                logger.error(f"FFmpeg error for segment {filename}: {stderr}")
            except Exception as e:
                logger.error(f"Error cutting segment {filename}: {str(e)}")

        logger.info(f"Completed segmentation. Successfully generated {len(results)} audio segments.")
        return results
