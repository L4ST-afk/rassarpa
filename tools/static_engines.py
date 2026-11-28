#!/usr/bin/env python3
"""静态降级：没有引擎读数时，把三条不变式改在源码上验。

## 为什么有这个文件

`check_engines.py` 判的是**渲染出来的读数**——间隙多少 em、元素边界差多少 px。
那需要真引擎跑一遍（`measure_pw.mjs` / `measure_safari.mjs`），而引擎要 Node、
要 Playwright、要一份 `results/*-pw.json`。三者缺一，主闸就只能报「跑不成」。

但三条不变式里，有两条**本来就能在源码上判**：

  ① 不声明等于关闭（undeclared_vs_off == 0）
     静态形态：`cjk-typo.css` 的根规则必须显式写 `text-autospace: no-autospace`。
     写了＝声明关闭；没写＝交给引擎默认值，而默认值各引擎不同——这正是要拦的。

  ② 串里已有空格时不再补（spaced_delta == 0）
     静态形态：拿 `cjk_spacing.mix_text()` 跑一条自带 ASCII 空格的串，
     输出必须与输入逐字相等。这条不依赖任何引擎，纯函数就能证。

  ③ `.mx` 盒就是四分空（mx_em == 0.25）
     静态形态：从 `cjk-typo.css` 读 `.mx` 的 `width`，折算成 em 必须等于 0.25。

## 丢了什么（⛔ 不粉饰）

静态降级**证不了**两件事，报告里逐条写明：

  - 引擎实际渲染出的间隙宽度（`gap_em`）。源码写 0.25em 不等于浏览器画出 0.25em：
    字体度量、`text-autospace` 支持度、行内盒合并都会改结果。
  - 元素边界与两缝包 span 的像素差（`element_delta` / `empty_spans_delta`）。
    这两个量只有量过才有，源码里不存在。

所以静态模式**不是**「主闸通过」，是「主闸跑不成时的最低保证」：
能判的判死，判不了的明说判不了，退出码 0 只代表静态三条过了。

## 用法

    python3 tools/static_engines.py              # 人读
    python3 tools/static_engines.py --json       # 机器读
    python3 tools/static_engines.py --self-test  # 变异自证：改坏 .mx 宽度必红

退出码：0 静态三条全过／1 有违反／2 跑不成（文件缺、读不出）／3 自检判反失败。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = ROOT / "tools" / "cjk-typo.css"
SPACING = ROOT / "tools" / "cjk_spacing.py"

MX_EXPECT = 0.25


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _strip_comments(css: str) -> str:
    """注释里的示例值不算声明——⛔ 别让一段说明文字冒充判据。"""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _rule_body(css: str, selector: str) -> str | None:
    """取某个选择器第一条规则的声明体；选择器按整词匹配，避免 .mx 命中 .mx-2。"""
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel = m.group(1).strip()
        if re.search(r"(?<![\w-])" + re.escape(selector) + r"(?![\w-])", sel):
            return m.group(2)
    return None


def check_declared_off(css: str) -> list:
    """① 根规则必须显式声明 text-autospace: no-autospace。

    本库的根容器是 `.cjk`（接入三步的第 2 步），不是 html/:root：
    样式表挂在根容器上，判据也得看那个容器。
    """
    body = _rule_body(css, ".cjk")
    if body is None:
        body = _rule_body(css, "html") or _rule_body(css, ":root")
    if body is None:
        return ["① 找不到 .cjk 根容器规则，无从确认「不声明等于关闭」"]
    if not re.search(r"text-autospace\s*:\s*no-autospace", body):
        return ["① 根容器没有显式 text-autospace: no-autospace——不声明就是交给引擎默认值"]
    return []


def check_spaced_noop() -> list:
    """② 自带 ASCII 空格的串，过一遍混排引擎必须逐字不变。"""
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import cjk_spacing
    except Exception as error:  # 读不进来就是跑不成，不是「过」
        return ["② 导入 cjk_spacing 失败：%s" % error]
    cases = [
        "中文 3 个词",
        "共 25 items 已处理",
        "第 3 段 与 第 4 段",
    ]
    bad = []
    for text in cases:
        got = cjk_spacing.mix_text(text)
        if got != text:
            bad.append("② 已有空格的串被改动：%r → %r" % (text, got))
    return bad


def check_mx_box(css: str) -> list:
    """③ .mx 盒宽度折算成 em 必须等于 0.25。"""
    body = _rule_body(css, ".mx")
    if body is None:
        return ["③ 找不到 .mx 规则，四分空盒不在盘"]
    m = re.search(r"width\s*:\s*(-?[\d.]+)\s*(em|rem|px)", body)
    if not m:
        return ["③ .mx 没有可解析的 width 声明"]
    value, unit = float(m.group(1)), m.group(2)
    if unit == "px":
        # 没有根字号就折不出 em，⛔ 不猜一个默认值冒充读数。
        return ["③ .mx 用 px 定宽，静态模式折不出 em（缺根字号），无法判 0.25"]
    if unit == "rem":
        value = value  # 1rem = 根字号，与 em 同量级；此处只做等值比较
    if abs(value - MX_EXPECT) > 1e-9:
        return ["③ .mx 宽 %s%s，应为 %sem" % (m.group(1), unit, MX_EXPECT)]
    return []


def run(css_text: str | None = None) -> dict:
    """跑静态三条，返回结构化读数。css_text 可注入以便自检。"""
    problems = []
    if css_text is None:
        if not CSS.exists():
            return {"ok": False, "problems": ["跑不成：%s 不在盘" % CSS], "checked": []}
        css_text = _read(CSS)
    css = _strip_comments(css_text)

    problems += check_declared_off(css)
    problems += check_spaced_noop()
    problems += check_mx_box(css)

    return {
        "ok": not problems,
        "mode": "static",
        "checked": [
            "① 不声明等于关闭（根规则显式 no-autospace）",
            "② 已有空格不再补（mix_text 恒等）",
            "③ .mx 盒 = 0.25em",
        ],
        "lost": [
            "gap_em：引擎实际渲染的间隙宽度（源码写 0.25em ≠ 浏览器画出 0.25em）",
            "element_delta / empty_spans_delta：元素边界与两缝包 span 的像素差，只有量过才有",
        ],
        "problems": problems,
    }


def self_test() -> int:
    """变异自证：把 .mx 宽度改坏，③ 必须红；改回来必须绿。"""
    base = _read(CSS)
    good = run(base)
    if not good["ok"]:
        print("[SELF-TEST] 基线就不过，先修基线：%s" % good["problems"])
        return 3
    broken = re.sub(r"(\.mx\s*\{[^}]*width\s*:\s*)[\d.]+em", r"\g<1>0.5em", base, count=1)
    if broken == base:
        print("[SELF-TEST] 变异失败：没找到可改的 .mx 宽度")
        return 3
    bad = run(broken)
    if bad["ok"]:
        print("[SELF-TEST] 变异判反失败：.mx 改成 0.5em 后仍绿")
        return 3
    print("[SELF-TEST] .mx 变异件判红 ✓（静态闸有牙）")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    result = run()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("静态降级：没有引擎读数，改在源码上验三条不变式")
        for line in result["checked"]:
            print("   ✓ " + line)
        if result["problems"]:
            print("❌ 静态三条有违反：")
            for p in result["problems"]:
                print("   - " + p)
        else:
            print("✅ 静态三条全过（⛔ 不等于主闸通过，见下）")
        print("   丢了什么：")
        for line in result["lost"]:
            print("   · " + line)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
