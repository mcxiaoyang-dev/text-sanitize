#!/usr/bin/env python3
"""text-sanitize —— 文本清洗：BOM、零宽字符、全角空格、行尾空白、连续空行。

  python text_sanitize.py 文件.txt --check      # 只检查，脏了返回码 1（适合 CI / pre-commit）
  python text_sanitize.py 文件.txt --write      # 就地清洗
  type 文件.txt | python text_sanitize.py      # 走 stdin / stdout

零依赖，只用标准库。
"""
from __future__ import annotations

import argparse
import re
import sys

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e"), None)


def fix_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def to_halfwidth(text: str) -> str:
    """只转换全角 ASCII（！到～）与全角空格，中文标点（。、「」）保持原样。"""
    chars = []
    for char in text:
        code = ord(char)
        if 0xFF01 <= code <= 0xFF5E:
            chars.append(chr(code - 0xFEE0))
        elif code == 0x3000:
            chars.append(" ")
        else:
            chars.append(char)
    return "".join(chars)


def clean(text: str, halfwidth: bool, collapse_spaces: bool) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.translate(ZERO_WIDTH)
    text = text.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2007", " ")
    if halfwidth:
        text = to_halfwidth(text)
    lines = [line.rstrip() for line in text.split("\n")]
    if collapse_spaces:
        lines = [re.sub(r"[ \t]{2,}", " ", line) for line in lines]

    result: list[str] = []
    for line in lines:
        if not line.strip():
            if not result or not result[-1].strip():
                continue  # 丢掉开头空行与连续空行
            result.append("")
            continue
        result.append(line)
    while result and not result[0].strip():
        result.pop(0)
    body = "\n".join(result).strip("\n")
    return body + "\n" if body else ""


def read_text(path: str) -> tuple[str, bool]:
    """保留 BOM 信息给统计用，解码时容忍 BOM 与 GB18030。"""
    with open(path, "rb") as fh:
        raw = fh.read()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(encoding), has_bom
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), has_bom


def stats(before: str, after: str, has_bom: bool) -> list[str]:
    def count(pattern: str, text: str) -> int:
        return len(re.findall(pattern, text))

    return [
        "BOM：" + ("有" if has_bom else "无"),
        f"零宽 / 软连字符：{count(r'[\u200b-\u200d\u2060\u00ad]', before)} 处",
        f"不间断空格 / 全角空格：{count(r'[\u00a0\u3000\u2007\u202f]', before)} 处",
        "CRLF 行尾：" + str(before.count("\r\n")) + " 行",
        f"行尾空白：{count(r'[ \t]+\n', before)} 行",
        f"连续空行：{count(r'(?:\r?\n){3,}', before)} 处",
        f"字符数：{len(before)} → {len(after)}",
    ]


def main() -> int:
    fix_stdout()
    parser = argparse.ArgumentParser(description="文本清洗")
    parser.add_argument("path", nargs="?", help="文件路径；省略则读 stdin")
    parser.add_argument("--write", action="store_true", help="就地写回文件（需要 path）")
    parser.add_argument("--check", action="store_true", help="只检查，不干净则返回码 1")
    parser.add_argument("--halfwidth", action="store_true", help="把全角 ASCII 转成半角（中文标点不动）")
    parser.add_argument("--keep-spaces", action="store_true", help="不合并行内连续空格")
    parser.add_argument("-q", "--quiet", action="store_true", help="只输出结果，不打印统计")
    args = parser.parse_args()

    if args.path:
        original, has_bom = read_text(args.path)
    else:
        original = sys.stdin.read()
        has_bom = original.startswith("\ufeff")

    cleaned = clean(original, args.halfwidth, not args.keep_spaces)

    if not args.quiet:
        for line in stats(original, cleaned, has_bom):
            print(f"  {line}", file=sys.stderr)

    if args.check:
        dirty = cleaned != original
        print("需要清洗" if dirty else "已经干净", file=sys.stderr)
        return 1 if dirty else 0

    if args.write:
        if not args.path:
            print("--write 需要指定文件", file=sys.stderr)
            return 2
        with open(args.path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(cleaned)
        print(f"已写回 {args.path}", file=sys.stderr)
        return 0

    sys.stdout.write(cleaned)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
