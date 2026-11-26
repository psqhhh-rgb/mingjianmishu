# -*- coding: utf-8 -*-
"""把 docs/assets 下超过阈值的媒体压到阈值以内（原文件在 D:\\psqhhh 源库不动）。"""
import io
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

LIMIT = 700_000
ASSETS = Path("docs/assets")
FFMPEG = None
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    pass

TARGETS = [
    "0a27e7f5d7404d10531f15b553b0c7ee.jpg",
    "0adbe9c6ca73cc62a1a3487b4d21027c.jpg",
    "0e7bd3bbc9ad1d130939fee7e218db30.jpg",
    "28292a6d67af2170fa701ff93d8c9e52.mp4",
    "2c28ab3198f4337a603ffeea481d4cf9.jpg",
    "3510ed7fa2ef11bb21c5d85bd329ea6a.jpg",
    "39f3974023a4684c5f8239902abc3b50.jpg",
    "3b6221621fecf4d2414188ba2d2333b7.jpg",
    "54dbc040ec785799ca32cadbcd8bb528.mp4",
    "5fef72494fd199a8752f951bc5bdc131.mp4",
    "61ed601c497c8d449c2a0d405001f53a.jpg",
    "6798863856f513b75c0e260e613482a6.jpg",
    "773a6e4cbed9b33344828cdfcf49afd6.jpg",
    "862ef862dd3afb4ec6aa7b7668720507.jpg",
    "8a9f87aa90a6165189750e0199b218c7.jpg",
    "a30eade0eb6e69a8528b6812168de16f.jpg",
    "b57c4d64c0e45f15e1c351d3082a8faa.jpg",
    "b7795cddaa3f3c5e55399b2d04849193.jpg",
    "c1c14aa6ca0c3c163d97bb76c3047090.jpg",
    "c9e215957a6a4a07479fd89971f11b18.jpg",
    "cd3f953acb32747429f7cc501b5099b9.mp4",
    "e3fdb2d2cf3a5cc6e83f0602c965a6bf.jpg",
    "e7399d253df55e63b711b3809670a52a.jpg",
    "e9357af23b6a86e36b940e76c6bac300.jpg",
]


def shrink_jpg(p: Path) -> int:
    from PIL import Image
    img = Image.open(p)
    img = img.convert("RGB")
    w, h = img.size
    best = p.stat().st_size
    for maxside in (2000, 1800, 1600, 1400, 1200):
        cur = img.copy()
        if max(w, h) > maxside:
            ratio = maxside / max(w, h)
            cur = cur.resize((max(1, int(w * ratio)), max(1, int(h * ratio))), Image.LANCZOS)
        for q in (86, 82, 78, 74):
            buf = io.BytesIO()
            cur.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
            if buf.tell() <= LIMIT:
                p.write_bytes(buf.getvalue())
                return buf.tell()
            best = min(best, buf.tell())
    # 兜底：最后再压一次最低档
    buf = io.BytesIO()
    cur.save(buf, "JPEG", quality=70, optimize=True, progressive=True)
    p.write_bytes(buf.getvalue())
    return buf.tell()


def shrink_mp4(p: Path) -> int:
    if not FFMPEG:
        raise RuntimeError("没有 ffmpeg")
    src = p.with_suffix(".src.mp4")
    p.replace(src)
    try:
        for scale, crf in ((1080, 30), (960, 32), (720, 34), (640, 36), (480, 38), (480, 42)):
            out = p.with_suffix(".tmp.mp4")
            cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", str(src),
                   "-vf", f"scale='min({scale},iw)':-2",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                   "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out)]
            subprocess.run(cmd, check=True)
            size = out.stat().st_size
            if size <= LIMIT:
                out.replace(p)
                return size
        # 兜底：最后一档硬拷
        out = p.with_suffix(".tmp.mp4")
        out.replace(p)
        return p.stat().st_size
    finally:
        if src.exists():
            src.unlink()


def main():
    total_before = total_after = 0
    for name in TARGETS:
        p = ASSETS / name
        before = p.stat().st_size
        total_before += before
        if name.lower().endswith(".jpg"):
            after = shrink_jpg(p)
        else:
            after = shrink_mp4(p)
        total_after += after
        flag = "OK " if after <= LIMIT else "超限"
        print(f"{flag} {before/1024:8.0f}K -> {after/1024:7.0f}K  {name}", flush=True)
    print(f"合计 {total_before/1048576:.1f}M -> {total_after/1048576:.1f}M")


if __name__ == "__main__":
    main()
