# YouTube Faceless Channel Automation

Generate complete YouTube videos with one command. This system automates script writing, voiceover generation, video assembly, and thumbnail creation for faceless YouTube channels.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Install FFmpeg (required for video processing)
# macOS:
brew install ffmpeg
# Ubuntu/Debian:
sudo apt install ffmpeg
# Windows:
# Download from https://ffmpeg.org/download.html

# Set up your API keys (see Configuration section)
cp config.yaml config.local.yaml
# Edit config.local.yaml with your API keys

# Generate a complete video
python main.py --topic "5 AI tools that will make you rich" --niche ai_news
```

## Features

- **AI Script Generation**: Claude AI writes engaging video scripts with hooks, body content, and CTAs
- **Natural Voiceovers**: Choose between free Edge-TTS or premium ElevenLabs voices
- **Automatic Video Assembly**: Combines voiceover with stock footage and adds subtitles
- **Thumbnail Generation**: Creates eye-catching thumbnails with niche-specific styling
- **Multiple Niches**: Optimized for finance, motivation, AI news, and facts content
- **One Command Pipeline**: Generate complete videos ready for upload

## Installation

### 1. Clone and Install

```bash
cd youtube-automation
pip install -r requirements.txt
```

### 2. Install FFmpeg

FFmpeg is required for video processing.

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH.

### 3. Configure API Keys

Copy the config file and add your API keys:

```bash
cp config.yaml config.local.yaml
```

Edit `config.local.yaml`:

```yaml
api_keys:
  claude_api_key: "your-claude-api-key"  # Required for script generation
  elevenlabs_api_key: "your-key"         # Optional, for premium voices
  pexels_api_key: "your-key"             # Optional, for stock footage
```

**Getting API Keys:**
- **Claude API**: [console.anthropic.com](https://console.anthropic.com/)
- **ElevenLabs** (optional): [elevenlabs.io](https://elevenlabs.io/)
- **Pexels** (optional): [pexels.com/api](https://www.pexels.com/api/)

## Usage

### Basic Usage

```bash
# Generate a video about AI tools
python main.py --topic "5 AI tools that will make you rich" --niche ai_news

# Finance content
python main.py -t "How to build wealth in your 20s" -n finance

# Motivational content
python main.py -t "Why successful people wake up at 5am" -n motivation

# Facts/educational content
python main.py -t "10 mind-blowing facts about space" -n facts
```

### Advanced Options

```bash
# Custom video length (in seconds)
python main.py -t "Quick tips" -n facts --length 60

# Use existing script (skip AI generation)
python main.py -t "My topic" --script existing_script.json

# Use existing voiceover (skip TTS)
python main.py -t "My topic" --voiceover my_voice.mp3

# Specify stock footage directory
python main.py -t "My topic" --footage /path/to/footage

# Add background music
python main.py -t "My topic" --music /path/to/music.mp3

# Custom output name
python main.py -t "My topic" -o "my_video_name"

# Verbose output
python main.py -t "My topic" -v
```

### Individual Components

You can also run each component separately:

```bash
# Generate script only
python scripts/generate_script.py --topic "Your topic" --niche finance --output script.json

# Generate voiceover only
python voice/generate_voice.py --file script.txt --output voiceover.mp3

# Assemble video only
python video/assemble_video.py --voiceover voice.mp3 --script script.json --output video.mp4

# Generate thumbnail only
python thumbnails/generate_thumbnail.py --title "Your Title" --output thumb.png
```

## Output Structure

After running the pipeline, you'll find all assets in the `output/` directory:

```
output/
└── Your_Topic_20240115_143022/
    ├── video.mp4           # Final video ready for upload
    ├── thumbnail.png       # YouTube thumbnail (1280x720)
    ├── script.json         # Generated script with metadata
    ├── voiceover.mp3       # Audio narration
    └── metadata.json       # Video details (title, description, tags)
```

## Adding Stock Footage

Place your stock footage clips in `assets/stock_footage/`:

```
assets/
├── stock_footage/
│   ├── clip1.mp4
│   ├── clip2.mp4
│   └── ...
├── music/
│   └── background.mp3
└── fonts/
    └── custom_font.ttf
```

**Free Stock Footage Sources:**
- [Pexels](https://www.pexels.com/videos/)
- [Pixabay](https://pixabay.com/videos/)
- [Coverr](https://coverr.co/)
- [Mixkit](https://mixkit.co/free-stock-video/)

## Niche Configurations

### Finance
- Professional, authoritative tone
- Clear actionable advice
- Green/blue color scheme for thumbnails

### Motivation
- Inspiring, energetic delivery
- Storytelling with metaphors
- Gold accent colors

### AI News
- Informative, forward-thinking
- Technical but accessible
- Cyan/blue tech aesthetics

### Facts
- Curious, engaging presentation
- Surprising revelations
- Red/purple color scheme

## Voice Options

### Free: Edge-TTS (Default)
Microsoft's neural text-to-speech. Great quality, no API key needed.

Available voices:
```bash
python voice/generate_voice.py --list-voices
```

Popular choices:
- `en-US-GuyNeural` - Professional male
- `en-US-JennyNeural` - Natural female
- `en-GB-RyanNeural` - British male

### Premium: ElevenLabs
Higher quality, more natural voices. Requires API key.

Change in `config.local.yaml`:
```yaml
voice:
  engine: "elevenlabs"  # Change from "edge_tts"
```

## Tips for Success

### Script Writing
- Keep topics specific and searchable
- Use numbers ("5 tips", "10 facts")
- Create curiosity gaps
- Target 3-5 minute videos for best engagement

### Thumbnails
- Use 3-4 words maximum
- High contrast colors
- Add relevant emoji or icons
- Test with YouTube Studio thumbnail preview

### Video Quality
- Add your own B-roll footage for uniqueness
- Use consistent background music (low volume)
- Keep subtitles readable (large font)

### Monetization Requirements
- 500 subscribers + 3,000 watch hours (Shorts)
- 1,000 subscribers + 4,000 watch hours (Long-form)
- Original content only - customize scripts!
- Add personal commentary for uniqueness

## Troubleshooting

### "FFmpeg not found"
Install FFmpeg for your platform (see Installation).

### "Claude API key not configured"
1. Get key from [console.anthropic.com](https://console.anthropic.com/)
2. Add to `config.local.yaml` or set `ANTHROPIC_API_KEY` env var

### "edge-tts not found"
```bash
pip install edge-tts
```

### Subtitles not appearing
- Check FFmpeg is installed with `--enable-libass`
- Try without subtitles: `--no-subtitles`

### Video too short/long
Adjust target length:
```bash
python main.py -t "Topic" --length 120  # 2 minutes
```

## License

This project is for educational purposes. Ensure you:
- Use royalty-free stock footage
- Don't copy scripts verbatim (customize!)
- Follow YouTube's Terms of Service
- Create genuinely valuable content

## Contributing

Contributions welcome! Areas for improvement:
- More voice options
- Better subtitle styling
- Auto stock footage download
- Batch video generation
- YouTube API integration for direct upload
