"""Join the checked master, final English dub and accessible text track."""

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

STORY = Path(__file__).resolve().parents[1] / "story"


def probe(path):
    argv = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", "-i", str(path)]
    return json.loads(subprocess.check_output(argv))["streams"]


def movie(path, master=True):
    tracks = probe(path)
    by_type = {
        k: [v for v in tracks if v["codec_type"] == k] for k in ("audio", "video", "subtitle")
    }
    counts = (0, 1, 0) if master else (1, 1, 1)
    if tuple(map(len, by_type.values())) != counts:
        raise ValueError("媒体流不符")
    v = by_type["video"][0]
    if (
        (v["width"], v["height"], v["codec_name"], v["pix_fmt"]) != (1920, 1080, "h264", "yuv420p")
        or int(v["nb_frames"]) != 1440
        or abs(float(v["duration"]) - 60) > 0.01
        or Fraction(v["avg_frame_rate"]) != 24
    ):
        raise ValueError("需要 60 秒 1080p、24 帧的 H.264 母版")
    if not master:
        a = by_type["audio"][0]
        if (
            a["codec_name"] != "aac"
            or a["sample_rate"] != "48000"
            or a["channels"] != 2
            or abs(float(a["duration"]) - 60) > 0.05
        ):
            raise ValueError("音轨与画面不一致")
        sub = by_type["subtitle"][0]
        if (
            sub["codec_name"] != "mov_text"
            or sub.get("tags", {}).get("language") != "eng"
            or int(sub["nb_frames"]) < 9
        ):
            raise ValueError("请检查英文字轨")
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
            check=True,
        )


def finish(src, dest):
    src, dest = src.resolve(), dest.resolve()
    if dest.exists() or dest.suffix.lower() != ".mp4":
        raise ValueError("请为成片指定一个不存在的 MP4 文件")
    movie(src)
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-v",
            "error",
            "-n",
            "-i",
            str(src),
            "-i",
            str(STORY / "mix.m4a"),
            "-i",
            str(STORY / "subtitles.en.srt"),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map",
            "2:s:0",
            "-map_metadata",
            "-1",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "22",
            "-pix_fmt",
            "yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-c:a",
            "copy",
            "-c:s",
            "mov_text",
            "-metadata:s:a:0",
            "language=eng",
            "-metadata:s:s:0",
            "language=eng",
            "-metadata",
            "title=Bay Lanterns | The Missing Petal",
            "-metadata",
            "comment=AI-assisted fictional animation. English voices and Chinese on-screen text.",
            "-movflags",
            "+faststart",
            str(dest),
        ],
        check=True,
    )
    movie(dest, False)
    print("1440 frames | 1080p24 | 60 s | stereo 48 kHz | English captions | decoded")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    finish(a.input, a.out)
