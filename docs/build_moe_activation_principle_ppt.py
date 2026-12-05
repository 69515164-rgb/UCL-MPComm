#!/usr/bin/env python3
"""One editable slide: why a MoE activation is expensive to recompute but small to store."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "moe-activation-principle.pptx"

W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = "F4F6F4"
INK = "18201C"
MUTED = "5E6B66"
WHITE = "FFFFFF"
BLACK = "101614"
GREEN = "76B900"
GREEN_DARK = "3E6E00"
GREEN_SOFT = "E7F3D4"
BLUE = "1F6F8B"
BLUE_SOFT = "E3F1F6"
ORANGE = "C85B22"
ORANGE_SOFT = "FDE8D8"
GOLD = "8A6A12"
LINE = "D5DBD6"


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


def rect(slide, x, y, w, h, fill=WHITE, line=None, radius=0.08, line_width=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    return shape


def plain(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def chevron(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "MoE 激活：计算贵、字节小"
    prs.core_properties.subject = "短向量乘大矩阵，重算代价在面积，保存代价在边长"
    prs.core_properties.author = "Cursor"
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    plain(slide, 0, 0, W, 0.08, GREEN)

    text(slide, 0.38, 0.18, 10.2, 0.38, "MoE 激活为什么计算贵、字节小", 26, BLACK, True)
    text(slide, 0.40, 0.58, 9.4, 0.28, "一次专家计算是短向量乘大矩阵。省掉重算，只需要留下这个短向量。", 13, MUTED)
    text(slide, 10.55, 0.24, 2.40, 0.24, "20T V4  ·  一层一个专家", 11, GREEN_DARK, True, PP_ALIGN.RIGHT)

    # Diagram panel
    rect(slide, 0.32, 1.02, 8.55, 4.72, WHITE, LINE, 0.05)
    text(slide, 0.50, 1.14, 4.2, 0.26, "原理：面积是计算，边长是存储", 14, BLACK, True)

    # input vector
    rect(slide, 0.58, 2.05, 1.18, 2.35, BLUE, None, 0.08)
    text(slide, 0.66, 2.28, 1.02, 0.70, "输入\nx", 16, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 0.66, 3.15, 1.02, 0.70, "7168", 22, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 0.50, 4.48, 1.34, 0.36, "短向量", 12, BLUE, True, PP_ALIGN.CENTER)

    chevron(slide, 1.88, 2.95, 0.42, 0.42, BLUE)

    # weight matrix: the area
    rect(slide, 2.46, 1.62, 3.15, 3.05, ORANGE_SOFT, ORANGE, 0.05, 1.25)
    text(slide, 2.62, 1.74, 2.85, 0.24, "专家权重  ·  三次 GEMM", 13, ORANGE, True, PP_ALIGN.CENTER)
    labels = [("Wgate", 2.10), ("Wup", 2.72), ("Wdown", 3.34)]
    for name, y in labels:
        rect(slide, 2.70, y, 2.68, 0.52, ORANGE, None, 0.08)
        text(slide, 2.82, y, 1.15, 0.52, name, 13, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 3.95, y, 1.30, 0.52, "7168 × 3072", 12, WHITE, False, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
    text(slide, 2.60, 4.05, 2.90, 0.42, "矩阵面积 = 计算量\n6 × 7168 × 3072", 12, ORANGE, True, PP_ALIGN.CENTER)

    chevron(slide, 5.74, 2.95, 0.42, 0.42, GREEN)

    # saved activation
    rect(slide, 6.32, 2.20, 2.22, 2.05, GREEN, None, 0.08)
    text(slide, 6.46, 2.36, 1.94, 0.46, "留下的激活\nu 和 g", 15, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 6.46, 2.95, 1.94, 0.55, "2 × 3072", 22, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 6.46, 3.55, 1.94, 0.42, "12 KB / 专家", 16, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 6.32, 4.40, 2.22, 0.40, "只保存向量长度", 13, GREEN_DARK, True, PP_ALIGN.CENTER)

    # cancellation strip
    rect(slide, 0.50, 4.95, 8.18, 0.62, GREEN_SOFT, None, 0.08)
    text(
        slide,
        0.68,
        5.03,
        7.85,
        0.46,
        "6 × 7168 × 3072   /   4 × 3072   =   1.5 × 7168   =   10752 FLOP/Byte\n中间维同时出现在分子和分母里，被消掉。比值由隐藏维决定。",
        12,
        GREEN_DARK,
        True,
        PP_ALIGN.CENTER,
    )

    # Right explanation
    cards = [
        (BLUE, BLUE_SOFT, "01  计算", "一个专家、一个 token、一层\n1.321×10⁸ FLOPs。\n7 个专家一层是 9.25×10⁸。"),
        (GREEN_DARK, GREEN_SOFT, "02  存储", "反向要的是 GEMM 的输入，\n不是权重。两个长度 3072 的\n向量，BF16 下只有 12 KB。"),
        (ORANGE, ORANGE_SOFT, "03  选择", "4951 个专家里只进 6 个路由\n专家和 1 个共享专家。没选中\n的专家不计算，也不写激活。"),
    ]
    for i, (accent, fill, title, body) in enumerate(cards):
        y = 1.02 + i * 1.58
        rect(slide, 9.05, y, 3.92, 1.48, fill, None, 0.06)
        plain(slide, 9.05, y, 0.08, 1.48, accent)
        text(slide, 9.30, y + 0.12, 3.50, 0.28, title, 14, accent, True)
        text(slide, 9.30, y + 0.46, 3.48, 0.88, body, 12, INK)

    rect(slide, 0.32, 5.90, 12.65, 1.28, BLACK, None, 0.05)
    text(slide, 0.52, 6.04, 2.2, 0.24, "和 Attention 的差别", 13, GREEN, True)
    text(
        slide,
        2.75,
        6.02,
        6.55,
        1.02,
        "Attention 的 score 矩阵，行和列都是序列长度，\n计算和存储一起随序列平方增长。\nMoE 的大维留在权重里，激活只是长度为 3072 的向量。",
        13,
        WHITE,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    rect(slide, 9.45, 6.12, 3.25, 0.84, "1C2820", None, 0.08)
    text(slide, 9.60, 6.20, 2.95, 0.28, "重算要付的代价", 12, "F0C36A", True, PP_ALIGN.CENTER)
    text(slide, 9.60, 6.48, 2.95, 0.36, "三次 GEMM 整段再做一遍", 13, WHITE, True, PP_ALIGN.CENTER)

    text(
        slide,
        0.38,
        7.24,
        12.6,
        0.18,
        "口径：SwiGLU 为 gate、up、down 三次 GEMM。保存 gate 与 up 的输出。BF16 = 2 字节。SiLU 是逐元素运算，不构成存储或重算的主体。",
        9,
        MUTED,
    )
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
