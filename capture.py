#!/usr/bin/env python3
"""
Simulator Screenshot Capture

Captures screenshots from the iOS Simulator by switching locale,
navigating via deep links, and saving to organized directories.

Works with any app — configure via command-line arguments or a JSON config file.

Usage:
  # Single language, manual screen list
  python3 capture.py --device DEVICE_UUID --bundle-id com.example.app \
    --screens "home=myapp://home,detail=myapp://detail?id=1,profile=myapp://profile" \
    --lang en --output ./screenshots/raw

  # Multiple languages
  python3 capture.py --device DEVICE_UUID --bundle-id com.example.app \
    --screens "home=myapp://home,detail=myapp://detail?id=1" \
    --lang en es fr ja --output ./screenshots/raw

  # All languages from config file
  python3 capture.py --config capture_config.json --lang all --output ./screenshots/raw

Config file format (capture_config.json):
  {
    "device": "DEVICE_UUID",
    "bundle_id": "com.example.app",
    "screens": [
      {"name": "home", "deeplink": "myapp://home", "wait": 3},
      {"name": "detail", "deeplink": "myapp://detail?id=1", "wait": 3}
    ],
    "languages": {
      "en": {"locale": "en", "region": "US"},
      "es": {"locale": "es", "region": "ES"},
      "fr": {"locale": "fr", "region": "FR"}
    }
  }
"""

import argparse
import json
import os
import subprocess
import sys
import time

# ── Default language/locale mapping ────────────────────────────────
DEFAULT_LANGUAGES = {
    "en": ("en", "US"),
    "es": ("es", "ES"),
    "ar": ("ar", "SA"),
    "de": ("de", "DE"),
    "fr": ("fr", "FR"),
    "it": ("it", "IT"),
    "pt-BR": ("pt", "BR"),
    "pt-PT": ("pt", "PT"),
    "ja": ("ja", "JP"),
    "ko": ("ko", "KR"),
    "zh-Hans": ("zh-Hans", "CN"),
    "zh-Hant": ("zh-Hant", "TW"),
    "ru": ("ru", "RU"),
    "uk": ("uk", "UA"),
    "tr": ("tr", "TR"),
    "pl": ("pl", "PL"),
    "nl": ("nl", "NL"),
    "sv": ("sv", "SE"),
    "da": ("da", "DK"),
    "no": ("nb", "NO"),
    "fi": ("fi", "FI"),
    "cs": ("cs", "CZ"),
    "sk": ("sk", "SK"),
    "hu": ("hu", "HU"),
    "ro": ("ro", "RO"),
    "hr": ("hr", "HR"),
    "sl": ("sl", "SI"),
    "el": ("el", "GR"),
    "he": ("he", "IL"),
    "th": ("th", "TH"),
    "vi": ("vi", "VN"),
    "id": ("id", "ID"),
    "ms": ("ms", "MY"),
    "hi": ("hi", "IN"),
    "ca": ("ca", "ES"),
}


def run(cmd, check=True):
    """Run a shell command, return stdout."""
    result = subprocess.run(cmd, capture_output=True, text=True, check=check)
    return result.stdout.strip()


def set_language(device, locale, region):
    """Set simulator language and region."""
    run(["xcrun", "simctl", "spawn", device, "defaults", "write",
         "NSGlobalDomain", "AppleLanguages", "-array", locale])
    run(["xcrun", "simctl", "spawn", device, "defaults", "write",
         "NSGlobalDomain", "AppleLocale", "-string", f"{locale}_{region}"])


def restart_app(device, bundle_id, boot_wait=4):
    """Terminate and relaunch the app."""
    run(["xcrun", "simctl", "terminate", device, bundle_id], check=False)
    time.sleep(1)
    run(["xcrun", "simctl", "launch", device, bundle_id])
    time.sleep(boot_wait)


def take_screenshot(device, output_path):
    """Capture a screenshot from the simulator."""
    run(["xcrun", "simctl", "io", device, "screenshot", output_path])


def navigate_and_capture(device, deeplink, wait_seconds, output_path):
    """Open a deep link, wait, then screenshot."""
    run(["xcrun", "simctl", "openurl", device, deeplink])
    time.sleep(wait_seconds)
    take_screenshot(device, output_path)


def ensure_booted(device):
    """Boot the simulator if it's not already running."""
    output = run(["xcrun", "simctl", "list", "devices"])
    for line in output.splitlines():
        if device in line:
            if "Booted" in line:
                return
            if "Shutdown" in line:
                print("Booting simulator...")
                run(["xcrun", "simctl", "boot", device])
                subprocess.Popen(["open", "-a", "Simulator"])
                time.sleep(5)
                return
    print(f"Error: device {device} not found")
    sys.exit(1)


def parse_screens_arg(screens_str):
    """Parse 'name=deeplink,name2=deeplink2' into screen list."""
    screens = []
    for item in screens_str.split(","):
        item = item.strip()
        if "=" in item:
            name, deeplink = item.split("=", 1)
            screens.append({"name": name.strip(), "deeplink": deeplink.strip(), "wait": 3})
        else:
            screens.append({"name": item.strip(), "deeplink": item.strip(), "wait": 3})
    return screens


def load_config(config_path):
    """Load configuration from JSON file."""
    with open(config_path) as f:
        cfg = json.load(f)

    languages = {}
    for code, info in cfg.get("languages", {}).items():
        languages[code] = (info["locale"], info["region"])

    return {
        "device": cfg["device"],
        "bundle_id": cfg["bundle_id"],
        "screens": cfg.get("screens", []),
        "languages": languages,
    }


def main():
    p = argparse.ArgumentParser(description="Capture simulator screenshots with locale switching")
    p.add_argument("--config", help="JSON config file path (alternative to individual args)")
    p.add_argument("--device", help="Simulator device UUID")
    p.add_argument("--bundle-id", help="App bundle identifier")
    p.add_argument("--screens", help="Screens as 'name=deeplink,name2=deeplink2'")
    p.add_argument("--lang", nargs="+", default=["en"], help="Language codes (or 'all')")
    p.add_argument("--output", required=True, help="Output directory")
    p.add_argument("--boot-wait", type=int, default=4, help="Seconds to wait after app launch (default: 4)")
    p.add_argument("--screen-wait", type=int, default=3, help="Seconds to wait before each capture (default: 3)")
    args = p.parse_args()

    # Load config from file or args
    if args.config:
        cfg = load_config(args.config)
        device = args.device or cfg["device"]
        bundle_id = args.bundle_id or cfg["bundle_id"]
        screens = cfg["screens"]
        languages = cfg["languages"]
    else:
        if not args.device or not args.bundle_id or not args.screens:
            p.error("--device, --bundle-id, and --screens are required when not using --config")
        device = args.device
        bundle_id = args.bundle_id
        screens = parse_screens_arg(args.screens)
        languages = DEFAULT_LANGUAGES

    # Resolve language list
    if args.lang == ["all"]:
        selected_langs = list(languages.keys())
    else:
        selected_langs = args.lang

    ensure_booted(device)

    print(f"Capturing screenshots for {len(selected_langs)} language(s): {', '.join(selected_langs)}")
    print(f"Screens per language: {len(screens)}")
    print()

    for lang_code in selected_langs:
        lang_info = languages.get(lang_code)
        if not lang_info:
            # Try default mapping
            lang_info = DEFAULT_LANGUAGES.get(lang_code)
        if not lang_info:
            print(f"  Warning: unknown language '{lang_code}', skipping")
            continue

        locale, region = lang_info
        lang_dir = os.path.join(args.output, lang_code)
        os.makedirs(lang_dir, exist_ok=True)

        print(f"[{lang_code}] ({locale}-{region})")

        # Set language and restart app
        set_language(device, locale, region)
        restart_app(device, bundle_id, args.boot_wait)

        # Capture each screen
        for screen in screens:
            name = screen["name"]
            deeplink = screen["deeplink"]
            wait = screen.get("wait", args.screen_wait)
            output_path = os.path.join(lang_dir, f"{name}.png")

            navigate_and_capture(device, deeplink, wait, output_path)
            print(f"  + {name}.png")

        print()

    # Restore English
    print("Restoring English...")
    en_info = languages.get("en", DEFAULT_LANGUAGES.get("en", ("en", "US")))
    set_language(device, en_info[0], en_info[1])
    restart_app(device, bundle_id, args.boot_wait)

    print(f"\nDone! Screenshots saved to {args.output}/")


if __name__ == "__main__":
    main()
