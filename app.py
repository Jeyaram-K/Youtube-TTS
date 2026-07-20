import argparse
import os
import shutil
import sys
from pathlib import Path
from loguru import logger

from config import Config
from modules.downloader import Downloader
from modules.parser import SubtitleParser
from modules.cleaner import TextCleaner
from modules.segmenter import AudioSegmenter
from modules.validator import DatasetValidator
from modules.metadata import DatasetBuilder

def setup_logger():
    """Sets up loguru configuration."""
    logger.remove()
    logger.add(sys.stdout, format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level:7}</level> | <cyan>{message}</cyan>", level="INFO")

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automated Audiobook-to-TTS Dataset Pipeline")
    parser.add_argument("url", type=str, help="YouTube video URL")
    parser.add_argument("--output", type=str, default="datasets", help="Final dataset directory (default: datasets)")
    parser.add_argument("--lang", type=str, default="auto", help="Subtitle language code, e.g., 'ta', 'en' (default: auto)")
    parser.add_argument("--min-duration", type=float, default=1.0, help="Min clip duration in seconds (default: 1.0)")
    parser.add_argument("--max-duration", type=float, default=20.0, help="Max clip duration in seconds (default: 20.0)")
    parser.add_argument("--sample-rate", type=int, default=22050, help="Target audio sample rate in Hz (default: 22050)")
    parser.add_argument("--channels", type=int, default=1, choices=[1, 2], help="Target channels (1: mono, 2: stereo, default: 1)")
    parser.add_argument("--format", type=str, default="wav", choices=["wav", "flac"], help="Output audio format (default: wav)")
    parser.add_argument("--no-header", action="store_true", help="Omit header row from metadata.csv")
    parser.add_argument("--keep-raw", action="store_true", help="Keep raw downloads in outputs/ folder")
    parser.add_argument("--latency-shift", type=float, default=0.18, help="Shift timestamps earlier in seconds (default: 0.18)")
    return parser.parse_args()

def main():
    setup_logger()
    args = parse_args()

    # Build Config
    config = Config(
        youtube_url=args.url,
        subtitle_lang=args.lang,
        sample_rate=args.sample_rate,
        channels=args.channels,
        audio_format=args.format,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
        latency_shift=args.latency_shift,
        output_dir=Path(args.output),
        no_header=args.no_header,
        keep_raw=args.keep_raw
    )

    logger.info("Starting Audiobook-to-TTS Dataset Pipeline")
    
    try:
        # Step 1: Download
        downloader = Downloader(config)
        audio_path, subtitle_path, info = downloader.download(config.youtube_url)
        
        if not subtitle_path:
            logger.error("Pipeline aborted: Subtitle file is missing or not downloaded.")
            sys.exit(1)

        # Step 2: Parse
        raw_segments = SubtitleParser.parse(subtitle_path, config.latency_shift)
        if not raw_segments:
            logger.error("Pipeline aborted: No subtitle segments found to parse.")
            sys.exit(1)

        # Step 3: Clean Text
        cleaned_segments = TextCleaner.clean_segments(raw_segments)
        if not cleaned_segments:
            logger.error("Pipeline aborted: All subtitle segments were filtered out during text cleaning.")
            sys.exit(1)

        # Step 4: Segment Audio
        audio_output_dir = config.output_dir / "audio"
        segmenter = AudioSegmenter(config)
        segmented_data = segmenter.segment(audio_path, cleaned_segments, audio_output_dir)
        
        if not segmented_data:
            logger.error("Pipeline aborted: Audio segmentation failed to generate any valid clips.")
            sys.exit(1)

        # Step 5: Validate
        validator = DatasetValidator(config)
        valid_segments, validation_stats = validator.validate_and_filter(segmented_data)
        
        if not valid_segments:
            logger.error("Pipeline aborted: Zero valid segments after quality checks.")
            sys.exit(1)

        # Step 6: Build Dataset Metadata and Stats
        builder = DatasetBuilder(config)
        csv_path, stats_path = builder.build(valid_segments, validation_stats, info)

        # Step 7: Clean up raw files if requested
        if not config.keep_raw:
            raw_video_dir = audio_path.parent
            logger.info(f"Cleaning up raw download folder: {raw_video_dir}")
            try:
                shutil.rmtree(raw_video_dir)
            except Exception as e:
                logger.warning(f"Could not remove raw directory {raw_video_dir}: {str(e)}")

        logger.info("==================================================")
        logger.info("PIPELINE COMPLETED SUCCESSFULLY!")
        logger.info(f"Dataset generated at: {config.output_dir.resolve()}")
        logger.info(f"Total audio segments: {len(valid_segments)}")
        logger.info(f"Metadata file: {csv_path.name}")
        logger.info(f"Stats file: {stats_path.name}")
        logger.info("==================================================")

    except Exception as e:
        logger.exception(f"Pipeline failed with unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
