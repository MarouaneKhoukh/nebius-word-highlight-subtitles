# Nebius DevRel subtitle style

This is the subtitle treatment from the square **Connect your coding agent to Nebius AI Cloud** demo featuring OpenCode. The settings below are for a 1080 × 1080 timeline at 30 fps.

## Choose a style

- **Sentence case** uses the capitalization in your corrected transcript. [Watch the sentence-case preview](../assets/Subtitle-style-preview.mp4).
- **ALL CAPS** renders every caption in uppercase. [Watch the all-caps preview](../assets/Subtitle-style-preview-all-caps.mp4).

Give your agent the extracted kit and your video, then ask for the style by name. Both use the same lime word highlight and timing. For hand editing, set the caption text to your chosen case before laying out the card.

## What goes on screen

| Setting | Reference value |
|---|---|
| Typeface | Inter SemiBold, 69 px, approximately −1 px tracking |
| Text | Sentence case or all caps, centered, `#F0F8FF` |
| Caption card | `#081822` at 92% opacity, 14 px corner radius, 16 px horizontal padding per side around the word tiles |
| Card shadow | Black, 32% opacity, 3 px down, 10 px blur |
| Active word | `#052B42` text on a `#DAFF33` tile, 7 px radius and 5 px horizontal padding per side |
| Layout | Up to two lines. 78 px line height, 3 px between lines, 8 px gap between word tiles |
| Placement | Center horizontally. Put the bottom of the card 42 px from the bottom. One line hugs the phrase. Two lines use a 984 px-wide card with 48 px side margins. |

Show the full phrase from the start of the cue. Leave previous words in white so the phrase remains readable. Keep each word fixed in place and use one lime tile at a time with a short opacity ramp of up to 70 ms at each end of the word. Let adjacent cues cut directly. Across a pause of about 150 ms or more, fade the card in over 80 ms and out over 100 ms.

At phone size, a short phrase should be readable at a glance. Break naturally around meaning, keeping terms such as “Nebius AI Cloud” and “$1.50 an hour” together when possible. Use separate cues when a line is crowded or would show a reveal early. The renderer scales the caption and its bottom inset by the shorter edge of the frame. Check placement for the new crop and shift the overlay in the editor if the platform interface or picture covers it.

## Use in a video editor

1. Transcribe the final narration and correct product names, numbers, and punctuation. Split the transcript into short, timed cues.
2. Create a card and centered base text for each cue. Put each word highlight on a layer above the card and base text. Match the color, spacing, and corners from the table. Trim the highlight layers against the recorded words. The cards and line breaks stay fixed for the whole cue.
3. Play the export with sound and check that the lime lands on the spoken word. Scrub a cue cut and a longer pause, then check on a phone. Keep the SRT as a separate selectable caption track if needed.

If you use the included renderer, import its ProRes 4444 MOV above your picture at timeline zero. The MOV has a transparent background. If you also imported the SRT for editing, hide its on-screen text before exporting the styled video to avoid doubling the captions.

## Render the caption track

Run these commands from the extracted skill folder on macOS or Linux. The renderer uses Python 3.10+, Pillow, and FFmpeg with the `prores_ks` encoder. The exact font file used by the demo and its license are included.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
.venv/bin/python scripts/render_subtitles.py assets/example.srt sentence-case.mov --words assets/example-words.json --duration 4.5
.venv/bin/python scripts/render_subtitles.py assets/example.srt all-caps.mov --words assets/example-words.json --duration 4.5 --all-caps
```

On Windows, start with `py -m venv .venv` and use `.venv\Scripts\python.exe` for the remaining commands.

Replace the sample SRT with your own plain-text UTF-8 SRT. Keep cues in chronological order with no overlaps. Use the same SRT and word timing file for either style. Adjust line breaks if uppercase text needs more room. Set `--duration` to the final timeline length in seconds if you want the overlay to extend beyond the final cue.

Use `--resolution WIDTHxHEIGHT` and `--fps RATE` to match the edit. The default is 1080 × 1080 at 30 fps. For a vertical edit at 29.97 fps, use `--resolution 1080x1920 --fps 30000/1001`. Both sides must be at least 64 px. Rates can be whole numbers, decimals, or fractions. Cue and word times remain in seconds.

For exact highlighting, pass a JSON file with one entry per cue number. Each listed word uses its written form from the SRT, including punctuation, followed by start and end times in seconds from timeline zero. Use the [sample word timing file](../assets/example-words.json) as a template. Times must be ordered and fall within the matching cue. Without `--words`, highlights are estimated by word length and need a review against the narration.

## Use in Codex

Copy the extracted `nebius-word-highlight-subtitles` folder into your project's `.agents/skills/` directory. From that project, open a Codex chat and give it the clean video or timed transcript.

> Use $nebius-word-highlight-subtitles on this square edit. Make the subtitles all caps and time the lime highlights to the narration.

Say “sentence case” to use the original capitalization.

[Codex skill setup](https://developers.openai.com/codex/skills/) · [Inter typeface](https://rsms.me/inter/)
