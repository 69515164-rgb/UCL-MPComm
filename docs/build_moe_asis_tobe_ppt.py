#!/usr/bin/env python3
"""One editable slide: MoE recompute versus storing gate and up."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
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
BLUE_SOFT = "E8F0F8"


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


def node(slide, x, center_y, w, label, detail, fill=BLUE_SOFT, color=BLUE):
    rect(slide, x, center_y - 0.29, w, 0.58, fill)
    text(slide, x + 0.04, center_y - 0.23, w - 0.08, 0.22, label, 13, color, True, PP_ALIGN.CENTER)
    text(slide, x + 0.04, center_y + 0.02, w - 0.08, 0.19, detail, 10.5, color, align=PP_ALIGN.CENTER)


def segment(slide, x1, y1, x2, y2):
    connector = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    connector.line.color.rgb = rgb(MUTED)
    connector.line.width = Pt(1.25)


def arrow(slide, x1, y, x2):
    segment(slide, x1, y, x2, y)
    segment(slide, x2 - 0.08, y - 0.055, x2, y)
    segment(slide, x2 - 0.08, y + 0.055, x2, y)


def compare(slide, x, title, keep, restore, cost, accent, fill):
    rect(slide, x, 3.04, 6.24, 1.38, fill)
    text(slide, x + 0.17, 3.13, 5.90, 0.30, title, 17, accent, True)
    text(slide, x + 0.17, 3.49, 5.90, 0.48, f"{keep}\n{restore}", 13)
    text(slide, x + 0.17, 4.07, 5.90, 0.24, cost, 12, accent, True)


def backward_card(slide, x, w, title, formulas, note, fill=BLUE_SOFT, color=BLUE):
    rect(slide, x, 5.33, w, 1.57, fill)
    text(slide, x + 0.14, 5.43, w - 0.28, 0.25, title, 13, color, True)
    text(slide, x + 0.14, 5.76, w - 0.28, 0.76, formulas, 12)
    text(slide, x + 0.14, 6.56, w - 0.28, 0.24, note, 10, MUTED)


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

    text(slide, 0.34, 0.18, 12.65, 0.43, "MoE 以存代算：存下两个中间向量，反向少做两次矩阵乘", 26, BLACK, True)
    text(slide, 0.36, 0.66, 12.42, 0.24, "以单层、一个专家处理一个 token 为例；对比按需重算与保存复用两种策略。", 13, MUTED)

    rect(slide, 0.28, 1.02, 12.77, 1.63, WHITE, LINE)
    text(slide, 0.45, 1.12, 5.0, 0.24, "01  前向：专家怎么算出输出 y？", 15, BLUE, True)
    y = 1.88
    node(slide, 0.47, y, 1.24, "输入 x", "[1×7168]")
    segment(slide, 1.71, y, 1.88, y)
    segment(slide, 1.88, y - 0.24, 1.88, y + 0.24)
    segment(slide, 5.02, y - 0.24, 5.02, y + 0.24)
    for cy, label in ((y - 0.24, "g = x @ Wg"), (y + 0.24, "u = x @ Wu")):
        arrow(slide, 1.88, cy, 2.06)
        rect(slide, 2.08, cy - 0.18, 2.78, 0.36, GREEN_SOFT)
        text(slide, 2.12, cy - 0.10, 2.70, 0.22, f"{label}   [1×3072]", 12, GREEN, True, PP_ALIGN.CENTER)
        segment(slide, 4.86, cy, 5.02, cy)
    arrow(slide, 5.02, y, 5.26)
    node(slide, 5.28, y, 2.07, "h = SiLU(g) ⊙ u", "[1×3072]", GOLD_SOFT, GOLD)
    arrow(slide, 7.35, y, 7.64)
    node(slide, 7.66, y, 1.83, "y = h @ Wd", "[1×7168]")
    arrow(slide, 9.49, y, 9.78)
    node(slide, 9.80, y, 3.03, "交给后续网络", "最终得到标量损失 L", BLUE, WHITE)
    text(slide, 0.49, 2.32, 12.27, 0.21, "权重形状：Wg、Wu 为 [7168×3072]；Wd 为 [3072×7168]。   @ 矩阵乘   ·   ⊙ 逐元素乘   ·   ᵀ 转置", 11.5, MUTED)

    text(slide, 0.45, 2.72, 12.4, 0.26, "02  策略差异：反向都需要 g、u，但从哪里拿？", 15, BLUE, True)
    compare(
        slide, 0.28, "AS IS  |  只留 x，反向重算",
        "前向：保存 x，不保存 g 和 u。",
        "反向：用 x 和 Wg、Wu 重算 g、u，再逐元素算 h。",
        "额外计算：2 × (2 × 7168 × 3072) ≈ 88.1 MFLOPs", RED, RED_SOFT,
    )
    compare(
        slide, 6.81, "TO BE  |  多存 g、u，反向复用",
        "前向：除 x 外，把 g、u 写入 HBM。",
        "反向：从 HBM 读回 g、u，同样逐元素算 h。",
        "额外容量：2 × 3072 × 2 B = 12 KiB（BF16）", GREEN, GREEN_SOFT,
    )

    rect(slide, 0.28, 4.52, 12.77, 2.52, WHITE, LINE)
    text(slide, 0.45, 4.62, 12.4, 0.28, "03  反向：拿到中间量后，两种方案做同样的梯度计算", 15, BLUE, True)
    text(slide, 0.45, 4.99, 12.4, 0.23, "后续网络传回 dy = ∂L/∂y [1×7168]：它表示损失对 y 的敏感度，不是 y，也不是要加到 y 上的改变量。", 12, INK)

    backward_card(
        slide, 0.45, 3.87, "① 输出投影：用 h、dy、Wd",
        "dWd = hᵀ @ dy  [3072×7168]\ndh = dy @ Wdᵀ  [1×3072]",
        "权重梯度是外积：第 i,j 项 = hᵢ × dyⱼ。",
    )
    backward_card(
        slide, 4.48, 3.85, "② 门控：用 dh、g、u",
        "dg = dh ⊙ u ⊙ SiLU′(g)\ndu = dh ⊙ SiLU(g)",
        "两条分支都逐元素求导，不做矩阵乘。",
        GOLD_SOFT, GOLD,
    )
    backward_card(
        slide, 8.49, 4.39, "③ 输入投影：用 x、dg、du 和权重",
        "dWg = xᵀ @ dg；dWu = xᵀ @ du\ndx = dg @ Wgᵀ + du @ Wuᵀ  [1×7168]",
        "权重梯度交给优化器；dx 继续向前一层传。",
    )
    text(slide, 0.35, 7.16, 12.61, 0.20, "注：d 表示损失梯度。dy 已由下游给出，不必重算 y；12 KiB 是额外保留容量，收益还要计入 HBM 写入和读回的时间。", 9.5, MUTED)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
