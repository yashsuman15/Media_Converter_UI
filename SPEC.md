# Media Converter UI - Specification

## Project Overview
- **Name**: Media Converter UI
- **Type**: Desktop Application (Windows)
- **Core Functionality**: GUI wrapper for FFmpeg batch conversions with drag-and-drop support
- **Target Users**: Power users who frequently convert media files

## Technology Stack
- Python 3.10+
- PyQt6 (GUI framework)
- PyInstaller (single .exe packaging)
- FFmpeg (external dependency)

## UI/UX Specification

### Window Layout
- **Size**: 700x550 pixels (resizable, min 600x450)
- **Title**: "Media Converter"
- **Style**: Modern flat design with clean borders

### Components

1. **Conversion Type Selector**
   - QComboBox with all conversion types:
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
     - Crop by Time (540s segments)
     - MP4 GitHub Compression

2. **File Selection Area**
   - Drag-and-drop zone (QFrame with dashed border)
   - "Browse Files" button
   - "Browse Folder" button (batch select all matching files)
   - File list display (QListWidget) showing selected files

3. **Output Configuration**
   - Output folder selector with "Browse" button
   - Default: creates "converted" subfolder in source file location

4. **Action Area**
   - "Convert" button (prominent, green)
   - "Clear" button
   - Progress bar (QProgressBar)
   - Status label showing current operation

5. **FFmpeg Status**
   - Small indicator in corner: green checkmark (found) / red X (missing)
   - Click to open FFmpeg path settings if manual configuration needed

### Visual Design
- **Primary Color**: #2196F3 (blue)
- **Accent Color**: #4CAF50 (green for convert button)
- **Background**: #1E1E1E (dark theme)
- **Text**: #FFFFFF / #B0B0B0
- **Font**: Segoe UI, 10pt

## Functionality Specification

### Core Features

1. **FFmpeg Detection**
   - Auto-detect FFmpeg in PATH
   - If not found, prompt user to set manual path
   - Store path in local config file

2. **File Selection**
   - Drag files onto drop zone
   - Browse button opens file dialog (multi-select)
   - Browse folder selects all matching extension files
   - Filter displayed files based on conversion type input

3. **Conversion Execution**
   - Run conversions in background thread (non-blocking UI)
   - Show progress per file
   - Log errors but continue with remaining files
   - Open output folder on completion (optional)

4. **Output Handling**
   - Create dedicated output folder
   - Name output files with appropriate suffix
   - Handle naming conflicts (append number)

### Conversion Commands (from user spec)
Each conversion type maps to specific FFmpeg command with proper escaping.

### Error Handling
- Show message box for critical errors
- Log detailed errors to file
- Graceful handling of permission errors

## Acceptance Criteria

1. App launches and displays main window
2. FFmpeg detection works or prompts for path
3. Can select files via drag-drop, browse files, browse folder
4. Conversion executes and produces output files
5. Progress is displayed during conversion
6. Output files are in selected output folder
7. Single .exe runs without Python installed
