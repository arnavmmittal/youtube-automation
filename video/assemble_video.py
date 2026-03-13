"""
Video Assembler for YouTube Faceless Videos
Combines voiceover with stock footage and adds subtitles
"""

import os
import re
import json
import logging
import subprocess
from pathlib import Path
from typing import Optional, List, Tuple
import yaml

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VideoAssembler:
    """Assemble videos from voiceover, footage, and subtitles"""

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the video assembler"""
        self.config = self._load_config(config_path)
        self.video_config = self.config.get("video", {})
        self._check_dependencies()

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        config_file = Path(config_path)

        local_config = config_file.parent / "config.local.yaml"
        if local_config.exists():
            config_file = local_config

        if not config_file.exists():
            logger.warning(f"Config file not found: {config_path}")
            return {}

        with open(config_file) as f:
            return yaml.safe_load(f)

    def _check_dependencies(self) -> None:
        """Check if required dependencies are installed"""
        # Check FFmpeg
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("FFmpeg not found. Install with: brew install ffmpeg (macOS) or apt install ffmpeg (Linux)")

    def get_audio_duration(self, audio_path: str) -> float:
        """Get duration of audio file in seconds"""
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", audio_path],
                capture_output=True,
                text=True,
                check=True
            )
            return float(result.stdout.strip())
        except Exception as e:
            logger.error(f"Failed to get audio duration: {e}")
            return 180.0  # Default fallback

    def generate_subtitles(
        self,
        text: str,
        audio_duration: float,
        output_path: str,
        max_chars: int = 40
    ) -> str:
        """
        Generate SRT subtitle file from text

        Args:
            text: Full script text
            audio_duration: Total audio duration in seconds
            output_path: Path to save SRT file
            max_chars: Maximum characters per subtitle line

        Returns:
            Path to generated SRT file
        """
        # Split text into words
        words = text.split()
        total_words = len(words)
        words_per_second = total_words / audio_duration if audio_duration > 0 else 2.5

        subtitles = []
        current_time = 0.0
        word_index = 0

        while word_index < total_words:
            # Build a subtitle chunk
            chunk_words = []
            chunk_length = 0

            while word_index < total_words and chunk_length < max_chars:
                word = words[word_index]
                if chunk_length + len(word) + 1 <= max_chars or not chunk_words:
                    chunk_words.append(word)
                    chunk_length += len(word) + 1
                    word_index += 1
                else:
                    break

            if not chunk_words:
                break

            # Calculate timing
            chunk_duration = len(chunk_words) / words_per_second
            start_time = current_time
            end_time = start_time + chunk_duration
            current_time = end_time

            subtitles.append({
                "index": len(subtitles) + 1,
                "start": start_time,
                "end": end_time,
                "text": " ".join(chunk_words)
            })

        # Write SRT file
        with open(output_path, "w") as f:
            for sub in subtitles:
                start_str = self._format_srt_time(sub["start"])
                end_str = self._format_srt_time(sub["end"])
                f.write(f"{sub['index']}\n")
                f.write(f"{start_str} --> {end_str}\n")
                f.write(f"{sub['text']}\n\n")

        logger.info(f"Generated {len(subtitles)} subtitles: {output_path}")
        return output_path

    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds as SRT timestamp (HH:MM:SS,mmm)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def create_background_video(
        self,
        duration: float,
        output_path: str,
        footage_dir: Optional[str] = None,
        color: str = "#1a1a2e"
    ) -> str:
        """
        Create background video from stock footage or solid color

        Args:
            duration: Video duration in seconds
            output_path: Path to save video
            footage_dir: Directory containing stock footage clips
            color: Background color if no footage available

        Returns:
            Path to generated video
        """
        resolution = self.video_config.get("resolution", {})
        width = resolution.get("width", 1920)
        height = resolution.get("height", 1080)
        fps = self.video_config.get("fps", 30)

        # Check for stock footage
        footage_files = []
        if footage_dir and Path(footage_dir).exists():
            for ext in ["*.mp4", "*.mov", "*.avi", "*.mkv"]:
                footage_files.extend(Path(footage_dir).glob(ext))

        if footage_files:
            # Use stock footage
            return self._combine_footage_clips(footage_files, duration, output_path)
        else:
            # Create solid color background
            logger.info(f"Creating solid color background: {color}")

            # Convert hex to FFmpeg format
            if color.startswith("#"):
                color = color[1:]

            cmd = [
                "ffmpeg", "-y",
                "-f", "lavfi",
                "-i", f"color=c=0x{color}:s={width}x{height}:d={duration}:r={fps}",
                "-c:v", "libx264",
                "-preset", "fast",
                "-pix_fmt", "yuv420p",
                output_path
            ]

            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Background video created: {output_path}")
            return output_path

    def _combine_footage_clips(
        self,
        clips: List[Path],
        target_duration: float,
        output_path: str
    ) -> str:
        """Combine multiple footage clips to reach target duration"""
        import random

        resolution = self.video_config.get("resolution", {})
        width = resolution.get("width", 1920)
        height = resolution.get("height", 1080)
        fps = self.video_config.get("fps", 30)

        # Shuffle clips for variety
        clips = list(clips)
        random.shuffle(clips)

        # Create concat file
        temp_dir = Path(output_path).parent / "temp"
        temp_dir.mkdir(exist_ok=True)

        concat_file = temp_dir / "concat.txt"
        current_duration = 0.0
        selected_clips = []

        # Select clips until we reach target duration
        while current_duration < target_duration and clips:
            clip = clips.pop(0)
            clips.append(clip)  # Cycle through clips

            # Get clip duration
            try:
                result = subprocess.run(
                    ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1:nokey=1", str(clip)],
                    capture_output=True, text=True, check=True
                )
                clip_duration = float(result.stdout.strip())
            except Exception:
                clip_duration = 10.0

            selected_clips.append(clip)
            current_duration += clip_duration

        # Write concat file
        with open(concat_file, "w") as f:
            for clip in selected_clips:
                f.write(f"file '{clip.absolute()}'\n")

        # Combine clips with scaling
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps}",
            "-t", str(target_duration),
            "-c:v", "libx264",
            "-preset", "fast",
            "-an",  # No audio from footage
            output_path
        ]

        subprocess.run(cmd, check=True, capture_output=True)
        logger.info(f"Combined {len(selected_clips)} clips: {output_path}")

        # Cleanup
        concat_file.unlink()

        return output_path

    def add_background_music(
        self,
        video_path: str,
        music_path: str,
        output_path: str,
        volume: float = 0.15,
        fade_in: float = 2.0,
        fade_out: float = 3.0
    ) -> str:
        """Add background music to video with fade in/out"""
        music_config = self.video_config.get("background_music", {})
        volume = music_config.get("volume", volume)
        fade_in = music_config.get("fade_in", fade_in)
        fade_out = music_config.get("fade_out", fade_out)

        # Get video duration
        duration = self.get_audio_duration(video_path)

        # Build audio filter
        fade_out_start = max(0, duration - fade_out)
        audio_filter = f"volume={volume},afade=t=in:st=0:d={fade_in},afade=t=out:st={fade_out_start}:d={fade_out}"

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-stream_loop", "-1", "-i", music_path,  # Loop music if needed
            "-filter_complex",
            f"[1:a]{audio_filter}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-t", str(duration),
            output_path
        ]

        subprocess.run(cmd, check=True, capture_output=True)
        logger.info(f"Added background music: {output_path}")
        return output_path

    def assemble(
        self,
        voiceover_path: str,
        output_path: str,
        script_text: Optional[str] = None,
        footage_dir: Optional[str] = None,
        music_path: Optional[str] = None,
        add_subtitles: bool = True
    ) -> str:
        """
        Assemble complete video from components

        Args:
            voiceover_path: Path to voiceover audio file
            output_path: Path to save final video
            script_text: Script text for subtitles
            footage_dir: Directory with stock footage
            music_path: Path to background music
            add_subtitles: Whether to add subtitles

        Returns:
            Path to assembled video
        """
        # Ensure output directory exists
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        temp_dir = output_dir / "temp"
        temp_dir.mkdir(exist_ok=True)

        # Get audio duration
        duration = self.get_audio_duration(voiceover_path)
        logger.info(f"Voiceover duration: {duration:.2f}s")

        # Video settings
        resolution = self.video_config.get("resolution", {})
        width = resolution.get("width", 1920)
        height = resolution.get("height", 1080)

        # Step 1: Create background video
        bg_video = str(temp_dir / "background.mp4")
        self.create_background_video(
            duration=duration,
            output_path=bg_video,
            footage_dir=footage_dir
        )

        # Step 2: Generate subtitles if requested
        subtitle_filter = ""
        if add_subtitles and script_text:
            srt_path = str(temp_dir / "subtitles.srt")
            sub_config = self.video_config.get("subtitles", {})

            self.generate_subtitles(
                text=script_text,
                audio_duration=duration,
                output_path=srt_path,
                max_chars=sub_config.get("max_chars_per_line", 40)
            )

            # Build subtitle filter
            font_size = sub_config.get("font_size", 60)
            color = sub_config.get("color", "white")
            stroke_color = sub_config.get("stroke_color", "black")
            stroke_width = sub_config.get("stroke_width", 3)

            # Escape path for FFmpeg
            srt_escaped = srt_path.replace(":", r"\:").replace("\\", "/")

            subtitle_filter = f",subtitles='{srt_escaped}':force_style='FontSize={font_size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline={stroke_width},Alignment=2'"

        # Step 3: Combine video and audio with subtitles
        video_with_audio = str(temp_dir / "with_audio.mp4")

        cmd = [
            "ffmpeg", "-y",
            "-i", bg_video,
            "-i", voiceover_path,
            "-filter_complex", f"[0:v]scale={width}:{height}{subtitle_filter}[outv]",
            "-map", "[outv]", "-map", "1:a",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            video_with_audio
        ]

        logger.info("Combining video and audio...")
        subprocess.run(cmd, check=True, capture_output=True)

        # Step 4: Add background music if provided
        final_video = video_with_audio
        if music_path and Path(music_path).exists():
            if self.video_config.get("background_music", {}).get("enabled", True):
                final_with_music = str(temp_dir / "with_music.mp4")
                self.add_background_music(
                    video_path=video_with_audio,
                    music_path=music_path,
                    output_path=final_with_music
                )
                final_video = final_with_music

        # Step 5: Copy to final output
        import shutil
        shutil.copy(final_video, output_path)

        # Cleanup temp files if configured
        if not self.config.get("output", {}).get("keep_intermediate_files", False):
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

        logger.info(f"Video assembled: {output_path}")
        return output_path


def main():
    """CLI entry point for video assembly"""
    import argparse

    parser = argparse.ArgumentParser(description="Assemble YouTube videos")
    parser.add_argument("--voiceover", "-v", required=True, help="Path to voiceover audio")
    parser.add_argument("--output", "-o", required=True, help="Output video path")
    parser.add_argument("--script", "-s", help="Script text or path to script JSON")
    parser.add_argument("--footage", "-f", help="Directory with stock footage")
    parser.add_argument("--music", "-m", help="Path to background music")
    parser.add_argument("--no-subtitles", action="store_true", help="Disable subtitles")
    parser.add_argument("--config", "-c", default="config.yaml", help="Path to config")

    args = parser.parse_args()

    # Get script text
    script_text = None
    if args.script:
        if args.script.endswith(".json"):
            with open(args.script) as f:
                script_data = json.load(f)
                # Combine all parts
                parts = [script_data.get("hook", "")]
                parts.extend(script_data.get("body", []))
                parts.append(script_data.get("call_to_action", ""))
                script_text = " ".join(parts)
        else:
            script_text = args.script

    assembler = VideoAssembler(config_path=args.config)
    output = assembler.assemble(
        voiceover_path=args.voiceover,
        output_path=args.output,
        script_text=script_text,
        footage_dir=args.footage,
        music_path=args.music,
        add_subtitles=not args.no_subtitles
    )

    print(f"\nVideo created: {output}")


if __name__ == "__main__":
    main()
