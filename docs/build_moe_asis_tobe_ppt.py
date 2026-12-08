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

    text(slide, 0.34, 0.14, 12.6, 0.32, "前向留下短向量，反向直接做梯度运算", 24, BLACK, True)
    text(slide, 0.36, 0.48, 12.4, 0.22, "一个专家、一个 token。方框里是张量形状。", 13, MUTED)

    rect(slide, 0.28, 0.78, 8.55, 2.72, WHITE, LINE, 0.04)
    text(slide, 0.44, 0.86, 4.0, 0.22, "前向的三次矩阵乘", 14, BLUE, True)
    forward_row(slide, 1.16, ("x", "[7168]"), ("Wgate", "[7168 × 3072]"), ("gate", "[3072]"), (BLUE, "C46B2F", GREEN))
    forward_row(slide, 1.78, ("x", "[7168]"), ("Wup", "[7168 × 3072]"), ("up", "[3072]"), (BLUE, "C46B2F", GREEN))
    forward_row(slide, 2.40, ("h", "[3072]"), ("Wdown", "[3072 × 7168]"), ("y", "[7168]"), (GREEN, "C46B2F", BLUE))
    text(slide, 0.46, 3.02, 8.1, 0.32, "h [3072] = SiLU(gate) × up，逐元素相乘，不是大矩阵乘。", 13, GREEN, True)

    rect(slide, 8.98, 0.78, 4.04, 2.72, GOLD_SOFT, None, 0.04)
    text(slide, 9.14, 0.92, 3.72, 0.24, "6 从哪来", 14, GOLD, True)
    text(slide, 9.14, 1.28, 3.72, 1.95, "一次矩阵乘 = 2 × 两边长度\n乘一次、加一次。\n\n三块权重各一次：\n3 × 2 × 7168 × 3072\n= 1.321×10⁸ 次运算", 14, INK)

    rect(slide, 0.28, 3.64, 12.74, 2.18, WHITE, LINE, 0.04)
    text(slide, 0.44, 3.72, 6.0, 0.22, "梯度在做两种运算", 14, BLUE, True)
    rect(slide, 0.44, 4.04, 6.05, 1.60, BLUE_SOFT if False else "E8F0F8", None, 0.05)
    text(slide, 0.58, 4.12, 5.8, 0.24, "权重梯度 = 输入 外积 传回梯度", 13, BLUE, True)
    text(slide, 0.58, 4.42, 5.75, 1.10, "dWgate [7168×3072] = x [7168] ⊗ dgate [3072]\ndWup 同样用 x 和 dup\ndWdown [3072×7168] = h [3072] ⊗ dy [7168]", 13, INK)
    rect(slide, 6.65, 4.04, 6.15, 1.60, GREEN_SOFT, None, 0.05)
    text(slide, 6.80, 4.12, 5.85, 0.24, "往回传 = 传回梯度 × 权重转置", 13, GREEN, True)
    text(slide, 6.80, 4.42, 5.85, 1.10, "dh [3072] = dy [7168] × Wdown 转置\ndx [7168] = dgate × Wgate 转置\n        + dup × Wup 转置", 13, INK)

    rect(slide, 0.28, 5.96, 6.28, 1.22, RED_SOFT, None, 0.05)
    text(slide, 0.44, 6.04, 5.95, 0.22, "AS IS", 14, RED, True)
    text(slide, 0.44, 6.30, 5.95, 0.76, "只留了 x。反向缺少 gate、up 和 h，\n先把前向三次矩阵乘重做，再做外积和转置乘。", 13, INK)
    rect(slide, 6.72, 5.96, 6.30, 1.22, GREEN_SOFT, None, 0.05)
    text(slide, 6.88, 6.04, 5.95, 0.22, "TO BE", 14, GREEN, True)
    text(slide, 6.88, 6.30, 5.95, 0.76, "留下 gate 和 up，各 3072。h 由它们逐元素得到。\n反向直接做上面的外积和转置乘。", 13, INK)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
