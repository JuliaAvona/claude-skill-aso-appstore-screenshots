# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A Claude Code skill (`aso-appstore-screenshots`) that guides users through creating high-converting App Store screenshots. It is invoked via the `/aso-appstore-screenshots` slash command from within a user's app project.

## Architecture

Six files + one asset make up the skill:

- **SKILL.md** — The skill prompt. Defines a multi-phase workflow: Benefit Discovery → Screenshot Pairing → Generation → Localization. Uses Claude Code's memory system to persist state across conversations so users can resume mid-workflow. Generation first creates a deterministic scaffold via compose.py, then sends it to Nano Banana Pro for AI enhancement. Localization phase handles multi-language screenshot sets.
- **compose.py** — A standalone Python compositing script (Pillow-based) that deterministically renders App Store screenshots. Takes a background hex colour, action verb, benefit descriptor, and simulator screenshot path, then produces a pixel-perfect 1290×2796 PNG with headline text, device frame template, and the screenshot composited inside. The verb text auto-sizes to fit the canvas width.
- **capture.py** — Automated simulator screenshot capture script. Switches simulator locale via `xcrun simctl`, navigates to app screens via deep links, and captures screenshots. Supports multi-language capture in a single run. Configurable via command-line args or a JSON config file (`capture_config.json`).
- **generate_frame.py** — Generates the device frame template PNG (`assets/device_frame.png`). Run once to create or update the template. The template is a 1290×2796 RGBA PNG with a black iPhone body, transparent screen cutout, Dynamic Island, and side buttons.
- **showcase.py** — Generates a showcase image showing up to 3 final screenshots side-by-side with an optional GitHub link at the bottom. Used as the final step after all screenshots are approved.
- **capture_config_example.json** — Example configuration file for capture.py showing the expected format for device UUID, bundle ID, screen deep links, and language/locale mappings.
- **assets/device_frame.png** — Pre-rendered iPhone device frame template used by compose.py. Using a template instead of drawing the frame at compose time ensures pixel-perfect consistency across all generated screenshots.

## Running compose.py

```bash
# Requires: pip install Pillow
# Requires: SF Pro Display Black font at /Library/Fonts/SF-Pro-Display-Black.otf

python3 compose.py \
  --bg "#E31837" \
  --verb "TRACK" \
  --desc "TRADING CARD PRICES" \
  --screenshot path/to/simulator.png \
  --output output.png
```

## Running capture.py

```bash
# Capture English screenshots only
python3 capture.py --config capture_config.json --lang en --output screenshots/raw

# Capture multiple languages
python3 capture.py --config capture_config.json --lang en es fr ja --output screenshots/raw

# Capture all configured languages
python3 capture.py --config capture_config.json --lang all --output screenshots/raw

# Without config file (inline args)
python3 capture.py \
  --device DEVICE_UUID \
  --bundle-id com.example.app \
  --screens "home=myapp://home,detail=myapp://detail?id=1" \
  --lang en es \
  --output screenshots/raw
```

## Key Design Decisions

- **Two-stage generation**: compose.py creates a deterministic scaffold first (text + frame + screenshot), then Nano Banana Pro enhances it. This avoids the inconsistencies of generating from scratch.
- **compose.py outputs exact App Store Connect dimensions** (1290×2796 for iPhone 6.7") — no post-processing crop needed.
- **Device frame is a template image** (`assets/device_frame.png`) — not drawn at compose time. Regenerate with `python3 generate_frame.py` if the frame design needs updating.
- **Verb text auto-sizes** — shrinks from 256px down to 150px to fit multi-word verbs (e.g. "TURN YOURSELF") within the canvas width.
- **SKILL.md always generates 3 versions in parallel** for each benefit so the user can pick the best one.
- **The crop/resize step in SKILL.md is mandatory** after every `generate_image` or `edit_image` call — raw Nano Banana output is never the correct dimensions for App Store Connect.
- **Memory is central to the workflow** — benefits, screenshot assessments, pairings, brand colour, and generation state are all persisted so users can resume across conversations.
- **Automated simulator capture** — capture.py handles locale switching, deep link navigation, and screenshot capture. Supports 34+ languages out of the box with configurable screens and wait times.
- **Multi-language screenshots** — the LOCALIZATION phase in SKILL.md translates headlines, generates localized scaffolds, and organizes output by language (`screenshots/final/{lang}/`). Uses the first approved English screenshot as style template for cross-language consistency.
