"""
Thumbnail Generator for YouTube Faceless Videos
Creates eye-catching thumbnails with PIL/Pillow
"""

import os
import logging
from pathlib import Path
from typing import Optional, Tuple, List
import yaml

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
except ImportError:
    Image = None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ThumbnailGenerator:
    """Generate YouTube thumbnails with templates and text overlays"""

    # Default fonts to try (cross-platform)
    FONT_FALLBACKS = [
        # macOS
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNSDisplay.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        # Windows
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/impact.ttf",
    ]

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the thumbnail generator"""
        if Image is None:
            raise ImportError("Pillow not installed. Run: pip install Pillow")

        self.config = self._load_config(config_path)
        self.thumb_config = self.config.get("thumbnail", {})
        self.fonts_dir = Path(config_path).parent / "assets" / "fonts"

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

    def _get_font(self, size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
        """Get a font, falling back through options"""
        # First try custom fonts in assets
        if self.fonts_dir.exists():
            for font_file in self.fonts_dir.glob("*.ttf"):
                try:
                    return ImageFont.truetype(str(font_file), size)
                except Exception:
                    continue

        # Try system fonts
        for font_path in self.FONT_FALLBACKS:
            if Path(font_path).exists():
                try:
                    return ImageFont.truetype(font_path, size)
                except Exception:
                    continue

        # Fallback to default
        logger.warning("No custom fonts found, using default")
        return ImageFont.load_default()

    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def _wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
        """Wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            current_line.append(word)
            line_text = ' '.join(current_line)
            bbox = font.getbbox(line_text)
            line_width = bbox[2] - bbox[0]

            if line_width > max_width:
                if len(current_line) == 1:
                    lines.append(word)
                    current_line = []
                else:
                    current_line.pop()
                    lines.append(' '.join(current_line))
                    current_line = [word]

        if current_line:
            lines.append(' '.join(current_line))

        return lines

    def create_gradient_background(
        self,
        size: Tuple[int, int],
        color1: str,
        color2: str,
        direction: str = "diagonal"
    ) -> Image.Image:
        """Create a gradient background"""
        width, height = size
        img = Image.new('RGB', size)
        pixels = img.load()

        r1, g1, b1 = self._hex_to_rgb(color1)
        r2, g2, b2 = self._hex_to_rgb(color2)

        for y in range(height):
            for x in range(width):
                if direction == "diagonal":
                    ratio = (x + y) / (width + height)
                elif direction == "horizontal":
                    ratio = x / width
                else:  # vertical
                    ratio = y / height

                r = int(r1 + (r2 - r1) * ratio)
                g = int(g1 + (g2 - g1) * ratio)
                b = int(b1 + (b2 - b1) * ratio)
                pixels[x, y] = (r, g, b)

        return img

    def add_text_with_outline(
        self,
        draw: ImageDraw.Draw,
        position: Tuple[int, int],
        text: str,
        font: ImageFont.FreeTypeFont,
        fill: str,
        outline: str = "#000000",
        outline_width: int = 4
    ) -> None:
        """Add text with outline effect"""
        x, y = position

        # Draw outline
        for dx in range(-outline_width, outline_width + 1):
            for dy in range(-outline_width, outline_width + 1):
                if dx != 0 or dy != 0:
                    draw.text((x + dx, y + dy), text, font=font, fill=outline)

        # Draw main text
        draw.text(position, text, font=font, fill=fill)

    def add_shadow_effect(
        self,
        img: Image.Image,
        shadow_color: str = "#000000",
        opacity: float = 0.5,
        blur_radius: int = 20
    ) -> Image.Image:
        """Add shadow/glow effect around image"""
        # Create shadow layer
        shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
        shadow_draw = ImageDraw.Draw(shadow)

        # Draw shadow shapes (simple vignette effect)
        r, g, b = self._hex_to_rgb(shadow_color)
        for i in range(20):
            alpha = int(255 * opacity * (1 - i / 20))
            shadow_draw.rectangle(
                [i, i, img.size[0] - i, img.size[1] - i],
                outline=(r, g, b, alpha)
            )

        # Blur the shadow
        shadow = shadow.filter(ImageFilter.GaussianBlur(blur_radius))

        # Composite
        result = Image.alpha_composite(img.convert('RGBA'), shadow)
        return result.convert('RGB')

    def generate(
        self,
        title: str,
        output_path: str,
        niche: Optional[str] = None,
        background_image: Optional[str] = None,
        emoji: Optional[str] = None,
        style: str = "bold"
    ) -> str:
        """
        Generate a YouTube thumbnail

        Args:
            title: Main text for the thumbnail (keep short!)
            output_path: Path to save the thumbnail
            niche: Content niche for style preset
            background_image: Optional background image path
            emoji: Optional emoji to add
            style: "bold", "minimal", or "dramatic"

        Returns:
            Path to generated thumbnail
        """
        width = self.thumb_config.get("width", 1280)
        height = self.thumb_config.get("height", 720)

        # Get niche-specific colors
        styles = self.thumb_config.get("styles", {})
        niche_style = styles.get(niche, {})

        bg_color = niche_style.get("background_color", self.thumb_config.get("background_color", "#1a1a2e"))
        accent_color = niche_style.get("accent_color", self.thumb_config.get("accent_color", "#e94560"))
        text_color = self.thumb_config.get("text_color", "#ffffff")

        # Create background
        if background_image and Path(background_image).exists():
            img = Image.open(background_image)
            img = img.resize((width, height), Image.Resampling.LANCZOS)
            # Darken for text visibility
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(0.4)
        else:
            # Create gradient background
            img = self.create_gradient_background(
                (width, height),
                bg_color,
                self._darken_color(bg_color, 0.5),
                direction="diagonal"
            )

        draw = ImageDraw.Draw(img)

        # Add decorative elements based on style
        if style == "bold":
            self._add_bold_elements(draw, width, height, accent_color)
        elif style == "dramatic":
            self._add_dramatic_elements(draw, width, height, accent_color)

        # Add main text
        font_size = self.thumb_config.get("font_size", 80)
        font = self._get_font(font_size)

        # Wrap text to fit
        max_text_width = int(width * 0.85)
        lines = self._wrap_text(title.upper(), font, max_text_width)

        # Calculate text position (center)
        total_text_height = len(lines) * (font_size + 10)
        y_start = (height - total_text_height) // 2

        for i, line in enumerate(lines):
            bbox = font.getbbox(line)
            line_width = bbox[2] - bbox[0]
            x = (width - line_width) // 2
            y = y_start + i * (font_size + 10)

            self.add_text_with_outline(
                draw, (x, y), line, font,
                fill=text_color,
                outline=accent_color,
                outline_width=5
            )

        # Add emoji if provided
        if emoji:
            emoji_font = self._get_font(int(font_size * 1.5))
            draw.text((width - 150, 50), emoji, font=emoji_font, fill=text_color)

        # Add subtle branding bar
        self._add_branding_bar(draw, width, height, accent_color)

        # Save
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG", quality=95)

        logger.info(f"Thumbnail generated: {output_path}")
        return output_path

    def _darken_color(self, hex_color: str, factor: float) -> str:
        """Darken a hex color by factor (0-1)"""
        r, g, b = self._hex_to_rgb(hex_color)
        r = int(r * factor)
        g = int(g * factor)
        b = int(b * factor)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _add_bold_elements(
        self,
        draw: ImageDraw.Draw,
        width: int,
        height: int,
        accent_color: str
    ) -> None:
        """Add bold style decorative elements"""
        # Corner accents
        accent_rgb = self._hex_to_rgb(accent_color)

        # Top-left corner
        for i in range(5):
            draw.rectangle(
                [0, i * 20, 150 - i * 30, (i + 1) * 20],
                fill=accent_rgb
            )

        # Bottom-right corner
        for i in range(5):
            draw.rectangle(
                [width - 150 + i * 30, height - (i + 1) * 20, width, height - i * 20],
                fill=accent_rgb
            )

    def _add_dramatic_elements(
        self,
        draw: ImageDraw.Draw,
        width: int,
        height: int,
        accent_color: str
    ) -> None:
        """Add dramatic style decorative elements"""
        accent_rgb = self._hex_to_rgb(accent_color)

        # Diagonal stripes
        for i in range(0, width + height, 100):
            draw.line(
                [(i, 0), (0, i)],
                fill=(*accent_rgb, 50),
                width=3
            )

        # Central glow effect (circle)
        for r in range(200, 50, -10):
            alpha = int(30 * (1 - r / 200))
            # Create temporary image for alpha circle
            overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            overlay_draw = ImageDraw.Draw(overlay)
            overlay_draw.ellipse(
                [width // 2 - r, height // 2 - r, width // 2 + r, height // 2 + r],
                fill=(*accent_rgb, alpha)
            )

    def _add_branding_bar(
        self,
        draw: ImageDraw.Draw,
        width: int,
        height: int,
        accent_color: str
    ) -> None:
        """Add a subtle branding bar at the bottom"""
        bar_height = 8
        accent_rgb = self._hex_to_rgb(accent_color)
        draw.rectangle(
            [0, height - bar_height, width, height],
            fill=accent_rgb
        )

    def generate_from_script(
        self,
        script_json_path: str,
        output_path: str
    ) -> str:
        """Generate thumbnail from script JSON file"""
        import json

        with open(script_json_path) as f:
            script = json.load(f)

        title = script.get("title", "")
        niche = script.get("niche", "facts")

        # Shorten title for thumbnail
        if len(title) > 50:
            # Use first part or generate shorter version
            words = title.split()
            title = " ".join(words[:6])
            if not title.endswith("..."):
                title += "..."

        return self.generate(
            title=title,
            output_path=output_path,
            niche=niche
        )


def main():
    """CLI entry point for thumbnail generation"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate YouTube thumbnails")
    parser.add_argument("--title", "-t", help="Thumbnail title text")
    parser.add_argument("--script", "-s", help="Path to script JSON")
    parser.add_argument("--output", "-o", required=True, help="Output path")
    parser.add_argument("--niche", "-n",
                        choices=["finance", "motivation", "ai_news", "facts"],
                        help="Content niche for styling")
    parser.add_argument("--background", "-b", help="Background image path")
    parser.add_argument("--style", choices=["bold", "minimal", "dramatic"],
                        default="bold", help="Thumbnail style")
    parser.add_argument("--config", "-c", default="config.yaml",
                        help="Path to config")

    args = parser.parse_args()

    if not args.title and not args.script:
        parser.error("Either --title or --script is required")

    generator = ThumbnailGenerator(config_path=args.config)

    if args.script:
        output = generator.generate_from_script(args.script, args.output)
    else:
        output = generator.generate(
            title=args.title,
            output_path=args.output,
            niche=args.niche,
            background_image=args.background,
            style=args.style
        )

    print(f"\nThumbnail created: {output}")


if __name__ == "__main__":
    main()
