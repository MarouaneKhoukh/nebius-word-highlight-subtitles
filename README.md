# Nebius word-highlight subtitles

Add animated subtitles that keep the full phrase visible on a dark rounded card and highlight each spoken word in lime. The kit includes a transparent video renderer, the reference font, and a guide for editing by hand.

## Previews

### Sentence case

https://github.com/user-attachments/assets/410407da-73a7-4f65-942e-bbe5cf0083ff

### ALL CAPS

https://github.com/user-attachments/assets/9b69b9e6-94f5-487b-9feb-1011043bb8c4

[Style guide](references/style-guide.md)

## Install with one prompt

Paste this into your coding agent from the project where you edit videos. For a private repository, use an account with access.

```text
Install the nebius-word-highlight-subtitles Agent Skill for this project from
https://github.com/MarouaneKhoukh/nebius-word-highlight-subtitles.
Use the current folder if it is this repository, or use an extracted copy I
attached. In a fresh project, clone the public GitHub repository to a temporary folder.
Use your project’s skill location (.agents/skills/ for Codex). Copy SKILL.md,
requirements.txt, assets/, references/, and scripts/ into a folder named
nebius-word-highlight-subtitles. If writing to the skill folder needs approval,
request it for that step. If skill installation isn't available, keep the kit in
a regular project folder and read SKILL.md when I ask to use it.
Install the dependencies in a project-local Python environment and check that
FFmpeg can encode ProRes 4444. Render the bundled example with its word timing
JSON from the installed copy, then tell me where to find the subtitle track.
```

Once it’s set up, you can say “Use the Nebius subtitle style on this video. Make it all caps and match the video’s resolution and frame rate.”

## Render from an SRT

You need Python 3.10 or later and FFmpeg with the `prores_ks` encoder. From the repository root on macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/render_subtitles.py assets/example.srt subtitles.mov \
  --words assets/example-words.json --duration 4.5
```

On Windows, start with `py -m venv .venv` and use `.venv\Scripts\python.exe` for the Python commands that follow.

- Use `--all-caps` for uppercase. The default uses the SRT’s capitalization.
- Use `--resolution WIDTHxHEIGHT` to match the editing timeline, for example `1920x1080` or `1080x1920`. The default is `1080x1080`.
- Use `--fps` to match the editing timeline. It accepts a whole number, decimal, or fraction. For titles aligned to an NTSC timeline, pass the exact rate, for example `30000/1001`. The default is `30`.

The renderer writes a transparent ProRes 4444 MOV. Put it above the video at timeline zero. The [style guide](references/style-guide.md) covers word timings, aspect ratios, and editing by hand.

## Contribute

Create a branch and open a pull request with your change. For visual changes, include a frame or short preview with the resolution and frame rate used. Run the tests with Python, Pillow, FFmpeg, and ffprobe available.

```sh
.venv/bin/python -m unittest discover -s tests -v
```
