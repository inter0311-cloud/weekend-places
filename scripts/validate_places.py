#!/usr/bin/env python3
"""data/places.json 검사 (표준 라이브러리만 사용).

검사 항목
  1. 모든 장소에 region, name, desc 가 있고 비어 있지 않은지
  2. region 이 regions 목록에 있는지
  3. desc 가 30자 이하인지
  4. indoor 가 true 나 false 인지
  5. image 가 있으면 실제로 이미지로 열리는지
     - https 주소: 접속해서 200 응답과 image/* 형식인지 확인
     - 저장소 안 경로(예: assets/placeholder.svg): 파일이 있고 이미지 확장자인지 확인

사용법
  python3 scripts/validate_places.py                 # 검사만 (문제가 있으면 종료 코드 1)
  python3 scripts/validate_places.py --fix-images    # 열리지 않는 image 를 SVG 임시 그림으로 바꾸고 다시 검사
"""
import argparse
import json
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

MAX_DESC_LENGTH = 30  # desc(한 줄 설명)의 최대 글자 수
PLACEHOLDER = "assets/placeholder.svg"
IMAGE_EXTS = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif")
TIMEOUT_SECONDS = 15
USER_AGENT = "weekend-places-data-check/1.0"


def check_image(value, root):
    """이미지로 열리면 None, 아니면 이유(문자열)를 돌려준다."""
    if not isinstance(value, str) or not value.strip():
        return "image 가 비어 있거나 글자가 아닙니다"
    value = value.strip()

    if value.startswith("https://"):
        return check_remote_image(value)
    if value.startswith("http://"):
        return "http 주소입니다. 공개 사이트(https)에서는 막히니 https 주소를 써 주세요"
    if "://" in value or value.startswith(("//", "data:")):
        return "지원하지 않는 주소 형식입니다. https 주소나 저장소 안 경로를 써 주세요"

    root = root.resolve()
    path = (root / value).resolve()
    if root != path and root not in path.parents:
        return "저장소 바깥 경로는 쓸 수 없습니다"
    if not path.is_file():
        return f"저장소에 파일이 없습니다: {value}"
    if path.suffix.lower() not in IMAGE_EXTS:
        return f"이미지 확장자가 아닙니다: {path.suffix or '(없음)'}"
    if path.suffix.lower() == ".svg" and b"<svg" not in path.read_bytes()[:4096]:
        return "SVG 파일 안에 <svg 가 없습니다"
    return None


def check_remote_image(url):
    last_reason = ""
    for _ in range(2):  # 일시적인 네트워크 오류를 한 번 더 시도
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
                if response.status != 200:
                    return f"HTTP {response.status} 응답입니다"
                if not content_type.startswith("image/"):
                    return f"이미지가 아닙니다 (Content-Type: {content_type or '없음'})"
                return None
        except urllib.error.HTTPError as e:
            return f"HTTP {e.code} 오류로 열리지 않습니다"  # 404 등은 다시 시도해도 같음
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            reason = getattr(e, "reason", e)
            if isinstance(reason, ssl.SSLCertVerificationError):
                # 주소 문제일 수도, 이 컴퓨터의 Python 인증서 설정 문제일 수도 있음
                return f"보안 인증서를 확인하지 못했습니다 ({reason.verify_message}). 주소의 인증서가 잘못됐거나, 이 컴퓨터의 Python 인증서 설정이 빠진 경우입니다"
            last_reason = f"접속하지 못했습니다 ({reason})"
    return last_reason


def validate(data, root):
    """(문제 목록, 열리지 않는 image 가 있는 장소 인덱스 목록) 을 돌려준다."""
    problems = []
    broken_images = []

    if not isinstance(data, dict) or not isinstance(data.get("regions"), list) or not isinstance(data.get("places"), list):
        return ["최상위에 regions(목록)와 places(목록)가 있어야 합니다"], broken_images

    regions = data["regions"]
    for i, place in enumerate(data["places"]):
        if not isinstance(place, dict):
            problems.append(f"{i + 1}번째 장소가 객체가 아닙니다")
            continue
        name = place.get("name")
        label = f"{i + 1}번째 장소({name if isinstance(name, str) and name.strip() else '이름 없음'})"

        for key in ("region", "name", "desc"):
            value = place.get(key)
            if not isinstance(value, str) or not value.strip():
                problems.append(f"{label}: {key} 가 없거나 비어 있습니다")

        desc = place.get("desc")
        if isinstance(desc, str) and len(desc.strip()) > MAX_DESC_LENGTH:
            problems.append(
                f"{label}: desc 가 {len(desc.strip())}자입니다. {MAX_DESC_LENGTH}자 이하로 줄여 주세요 ({desc.strip()!r})"
            )

        region = place.get("region")
        if isinstance(region, str) and region.strip() and region not in regions:
            problems.append(f"{label}: region '{region}' 이 regions 목록에 없습니다")

        if not isinstance(place.get("indoor"), bool):
            problems.append(f"{label}: indoor 는 true 나 false 여야 합니다 (지금 값: {place.get('indoor')!r})")

        if "image" in place:
            reason = check_image(place["image"], root)
            if reason:
                problems.append(f"{label}: image 가 이미지로 열리지 않습니다 - {reason} ({place['image']!r})")
                broken_images.append(i)

    return problems, broken_images


def main():
    parser = argparse.ArgumentParser(description="data/places.json 검사")
    parser.add_argument("path", nargs="?", default="data/places.json")
    parser.add_argument("--root", default=".", help="저장소 안 경로 image 를 찾을 기준 폴더")
    parser.add_argument("--fix-images", action="store_true", help="열리지 않는 image 를 SVG 임시 그림으로 바꿉니다")
    args = parser.parse_args()

    data_path = Path(args.path)
    root = Path(args.root)
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"::error file={args.path}::파일을 찾을 수 없습니다")
        return 1
    except json.JSONDecodeError as e:
        print(f"::error file={args.path},line={e.lineno}::JSON 형식이 잘못됐습니다: {e.msg}")
        return 1

    problems, broken = validate(data, root)

    if broken and args.fix_images:
        if check_image(PLACEHOLDER, root):
            print(f"::error::임시 그림 {PLACEHOLDER} 가 없거나 열리지 않아 바꿀 수 없습니다")
            return 1
        for i in broken:
            place = data["places"][i]
            print(f"바꿈: {place.get('name')}: {place['image']!r} -> {PLACEHOLDER!r}")
            place["image"] = PLACEHOLDER
        data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        problems, broken = validate(data, root)

    for problem in problems:
        print(f"::error file={args.path}::{problem}")

    count = len(data.get("places", [])) if isinstance(data, dict) and isinstance(data.get("places"), list) else 0
    if problems:
        print(f"\n검사 실패: 문제 {len(problems)}개 (장소 {count}곳 검사)")
        return 1
    images = sum(1 for p in data["places"] if "image" in p)
    print(f"검사 통과: 장소 {count}곳, image 가 있는 장소 {images}곳")
    return 0


if __name__ == "__main__":
    sys.exit(main())
