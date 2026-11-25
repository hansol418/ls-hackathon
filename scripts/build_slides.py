"""발표 슬라이드 한 파일 만들기: slides/의 본문·추가 스타일 + LS Jump Up 디자인 시스템(slides/ds) → public/slides/index.html.

디자인 값은 손으로 옮기지 않고 tokens.json에서 CSS 변수와 글자 클래스를 만든다(디자인 시스템이 바뀌면 ds/만 바꾸고 다시 실행).
외부 요청 없이 열리도록 글꼴은 base64로 넣는다. 실행: py -3.11 scripts/build_slides.py
"""

import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLIDES = ROOT / "slides"
DESIGN = SLIDES / "ds"
OUTPUT = ROOT / "public" / "slides" / "index.html"
TITLE = "이음 — 최종 발표"
PHRASES = ["MSM", "간식왔어요", "빨리빨리 하셨어야죠!!"]


def css_value(value: str) -> str:
    return re.sub(r"\{([a-z0-9-]+)\}", r"var(--\1)", value)


def token_variables(tokens: dict) -> list[str]:
    lines = [f"  --{t['name']}: {css_value(t['value'])};" for t in tokens["color"]["tokens"]]
    for group in ("spacing", "radius", "layout"):
        lines += [f"  --{t['name']}: {t['value']};" for t in tokens[group]["tokens"]]
    lines += [f"  --font-{name}: {stack};" for name, stack in tokens["type"]["families"].items()]
    return lines


def type_classes(tokens: dict) -> list[str]:
    rules = []
    for group in tokens["type"]["groups"]:
        family = f"var(--font-{group['family']})"
        for style in group["styles"]:
            parts = [f"font-family: {family}", f"font-size: {style['fontSize']}",
                     f"line-height: {style['lineHeight']}", f"font-weight: {style['fontWeight']}"]
            if "letterSpacing" in style:
                parts.append(f"letter-spacing: {style['letterSpacing']}")
            rules.append(f".{style['name']} {{ {'; '.join(parts)}; }}")
    return rules


def font_face(tokens: dict) -> str:
    font = tokens["type"]["fonts"][0]
    encoded = base64.b64encode((DESIGN / Path(font["file"]).name).read_bytes()).decode("ascii")
    return (f"@font-face {{ font-family: \"{font['family']}\"; font-weight: {font['weight']}; "
            f"font-style: {font['style']}; font-display: block; src: url(data:font/woff2;base64,{encoded}) format(\"woff2\"); }}")


def stylesheet() -> str:
    tokens = json.loads((DESIGN / "tokens.json").read_text(encoding="utf-8"))
    root = ":root {\n" + "\n".join(token_variables(tokens)) + "\n}"
    parts = [font_face(tokens), root, *type_classes(tokens),
             (DESIGN / "bundle.css").read_text(encoding="utf-8"),
             (SLIDES / "deck.css").read_text(encoding="utf-8")]
    return "\n".join(parts)


def page() -> str:
    body = (SLIDES / "deck.body.html").read_text(encoding="utf-8")
    runtime = (DESIGN / "bundle.js").read_text(encoding="utf-8")
    init = f"LSJumpUp.init({{ phrases: {json.dumps(PHRASES, ensure_ascii=False)} }});"
    return ("<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{TITLE}</title>\n<style>\n{stylesheet()}\n</style>\n</head>\n<body>\n"
            f"{body}\n<script>\n{runtime}\n{init}\n</script>\n</body>\n</html>\n")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(page(), encoding="utf-8")
    print(f"만듦: {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
