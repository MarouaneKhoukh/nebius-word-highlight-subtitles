#!/usr/bin/env python3
"""Render editable word-highlight subtitles as a transparent ProRes 4444 track."""

import argparse
from bisect import bisect_right
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cached_property, lru_cache
import json
import math
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFilter, ImageFont


REFERENCE_SIZE = 1080
SCALE = 2
FONT_SIZE = 69
BOTTOM = 42
CARD_WIDTH = 984
FOG = (240, 248, 255)
INK = (5, 43, 66)
LIME = (218, 255, 51)
CARD = (8, 24, 34, 234)
FONT = Path(__file__).resolve().parents[1] / "assets" / "Inter-SemiBold.ttf"
STAMP = re.compile(r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})")


@dataclass(frozen=True)
class Layout:
    width: int
    height: int

    @cached_property
    def scale(self):
        return min(self.width, self.height) * SCALE / REFERENCE_SIZE

    @property
    def size(self):
        return self.width, self.height

    def pixels(self, reference_pixels):
        return round(reference_pixels * self.scale)


@dataclass(frozen=True)
class Cue:
    number: str
    start: float
    end: float
    text: str
    words: tuple


def seconds(stamp):
    match = STAMP.fullmatch(stamp)
    if not match:
        raise ValueError(f"Invalid SRT timestamp {stamp!r}.")
    hours, minutes, seconds, millis = map(int, match.groups())
    return 3600 * hours + 60 * minutes + seconds + millis / 1000


def estimate_word_times(tokens, start, end):
    weights = [max(.72, min(2.5, sum(char.isalnum() for char in word) / 4.7))
               for word in tokens]
    duration_per_weight = (end - start) / sum(weights)
    timings = []
    for weight in weights:
        stop = start + weight * duration_per_weight
        timings.append((start, stop))
        start = stop
    return tuple(timings)


def read_word_times(entries, tokens, start, end):
    if not isinstance(entries, list) or len(entries) != len(tokens):
        raise ValueError("Provide one timed entry per word.")
    timings = []
    previous_end = start
    for token, entry in zip(tokens, entries):
        if not isinstance(entry, list) or len(entry) != 3 or entry[0] != token:
            raise ValueError(f"Expected a timing entry for {token!r}.")
        begin, stop = entry[1:]
        if (type(begin) not in (int, float) or type(stop) not in (int, float)
                or not start <= begin < stop <= end or begin < previous_end):
            raise ValueError(f"Word times for {token!r} must be ordered within the cue.")
        timings.append((begin, stop))
        previous_end = stop
    return tuple(timings)


def read_cues(path, word_file):
    explicit = json.loads(word_file.read_text(encoding="utf-8-sig")) if word_file else {}
    if not isinstance(explicit, dict):
        raise ValueError("Word timing JSON must be an object keyed by SRT cue number.")
    cues = []
    numbers = set()
    for block in re.split(r"\n[ \t]*\n+", path.read_text(encoding="utf-8-sig").strip()):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].strip().isascii() or not lines[0].strip().isdigit():
            raise ValueError("Use numbered SRT cues with timestamps and plain text.")
        number = lines[0].strip()
        try:
            if number in numbers:
                raise ValueError("Duplicate cue number.")
            start, end = [seconds(value.strip()) for value in lines[1].split("-->")]
            if start >= end or (cues and start < cues[-1].end):
                raise ValueError("Cues must be in time order and cannot overlap.")
            text = "\n".join(" ".join(line.split()) for line in lines[2:])
            if not text.strip() or re.search(r"</?\w[^>]*>", text):
                raise ValueError("Use plain text without SRT styling tags.")
            tokens = text.split()
            timings = (read_word_times(explicit.get(number), tokens, start, end) if word_file
                       else estimate_word_times(tokens, start, end))
            cues.append(Cue(number, start, end, text, timings))
            numbers.add(number)
        except ValueError as error:
            raise ValueError(f"Cue {number}. {error}") from error
    extra = explicit.keys() - numbers
    if extra:
        raise ValueError(f"Word timing JSON refers to unknown cue numbers {sorted(extra)}.")
    return cues


@lru_cache(maxsize=4)
def typography(layout):
    font = ImageFont.truetype(str(FONT), layout.pixels(FONT_SIZE))
    line_height = layout.pixels(FONT_SIZE * 1.1 + 2)
    ascent, descent = font.getmetrics()
    baseline = round((line_height - ascent - descent) / 2 + ascent)
    return font, line_height, baseline


@lru_cache(maxsize=256)
def word_mask(word, layout):
    font, height, baseline = typography(layout)
    tracking = layout.scale
    inset = layout.pixels(5)
    width = max(1, round(font.getlength(word) - (len(word) - 1) * tracking) + 2 * inset)
    mask = Image.new("L", (width, height))
    draw = ImageDraw.Draw(mask)
    for index, character in enumerate(word):
        x = inset + font.getlength(word[:index + 1]) - font.getlength(character) - index * tracking
        draw.text((x, baseline), character, font=font, fill=255, anchor="ls")
    return mask


def row_width(row, gap):
    return sum(mask.width for mask in row) + gap * (len(row) - 1)


def caption_rows(cue, layout):
    limit = layout.pixels(CARD_WIDTH) - layout.pixels(32)
    gap = layout.pixels(8)
    rows = [[word_mask(word, layout) for word in line.split()] for line in cue.text.splitlines()]
    if len(rows) == 1 and row_width(rows[0], gap) > limit:
        row = rows[0]
        fits = []
        for i in range(1, len(row)):
            left = row_width(row[:i], gap)
            right = row_width(row[i:], gap)
            if max(left, right) <= limit:
                fits.append((abs(left - right), i))
        if fits:
            _, split = min(fits)
            rows = [row[:split], row[split:]]
    if len(rows) > 2 or any(row_width(row, gap) > limit for row in rows):
        raise ValueError(f"Cue {cue.number} needs a shorter phrase or a better two-line break.")
    return rows


def draw_lettering(image, position, mask, color):
    ink = Image.new("RGBA", mask.size, color)
    ink.putalpha(mask)
    image.alpha_composite(ink, position)


@lru_cache(maxsize=8)
def make_card(cue, layout):
    rows = caption_rows(cue, layout)
    _, line_height, _ = typography(layout)
    gap = layout.pixels(8)
    line_gap = layout.pixels(3)
    card_width = (layout.pixels(CARD_WIDTH) if len(rows) == 2
                  else row_width(rows[0], gap) + layout.pixels(32))
    card_height = layout.pixels(20) + len(rows) * line_height + (len(rows) - 1) * line_gap
    pad = layout.pixels(30)
    size = ((card_width + 2 * pad + 1) // 2 * 2, (card_height + 2 * pad + 1) // 2 * 2)
    rect = (pad, pad, pad + card_width - 1, pad + card_height - 1)
    origin = (round((layout.width - card_width / SCALE) / 2 - pad / SCALE),
              round(layout.height - (layout.pixels(BOTTOM) + card_height + pad) / SCALE))

    shadow = Image.new("L", size)
    offset = layout.pixels(3)
    shadow_rect = (rect[0], rect[1] + offset, rect[2], rect[3] + offset)
    radius = layout.pixels(14)
    ImageDraw.Draw(shadow).rounded_rectangle(shadow_rect, radius, fill=82)
    base = Image.new("RGBA", size)
    base.putalpha(shadow.filter(ImageFilter.GaussianBlur(layout.pixels(10))))
    panel = Image.new("RGBA", size)
    ImageDraw.Draw(panel).rounded_rectangle(rect, radius, fill=CARD)
    base.alpha_composite(panel)

    parts = []
    for index, row in enumerate(rows):
        x = pad + round((card_width - row_width(row, gap)) / 2)
        y = pad + layout.pixels(9) + index * (line_height + line_gap)
        for mask in row:
            draw_lettering(base, (x, y), mask, FOG)
            parts.append(((x, y), mask))
            x += mask.width + gap
    return base, origin, parts


def caption_frame(cues, index, time, duration, layout):
    cue = cues[index]
    base, origin, parts = make_card(cue, layout)
    art = base
    for (begin, end), (position, mask) in zip(cue.words, parts):
        if begin < time < end:
            ease = min(.07, (end - begin) / 3)
            amount = min(1., (time - begin) / ease, (end - time) / ease)
            highlight = Image.new("RGBA", mask.size)
            bounds = (0, 0, mask.width - 1, mask.height - 1)
            ImageDraw.Draw(highlight).rounded_rectangle(bounds, layout.pixels(7),
                                                       fill=(*LIME, round(255 * amount)))
            patch = Image.new("RGBA", mask.size, CARD)
            patch.alpha_composite(highlight)
            draw_lettering(patch, (0, 0), mask, INK if amount >= .58 else FOG)
            art = base.copy()
            art.paste(patch, position)
            break
    art = art.resize((art.width // SCALE, art.height // SCALE), Image.Resampling.LANCZOS)
    next_start = cues[index + 1].start if index + 1 < len(cues) else duration
    fade_in = (time - cue.start) / .08 if index == 0 or cue.start - cues[index - 1].end >= .15 else 1.
    fade_out = (cue.end - time) / .10 if next_start - cue.end >= .15 else 1.
    opacity = min(1., fade_in, fade_out)
    if opacity < 1:
        art.putalpha(art.getchannel("A").point([round(value * opacity) for value in range(256)]))
    canvas = Image.new("RGBA", layout.size)
    canvas.paste(art, origin)
    return canvas.tobytes()


def render(cues, duration, output, layout, fps):
    starts = [cue.start for cue in cues]
    frame_count = math.ceil(Fraction(str(duration)) * fps)
    blank = bytes(layout.width * layout.height * 4)
    with TemporaryDirectory(dir=output.parent) as temp:
        track = Path(temp) / "subtitles.mov"
        command = [
            "ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
            "-video_size", f"{layout.width}x{layout.height}", "-framerate", str(fps), "-i", "-",
            "-an", "-c:v", "prores_ks", "-profile:v", "4444", "-vendor", "apl0",
            "-alpha_bits", "16", "-pix_fmt", "yuva444p10le", "-threads", "3", str(track),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for frame in range(frame_count):
                time = float(frame / fps)
                index = bisect_right(starts, time) - 1
                active = index >= 0 and time < cues[index].end
                data = caption_frame(cues, index, time, duration, layout) if active else blank
                encoder.stdin.write(data)
            encoder.stdin.close()
            if encoder.wait() != 0:
                raise ValueError("FFmpeg could not encode the ProRes 4444 track.")
        os.link(track, output)


def parse_resolution(value):
    match = re.fullmatch(r"([0-9]+)[xX]([0-9]+)", value)
    if not match or min(map(int, match.groups())) < 64:
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT with both sides at least 64 px.")
    return Layout(*map(int, match.groups()))


def parse_fps(value):
    try:
        fps = Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("Use a positive rate such as 30, 29.97 or 30000/1001.") from error
    if fps <= 0 or max(fps.numerator, fps.denominator) >= 2**31:
        raise argparse.ArgumentTypeError("Frame rate must be a positive FFmpeg-compatible rate.")
    return fps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("srt", type=Path, help="Timed, plain-text SRT file")
    parser.add_argument("output", type=Path, help="New .mov file")
    parser.add_argument("--words", type=Path, help="Word timing JSON for the final narration")
    parser.add_argument("--duration", type=float, help="Full edit duration in seconds")
    parser.add_argument("--all-caps", action="store_true", help="Render the subtitle text in uppercase")
    parser.add_argument("--resolution", type=parse_resolution, default=Layout(REFERENCE_SIZE, REFERENCE_SIZE),
                        help="Output width and height in pixels (default: 1080x1080)")
    parser.add_argument("--fps", type=parse_fps, default=Fraction(30),
                        help="Frame rate as a whole number, decimal or fraction (default: 30)")
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".mov" or args.output.exists():
            raise ValueError("Choose a new output filename ending in .mov.")
        cues = read_cues(args.srt, args.words)
        if args.all_caps:
            cues = [replace(cue, text=cue.text.upper()) for cue in cues]
        for cue in cues:
            caption_rows(cue, args.resolution)
        duration = args.duration if args.duration is not None else cues[-1].end
        if not math.isfinite(duration) or duration < cues[-1].end:
            raise ValueError("Duration must reach the end of the last cue.")
        render(cues, duration, args.output, args.resolution, args.fps)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Subtitle render failed. {error}\n")
    if not args.words:
        print("Used estimated word timing. Review the highlights against the final narration.")
    print(f"Rendered {len(cues)} cues to {args.output}")


if __name__ == "__main__":
    main()
