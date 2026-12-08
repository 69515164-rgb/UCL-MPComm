#!/usr/bin/env python3
"""One editable slide: MoE recompute versus storing gate and up."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "moe-asis-tobe.pptx"
W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = "F6F4EF"
INK = "1C2430"
MUTED = "5E6872"
WHITE = "FFFFFF"
BLACK = "142033"
RED = "A33B32"
RED_SOFT = "F8E8E4"
GREEN = "1F7A4D"
GREEN_SOFT = "E5F4EC"
BLUE = "1F4E79"
GOLD = "8A6A12"
GOLD_SOFT = "FBF3D8"
LINE = "DDD6CC"


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16))


def style_run(run, size: float, color: str, bold: bool = False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def text(slide, x, y, w, h, value, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, margin, Emu(0))
    for i, line_value in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        run = p.add_run()
        run.text = line_value
        style_run(run, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill, line=None, radius=0.06):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1.0)
    else:
        shape.line.fill.background()
    return shape


def plain(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def chip(slide, x, y, w, h, name, shape, fill, fg=WHITE):
    rect(slide, x, y, w, h, fill, None, 0.1)
    text(slide, x + 0.06, y + 0.04, w - 0.12, 0.24, name, 12, fg, True, PP_ALIGN.CENTER)
    text(slide, x + 0.06, y + 0.28, w - 0.12, 0.24, shape, 11, fg, False, PP_ALIGN.CENTER)


def op(slide, x, y, symbol):
    text(slide, x, y, 0.36, 0.52, symbol, 18, MUTED, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def forward_row(slide, y, left, weight, right, fills):
    chip(slide, 0.46, y, 1.28, 0.52, left[0], left[1], fills[0])
    op(slide, 1.76, y, "×")
    chip(slide, 2.12, y, 2.05, 0.52, weight[0], weight[1], fills[1])
    op(slide, 4.18, y, "=")
    chip(slide, 4.54, y, 1.42, 0.52, right[0], right[1], fills[2])


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "MoE 激活：AS IS 与 TO BE"
    prs.core_properties.author = "Cursor"
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    plain(slide, 0, 0, W, 0.08, GREEN)

    text(slide, 0.34, 0.14, 12.6, 0.32, "先交出答案 y，再收到修改单 dy", 26, BLACK, True)
    text(slide, 0.36, 0.50, 12.4, 0.22, "一个专家、一个 token。dy 和 y 一样长，但 dy 不是 y。", 14, MUTED)

    rect(slide, 0.28, 0.84, 7.55, 3.05, WHITE, LINE, 0.04)
    text(slide, 0.44, 0.92, 4.5, 0.22, "1  前向：算出答案 y", 15, BLUE, True)
    forward_row(slide, 1.24, ("x", "[7168]"), ("Wgate", "[7168×3072]"), ("gate", "[3072]"), (BLUE, "C46B2F", GREEN))
    forward_row(slide, 1.86, ("x", "[7168]"), ("Wup", "[7168×3072]"), ("up", "[3072]"), (BLUE, "C46B2F", GREEN))
    forward_row(slide, 2.48, ("h", "[3072]"), ("Wdown", "[3072×7168]"), ("y 答案", "[7168]"), (GREEN, "C46B2F", BLUE))
    text(slide, 0.46, 3.12, 7.15, 0.55, "h 由 gate 和 up 逐个相乘得到，形状仍是 [3072]。\n三次矩阵乘合计 6 × 7168 × 3072 = 1.321×10⁸ 次运算。", 13, INK)

    rect(slide, 8.00, 0.84, 5.02, 3.05, GOLD_SOFT, None, 0.04)
    text(slide, 8.16, 0.96, 4.7, 0.24, "2  反向：退回修改单 dy", 15, GOLD, True)
    text(slide, 8.16, 1.32, 4.7, 0.36, "把 7168 个数缩成 2 个来看", 13, MUTED)
    rect(slide, 8.16, 1.74, 4.68, 0.78, WHITE, None, 0.08)
    text(slide, 8.30, 1.82, 4.4, 0.28, "y = [0.2,  0.8]", 16, BLUE, True)
    text(slide, 8.30, 2.12, 4.4, 0.28, "专家交出去的答案", 13, INK)
    rect(slide, 8.16, 2.64, 4.68, 0.98, WHITE, None, 0.08)
    text(slide, 8.30, 2.72, 4.4, 0.28, "dy = [0.01,  -0.03]", 16, RED, True)
    text(slide, 8.30, 3.04, 4.4, 0.46, "第一个再大一点，第二个再小一点。\n这是修改意见，不是把 y 退回来。", 13, INK)

    rect(slide, 0.28, 4.04, 12.74, 1.42, WHITE, LINE, 0.04)
    text(slide, 0.44, 4.12, 6.0, 0.22, "3  改权重时，把原料和修改单配在一起", 15, BLUE, True)
    text(slide, 0.44, 4.42, 12.3, 0.88, "改最后一块权重：dWdown = h 外积 dy。h 是 [3072]，dy 是 [7168]，得到 [3072×7168]。\n改前两块权重：dWgate = x 外积 dgate，dWup = x 外积 dup。x 是 [7168]。\ndgate 和 dup 由 dy 顺着权重传回到 gate、up 之后，再和 gate、up 逐个相乘得到。", 14, INK)

    rect(slide, 0.28, 5.62, 6.28, 1.52, RED_SOFT, None, 0.05)
    text(slide, 0.44, 5.72, 5.95, 0.24, "AS IS", 16, RED, True)
    text(slide, 0.44, 6.04, 5.95, 0.92, "dy 到达时，gate 和 up 已经丢了，h 也没了。\n只能用 x 把三次矩阵乘重做一遍，\n再拿着重做出来的 h 去配 dy。", 14, INK)
    rect(slide, 6.72, 5.62, 6.30, 1.52, GREEN_SOFT, None, 0.05)
    text(slide, 6.88, 5.72, 5.95, 0.24, "TO BE", 16, GREEN, True)
    text(slide, 6.88, 6.04, 5.95, 0.92, "前向多写下 gate 和 up，各 3072 个数、12 KB。\ndy 一到，先还原 h，再和 dy 做外积。\n三次矩阵乘不用再做。", 14, INK)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
