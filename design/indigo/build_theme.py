# =============================================================================
# Project     : Password Studio
# File        : build_theme.py
# Description : Build the packaged Indigo stylesheets and SVG icons.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Build the packaged Indigo stylesheets and SVG icons."""

import argparse
import json
import re
from pathlib import Path

from check_tokens import PAIRS, ratio

HERE = Path(__file__).resolve().parent
ASSET_ROOT = "__INDIGO_ASSETS__"
PLACEHOLDER = re.compile(r"@([a-z][a-z0-9-]*)")
# eye-off only appears on a checked (password shown) icon button, which sits on
# primary-soft with a primary edge, so it takes the primary color too.
ICON_COLOR_TOKENS = {
    "copy": "primary-text",
    "eye-off": "primary",
    "alert": "warning",
    "check": "success",
}
ICON_PATHS = {
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "eye-off": '<path d="M3 3l18 18"/><path d="M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.2'
    'M6.6 6.6A17 17 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    "copy": '<rect x="9" y="9" width="12" height="12" rx="2"/>'
    '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    "refresh": '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
    "alert": '<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17h.01"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}


def check_contrast(colors_by_theme):
    failed = []
    for theme, colors in colors_by_theme.items():
        for fg, bg, minimum in PAIRS:
            value = ratio(colors[fg], colors[bg])
            if value < minimum:
                failed.append(f"{theme}: {fg} on {bg} = {value:.2f} (min {minimum})")
    lowest = {
        theme: min(ratio(c[fg], c[bg]) for fg, bg, m in PAIRS if m == 4.5)
        for theme, c in colors_by_theme.items()
    }
    return failed, lowest


def theme_values(tokens, theme, asset_dir):
    """Flatten the tokens into the @names the template uses."""
    values = dict(tokens["color"][theme])
    font, size, radius = tokens["font"], tokens["size"], tokens["radius"]

    values.update({f"font-{k}": f"{v}px" for k, v in font["size"].items()})
    values.update({f"weight-{k}": str(v) for k, v in font["weight"].items()})
    values.update({f"space-{k}": f"{v}px" for k, v in tokens["space"].items()})
    values.update({f"radius-{k}": f"{v}px" for k, v in radius.items()})
    values.update({f"size-{k}": f"{v}px" for k, v in size.items()})

    # The primary button carries a fixed transparent border of
    # focus-ring-width + focus-offset + focus-ring-width so focus never moves it.
    ring = size["focus-ring-width"] * 2 + size["focus-offset"]
    values["radius-primary-outer"] = f"{radius['md'] + ring}px"
    values["primary-inner-height"] = f"{size['button-height'] - 2 * ring}px"

    # The scrollbar handle is a pill inset by scrollbar-margin on each side.
    handle = size["scrollbar-width"] - 2 * size["scrollbar-margin"]
    values["radius-scrollbar"] = f"{handle // 2}px"

    values["theme"] = theme
    values["asset"] = asset_dir
    return values


def render(template, values):
    missing = sorted(
        {name for name in PLACEHOLDER.findall(template) if name not in values}
    )
    if missing:
        raise SystemExit(f"Template uses unknown tokens: {', '.join(missing)}")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], template)


def icons(colors):
    """Return {file name: svg} for one theme. Switch images are 42x28 with a
    4px margin so the focus ring sits 2px away from the 34x20 track."""

    def switch(track, thumb, on, stroke=None, ring=False):
        cx = 28 if on else 14
        edge = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
        focus = (
            (
                f'<rect x="1" y="1" width="40" height="26" rx="13" fill="none" '
                f'stroke="{colors["focus-ring"]}" stroke-width="2"/>'
            )
            if ring
            else ""
        )
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="42" height="28" viewBox="0 0 42 28">'
            f'{focus}<rect x="4" y="4" width="34" height="20" rx="10" fill="{track}"{edge}/>'
            f'<circle cx="{cx}" cy="14" r="7" fill="{thumb}"/></svg>'
        )

    def chevron(path):
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
            f'fill="none" stroke="{colors["text-muted"]}" stroke-width="2.5" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>'
        )

    c = colors
    return {
        "switch-on.svg": switch(c["primary"], c["surface"], True),
        "switch-off.svg": switch(c["border-strong"], c["surface"], False),
        "switch-on-focus.svg": switch(c["primary"], c["surface"], True, ring=True),
        "switch-off-focus.svg": switch(
            c["border-strong"], c["surface"], False, ring=True
        ),
        "switch-on-disabled.svg": switch(
            c["disabled-bg"], c["text-disabled"], True, c["disabled-border"]
        ),
        "switch-off-disabled.svg": switch(
            c["disabled-bg"], c["text-disabled"], False, c["disabled-border"]
        ),
        "chevron-right.svg": chevron("M9 6l6 6-6 6"),
        "chevron-down.svg": chevron("M6 9l6 6 6-6"),
    }


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\r\n")


def content_icons(colors):
    """Render the mockup icons in their theme colors."""
    paths_by_name = {**ICON_PATHS, "copy-muted": ICON_PATHS["copy"]}
    for name, paths in paths_by_name.items():
        color = colors[ICON_COLOR_TOKENS.get(name, "text-muted")]
        yield (
            name,
            (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
                f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" '
                f'stroke-linejoin="round">{paths}</svg>'
            ),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=HERE.parents[1] / "src/password_studio/assets"
    )
    args = parser.parse_args()

    tokens = json.loads((HERE / "indigo.tokens.json").read_text(encoding="utf-8"))
    template = (HERE / "theme_template.qss").read_text(encoding="utf-8")
    failed, lowest = check_contrast(tokens["color"])
    if failed:
        print("Contrast check failed:\n  " + "\n  ".join(failed))
        return 1

    for theme, colors in tokens["color"].items():
        qss = render(
            template, theme_values(tokens, theme, f"{ASSET_ROOT}/icons/{theme}")
        )
        write(args.out / f"{theme}.qss", qss)
        for name, svg in icons(colors).items():
            write(args.out / "icons" / theme / name, svg)
        for name, svg in content_icons(colors):
            write(args.out / "icons" / theme / f"{name}.svg", svg)
        print(
            f"{theme}: {len(PAIRS)} contrast checks passed (lowest text {lowest[theme]:.2f})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
