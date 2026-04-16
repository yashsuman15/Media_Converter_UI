import os
import subprocess
import shutil
from pathlib import Path

CONVERSION_TYPES = {
    "AAC → MP3": {
        "input_ext": ".aac",
        "output_ext": ".mp3",
        "command": '"{ffmpeg}" -i "{input}" -acodec libmp3lame -q:a {quality} "{output}"',
        "input_fields": [
            {
                "name": "quality",
                "label": "Quality (0-9, 0=best):",
                "default": "2",
                "type": "int",
            }
        ],
    },
    "GIF → MP4": {
        "input_ext": ".gif",
        "output_ext": ".mp4",
        "command": '"{ffmpeg}" -i "{input}" -movflags faststart -pix_fmt yuv420p -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" "{output}"',
    },
    "MOV → MP4": {
        "input_ext": ".mov",
        "output_ext": ".mp4",
        "command": '"{ffmpeg}" -i "{input}" -c:v libx264 -crf {crf} -preset {preset} -pix_fmt yuv420p -c:a aac -b:a {audio_bitrate} -movflags +faststart "{output}"',
        "input_fields": [
            {
                "name": "crf",
                "label": "CRF (0-51, lower=better):",
                "default": "18",
                "type": "int",
            },
            {
                "name": "preset",
                "label": "Preset:",
                "default": "slow",
                "type": "combo",
                "options": [
                    "ultrafast",
                    "superfast",
                    "veryfast",
                    "faster",
                    "fast",
                    "medium",
                    "slow",
                    "slower",
                    "veryslow",
                ],
            },
            {
                "name": "audio_bitrate",
                "label": "Audio Bitrate:",
                "default": "192k",
                "type": "combo",
                "options": ["128k", "192k", "256k", "320k"],
            },
        ],
    },
    "AVI → MP4": {
        "input_ext": ".avi",
        "output_ext": ".mp4",
        "command": '"{ffmpeg}" -i "{input}" -c:v libx264 -crf {crf} -preset {preset} -c:a aac -b:a {audio_bitrate} "{output}"',
        "input_fields": [
            {
                "name": "crf",
                "label": "CRF (0-51, lower=better):",
                "default": "23",
                "type": "int",
            },
            {
                "name": "preset",
                "label": "Preset:",
                "default": "medium",
                "type": "combo",
                "options": [
                    "ultrafast",
                    "superfast",
                    "veryfast",
                    "faster",
                    "fast",
                    "medium",
                    "slow",
                    "slower",
                    "veryslow",
                ],
            },
            {
                "name": "audio_bitrate",
                "label": "Audio Bitrate:",
                "default": "128k",
                "type": "combo",
                "options": ["128k", "192k", "256k", "320k"],
            },
        ],
    },
    "AVI → WebM": {
        "input_ext": ".avi",
        "output_ext": ".webm",
        "command": '"{ffmpeg}" -i "{input}" -c:v libvpx-vp9 -crf {crf} -b:v 0 -c:a libopus "{output}"',
        "input_fields": [
            {
                "name": "crf",
                "label": "CRF (0-63, lower=better):",
                "default": "30",
                "type": "int",
            }
        ],
    },
    "MP4 → WebM": {
        "input_ext": ".mp4",
        "output_ext": ".webm",
        "command": '"{ffmpeg}" -i "{input}" -c:v libvpx-vp9 -crf {crf} -b:v 0 "{output}"',
        "input_fields": [
            {
                "name": "crf",
                "label": "CRF (0-63, lower=better):",
                "default": "30",
                "type": "int",
            }
        ],
    },
    "PNG → WebP": {
        "input_ext": ".png",
        "output_ext": ".webp",
        "command": '"{ffmpeg}" -i "{input}" -c:v libwebp -q:v {quality} "{output}"',
        "input_fields": [
            {
                "name": "quality",
                "label": "Quality (0-100):",
                "default": "80",
                "type": "int",
            }
        ],
    },
    "Grayscale (MP4)": {
        "input_ext": ".mp4",
        "output_ext": "_bw.mp4",
        "command": '"{ffmpeg}" -i "{input}" -vf hue=s=0 "{output}"',
    },
    "Extract Audio": {
        "input_ext": ".mp4",
        "output_ext": ".mp3",
        "command": '"{ffmpeg}" -i "{input}" -vn -acodec libmp3lame -b:a {audio_bitrate} "{output}"',
        "input_fields": [
            {
                "name": "audio_bitrate",
                "label": "Audio Bitrate:",
                "default": "192k",
                "type": "combo",
                "options": ["128k", "192k", "256k", "320k"],
            }
        ],
    },
    "Trim by Frames": {
        "input_ext": ".mp4",
        "output_ext": "_trimmed.mp4",
        "command": '"{ffmpeg}" -i "{input}" -vf "trim=start_frame={start_frame}:end_frame={end_frame},setpts=PTS-STARTPTS" -c:v libx264 -c:a aac "{output}"',
        "input_fields": [
            {
                "name": "start_frame",
                "label": "Start Frame:",
                "default": "100",
                "type": "int",
            },
            {
                "name": "end_frame",
                "label": "End Frame:",
                "default": "500",
                "type": "int",
            },
        ],
    },
    "Crop by Time": {
        "input_ext": ".mp4",
        "output_ext": "_part%d.mp4",
        "command": '"{ffmpeg}" -i "{input}" -c copy -f segment -segment_time {segment_time} -reset_timestamps 1 -map 0 "{output}"',
        "input_fields": [
            {
                "name": "segment_time",
                "label": "Segment Time (sec):",
                "default": "540",
                "type": "int",
            }
        ],
    },
    "MP4 GitHub Compression": {
        "input_ext": ".mp4",
        "output_ext": "_compressed.mp4",
        "command": '"{ffmpeg}" -i "{input}" -vcodec libx264 -crf {crf} -preset {preset} -vf "scale={scale}:-2" -an -movflags +faststart "{output}"',
        "input_fields": [
            {
                "name": "crf",
                "label": "CRF (0-51, lower=better):",
                "default": "28",
                "type": "int",
            },
            {
                "name": "preset",
                "label": "Preset:",
                "default": "slow",
                "type": "combo",
                "options": [
                    "ultrafast",
                    "superfast",
                    "veryfast",
                    "faster",
                    "fast",
                    "medium",
                    "slow",
                    "slower",
                    "veryslow",
                ],
            },
            {
                "name": "scale",
                "label": "Width (px, -2=auto):",
                "default": "1280",
                "type": "int",
            },
        ],
    },
}

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "ffmpeg_path.txt")


def detect_ffmpeg():
    """Detect FFmpeg in PATH or common locations."""
    ffmpeg_path = None

    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            saved_path = f.read().strip()
            if saved_path and shutil.which(saved_path):
                return saved_path

    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        save_ffmpeg_path(ffmpeg_path)
        return ffmpeg_path

    common_paths = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
    ]

    for path in common_paths:
        if os.path.exists(path):
            save_ffmpeg_path(path)
            return path

    return None


def save_ffmpeg_path(path):
    """Save FFmpeg path to config file."""
    with open(CONFIG_FILE, "w") as f:
        f.write(path)


def get_base_name(file_path):
    """Get filename without extension."""
    return Path(file_path).stem


def run_conversion(
    input_file, output_dir, conversion_type, ffmpeg_path, extra_params=None
):
    """Run FFmpeg conversion on a single file."""
    config = CONVERSION_TYPES[conversion_type]
    input_ext = config["input_ext"]
    output_ext = config["output_ext"]
    command_template = config["command"]

    base_name = get_base_name(input_file)
    output_name = base_name + output_ext
    output_path = os.path.join(output_dir, output_name)

    counter = 1
    while os.path.exists(output_path):
        if "%d" in output_ext or "%03d" in output_ext:
            break
        output_name = f"{base_name}_{counter}{output_ext}"
        output_path = os.path.join(output_dir, output_name)
        counter += 1

    cmd_params = {"ffmpeg": ffmpeg_path, "input": input_file, "output": output_path}
    if extra_params:
        cmd_params.update(extra_params)

    command = command_template.format(**cmd_params)

    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)

        if result.returncode != 0:
            return False, result.stderr

        return True, output_path

    except Exception as e:
        return False, str(e)


def get_input_extensions():
    """Get list of supported input extensions."""
    exts = set()
    for config in CONVERSION_TYPES.values():
        exts.add(config["input_ext"].lower())
    return sorted(exts)


def filter_files_by_extension(files, extension):
    """Filter files by extension."""
    ext = extension.lower()
    return [f for f in files if f.lower().endswith(ext)]


def has_input_fields(conversion_type):
    """Check if conversion type has configurable input fields."""
    return "input_fields" in CONVERSION_TYPES[conversion_type]
