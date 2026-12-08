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

    text(slide, 0.36, 0.16, 10.6, 0.34, "反向求梯度，要的是当时的短向量", 24, BLACK, True)
    text(slide, 0.38, 0.52, 10.2, 0.24, "一个专家、一个 token。三次大矩阵乘的输入留下了，反向就不用再乘一遍。", 13, MUTED)

    rect(slide, 0.32, 0.88, 12.68, 1.18, WHITE, LINE, 0.05)
    text(slide, 0.48, 0.98, 2.0, 0.24, "前向在算什么", 13, BLUE, True)
    text(slide, 2.40, 0.96, 10.3, 0.96, "输入 x 是长度 7168 的向量。它分别乘三块权重，得到 gate、up，再乘回 y。\n每次矩阵乘含乘和加，三次就是 6 × 7168 × 3072 = 1.321×10⁸ 次运算。", 15, INK)

    # AS IS
    rect(slide, 0.32, 2.22, 6.20, 2.72, RED_SOFT, None, 0.05)
    plain(slide, 0.32, 2.22, 6.20, 0.42, RED)
    text(slide, 0.48, 2.28, 5.9, 0.30, "AS IS    反向时重做三次矩阵乘", 15, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.50, 2.78, 5.85, 1.95, "前向只记住 x，14 KB。gate 和 up 随即丢掉。\n\n反向手里只有 x，和上一层传回的梯度。\n只能用 x 把三次矩阵乘再跑一遍，重新得到 gate 和 up，\n然后才能算权重梯度和要回传的梯度。", 14, INK)

    # TO BE
    rect(slide, 6.70, 2.22, 6.30, 2.72, GREEN_SOFT, None, 0.05)
    plain(slide, 6.70, 2.22, 6.30, 0.42, GREEN)
    text(slide, 6.86, 2.28, 6.0, 0.30, "TO BE    前向留下 gate 和 up", 15, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 6.88, 2.78, 5.95, 1.95, "前向除了 x，再写下这个专家的 gate 和 up，12 KB。\n\n反向把 x、gate、up 读回来。\n逐元素算出中间结果后，直接求梯度。\n那 1.321×10⁸ 次矩阵乘不再执行。", 14, INK)

    rect(slide, 0.32, 5.10, 12.68, 1.95, GOLD_SOFT, None, 0.05)
    text(slide, 0.50, 5.22, 4.2, 0.26, "梯度计算要求的输入", 15, GOLD, True)
    items = [
        ("x", "当初送进专家的向量\n长度 7168，14 KB"),
        ("gate", "第一次矩阵乘的结果\n长度 3072"),
        ("up", "第二次矩阵乘的结果\n长度 3072"),
    ]
    for i, (name, body) in enumerate(items):
        x = 0.50 + i * 2.55
        rect(slide, x, 5.58, 2.40, 1.28, WHITE, None, 0.08)
        text(slide, x + 0.12, 5.66, 2.16, 0.28, name, 16, BLUE, True)
        text(slide, x + 0.12, 5.98, 2.16, 0.74, body, 12, INK)
    text(slide, 8.20, 5.62, 4.50, 1.20, "gate 和 up 逐元素相乘，就得到第三次矩阵乘的输入。\n这一步很便宜。\n7 个专家一共多记 86 KB，少做 9.25×10⁸ 次运算。", 14, INK, True, anchor=MSO_ANCHOR.MIDDLE)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
