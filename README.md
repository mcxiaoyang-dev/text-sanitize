# text-sanitize

把从网页、微信、Word、PDF 里复制出来的脏文本洗成干净文本：去掉 BOM、零宽字符、不间断空格，统一换行、去掉行尾空白、合并连续空行。可以当 CI 检查用。

零依赖，标准库。

## 它解决什么

复制粘贴来的文本里藏着肉眼看不见的东西：

- `\ufeff`（BOM）会让 JSON 解析、shell 脚本、第一行 shebang 直接报错；
- `\u200b` 零宽空格会让「看起来一样的两个字符串」`==` 判断为假，搜索匹配不上；
- `\u00a0` 不间断空格会让正则 `\s` 失效、Markdown 不换行；
- CRLF 混进 shell 脚本，在 Linux 上跑出 `\r: command not found`。

这些都不是「看着不对」，而是「看着完全正常但程序报错」，所以需要一个能自动兜住的清洗器。

## 特性

- **五类脏字符一次搞定**：BOM、零宽字符（`\u200b-\u200d`、`\u2060`、软连字符）、不间断空格、CRLF、行尾空白。
- **只压连续空行，不动段落**：段落之间保留一个空行，符合 Markdown 语义。
- **全角转半角是可选的**：`--halfwidth` 只转全角 ASCII（`！` 到 `～`）与全角空格，中文标点 `。`、`「」` 原样保留——避免把中文正文改坏。
- **三种用法**：管道过滤（stdin → stdout）、就地清洗（`--write`）、只检查（`--check`，脏了返回 1）。
- **统计信息走 stderr**：所以 `python text_sanitize.py a.txt > b.txt` 不会把统计混进正文。

## 用法

```bash
# 看看有多脏（不写盘）
python text_sanitize.py messy.txt --check

# 就地清洗
python text_sanitize.py messy.txt --write

# 当作管道过滤器
type messy.txt | python text_sanitize.py > clean.txt

# 顺手把全角标点也转半角
python text_sanitize.py messy.txt --write --halfwidth
```

检查输出示例（stderr）：

```text
  BOM：有
  零宽 / 软连字符：3 处
  不间断空格 / 全角空格：17 处
  CRLF 行尾：42 行
  行尾空白：8 行
  连续空行：2 处
  字符数：10431 → 10388
需要清洗
```

## 参数

| 参数 | 说明 |
| --- | --- |
| `path` | 文件路径，省略则读 stdin |
| `--write` | 就地写回 |
| `--check` | 只检查，需要清洗时返回码 1 |
| `--halfwidth` | 全角 ASCII → 半角 |
| `--keep-spaces` | 不合并行内连续空格（保留对齐用的空格） |
| `-q` | 不打印统计 |

## 边界与取舍

- **不做繁简转换、不做拼写检查**：那是另一类需求，混进来会让「清洗」变得不可预期。
- **不合并行内空格是默认关闭的**：代码块、表格里的对齐空格有意义，需要时用 `--keep-spaces`。
- **不做换行重排**：一段一行还是硬换行，取决于你的排版习惯，脚本不替你决定。
- **只处理 UTF-8**：读文件时容忍 BOM 和非法字节（`errors="replace"`），但输出统一为 UTF-8 + LF。

## License

MIT
