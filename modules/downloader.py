import re
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import yt_dlp
from loguru import logger
from config import Config

def sanitize_filename(name: str) -> str:
    """Sanitize title to be safe for filenames."""
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_")

class Downloader:
    def __init__(self, config: Config):
        self.config = config

    def download(self, url: str) -> Tuple[Path, Optional[Path], Dict[str, Any]]:
        """
        Downloads audio and subtitles from the YouTube URL.
        Returns:
            Tuple[audio_path, subtitle_path, info_dict]
        """
        # First extract info to get video details
        ydl_opts_info = {
            'extract_flat': False,
            'skip_download': True,
        }
        
        logger.info(f"Extracting video metadata for: {url}")
        with yt_dlp.YoutubeDL(ydl_opts_info) as ydl:
            info = ydl.extract_info(url, download=False)
            
        video_id = info.get('id', 'unknown_video')
        video_title = sanitize_filename(info.get('title', 'audiobook'))
        
        # Check if files already exist to skip downloading and avoid lock issues
        video_raw_dir = self.config.raw_dir / video_id
        audio_target = video_raw_dir / "audio.wav"
        existing_sub = None
        if video_raw_dir.exists():
            for f in video_raw_dir.glob("*"):
                if f.suffix in ['.srt', '.vtt'] and ('subtitle' in f.name or 'audio' in f.name):
                    existing_sub = f
                    break
        
        if audio_target.exists() and existing_sub:
            logger.info(f"Raw audio and subtitle already exist in {video_raw_dir}. Skipping download.")
            return audio_target, existing_sub, info

        # Define output directory for this video
        video_raw_dir.mkdir(parents=True, exist_ok=True)
        
        # Set up download options
        # We download best audio and post-process to WAV at the target sample rate and channels
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': str(video_raw_dir / 'audio.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }],
            # Subtitle options
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitlesformat': 'srt/vtt',
            'quiet': True,
            'no_warnings': True,
        }
        
        # Determine subtitle language to download
        lang = self.config.subtitle_lang
        if lang == 'auto':
            # Check what languages are available
            manual_subs = info.get('subtitles', {})
            auto_subs = info.get('automatic_captions', {})
            
            # Prioritize: ta (Tamil) -> en (English) -> first available manual -> first available auto
            target_lang = None
            for candidate in ['ta', 'en']:
                if candidate in manual_subs or any(candidate in k for k in manual_subs):
                    target_lang = candidate
                    break
            
            if not target_lang:
                for candidate in ['ta', 'en']:
                    if candidate in auto_subs or any(candidate in k for k in auto_subs):
                        target_lang = candidate
                        break
            
            if not target_lang and manual_subs:
                target_lang = list(manual_subs.keys())[0]
            elif not target_lang and auto_subs:
                target_lang = list(auto_subs.keys())[0]
                
            if target_lang:
                logger.info(f"Auto-detected subtitle language: {target_lang}")
                ydl_opts['subtitleslangs'] = [target_lang]
                actual_lang = target_lang
            else:
                logger.warning("No subtitles or captions found for this video.")
                ydl_opts['writesubtitles'] = False
                ydl_opts['writeautomaticsub'] = False
                actual_lang = None
        else:
            ydl_opts['subtitleslangs'] = [lang]
            actual_lang = lang

        logger.info(f"Downloading audio and subtitles to {video_raw_dir}...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # Verify downloads
        # Check audio
        if not audio_target.exists():
            # If the postprocessor left it as another extension, find it
            wav_files = list(video_raw_dir.glob("audio.wav"))
            if not wav_files:
                raise FileNotFoundError(f"Failed to download/convert audio to WAV in {video_raw_dir}")
            audio_target = wav_files[0]
            
        # Check subtitle file
        subtitle_path = None
        if actual_lang:
            # Look for subtitle file, e.g., audio.ta.srt or audio.ta.vtt or audio.srt etc.
            subtitle_patterns = [
                f"audio.{actual_lang}.srt",
                f"audio.{actual_lang}.vtt",
                "audio.srt",
                "audio.vtt",
                f"audio.ta.vtt" # fallback pattern matching the active document path structure
            ]
            
            # Scan files in directory to match the actual subtitle file
            for f in video_raw_dir.glob("*"):
                if f.suffix in ['.srt', '.vtt'] and ('subtitle' in f.name or 'audio' in f.name):
                    subtitle_path = f
                    break
            
            # If not found by scanning, check exact common patterns
            if not subtitle_path:
                for pattern in subtitle_patterns:
                    candidate = video_raw_dir / pattern
                    if candidate.exists():
                        subtitle_path = candidate
                        break

        if subtitle_path:
            logger.info(f"Downloaded subtitle: {subtitle_path.name}")
        else:
            logger.warning("No subtitle file was found after download process.")

        return audio_target, subtitle_path, info
