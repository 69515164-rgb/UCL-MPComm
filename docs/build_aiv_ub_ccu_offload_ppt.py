#!/usr/bin/env python3
"""Huawei-template slide: AIV communication is capped by UB, CCU offload returns UB to compute."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "aiv-ub-ccu-offload.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL = "0E7A76"
TEAL_BG, RED_BG, PALE = "E7F4F3", "FDECEC", "F8F1F1"
PINK, GOLD, GRAY = "E7A0A4", "C9842A", "D5DAE0"


def rgb(value):
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def set_font(run, size, bold, color):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    for tag in ("latin", "ea", "cs"):
        el = rpr.find(qn(f"a:{tag}"))
        if el is None:
            el = OxmlElement(f"a:{tag}")
            rpr.append(el)
        el.set("typeface", FONT)


def text(slide, x, y, w, h, value, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(0))
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)
    return box


def rich(slide, x, y, w, h, parts, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(0))
    p = frame.paragraphs[0]
    p.alignment = align
    for value, size, bold, color in parts:
        run = p.add_run()
        run.text = value
        set_font(run, size, bold, color)
    return box


def rect(slide, x, y, w, h, fill, line=None, lw=0.75):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    return shape


def rrect(slide, x, y, w, h, fill, line=None, lw=1.0, radius=0.08):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    shape.adjustments[0] = radius
    return shape


def box(slide, x, y, w, h, label, fill, fg, size=12):
    rrect(slide, x, y, w, h, fill, fill, 1.0, 0.12)
    text(slide, x + 0.02, y, w - 0.04, h, label, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def arrow_right(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def legend(slide, x, y, items):
    cursor = x
    for fill, label, width in items:
        rect(slide, cursor, y + 0.04, 0.14, 0.14, fill)
        text(slide, cursor + 0.18, y, width, 0.22, label, 11, True, INK, anchor=MSO_ANCHOR.MIDDLE)
        cursor += 0.18 + width + 0.06


def chrome(slide):
    rich(
        slide, 0.38, 0.14, 12.5, 0.40,
        [("AIV 通信卡在 UB，", 22, True, INK), ("CCU 卸载后把 UB 还给计算", 22, True, RED)],
    )
    rect(slide, 0.38, 0.58, 0.86, 0.045, RED)
    rect(slide, 0.38, 6.92, 12.55, 0.012, LINE)
    text(slide, 0.38, 7.02, 0.42, 0.28, "01", 12, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(
        slide, 0.84, 7.02, 10.6, 0.28,
        "MegaMoE AIV1  ·  hidden 7168  ·  early reduce  ·  当前 CCU 公开路径为 URMA",
        11, False, MUTED, anchor=MSO_ANCHOR.MIDDLE,
    )
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.94), Inches(1.05), Inches(0.24))


def build():
    if not LOGO.exists():
        raise SystemExit(f"missing Huawei logo: {LOGO}")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    chrome(slide)

    # AS IS
    rrect(slide, 0.38, 0.76, 6.20, 5.42, RED_BG, "F0C8CB", 1.0, 0.04)
    rect(slide, 0.38, 0.76, 0.08, 5.42, RED)
    text(slide, 0.58, 0.84, 3.0, 0.28, "AS IS    AIV 通信", 15, True, RED)
    text(slide, 3.40, 0.86, 2.98, 0.24, "通信和计算抢同一块 UB", 11, False, RED, PP_ALIGN.RIGHT)

    text(slide, 0.58, 1.18, 5.8, 0.20, "dispatch：每一行都要经过 AIV UB", 12, True, INK)
    nodes = [
        (0.58, 1.08, "对端 GM", NAVY),
        (1.88, 0.74, "MTE2", RED),
        (2.84, 1.00, "UB  3 格", "8C1D24"),
        (4.06, 0.74, "MTE3", RED),
        (5.02, 1.28, "本地 GM", NAVY),
    ]
    for x, w, label, fill in nodes:
        box(slide, x, 1.42, w, 0.46, label, fill, WHITE, 11)
    for x in (1.68, 2.64, 3.86, 4.82):
        arrow_right(slide, x, 1.56, 0.18, 0.16, RED)
    text(slide, 0.58, 1.92, 5.8, 0.20, "combine 同样是 本地 GM → UB → 对端 GM", 11, False, MUTED)

    text(slide, 0.58, 2.16, 5.8, 0.20, "AIV1 UB 256 KB 被切成四段", 12, True, INK)
    bar_x, bar_y, bar_w, bar_h = 0.58, 2.40, 5.78, 0.30
    cursor = bar_x
    for kb, fill in ((130, PINK), (22, RED), (42, GOLD), (62, GRAY)):
        w = bar_w * kb / 256
        rect(slide, cursor, bar_y, w, bar_h, fill, WHITE, 0.8)
        cursor += w
    legend(slide, 0.58, 2.74, [
        (PINK, "计算 130", 0.72),
        (RED, "pull 22", 0.58),
        (GOLD, "push 42", 0.64),
        (GRAY, "规约 62", 0.64),
    ])
    text(slide, 0.58, 2.98, 5.8, 0.18, "单位 KB。pull = 3 × (7168 B token + SF)", 11, False, MUTED)

    text(slide, 0.58, 3.22, 5.8, 0.20, "3 格拉满后，下一行只能等空格", 12, True, INK)
    for x, title, body in ((0.58, "格 0", "远端 → UB"), (2.50, "格 1", "行停在 UB"), (4.42, "格 2", "UB → 本地")):
        rrect(slide, x, 3.46, 1.76, 0.68, WHITE, RED, 1.15, 0.10)
        text(slide, x, 3.48, 1.76, 0.22, title, 11, True, RED, PP_ALIGN.CENTER)
        text(slide, x, 3.70, 1.76, 0.34, body, 12, True, INK, PP_ALIGN.CENTER)
    text(slide, 0.58, 4.20, 5.8, 0.18, "pull 事件只有 0–2，级数加不上去", 11, False, MUTED)

    rrect(slide, 0.58, 4.48, 5.78, 1.52, WHITE, "F0C8CB", 1.0, 0.08)
    for x, num, label in (
        (0.68, "3 行", "单核 pull 在途"),
        (2.56, "22 KB", "3 格拉满"),
        (4.44, "32 核", "AIV1 兼做通信"),
    ):
        text(slide, x, 4.62, 1.76, 0.56, num, 22, True, RED, PP_ALIGN.CENTER)
        text(slide, x, 5.22, 1.76, 0.52, label, 12, False, INK, PP_ALIGN.CENTER)

    # TO BE
    rrect(slide, 6.76, 0.76, 6.20, 5.42, TEAL_BG, "B7D9D6", 1.0, 0.04)
    rect(slide, 6.76, 0.76, 0.08, 5.42, TEAL)
    text(slide, 6.96, 0.84, 3.2, 0.28, "TO BE    CCU 卸载", 15, True, TEAL)
    text(slide, 9.90, 0.86, 2.86, 0.24, "在途和搬运离开 AIV", 11, False, TEAL, PP_ALIGN.RIGHT)

    text(slide, 6.96, 1.18, 5.8, 0.20, "dispatch：数据不再进入 AIV UB", 12, True, INK)
    to_nodes = [
        (6.96, 1.16, "对端 GM", NAVY),
        (8.40, 1.16, "CCU", TEAL),
        (9.84, 1.16, "本地 GM", NAVY),
        (11.28, 1.00, "AIC", TEAL),
    ]
    for x, w, label, fill in to_nodes:
        box(slide, x, 1.42, w, 0.46, label, fill, WHITE, 11)
    for x in (8.16, 9.60, 11.04):
        arrow_right(slide, x, 1.56, 0.20, 0.16, TEAL)
    text(slide, 6.96, 1.92, 5.8, 0.20, "CCU 可用 4 KB MS 中转，也可以直接搬 GM", 11, False, MUTED)

    text(slide, 6.96, 2.16, 5.8, 0.20, "AIV1 UB 256 KB 整块留给计算", 12, True, INK)
    rect(slide, 6.96, 2.40, 5.78, 0.30, TEAL)
    text(slide, 6.96, 2.40, 5.78, 0.30, "epilogue  ·  规约  ·  计算缓冲", 12, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    legend(slide, 6.96, 2.74, [
        (TEAL, "计算 256", 0.72),
        (NAVY, "通信 0", 0.58),
    ])
    text(slide, 6.96, 2.98, 5.8, 0.18, "pull / push 格子从 AIV UB 上撤掉", 11, False, MUTED)

    text(slide, 6.96, 3.22, 5.8, 0.20, "三处资源回到计算侧", 12, True, INK)
    for x, title, body in (
        (6.96, "UB", "256 KB 不再切通信格"),
        (8.88, "MTE", "不再搬远端 token"),
        (10.80, "核", "32 颗 AIV1 做计算"),
    ):
        rrect(slide, x, 3.46, 1.80, 0.68, WHITE, TEAL, 1.15, 0.10)
        text(slide, x, 3.48, 1.80, 0.22, title, 11, True, TEAL, PP_ALIGN.CENTER)
        text(slide, x + 0.04, 3.70, 1.72, 0.34, body, 11, True, INK, PP_ALIGN.CENTER)
    text(slide, 6.96, 4.20, 5.8, 0.18, "收益来自资源搬家：在途不再占 AIV 的 UB 格", 11, False, MUTED)

    rrect(slide, 6.96, 4.48, 5.78, 1.52, WHITE, "B7D9D6", 1.0, 0.08)
    for x, num, label in (
        (7.06, "0 格", "AIV UB 给通信"),
        (8.94, "4 KB", "CCU 单块 MS"),
        (10.82, "计算", "UB / MTE / 核"),
    ):
        text(slide, x, 4.62, 1.76, 0.56, num, 22, True, TEAL, PP_ALIGN.CENTER)
        text(slide, x, 5.22, 1.76, 0.52, label, 12, False, INK, PP_ALIGN.CENTER)

    rect(slide, 0.38, 6.30, 0.08, 0.48, RED)
    rect(slide, 0.46, 6.30, 12.47, 0.48, PALE)
    text(
        slide, 0.64, 6.30, 12.15, 0.48,
        "在途行数等于还占着的 UB 格，pull 上限 3 行。CCU 卸载后，AIV 的 UB、MTE 和核回到计算。",
        13, True, INK, anchor=MSO_ANCHOR.MIDDLE,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
