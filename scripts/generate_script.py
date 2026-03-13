"""
Script Generator for YouTube Faceless Videos
Uses Claude API to generate engaging video scripts
"""

import os
import json
import yaml
import logging
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict
from datetime import datetime

try:
    import anthropic
except ImportError:
    anthropic = None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class VideoScript:
    """Structured video script with all components"""
    title: str
    hook: str
    body: list[str]
    call_to_action: str
    description: str
    tags: list[str]
    estimated_duration: int  # in seconds
    word_count: int
    niche: str
    created_at: str

    def to_full_script(self) -> str:
        """Combine all parts into a single narration script"""
        parts = [self.hook]
        parts.extend(self.body)
        parts.append(self.call_to_action)
        return "\n\n".join(parts)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)

    def save(self, output_path: str) -> None:
        """Save script to JSON file"""
        with open(output_path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.info(f"Script saved to {output_path}")


class ScriptGenerator:
    """Generate video scripts using Claude API"""

    NICHE_PROMPTS = {
        "finance": {
            "system": """You are an expert financial content creator for YouTube.
            Your scripts are engaging, educational, and create urgency without being clickbait.
            You explain complex financial concepts simply and actionably.""",
            "style": "authoritative yet accessible, with clear actionable advice"
        },
        "motivation": {
            "system": """You are a world-class motivational speaker and storyteller.
            Your scripts inspire action through powerful stories, metaphors, and emotional resonance.
            You balance vulnerability with strength, making viewers feel understood and empowered.""",
            "style": "inspiring, emotionally resonant, with powerful storytelling"
        },
        "ai_news": {
            "system": """You are a tech journalist specializing in AI and emerging technology.
            Your scripts make complex AI topics accessible while maintaining accuracy.
            You highlight practical implications and what viewers should know.""",
            "style": "informative, forward-thinking, with clear real-world applications"
        },
        "facts": {
            "system": """You are an engaging educator known for making facts fascinating.
            Your scripts present surprising information with context that makes it memorable.
            You connect facts to broader themes that resonate with viewers.""",
            "style": "curious, engaging, with surprising revelations and connections"
        }
    }

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the script generator"""
        self.config = self._load_config(config_path)
        self.client = self._init_client()

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        config_file = Path(config_path)

        # Try local config first, then default
        local_config = config_file.parent / "config.local.yaml"
        if local_config.exists():
            config_file = local_config

        if not config_file.exists():
            logger.warning(f"Config file not found: {config_path}")
            return {}

        with open(config_file) as f:
            return yaml.safe_load(f)

    def _init_client(self):
        """Initialize Claude API client"""
        if anthropic is None:
            logger.error("anthropic package not installed. Run: pip install anthropic")
            return None

        api_key = self.config.get("api_keys", {}).get("claude_api_key")
        if not api_key or api_key == "your-claude-api-key-here":
            # Try environment variable
            api_key = os.environ.get("ANTHROPIC_API_KEY")

        if not api_key:
            logger.error("Claude API key not configured. Set in config.yaml or ANTHROPIC_API_KEY env var")
            return None

        return anthropic.Anthropic(api_key=api_key)

    def generate(
        self,
        topic: str,
        niche: str = "facts",
        target_length: Optional[int] = None,
        custom_instructions: Optional[str] = None
    ) -> VideoScript:
        """
        Generate a complete video script for the given topic

        Args:
            topic: The video topic/title
            niche: Content niche (finance, motivation, ai_news, facts)
            target_length: Target video length in seconds
            custom_instructions: Additional instructions for the script

        Returns:
            VideoScript object with all components
        """
        if self.client is None:
            raise RuntimeError("Claude API client not initialized")

        # Get niche-specific settings
        niche_config = self.NICHE_PROMPTS.get(niche, self.NICHE_PROMPTS["facts"])
        script_config = self.config.get("script", {})

        target_length = target_length or script_config.get("target_length", 180)
        words_per_minute = script_config.get("words_per_minute", 150)
        target_words = int((target_length / 60) * words_per_minute)

        # Build the prompt
        user_prompt = f"""Create a YouTube video script about: "{topic}"

Target length: {target_length} seconds (approximately {target_words} words)
Style: {niche_config['style']}

Structure your response as JSON with these exact fields:
{{
    "title": "Catchy YouTube title (under 60 characters)",
    "hook": "Opening hook (first 5-10 seconds, create curiosity/urgency)",
    "body": ["Point 1 with explanation", "Point 2 with explanation", ...],
    "call_to_action": "Engaging CTA (subscribe, comment, watch next)",
    "description": "YouTube description (2-3 sentences)",
    "tags": ["tag1", "tag2", "tag3", ...]
}}

Requirements:
- Hook must grab attention immediately (question, shocking fact, or bold statement)
- Body should have 3-7 main points, each with engaging explanation
- Use conversational language suitable for voiceover
- Include natural transitions between sections
- CTA should feel organic, not forced
- The script should flow naturally when read aloud

{custom_instructions or ''}

Respond ONLY with valid JSON, no other text."""

        logger.info(f"Generating script for topic: {topic}")

        # Call Claude API
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=niche_config["system"],
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        # Parse the response
        response_text = response.content[0].text

        # Clean up response if needed (remove markdown code blocks)
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]

        try:
            script_data = json.loads(response_text.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse script JSON: {e}")
            logger.error(f"Response was: {response_text[:500]}")
            raise ValueError("Failed to generate valid script")

        # Calculate metrics
        full_script = script_data["hook"] + " " + " ".join(script_data["body"]) + " " + script_data["call_to_action"]
        word_count = len(full_script.split())
        estimated_duration = int((word_count / words_per_minute) * 60)

        # Create VideoScript object
        video_script = VideoScript(
            title=script_data["title"],
            hook=script_data["hook"],
            body=script_data["body"],
            call_to_action=script_data["call_to_action"],
            description=script_data["description"],
            tags=script_data["tags"],
            estimated_duration=estimated_duration,
            word_count=word_count,
            niche=niche,
            created_at=datetime.now().isoformat()
        )

        logger.info(f"Generated script: {word_count} words, ~{estimated_duration}s duration")
        return video_script


def main():
    """CLI entry point for script generation"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate YouTube video scripts using AI")
    parser.add_argument("--topic", "-t", required=True, help="Video topic")
    parser.add_argument("--niche", "-n", default="facts",
                        choices=["finance", "motivation", "ai_news", "facts"],
                        help="Content niche")
    parser.add_argument("--length", "-l", type=int, default=180,
                        help="Target video length in seconds")
    parser.add_argument("--output", "-o", help="Output file path (JSON)")
    parser.add_argument("--config", "-c", default="config.yaml",
                        help="Path to config file")

    args = parser.parse_args()

    generator = ScriptGenerator(config_path=args.config)
    script = generator.generate(
        topic=args.topic,
        niche=args.niche,
        target_length=args.length
    )

    # Output
    if args.output:
        script.save(args.output)
    else:
        print("\n" + "=" * 50)
        print(f"TITLE: {script.title}")
        print("=" * 50)
        print(f"\nHOOK:\n{script.hook}")
        print(f"\nBODY:")
        for i, point in enumerate(script.body, 1):
            print(f"\n{i}. {point}")
        print(f"\nCALL TO ACTION:\n{script.call_to_action}")
        print(f"\n" + "-" * 50)
        print(f"Word count: {script.word_count}")
        print(f"Estimated duration: {script.estimated_duration}s")
        print(f"Tags: {', '.join(script.tags)}")


if __name__ == "__main__":
    main()
