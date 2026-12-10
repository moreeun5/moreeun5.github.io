#!/usr/bin/env python3
"""Codex(ChatGPT 계정)로 그림 한 장을 그려 images 폴더에 저장한다.

사용법:
  python3 draw.py "그림 설명" --ratio 세로|가로|정사각 [--name 파일이름] [--out-dir 폴더]

- codex exec 는 stdin 을 /dev/null 로 막아서 실행한다(안 그러면 입력을 기다리며 멈춤).
- 모델 에러가 나면 FALLBACK_MODELS 순서대로 바꿔 다시 시도하고, 된 모델을 기억한다.
- 비율은 그림 설명 문장 안에 넣고, 결과 비율이 다르면 늘리지 않고 가운데를 잘라 맞춘다.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
MODEL_MEMO = HERE / ".working-model"

# None = Codex 기본 모델. 이름은 Codex 버전에 따라 바뀔 수 있음.
FALLBACK_MODELS = [None, "gpt-5.5", "gpt-5.4", "gpt-5.3-codex", "gpt-5.2", "gpt-5-codex", "gpt-5"]

RATIOS = {
    "세로": ((2, 3), (1024, 1536), "세로로 긴 2:3 비율(1024x1536) 세로형 그림"),
    "가로": ((3, 2), (1536, 1024), "가로로 넓은 3:2 비율(1536x1024) 가로형 그림"),
    "정사각": ((1, 1), (1024, 1024), "1:1 정사각형(1024x1024) 그림"),
}
ALIASES = {
    "portrait": "세로", "vertical": "세로", "세로형": "세로",
    "landscape": "가로", "horizontal": "가로", "가로형": "가로",
    "square": "정사각", "정사각형": "정사각", "1:1": "정사각",
}
MODEL_ERR = re.compile(
    r"(model).{0,80}(not supported|not available|unsupported|does not exist|not found|"
    r"invalid|not allowed|unknown)|(unknown|unsupported|invalid) model",
    re.I | re.S,
)
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}


def run_codex(prompt, out_dir, model):
    cmd = ["codex", "exec", "--skip-git-repo-check", "--sandbox", "workspace-write",
           "-C", str(out_dir)]
    if model:
        cmd += ["-m", model]
    cmd.append(prompt)
    # stdin=DEVNULL 은 쉘의 `< /dev/null` 과 같음
    p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
    return p.returncode, (p.stdout or "") + "\n" + (p.stderr or "")


def find_new_image(start, dirs):
    best = None
    for d in dirs:
        if not d.exists():
            continue
        for f in d.rglob("*"):
            if f.suffix.lower() in IMG_EXT and f.is_file():
                m = f.stat().st_mtime
                if m >= start and (best is None or m > best[0]):
                    best = (m, f)
    return best[1] if best else None


def crop_to_ratio(path, ratio):
    rw, rh = ratio
    im = Image.open(path)
    w, h = im.size
    if w * rh == h * rw:
        return False
    if w * rh > h * rw:  # 너무 넓음 → 좌우를 자름
        nw = h * rw // rh
        box = ((w - nw) // 2, 0, (w - nw) // 2 + nw, h)
    else:  # 너무 높음 → 위아래를 자름
        nh = w * rh // rw
        box = (0, (h - nh) // 2, w, (h - nh) // 2 + nh)
    im.crop(box).save(path)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("desc")
    ap.add_argument("--ratio", default="정사각")
    ap.add_argument("--name", default=None)
    ap.add_argument("--out-dir", default=str(Path.cwd() / "images"))
    a = ap.parse_args()

    key = ALIASES.get(a.ratio.strip().lower(), a.ratio.strip())
    if key not in RATIOS:
        sys.exit(f"비율은 세로·가로·정사각 중 하나여야 해요: {a.ratio}")
    ratio, size, ratio_text = RATIOS[key]

    out_dir = Path(a.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    name = a.name or datetime.now().strftime("gpt-%Y%m%d-%H%M%S")
    target = out_dir / f"{name}.png"

    prompt = (
        f"이미지 생성 도구로 그림을 딱 한 장 만들어줘. 그림 설명: {a.desc}. "
        f"이 그림은 {ratio_text}이어야 해. "
        f"완성된 그림 파일은 PNG로 {target} 경로에 저장해. 다른 파일은 만들거나 고치지 마."
    )

    models = list(FALLBACK_MODELS)
    if MODEL_MEMO.exists():
        remembered = MODEL_MEMO.read_text().strip() or None
        models = [remembered] + [m for m in models if m != remembered]

    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    last_out = ""
    for model in models:
        start = time.time() - 1
        code, out = run_codex(prompt, out_dir, model)
        last_out = out
        if code != 0 and MODEL_ERR.search(out):
            print(f"[모델 에러] {model or '기본 모델'} → 다른 모델로 다시 시도", file=sys.stderr)
            continue
        if code != 0:
            sys.exit(f"Codex 실행 실패 (모델: {model or '기본'}):\n{out[-2000:]}")
        img = target if target.exists() else find_new_image(start, [out_dir, codex_home])
        if not img:
            sys.exit(f"그림 파일을 찾지 못했어요. Codex 출력 끝부분:\n{out[-2000:]}")
        if img != target:
            shutil.copy2(img, target)
        MODEL_MEMO.write_text(model or "")
        cropped = crop_to_ratio(target, ratio)
        w, h = Image.open(target).size
        print(f"저장: {target} ({w}x{h}, {key}{', 비율 맞춰 자름' if cropped else ''}, 모델: {model or '기본'})")
        return
    sys.exit(f"쓸 수 있는 모델을 못 찾았어요. 마지막 출력:\n{last_out[-2000:]}")


if __name__ == "__main__":
    main()
