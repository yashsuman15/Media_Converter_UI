# Media Converter UI

A Windows desktop application for batch converting media files using FFmpeg. Provides a modern GUI with drag-and-drop support.

## Features

- **12 Conversion Types:**
  - AAC → MP3
  - GIF → MP4
  - MOV → MP4
  - AVI → MP4
  - AVI → WebM
  - MP4 → WebM
  - PNG → WebP
  - Grayscale (MP4)
  - Extract Audio (MP4 → MP3)
  - Trim by Frames
  - Crop by Time (split by duration)
  - MP4 GitHub Compression

- **User Input Support:** Configurable settings for each conversion type
- **Drag & Drop:** Drop files directly into the app
- **Batch Processing:** Convert multiple files at once
- **Progress Tracking:** Real-time progress display
- **FFmpeg Detection:** Auto-detects FFmpeg in PATH or common locations

## Requirements

1. **FFmpeg** must be installed on your system
   - Download from: https://ffmpeg.org/download.html
   - Add to PATH, or configure via Settings menu

2. **Windows OS** (tested on Windows 10/11)

## Usage

1. Run `MediaConverter.exe`
2. Select conversion type from dropdown
3. Add files:
   - Drag and drop files onto the drop zone
   - Click "Browse Files" to select specific files
   - Click "Browse Folder" to select all matching files in a folder
4. (Optional) Configure settings - a dialog will appear for conversions with configurable options
5. (Optional) Set output folder
6. Click "Convert"

Output files are saved to the selected output folder (default: `converted` subfolder in the source file location)

## Input Settings

| Conversion | Options |
|------------|---------|
| AAC → MP3 | Quality (0-9, 0=best) |
| MOV → MP4 | CRF (0-51), Preset, Audio Bitrate |
| AVI → MP4 | CRF (0-51), Preset, Audio Bitrate |
| AVI → WebM | CRF (0-63) |
| MP4 → WebM | CRF (0-63) |
| PNG → WebP | Quality (0-100) |
| Extract Audio | Audio Bitrate |
| Trim by Frames | Start Frame, End Frame |
| Crop by Time | Segment Time (seconds) |
| MP4 Compression | CRF, Preset, Width |

## Files

- `MediaConverter.exe` - Single executable (portable)
- `converter.py` - Main application source
- `converter_logic.py` - FFmpeg command logic
- `requirements.txt` - Python dependencies
- `build.bat` - Build script (run to rebuild)

## Build from Source

```batch
uv venv
uv sync
.venv\Scripts\pyinstaller --onefile --noconsole converter.py
```

## Notes

- The executable is self-contained and does not require Python
- FFmpeg is an external dependency that must be installed separately
- Large files may take time to convert - progress is shown per file
