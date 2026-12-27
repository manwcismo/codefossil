# CodeFossil 代码化石

**把一段代码当化石一样往下挖：现代语言 → C → B 语言 → x86-64 汇编 →
机器码 → Hollerith 打孔卡片 → 摩尔斯电报码。**

> CodeFossil excavates a program through the strata of computing
> history: modern language → C → B → x86-64 assembly → machine code
> → Hollerith punch cards → Morse telegraph code. Drop in a file or
> paste code, then walk down layer by layer. Zero runtime
> dependencies, Python 3.10+, MIT licensed.

![license](https://img.shields.io/badge/license-MIT-green)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

## 地层一览 / The strata

| 地层 | 年代 | 内容 |
|---|---|---|
| 现代语言（源代码） | today | 你拖入/粘贴的代码，20 种语言 + B + 汇编 + 机器码均可作源 |
| C 语言 | 1972 | 同一程序的 C 版本 |
| B 语言 | 1969 | C 的前身，`main() { extrn printf; … }` |
| x86-64 汇编 | 1978 / 2003 | NASM 风格，Linux syscall，可汇编链接运行 |
| 机器码 | raw bytes | 原始 x86-64 字节的 hex dump（不是 ELF 可执行文件） |
| 打孔卡片 | 1890 / 1928 | Hollerith 80 列 × 12 行点阵，Canvas 渲染成米黄色卡片 |
| 电报码（摩尔斯） | 1844 | ITU 摩尔斯码，网页版可用 WebAudio 播放电报声 |

B 语言（1969）其实比 C（1972）更早，地层顺序按「离现代的远近」排，
不是严格的年代倒序。

打孔卡片层和摩尔斯层编码的是机器码的**十六进制文本**（大写、无分隔符）：
十六进制字符 `0-9A-F` 都有经典的 Hollerith 打孔编码和摩尔斯码，
所以这两层都能原样解码回同一串 hex——化石挖到底，还能再拼回去。

## 在线演示 / Web demo

`docs/index.html` 是自包含的在线演示（Pyodide 在浏览器里跑 Python 包，
与 LangBridge 的演示方案相同）：深色主题、移动端可用、拖放/粘贴、
示例一键填入、打孔卡片 Canvas 渲染、摩尔斯 WebAudio 播放（可调速、可停止）。
代码全部在浏览器本地转换，不上传任何服务器；首次加载需联网下载
Pyodide 运行时（几 MB）。

本地预览：

```bash
python3 -m http.server 8000 -d docs
# 打开 http://127.0.0.1:8000/
```

发布到 GitHub Pages 时把 Pages 来源设为 `docs/` 目录即可
（`docs/.nojekyll` 已就位，`docs/codefossil/` 是随页面发布的包副本）。

## 命令行 / CLI

不需要安装任何第三方包，克隆后直接用：

```bash
# 输出全部地层（按扩展名自动识别源语言）
python3 -m codefossil examples/grade.py
python3 -m codefossil examples/fibonacci.c
python3 -m codefossil examples/sum.js

# 只看某一层：source / c / b / asm / machine / punchcard / morse
python3 -m codefossil examples/grade.py --layer b
python3 -m codefossil examples/grade.py --layer punchcard
python3 -m codefossil examples/grade.py --layer morse

# JSON 输出（打孔卡片含每列的打孔行数据，方便自己渲染）
python3 -m codefossil examples/grade.py --json

# 从 stdin 读
echo 'print(1 + 2)' | python3 -m codefossil - --from python

# 机器码也能作源：.bin 原始字节 / .hex 十六进制文本自动识别，
# 或 --from binary 从 stdin 读原始字节
python3 -m codefossil prog.bin --layer c
python3 -m codefossil prog.hex --layer morse
```

`--json` 与 `--layer` 不能同时用（同时给会报错退出码 2）。

也可以安装成命令：`pip install .` 后直接 `codefossil file.c`。

挖不动的地层不会让程序崩溃：该层显示警告、其余层照常输出。
全部生成层都失败（或指定的单层失败）时退出码为 1，读文件失败为 2。

## 作为库使用 / Library

```python
from codefossil import excavate, encode_punchcards, decode_punchcards
from codefossil import encode_morse, decode_morse

result = excavate(open("grade.py").read(), "python")
for layer in result.layers:
    print(layer.era, layer.title_zh, layer.error or "ok")
print(result.layer("b").content)
print(result.layer("machine").data["hex"])

# 打孔卡片与摩尔斯编解码（往返精确）
cards = encode_punchcards("HELLO 123")
assert decode_punchcards(cards) == "HELLO 123"
assert decode_morse(encode_morse("SOS 123")) == "SOS 123"
```

## 打孔编码说明 / Punch code

每列一个字符，12 行自上而下为 `12, 11, 0, 1, 2, …, 9`，
字母与数字遵循经典 IBM 029 / Hollerith 编码：

- 数字 `0-9`：在对应数字行打一个孔（`0` 打 0 行）；
- `A-I`：12 行 + 1-9；`J-R`：11 行 + 1-9；`S-Z`：0 行 + 2-9；
- 空格：不打孔；`&` = 12 行，`-` = 11 行，`/` = 0+1 行；
- 其余少量标点（`.,:;()+=*'"?!$@#%_`）使用不与上述冲突的扩展组合，
  保证每个支持的字符都能往返解码；不支持的字符会明确报错，不会静默丢失。

文本超过 80 列自动续到下一张卡。数据模型保留确切列数（不补齐到 80 列），
所以解码能逐字还原，包括末尾空格。

## 限制 / Limitations

- **教学代码子集**：变量、赋值、条件、循环、函数、递归、打印、数组等
  常见语法可以挖掘；类与面向对象、指针、异常、模块系统等不在范围内。
  某些构造（如数组的 for-each）能转到 C/B 层，但汇编/机器码层挖不动，
  这时会显示警告，下面的打孔/摩尔斯层随之不可用——页面和 CLI 都不会崩溃。
- **各层同源生成**：C / B / 汇编 / 机器码由同一套中间表示（IR）生成，
  不是把上一层的文本再解析一遍，这样每层都尽量保真；因此相邻两层
  不保证逐字互转。
- **机器码是原始字节**：x86-64 子集的编码结果，不是 ELF 可执行文件；
  任意现成二进制也无法无损还原成高级语言。
- **打孔/摩尔斯编码的是 hex 文本**，不是把原始字节直接打孔/发报；
  这是为了让两层都能精确解码回机器码。程序越长，卡片越多、电报越长
  （网页版最多渲染前 24 张卡，完整内容用 CLI 查看；电报声可随时停止）。
- 网页演示首次加载需要联网下载 Pyodide；之后转换全在本地。

## 来源与许可 / Credits & license

语言转换核心复用同作者的
[LangBridge](https://github.com/manwcismo/langbridge)（MIT）：
其解析/生成模块复制在 `codefossil/_langbridge/` 下并注明了来源，
使本项目自包含、零第三方运行时依赖。打孔卡片、摩尔斯、地层逻辑、
CLI 与网页演示为 CodeFossil 新增部分。

MIT License, Copyright (c) 2026 manwcismo. 见 [LICENSE](LICENSE)。

## 开发 / Development

```bash
python3 -m unittest discover -s tests   # 全部测试
python3 scripts/sync_docs.py            # 改了 codefossil/ 后同步 docs/ 副本
```

`tests/test_docs_sync.py` 会校验 `docs/codefossil/` 副本与源码一致、
且 `docs/index.html` 的包文件清单完整，忘了同步会直接红。
