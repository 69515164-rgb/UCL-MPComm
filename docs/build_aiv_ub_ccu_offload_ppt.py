#!/usr/bin/env python3
"""One slide: AIV communication is capped by UB, CCU offload returns UB to compute."""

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
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED = "FFFFFF", "5C6570"
TEAL = "0E7A76"
TEAL_BG, RED_BG = "E7F4F3", "FDECEC"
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
        rect(slide, cursor, y + 0.05, 0.16, 0.16, fill)
        text(slide, cursor + 0.20, y, width, 0.26, label, 11, True, INK, anchor=MSO_ANCHOR.MIDDLE)
        cursor += 0.20 + width + 0.08


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 13.333, 7.5, WHITE)

    text(slide, 0.32, 0.12, 10.2, 0.36, "AIV 通信卡在 UB，CCU 卸载后把 UB 还给计算", 22, True, INK)
    text(slide, 0.32, 0.48, 9.8, 0.24, "MegaMoE AIV1    ·    hidden 7168    ·    UB 256 KB    ·    early reduce", 12, False, MUTED)
    text(slide, 10.4, 0.18, 2.6, 0.28, "AS IS  /  TO BE", 13, True, NAVY, PP_ALIGN.RIGHT)

    # AS IS
    rrect(slide, 0.28, 0.84, 6.28, 5.92, RED_BG, "F0C8CB", 1.0, 0.04)
    rect(slide, 0.28, 0.84, 0.10, 5.92, RED)
    text(slide, 0.52, 0.94, 3.2, 0.30, "AS IS    AIV 通信", 16, True, RED)
    text(slide, 3.55, 0.98, 2.8, 0.24, "通信和计算抢同一块 UB", 12, False, RED, PP_ALIGN.RIGHT)

    text(slide, 0.52, 1.34, 5.8, 0.22, "dispatch：每一行都要经过 AIV UB", 12, True, INK)
    nodes = [
        (0.52, 1.10, "对端 GM", NAVY),
        (1.86, 0.78, "MTE2", RED),
        (2.88, 1.05, "UB  3 格", "8C1D24"),
        (4.18, 0.78, "MTE3", RED),
        (5.20, 1.12, "本地 GM", NAVY),
    ]
    for x, w, label, fill in nodes:
        box(slide, x, 1.62, w, 0.56, label, fill, WHITE, 12)
    for x in (1.64, 2.66, 3.96, 4.98):
        arrow_right(slide, x, 1.80, 0.20, 0.18, RED)
    text(slide, 0.52, 2.24, 5.8, 0.22, "combine 同样是 本地 GM → UB → 对端 GM", 11, False, MUTED)

    text(slide, 0.52, 2.52, 5.8, 0.22, "AIV1 UB 256 KB 被切成四段", 12, True, INK)
    # 130 + 22 + 42 + 62 = 256
    bar_x, bar_y, bar_w, bar_h = 0.52, 2.80, 5.80, 0.36
    segs = [(130, PINK), (22, RED), (42, GOLD), (62, GRAY)]
    cursor = bar_x
    for kb, fill in segs:
        w = bar_w * kb / 256
        rect(slide, cursor, bar_y, w, bar_h, fill, WHITE, 0.8)
        cursor += w
    legend(slide, 0.52, 3.22, [
        (PINK, "计算 130", 0.78),
        (RED, "pull 22", 0.62),
        (GOLD, "push 42", 0.68),
        (GRAY, "规约 62", 0.68),
    ])
    text(slide, 0.52, 3.50, 5.8, 0.20, "单位 KB。pull = 3 × (7168 B token + SF)", 11, False, MUTED)

    text(slide, 0.52, 3.78, 5.8, 0.22, "3 格拉满后，下一行只能等空格", 12, True, INK)
    slots = [
        (0.52, "格 0", "远端 → UB"),
        (2.46, "格 1", "行停在 UB"),
        (4.40, "格 2", "UB → 本地"),
    ]
    for x, title, body in slots:
        rrect(slide, x, 4.06, 1.76, 0.78, WHITE, RED, 1.15, 0.10)
        text(slide, x, 4.10, 1.76, 0.26, title, 12, True, RED, PP_ALIGN.CENTER)
        text(slide, x, 4.38, 1.76, 0.36, body, 13, True, INK, PP_ALIGN.CENTER)
    text(slide, 0.52, 4.92, 5.8, 0.22, "pull 事件只有 0–2，级数加不上去", 11, False, MUTED)

    rrect(slide, 0.52, 5.24, 5.80, 1.32, WHITE, "F0C8CB", 1.0, 0.08)
    for x, num, label in (
        (0.64, "3 行", "单核 pull 在途"),
        (2.52, "22 KB", "3 格拉满"),
        (4.40, "32 核", "AIV1 兼做通信"),
    ):
        text(slide, x, 5.36, 1.76, 0.50, num, 22, True, RED, PP_ALIGN.CENTER)
        text(slide, x, 5.90, 1.76, 0.46, label, 12, False, INK, PP_ALIGN.CENTER)

    # TO BE
    rrect(slide, 6.76, 0.84, 6.28, 5.92, TEAL_BG, "B7D9D6", 1.0, 0.04)
    rect(slide, 6.76, 0.84, 0.10, 5.92, TEAL)
    text(slide, 7.00, 0.94, 3.4, 0.30, "TO BE    CCU 卸载", 16, True, TEAL)
    text(slide, 10.15, 0.98, 2.65, 0.24, "在途和搬运离开 AIV", 12, False, TEAL, PP_ALIGN.RIGHT)

    text(slide, 7.00, 1.34, 5.8, 0.22, "dispatch：数据不再进入 AIV UB", 12, True, INK)
    to_nodes = [
        (7.00, 1.18, "对端 GM", NAVY),
        (8.48, 1.28, "CCU", TEAL),
        (10.06, 1.18, "本地 GM", NAVY),
        (11.54, 1.02, "AIC", TEAL),
    ]
    for x, w, label, fill in to_nodes:
        box(slide, x, 1.62, w, 0.56, label, fill, WHITE, 12)
    for x in (8.22, 9.80, 11.28):
        arrow_right(slide, x, 1.80, 0.22, 0.18, TEAL)
    text(slide, 7.00, 2.24, 5.8, 0.22, "CCU 可用 4 KB MS 中转，也可以直接搬 GM", 11, False, MUTED)

    text(slide, 7.00, 2.52, 5.8, 0.22, "AIV1 UB 256 KB 整块留给计算", 12, True, INK)
    rect(slide, 7.00, 2.80, 5.80, 0.36, TEAL)
    text(slide, 7.00, 2.80, 5.80, 0.36, "epilogue  ·  规约  ·  计算缓冲", 13, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    legend(slide, 7.00, 3.22, [
        (TEAL, "计算 256", 0.78),
        (NAVY, "通信 0", 0.62),
    ])
    text(slide, 7.00, 3.50, 5.8, 0.20, "pull / push 格子从 AIV UB 上撤掉", 11, False, MUTED)

    text(slide, 7.00, 3.78, 5.8, 0.22, "三处资源回到计算侧", 12, True, INK)
    benefits = [
        (7.00, "UB", "256 KB 不再切通信格"),
        (8.94, "MTE", "不再搬远端 token"),
        (10.88, "核", "32 颗 AIV1 做计算"),
    ]
    for x, title, body in benefits:
        rrect(slide, x, 4.06, 1.80, 0.78, WHITE, TEAL, 1.15, 0.10)
        text(slide, x, 4.10, 1.80, 0.26, title, 12, True, TEAL, PP_ALIGN.CENTER)
        text(slide, x + 0.06, 4.38, 1.68, 0.36, body, 11, True, INK, PP_ALIGN.CENTER)
    text(slide, 7.00, 4.92, 5.8, 0.22, "收益来自资源搬家：在途不再占 AIV 的 UB 格", 11, False, MUTED)

    rrect(slide, 7.00, 5.24, 5.80, 1.32, WHITE, "B7D9D6", 1.0, 0.08)
    for x, num, label in (
        (7.12, "0 格", "AIV UB 给通信"),
        (9.00, "4 KB", "CCU 单块 MS"),
        (10.88, "计算", "UB / MTE / 核"),
    ):
        text(slide, x, 5.36, 1.76, 0.50, num, 22, True, TEAL, PP_ALIGN.CENTER)
        text(slide, x, 5.90, 1.76, 0.46, label, 12, False, INK, PP_ALIGN.CENTER)

    text(
        slide, 0.32, 6.88, 12.7, 0.42,
        "AS IS：在途行数等于还占着的 UB 格，pull 上限 3 行。    TO BE：CCU 承接搬运，AIV 的 UB、MTE 和核回到计算。\n"
        "当前 CCU 公开路径是 URMA。4 KB 是单块 MemorySlice；多 Loop 并发用来撑带宽，不是 AIV UB 的替代级数。",
        11, False, MUTED,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
