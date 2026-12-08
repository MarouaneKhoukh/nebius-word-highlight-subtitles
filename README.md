# Nebius word-highlight subtitles

Recreate the subtitles from the square [OpenCode demo on LinkedIn](https://www.linkedin.com/posts/marouanekhoukh_you-can-now-connect-your-coding-agent-to-activity-7535641368572981248-Aury), where OpenCode connects to Nebius AI Cloud and starts a Jupyter notebook on an NVIDIA H200. The full phrase stays visible and a lime highlight follows the spoken word. The kit includes a transparent video renderer, the reference font, and a guide for editing by hand.

[Sentence-case preview](assets/Subtitle-style-preview.mp4) · [ALL CAPS preview](assets/Subtitle-style-preview-all-caps.mp4) · [Style guide](references/style-guide.md)

## Install with one prompt

Paste this into your coding agent from the project where you edit videos. For a private repository, use an account with access.

```text
Install the nebius-word-highlight-subtitles Agent Skill for this project from
https://github.com/MarouaneKhoukh/nebius-word-highlight-subtitles.
If the repository is already checked out or I attached an extracted copy, use that.
Use your project’s skill location (.agents/skills/ for Codex). Copy SKILL.md,
assets/, references/, and scripts/ into a folder named nebius-word-highlight-subtitles.
Set up the renderer with the requirements.txt from the source repo, check that
FFmpeg can encode ProRes 4444, then run the bundled example to verify installation.
If your agent cannot install skills, keep the full kit together and read SKILL.md
and references/style-guide.md when I ask to use it.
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
