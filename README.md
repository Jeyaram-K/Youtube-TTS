<p align="center">
  <img src="/assets/banner.svg" alt="YouTube to TTS Dataset Pipeline Banner" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/yt-dlp/yt-dlp"><img src="https://img.shields.io/badge/Downloader-yt--dlp-FF0000.svg?style=for-the-badge&logo=youtube" alt="yt-dlp"></a>
  <a href="https://ffmpeg.org/"><img src="https://img.shields.io/badge/Audio-FFmpeg-007ACC.svg?style=for-the-badge&logo=ffmpeg" alt="FFmpeg"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-blue.svg?style=for-the-badge&logo=python" alt="Python"></a>
  <a href="https://github.com/Delgan/loguru"><img src="https://img.shields.io/badge/Logging-Loguru-0052CC.svg?style=for-the-badge" alt="Loguru"></a>
</p>

<p align="center">
  <strong>An automated end-to-end pipeline to convert YouTube audiobooks and speech videos into high-quality, aligned Text-to-Speech (TTS) datasets.</strong>
</p>

---

## 📖 Overview

This repository provides an automated utility that handles the entire workflow of generating speech datasets for TTS training (such as VITS, Tacotron, or YourTTS) directly from YouTube links. 

It handles downloading raw audio and subtitles, parsing and aligning subtitle segments to natural sentence boundaries, cleaning transcription texts, segmenting audio using sub-millisecond precision FFmpeg queries, validating segment quality, and generating training-ready metadata configurations.

---

## ⚡ Key Features

- **🚀 Automated Retrieval**: Fetches best-quality audio tracks and available subtitles/captions (manual or auto-generated) with language selection fallback.
- **🎯 Sentence Alignment**: Re-groups noisy, split subtitles (raw SRT/VTT timeblocks) into natural sentence boundaries (ending with `.`, `?`, `!`) for optimal TTS speech chunks.
- **🔊 High-Precision Segmentation**: Utilizes `ffmpeg` fast-seeking to segment clips at sample-level accuracy without clipping.
- **🛡️ Quality Assurance & Validation**: Filters out segments failing duration limits (e.g., too short or too long) or containing corrupted audio data.
- **📊 Standardized Dataset Generation**: Emits an LJS-style `metadata.csv` (usable directly with most TTS architectures) along with a rich `stats.json` capturing dataset demographics.

---

## ⚙️ Requirements

1. **Python 3.10+**
2. **FFmpeg** installed and accessible via system environment variables (`PATH`).
   * **Windows**: `choco install ffmpeg` or download binaries from [ffmpeg.org](https://ffmpeg.org).
   * **macOS**: `brew install ffmpeg`
   * **Linux**: `sudo apt update && sudo apt install ffmpeg`

---

## 🚀 Quick Start

### 1. Installation
Clone this repository and install the dependencies:
```bash
pip install -r requirements.txt
```

### 2. Execution
Run the pipeline by passing any speech or audiobook YouTube URL:
```bash
python app.py "https://www.youtube.com/watch?v=boKhUN7AkD8" --keep-raw
```

---

## 🛠️ Pipeline Architecture

The pipeline processes data through sequential modules:

```mermaid
graph TD
    A[YouTube URL] --> B[downloader.py: Download Audio & Subs]
    B --> C[parser.py: Subtitle Timestamp Alignment]
    C --> D[cleaner.py: Text Normalization & Cleaning]
    D --> E[segmenter.py: FFmpeg Audio Slicing]
    E --> F[validator.py: Quality & Duration Filters]
    F --> G[metadata.py: Generate metadata.csv & stats.json]
    G --> H[Final Dataset]
```

1. **`Downloader`**: Automates `yt-dlp` to download the best audio format, converts it to WAV, and extracts corresponding subtitle tracks.
2. **`SubtitleParser`**: Resolves subtitle latency and combines multi-line phrases into sentence boundaries.
3. **`TextCleaner`**: Cleans up text, formats whitespaces, and removes unsupported formatting.
4. **`AudioSegmenter`**: Invokes `ffmpeg` to crop and format the audio clips concurrently according to configurations.
5. **`DatasetValidator`**: Rejects clips failing duration thresholds to prevent training issues.
6. **`DatasetBuilder`**: Compiles the dataset mapping files and exports runtime analytics.

---

## 🎛️ Configuration options

Use command-line flags to tune your dataset parameters:

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `url` | *Position* | *Required* | YouTube URL to scrape. |
| `--output` | `str` | `datasets` | Root directory for the exported dataset. |
| `--lang` | `str` | `auto` | Subtitle language (e.g., `ta`, `en`). `auto` falls back to Tamil/English if present. |
| `--min-duration` | `float` | `1.0` | Minimum accepted audio clip duration in seconds. |
| `--max-duration` | `float` | `20.0` | Maximum accepted audio clip duration in seconds. |
| `--sample-rate` | `int` | `22050` | Output sample rate in Hz (e.g., 16000, 22050, 44100). |
| `--channels` | `int` | `1` | Audio channels (1: Mono, 2: Stereo). |
| `--format` | `str` | `wav` | Codec format (`wav`, `flac`). |
| `--latency-shift`| `float` | `0.18` | Timing shift (seconds) to offset delayed subtitle timings. |
| `--keep-raw` | *Flag* | `False` | Retain downloaded raw files in `outputs/` folder. |
| `--no-header` | *Flag* | `False` | Exclude column headers from `metadata.csv`. |

---

## 📁 Output Dataset Structure

The final dataset is fully structured and ready for training:

```text
datasets/
├── audio/
│   ├── 000001.wav   <- Aligned high-quality audio clip
│   ├── 000002.wav
│   └── ...
├── metadata.csv     <- Transcription mapping file
└── stats.json       <- Dataset diagnostics and video source info
```

### `metadata.csv` Format
Standard pipe-separated formatting matching public speech corpus structures:
```csv
file_name|transcription|normalized_transcription
audio/000001.wav|வணக்கம், இது ஒரு உதாரணம்.|வணக்கம், இது ஒரு உதாரணம்.
```

### `stats.json` Fields
```json
{
  "dataset_summary": {
    "total_segments": 344,
    "total_duration_sec": 1567.98,
    "avg_segment_duration_sec": 4.56,
    "sample_rate": 22050,
    "channels": 1,
    "format": "wav"
  },
  "source_metadata": {
    "video_id": "boKhUN7AkD8",
    "title": "Audiobook Title",
    "channel": "Publisher Channel",
    "webpage_url": "https://www.youtube.com/watch?v=boKhUN7AkD8"
  }
}
```
