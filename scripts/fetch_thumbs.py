#!/usr/bin/env python3
"""각 공고 링크의 og:image / twitter:image 를 받아 카드용 썸네일로 저장한다.

사용법:
    python3 scripts/fetch_thumbs.py            # 아직 썸네일이 없는 항목만
    python3 scripts/fetch_thumbs.py --force    # 전부 다시 받기
    python3 scripts/fetch_thumbs.py --limit 5  # 앞에서 5건만 (테스트용)

동작
  1. data/surveys.json 의 각 item.url 을 연다.
  2. og:image / twitter:image 메타태그에서 대표 이미지 주소를 찾는다.
  3. 이미지를 내려받아 16:9로 잘라 assets/thumbs/<id>.jpg 로 저장한다.
  4. 성공한 항목에만 "thumb" 필드를 넣는다. 실패하면 필드를 지우고 카드에서는
     플레이스홀더가 표시된다.

외부 사이트의 이미지를 그대로 핫링크하면 차단되거나 깨지므로 직접 저장한다.
이미지는 320x180, JPEG 품질 80으로 줄여 저장한다(장당 10~25KB).
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "surveys.json"
THUMB_DIR = ROOT / "assets" / "thumbs"
THUMB_SIZE = (320, 180)
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

META_PATTERNS = [
    re.compile(
        r'<meta[^>]+(?:property|name)\s*=\s*["\'](?:og:image|og:image:secure_url|twitter:image|twitter:image:src)["\'][^>]*>',
        re.I,
    ),
]
CONTENT_RE = re.compile(r'content\s*=\s*["\']([^"\']+)["\']', re.I)


def fetch(url: str, limit: int = 3_000_000, timeout: int = 12) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,image/*;q=0.9,*/*;q=0.8",
            "Accept-Language": "ko-KR,ko;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(limit + 1)[:limit]


def find_og_image(page: bytes, base_url: str) -> str | None:
    try:
        html = page.decode("utf-8", "ignore")
    except Exception:
        return None
    for pattern in META_PATTERNS:
        for tag in pattern.findall(html):
            match = CONTENT_RE.search(tag)
            if not match:
                continue
            value = match.group(1).strip()
            if not value or value.startswith("data:"):
                continue
            return urllib.parse.urljoin(base_url, value)
    return None


def save_thumb(raw: bytes, dest: Path) -> bool:
    try:
        image = Image.open(io.BytesIO(raw))
        image = ImageOps.exif_transpose(image)
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        source_ratio = image.width / image.height
        target_ratio = THUMB_SIZE[0] / THUMB_SIZE[1]
        if source_ratio > target_ratio:
            new_width = int(image.height * target_ratio)
            left = (image.width - new_width) // 2
            image = image.crop((left, 0, left + new_width, image.height))
        else:
            new_height = int(image.width / target_ratio)
            top = (image.height - new_height) // 2
            image = image.crop((0, top, image.width, top + new_height))
        image = image.resize(THUMB_SIZE, Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        image.save(dest, "JPEG", quality=80, optimize=True, progressive=True)
        return dest.stat().st_size > 1500
    except Exception:
        return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = data["items"]
    if args.limit:
        items = items[: args.limit]

    ok, skipped, failed = 0, 0, []
    for index, item in enumerate(items, start=1):
        dest = THUMB_DIR / f"{item['id']}.jpg"
        if dest.exists() and not args.force:
            item["thumb"] = f"assets/thumbs/{dest.name}"
            skipped += 1
            continue
        if dest.exists() and args.force:
            dest.unlink()
        try:
            page = fetch(item["url"])
            og_url = find_og_image(page, item["url"])
            if not og_url:
                raise ValueError("og:image 없음")
            raw = fetch(og_url, limit=8_000_000, timeout=15)
            if not save_thumb(raw, dest):
                raise ValueError("이미지 변환 실패")
            item["thumb"] = f"assets/thumbs/{dest.name}"
            ok += 1
            print(f"[{index:02d}] OK   {item['id']:<24} {og_url[:70]}")
        except Exception as error:
            item.pop("thumb", None)
            failed.append(item["id"])
            print(f"[{index:02d}] --   {item['id']:<24} {error}")
        time.sleep(0.4)

    DATA_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    total = sum(1 for i in data["items"] if i.get("thumb"))
    print(f"\n새로 저장 {ok} · 건너뜀 {skipped} · 실패 {len(failed)} · 전체 썸네일 {total}/{len(data['items'])}")
    if failed:
        print("실패:", ", ".join(failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
