import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SRT = ROOT / "assets/example.srt"
WORDS = ROOT / "assets/example-words.json"
RENDERER = [sys.executable, str(ROOT / "scripts/render_subtitles.py")]


def decode_frame(path, at, size):
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(at), "-i", str(path),
        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    return Image.frombytes("RGBA", size, pixels)


class RenderSubtitles(unittest.TestCase):
    def test_formats(self):
        examples = (
            ([], (1080, 1080), "30/1", 135),
            (["--resolution", "640x360", "--fps", "25"], (640, 360), "25/1", 113),
            (["--resolution", "360x640", "--fps", "30000/1001", "--all-caps"],
             (360, 640), "30000/1001", 135),
            (["--resolution", "321x181", "--fps", "23.976"],
             (321, 181), "2997/125", 108),
        )
        with TemporaryDirectory() as temp:
            for index, (options, size, rate, frames) in enumerate(examples):
                with self.subTest(size=size, rate=rate):
                    output = Path(temp) / f"captions-{index}.mov"
                    subprocess.run(RENDERER + [
                        str(SRT), str(output), "--words", str(WORDS), "--duration", "4.5",
                    ] + options, check=True, capture_output=True, text=True)
                    result = subprocess.check_output([
                        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output),
                    ])
                    stream, = json.loads(result)["streams"]
                    self.assertEqual((stream["width"], stream["height"]), size)
                    self.assertEqual(stream["avg_frame_rate"], rate)
                    self.assertEqual(int(stream["nb_frames"]), frames)
                    self.assertEqual(stream["profile"], "4444")
                    self.assertTrue(stream["pix_fmt"].startswith("yuva"))

                    self.assertIsNone(decode_frame(output, 0.1, size).getchannel("A").getbbox())
                    picture = decode_frame(output, 2.7, size)
                    alpha = picture.getchannel("A").point(lambda value: 255 if value > 200 else 0)
                    left, top, right, bottom = alpha.getbbox()
                    self.assertAlmostEqual((left + right) / 2, size[0] / 2, delta=2)
                    self.assertAlmostEqual(size[1] - bottom, 42 * min(size) / 1080, delta=2)
                    self.assertGreater(top, size[1] * .7)
                    self.assertTrue(any(r > 160 and g > 220 and b < 100 and a > 240
                                        for r, g, b, a in picture.crop(alpha.getbbox()).getdata()))

    def test_invalid_format_leaves_no_output(self):
        with TemporaryDirectory() as temp:
            output = Path(temp) / "captions.mov"
            for option, value in (("--fps", "0"), ("--fps", "30/0"), ("--resolution", "640x0")):
                with self.subTest(option=option, value=value):
                    result = subprocess.run(
                        RENDERER + [str(SRT), str(output), option, value],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(f"argument {option}:", result.stderr)
                    self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
