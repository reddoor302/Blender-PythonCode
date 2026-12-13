# -*- coding: utf-8 -*-
"""input/<作品>/sceneNN.md を1ファイルずつ処理して
output/<作品>/sceneNN.html を出力し、最後に index.html（一覧）で繋ぐ。

使い方: python tools/build_scenes.py osaka-castle-hall
テンプレート: output/<作品>-manual.html（全シーン版）のプレイヤー部分を流用
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def parse_scene(md):
    title = re.search(r"#\s*(.+)", md).group(1).strip()
    narr = re.search(r"## ナレーション\s*(.*?)(?=\n## |\Z)", md, re.S)
    screen = re.search(r"## 画面表示\s*(.*?)(?=\n#|\Z)", md, re.S)
    return {
        "title": title,
        "narration": [s.strip() for s in (narr.group(1).split("\n") if narr else []) if s.strip()],
        "bullets": [re.sub(r"^[-0-9.、\s]+", "", s).strip()
                    for s in (screen.group(1).split("\n") if screen else []) if s.strip()],
    }


def main(work):
    inp = ROOT / "input" / work
    out = ROOT / "output" / work
    out.mkdir(parents=True, exist_ok=True)
    template = (ROOT / "output" / f"{work}-manual.html").read_text(encoding="utf-8")
    scenes = []
    for md_file in sorted(inp.glob("scene*.md")):  # 1ファイルずつ処理
        scene = parse_scene(md_file.read_text(encoding="utf-8"))
        scenes.append((md_file.stem, scene))
        html = re.sub(r"const SCENES=.*?;\nconst app",
                      "const SCENES=" + json.dumps([scene], ensure_ascii=False) + ";\nconst app",
                      template, flags=re.S)
        (out / f"{md_file.stem}.html").write_text(html, encoding="utf-8")
        print("processed", md_file.name)
    links = "\n".join(f'<li><a href="{stem}.html">{s["title"]}</a></li>' for stem, s in scenes)
    (out / "index.html").write_text(
        "<!DOCTYPE html><html lang=\"ja\"><head><meta charset=\"utf-8\">"
        f"<title>{work} シーン一覧</title></head><body><ol>{links}</ol></body></html>",
        encoding="utf-8")
    print("combined", len(scenes), "scenes ->", out / "index.html")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "osaka-castle-hall")
