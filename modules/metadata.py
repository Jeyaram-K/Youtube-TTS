import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple
from loguru import logger
from config import Config
from modules.parser import SubtitleSegment

class DatasetBuilder:
    def __init__(self, config: Config):
        self.config = config

    def build(
        self, 
        valid_data: List[Tuple[Path, SubtitleSegment, float]], 
        validation_stats: Dict[str, int],
        info: Dict[str, Any]
    ) -> Tuple[Path, Path]:
        """
        Creates metadata.csv and stats.json inside output_dir.
        """
        # Ensure directories exist
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        
        metadata_csv = self.config.output_dir / "metadata.csv"
        stats_json = self.config.output_dir / "stats.json"

        # 1. Generate metadata.csv
        logger.info(f"Generating metadata.csv at: {metadata_csv}")
        with open(metadata_csv, mode='w', encoding='utf-8', newline='') as f:
            # Using | as delimiter (standard for Coqui TTS / LJSpeech style datasets)
            writer = csv.writer(f, delimiter='|')
            
            # Check if user wants a header row (standard metadata.csv sometimes doesn't have it, but configurable)
            if not self.config.no_header:
                writer.writerow(["filename", "text"])
                
            for path, seg, _ in valid_data:
                writer.writerow([path.name, seg.text])

        # 2. Compute statistics
        durations = [dur for _, _, dur in valid_data]
        total_duration = sum(durations)
        avg_duration = total_duration / len(durations) if durations else 0.0
        min_duration = min(durations) if durations else 0.0
        max_duration = max(durations) if durations else 0.0

        stats_data = {
            "source": {
                "url": info.get('webpage_url', self.config.youtube_url),
                "title": info.get('title', 'Unknown Title'),
                "id": info.get('id', 'Unknown ID'),
                "uploader": info.get('uploader', 'Unknown Uploader'),
                "duration_sec": info.get('duration', 0)
            },
            "dataset_stats": {
                "total_segments_processed": len(valid_data) + sum(validation_stats.values()) - validation_stats.get('overlaps_logged', 0),
                "accepted_segments": len(valid_data),
                "rejected_segments": sum(validation_stats.values()) - validation_stats.get('overlaps_logged', 0),
                "total_duration_sec": round(total_duration, 2),
                "avg_duration_sec": round(avg_duration, 2),
                "min_duration_sec": round(min_duration, 2),
                "max_duration_sec": round(max_duration, 2),
                "overlaps_detected": validation_stats.get('overlaps_logged', 0)
            },
            "rejections": {
                "empty_text": validation_stats.get("empty_text", 0),
                "too_short": validation_stats.get("too_short", 0),
                "too_long": validation_stats.get("too_long", 0),
                "corrupt_audio": validation_stats.get("corrupt_audio", 0)
            },
            "pipeline_config": {
                "sample_rate": self.config.sample_rate,
                "channels": self.config.channels,
                "audio_format": self.config.audio_format,
                "min_duration_limit": self.config.min_duration,
                "max_duration_limit": self.config.max_duration
            },
            "created_at": datetime.now().isoformat()
        }

        logger.info(f"Generating stats.json at: {stats_json}")
        with open(stats_json, mode='w', encoding='utf-8') as f:
            json.dump(stats_data, f, indent=2, ensure_ascii=False)

        logger.info("Dataset files successfully built.")
        return metadata_csv, stats_json
