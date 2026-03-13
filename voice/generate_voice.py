"""
Voiceover Generator for YouTube Faceless Videos
Supports ElevenLabs (premium) and Edge-TTS (free)
"""

import os
import asyncio
import logging
from pathlib import Path
from typing import Optional
import yaml

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VoiceGenerator:
    """Generate voiceovers from text using various TTS engines"""

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the voice generator"""
        self.config = self._load_config(config_path)
        self.voice_config = self.config.get("voice", {})
        self.engine = self.voice_config.get("engine", "edge_tts")

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        config_file = Path(config_path)

        # Try local config first
        local_config = config_file.parent / "config.local.yaml"
        if local_config.exists():
            config_file = local_config

        if not config_file.exists():
            logger.warning(f"Config file not found: {config_path}")
            return {}

        with open(config_file) as f:
            return yaml.safe_load(f)

    async def generate_with_edge_tts(
        self,
        text: str,
        output_path: str,
        voice: Optional[str] = None,
        rate: Optional[str] = None,
        pitch: Optional[str] = None
    ) -> str:
        """
        Generate voiceover using Microsoft Edge TTS (free)

        Args:
            text: Text to convert to speech
            output_path: Path to save the audio file
            voice: Voice name (e.g., "en-US-GuyNeural")
            rate: Speech rate (e.g., "+10%", "-5%")
            pitch: Pitch adjustment (e.g., "+5Hz", "-10Hz")

        Returns:
            Path to the generated audio file
        """
        try:
            import edge_tts
        except ImportError:
            raise ImportError("edge-tts not installed. Run: pip install edge-tts")

        edge_config = self.voice_config.get("edge_tts", {})
        voice = voice or edge_config.get("voice", "en-US-GuyNeural")
        rate = rate or edge_config.get("rate", "+0%")
        pitch = pitch or edge_config.get("pitch", "+0Hz")

        logger.info(f"Generating voice with Edge-TTS: voice={voice}")

        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        await communicate.save(output_path)

        logger.info(f"Voiceover saved to: {output_path}")
        return output_path

    def generate_with_elevenlabs(
        self,
        text: str,
        output_path: str,
        voice_id: Optional[str] = None,
        model_id: Optional[str] = None,
        stability: Optional[float] = None,
        similarity_boost: Optional[float] = None
    ) -> str:
        """
        Generate voiceover using ElevenLabs API (premium)

        Args:
            text: Text to convert to speech
            output_path: Path to save the audio file
            voice_id: ElevenLabs voice ID
            model_id: Model to use
            stability: Voice stability (0-1)
            similarity_boost: Voice similarity boost (0-1)

        Returns:
            Path to the generated audio file
        """
        try:
            from elevenlabs import ElevenLabs
        except ImportError:
            raise ImportError("elevenlabs not installed. Run: pip install elevenlabs")

        eleven_config = self.voice_config.get("elevenlabs", {})

        # Get API key
        api_key = self.config.get("api_keys", {}).get("elevenlabs_api_key")
        if not api_key or api_key == "your-elevenlabs-api-key-here":
            api_key = os.environ.get("ELEVENLABS_API_KEY")

        if not api_key:
            raise ValueError("ElevenLabs API key not configured")

        voice_id = voice_id or eleven_config.get("voice_id", "21m00Tcm4TlvDq8ikWAM")
        model_id = model_id or eleven_config.get("model_id", "eleven_monolingual_v1")
        stability = stability if stability is not None else eleven_config.get("stability", 0.5)
        similarity_boost = similarity_boost if similarity_boost is not None else eleven_config.get("similarity_boost", 0.75)

        logger.info(f"Generating voice with ElevenLabs: voice_id={voice_id}")

        client = ElevenLabs(api_key=api_key)

        audio = client.generate(
            text=text,
            voice=voice_id,
            model=model_id,
            voice_settings={
                "stability": stability,
                "similarity_boost": similarity_boost
            }
        )

        # Save audio to file
        with open(output_path, 'wb') as f:
            for chunk in audio:
                f.write(chunk)

        logger.info(f"Voiceover saved to: {output_path}")
        return output_path

    def generate(
        self,
        text: str,
        output_path: str,
        engine: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate voiceover using the configured engine

        Args:
            text: Text to convert to speech
            output_path: Path to save the audio file
            engine: Override default engine ("edge_tts" or "elevenlabs")
            **kwargs: Engine-specific options

        Returns:
            Path to the generated audio file
        """
        engine = engine or self.engine

        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        if engine == "elevenlabs":
            return self.generate_with_elevenlabs(text, output_path, **kwargs)
        else:
            # Use edge-tts (free)
            return asyncio.run(self.generate_with_edge_tts(text, output_path, **kwargs))

    @staticmethod
    async def list_edge_voices(language: str = "en") -> list:
        """List available Edge-TTS voices for a language"""
        try:
            import edge_tts
        except ImportError:
            raise ImportError("edge-tts not installed. Run: pip install edge-tts")

        voices = await edge_tts.list_voices()
        return [v for v in voices if v["Locale"].startswith(language)]


def main():
    """CLI entry point for voice generation"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate voiceovers from text")
    parser.add_argument("--text", "-t", help="Text to convert to speech")
    parser.add_argument("--file", "-f", help="Text file to convert")
    parser.add_argument("--output", "-o", required=True, help="Output audio file path")
    parser.add_argument("--engine", "-e", choices=["edge_tts", "elevenlabs"],
                        help="TTS engine to use")
    parser.add_argument("--voice", "-v", help="Voice name/ID")
    parser.add_argument("--list-voices", action="store_true",
                        help="List available Edge-TTS voices")
    parser.add_argument("--config", "-c", default="config.yaml",
                        help="Path to config file")

    args = parser.parse_args()

    if args.list_voices:
        voices = asyncio.run(VoiceGenerator.list_edge_voices())
        print("\nAvailable English voices:")
        print("-" * 60)
        for voice in voices:
            print(f"{voice['ShortName']:30} - {voice['Gender']:8} ({voice['Locale']})")
        return

    if not args.text and not args.file:
        parser.error("Either --text or --file is required")

    text = args.text
    if args.file:
        with open(args.file) as f:
            text = f.read()

    generator = VoiceGenerator(config_path=args.config)

    kwargs = {}
    if args.voice:
        kwargs["voice"] = args.voice

    output = generator.generate(
        text=text,
        output_path=args.output,
        engine=args.engine,
        **kwargs
    )

    print(f"\nVoiceover generated: {output}")


if __name__ == "__main__":
    main()
