import os
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Config:
    # YouTube URL to process
    youtube_url: str = ""
    
    # Subtitle configuration
    subtitle_lang: str = "auto"  # 'auto' to download all, or specific code like 'ta', 'en'
    
    # Audio configuration
    sample_rate: int = 22050
    channels: int = 1  # 1 for mono, 2 for stereo
    audio_format: str = "wav"  # wav or flac
    
    # Segmentation filters
    min_duration: float = 1.0  # seconds
    max_duration: float = 20.0  # seconds
    latency_shift: float = 0.18  # seconds to shift timestamps earlier to account for subtitle delay
    
    # Paths
    workspace_dir: Path = Path(os.getcwd())
    output_dir: Path = Path(os.getcwd()) / "datasets"
    raw_dir: Path = Path(os.getcwd()) / "outputs"
    
    # Metadata config
    no_header: bool = False
    keep_raw: bool = False

    def __post_init__(self):
        # Create directories if they don't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
