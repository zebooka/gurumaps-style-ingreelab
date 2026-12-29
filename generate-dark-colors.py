#!/usr/bin/env python3

import math
import re
from pathlib import Path


COLOR_PATTERN = re.compile(
    r"#([0-9a-f]{1,8})\s*;\s*//\s*(s|l|c):\s*(-?\d+(?:\.\d+)?|#[0-9a-f]{1,8})",
    re.IGNORECASE,
)


def md_table_line(col1, col2, col3, pad1=" ", pad2=" ", pad3=" "):
    return f"| {col1:{pad1}<8} | {col2:{pad2}<11} | {col3:{pad3}<8} |\n"


def decode_color(hex_color):
    if len(hex_color) == 1:
        value = int(hex_color, 16)
        return [value, value, value, 255]
    if len(hex_color) in (3, 4):
        rgba = [int(char * 2, 16) for char in hex_color]
        return rgba if len(rgba) == 4 else rgba + [255]
    if len(hex_color) in (6, 8):
        rgba = [int(hex_color[i:i + 2], 16) for i in range(0, len(hex_color), 2)]
        return rgba if len(rgba) == 4 else rgba + [255]
    raise ValueError(f"Can not decode color #{hex_color}.")


def encode_color(rgba):
    channels = [f"{min(255, max(0, int(channel))):02X}" for channel in rgba]
    return "".join(channels[:3]) + (channels[3] if channels[3] != "FF" else "")


def rgb2hsl(rgba):
    r, g, b = (channel / 255 for channel in rgba[:3])
    maximum = max(r, g, b)
    minimum = min(r, g, b)
    lightness = (maximum + minimum) / 2
    delta = maximum - minimum
    if delta == 0:
        hue = saturation = 0
    else:
        saturation = delta / (1 - abs(2 * lightness - 1))
        if maximum == r:
            hue = 60 * math.fmod((g - b) / delta, 6)
            if b > g:
                hue += 360
        elif maximum == g:
            hue = 60 * ((b - r) / delta + 2)
        else:
            hue = 60 * ((r - g) / delta + 4)
    return [hue, saturation, lightness, rgba[3]]


def hsl2rgb(hsla):
    hue, saturation, lightness, alpha = hsla
    chroma = (1 - abs(2 * lightness - 1)) * saturation
    x = chroma * (1 - abs(math.fmod(hue / 60, 2) - 1))
    m = lightness - chroma / 2
    if hue < 60:
        r, g, b = chroma, x, 0
    elif hue < 120:
        r, g, b = x, chroma, 0
    elif hue < 180:
        r, g, b = 0, chroma, x
    elif hue < 240:
        r, g, b = 0, x, chroma
    elif hue < 300:
        r, g, b = x, 0, chroma
    else:
        r, g, b = chroma, 0, x
    return [math.floor((channel + m) * 255) for channel in (r, g, b)] + [alpha]


def main():
    for colors_file in sorted(Path(__file__).resolve().parent.glob("*/colors.mapcss")):
        if colors_file.parent.name.startswith("."):
            continue
        colors_dark_file = colors_file.parent / "colors_dark.mapcss"
        with colors_file.open(encoding="utf-8", newline="") as source:
            lines = source.readlines()

        print(md_table_line("Light", "Function", "Dark"), end="")
        print(md_table_line("", "", "", "-", "-", "-"), end="")

        for i, line in enumerate(lines):
            match = COLOR_PATTERN.search(line)
            if not match:
                continue
            color, modifier, value = match.groups()
            hsla = rgb2hsl(decode_color(color))
            if modifier.lower() == "c":
                dark_color = value.lstrip("#")
            else:
                # PHP casts a hexadecimal string such as "#abc" to 0.0.
                adjustment = 0.0 if value.startswith("#") else float(value)
                hsla[2] = 1 - hsla[2]
                if modifier.lower() == "l":
                    hsla[2] += adjustment
                else:
                    hsla[1] += adjustment
                dark_color = encode_color(hsl2rgb(hsla))
            print(md_table_line(color, f"{modifier}:{value}", dark_color), end="")
            lines[i] = line.replace(f"#{color}", f"#{dark_color}")

        with colors_dark_file.open("w", encoding="utf-8", newline="") as output:
            output.writelines(lines)
        print(f"{colors_file}\n --> {colors_dark_file}")


if __name__ == "__main__":
    main()
