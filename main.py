#!/usr/bin/env python3
"""
YouTube Faceless Channel Automation Pipeline
=============================================

One command to generate complete YouTube videos ready for upload.

Usage:
    python main.py --topic "5 AI tools that will make you rich" --niche ai_news
    python main.py -t "How to build wealth in your 20s" -n finance
    python main.py -t "10 mind-blowing facts about the universe" -n facts

Author: YouTube Automation System
"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

import yaml

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_script import ScriptGenerator, VideoScript
from voice.generate_voice import VoiceGenerator
from video.assemble_video import VideoAssembler
from thumbnails.generate_thumbnail import ThumbnailGenerator

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class YouTubeAutomation:
    """
    Complete automation pipeline for faceless YouTube videos.

    Pipeline steps:
    1. Generate script from topic using Claude AI
    2. Convert script to voiceover using TTS
    3. Assemble video with footage and subtitles
    4. Generate thumbnail
    5. Output ready-to-upload package
    """

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the automation pipeline"""
        self.config_path = config_path
        self.config = self._load_config()
        self.output_dir = Path(self.config.get("output", {}).get("directory", "output"))
        self.assets_dir = PROJECT_ROOT / "assets"

        # Initialize components
        self.script_generator = ScriptGenerator(config_path)
        self.voice_generator = VoiceGenerator(config_path)
        self.video_assembler = VideoAssembler(config_path)
        self.thumbnail_generator = ThumbnailGenerator(config_path)

    def _load_config(self) -> dict:
        """Load configuration"""
        config_file = Path(self.config_path)

        local_config = config_file.parent / "config.local.yaml"
        if local_config.exists():
            config_file = local_config

        if config_file.exists():
            with open(config_file) as f:
                return yaml.safe_load(f)
        return {}

    def _sanitize_filename(self, text: str) -> str:
        """Create safe filename from text"""
        # Remove special characters
        safe = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in text)
        # Replace spaces with underscores
        safe = safe.replace(' ', '_')
        # Limit length
        return safe[:50]

    def run(
        self,
        topic: str,
        niche: str = "facts",
        target_length: int = 180,
        output_name: Optional[str] = None,
        skip_script: Optional[str] = None,
        skip_voice: Optional[str] = None,
        footage_dir: Optional[str] = None,
        music_path: Optional[str] = None,
        verbose: bool = False
    ) -> dict:
        """
        Run the complete automation pipeline.

        Args:
            topic: Video topic
            niche: Content niche (finance, motivation, ai_news, facts)
            target_length: Target video length in seconds
            output_name: Custom output name (optional)
            skip_script: Path to existing script JSON to skip generation
            skip_voice: Path to existing voiceover to skip generation
            footage_dir: Directory with stock footage
            music_path: Path to background music
            verbose: Enable verbose logging

        Returns:
            Dictionary with paths to all generated assets
        """
        if verbose:
            logging.getLogger().setLevel(logging.DEBUG)

        # Create output directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_topic = self._sanitize_filename(topic)
        output_name = output_name or f"{safe_topic}_{timestamp}"
        video_output_dir = self.output_dir / output_name
        video_output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Starting pipeline for: {topic}")
        logger.info(f"Output directory: {video_output_dir}")

        results = {
            "topic": topic,
            "niche": niche,
            "output_dir": str(video_output_dir),
            "timestamp": timestamp
        }

        # ========================================
        # Step 1: Generate Script
        # ========================================
        script_path = video_output_dir / "script.json"

        if skip_script and Path(skip_script).exists():
            logger.info(f"Using existing script: {skip_script}")
            with open(skip_script) as f:
                script_data = json.load(f)
            script = VideoScript(**script_data)
            # Copy to output dir
            script.save(str(script_path))
        else:
            logger.info("Step 1/4: Generating script...")
            try:
                script = self.script_generator.generate(
                    topic=topic,
                    niche=niche,
                    target_length=target_length
                )
                script.save(str(script_path))
                logger.info(f"Script generated: {script.word_count} words")
            except Exception as e:
                logger.error(f"Script generation failed: {e}")
                raise

        results["script"] = str(script_path)
        results["title"] = script.title
        results["description"] = script.description
        results["tags"] = script.tags

        # Get full script text for voiceover
        full_script_text = script.to_full_script()

        # ========================================
        # Step 2: Generate Voiceover
        # ========================================
        voiceover_path = video_output_dir / "voiceover.mp3"

        if skip_voice and Path(skip_voice).exists():
            logger.info(f"Using existing voiceover: {skip_voice}")
            import shutil
            shutil.copy(skip_voice, voiceover_path)
        else:
            logger.info("Step 2/4: Generating voiceover...")
            try:
                self.voice_generator.generate(
                    text=full_script_text,
                    output_path=str(voiceover_path)
                )
                logger.info("Voiceover generated successfully")
            except Exception as e:
                logger.error(f"Voiceover generation failed: {e}")
                raise

        results["voiceover"] = str(voiceover_path)

        # ========================================
        # Step 3: Assemble Video
        # ========================================
        video_path = video_output_dir / f"{output_name}.mp4"

        logger.info("Step 3/4: Assembling video...")

        # Use provided footage dir or default
        if not footage_dir:
            footage_dir = str(self.assets_dir / "stock_footage")
            if not Path(footage_dir).exists() or not list(Path(footage_dir).glob("*")):
                footage_dir = None

        # Use provided music or default
        if not music_path:
            music_dir = self.assets_dir / "music"
            if music_dir.exists():
                music_files = list(music_dir.glob("*.mp3"))
                if music_files:
                    music_path = str(music_files[0])

        try:
            self.video_assembler.assemble(
                voiceover_path=str(voiceover_path),
                output_path=str(video_path),
                script_text=full_script_text,
                footage_dir=footage_dir,
                music_path=music_path
            )
            logger.info("Video assembled successfully")
        except Exception as e:
            logger.error(f"Video assembly failed: {e}")
            raise

        results["video"] = str(video_path)

        # ========================================
        # Step 4: Generate Thumbnail
        # ========================================
        thumbnail_path = video_output_dir / "thumbnail.png"

        logger.info("Step 4/4: Generating thumbnail...")
        try:
            self.thumbnail_generator.generate(
                title=script.title,
                output_path=str(thumbnail_path),
                niche=niche
            )
            logger.info("Thumbnail generated successfully")
        except Exception as e:
            logger.error(f"Thumbnail generation failed: {e}")
            raise

        results["thumbnail"] = str(thumbnail_path)

        # ========================================
        # Save Metadata
        # ========================================
        metadata_path = video_output_dir / "metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(results, f, indent=2)

        results["metadata"] = str(metadata_path)

        # ========================================
        # Summary
        # ========================================
        logger.info("\n" + "=" * 60)
        logger.info("PIPELINE COMPLETE!")
        logger.info("=" * 60)
        logger.info(f"Title: {script.title}")
        logger.info(f"Duration: ~{script.estimated_duration}s")
        logger.info(f"Output: {video_output_dir}")
        logger.info("\nGenerated files:")
        logger.info(f"  - Video: {video_path.name}")
        logger.info(f"  - Thumbnail: thumbnail.png")
        logger.info(f"  - Script: script.json")
        logger.info(f"  - Voiceover: voiceover.mp3")
        logger.info(f"  - Metadata: metadata.json")
        logger.info("\nReady to upload to YouTube!")
        logger.info("=" * 60)

        return results


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="YouTube Faceless Channel Automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --topic "5 AI tools that will make you rich" --niche ai_news
  %(prog)s -t "How to build wealth in your 20s" -n finance
  %(prog)s -t "10 mind-blowing facts" -n facts --length 120

Niches:
  finance     - Financial education and wealth building
  motivation  - Inspirational and self-improvement content
  ai_news     - AI and technology updates
  facts       - Interesting facts and educational content
        """
    )

    parser.add_argument(
        "--topic", "-t",
        required=True,
        help="Video topic (e.g., '5 AI tools that will make you rich')"
    )
    parser.add_argument(
        "--niche", "-n",
        default="facts",
        choices=["finance", "motivation", "ai_news", "facts"],
        help="Content niche (default: facts)"
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=180,
        help="Target video length in seconds (default: 180)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Custom output directory name"
    )
    parser.add_argument(
        "--script",
        help="Path to existing script JSON (skip generation)"
    )
    parser.add_argument(
        "--voiceover",
        help="Path to existing voiceover (skip generation)"
    )
    parser.add_argument(
        "--footage",
        help="Directory with stock footage clips"
    )
    parser.add_argument(
        "--music",
        help="Path to background music file"
    )
    parser.add_argument(
        "--config", "-c",
        default="config.yaml",
        help="Path to config file"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )

    args = parser.parse_args()

    # Change to project directory
    os.chdir(PROJECT_ROOT)

    # Run pipeline
    try:
        automation = YouTubeAutomation(config_path=args.config)
        results = automation.run(
            topic=args.topic,
            niche=args.niche,
            target_length=args.length,
            output_name=args.output,
            skip_script=args.script,
            skip_voice=args.voiceover,
            footage_dir=args.footage,
            music_path=args.music,
            verbose=args.verbose
        )

        # Print final output path
        print(f"\nVideo ready: {results['video']}")

    except KeyboardInterrupt:
        logger.info("\nPipeline cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\nPipeline failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
