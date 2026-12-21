#!/usr/bin/env python3
"""Two abstract slides: recomputation, and expert-imbalance bubbles."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "recompute-and-expert-bubble.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK = "181C23"
RED = "C7000B"
NAVY = "344659"
WHITE = "FFFFFF"
MUTED = "5C6570"
LINE = "D5DCE3"
ZEBRA = "F4F6F8"
PALE = "F8EEEE"
TEAL = "0E7A76"
TEAL_BG = "E7F4F3"


def rgb(value: str) -> RGBColor:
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


def text(slide, x, y, w, h, value, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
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
        p.space_after = Pt(1)
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)
    return box


def rich_title(slide, parts):
    box = slide.shapes.add_textbox(Inches(0.41), Inches(0.12), Inches(12.58), Inches(0.58))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    p = frame.paragraphs[0]
    for value, color in parts:
        run = p.add_run()
        run.text = value
        set_font(run, 22, True, color)


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def section(slide, x, y, title, width=6.2):
    rect(slide, x, y, 0.045, 0.20, RED)
    text(slide, x + 0.12, y - 0.04, width, 0.28, title, 14, True, INK)


def judgment(slide, label, sentence):
    rect(slide, 0.42, 6.28, 12.50, 0.52, PALE)
    rect(slide, 0.42, 6.28, 0.06, 0.52, RED)
    text(slide, 0.60, 6.38, 1.45, 0.32, label, 13, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 2.10, 6.36, 10.60, 0.36, sentence, 13, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def chrome(slide, page, title_parts, foot):
    rich_title(slide, title_parts)
    text(slide, 0.40, 6.97, 0.36, 0.30, f"{page:02d}", 13, True, RED)
    rect(slide, 0.78, 7.08, 0.01, 0.16, LINE)
    text(slide, 0.92, 6.97, 10.4, 0.30, foot, 11, False, MUTED)
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.92), Inches(1.05), Inches(0.24))


def arrow(slide, x, y):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(0.28), Inches(0.16))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(RED)
    shape.line.fill.background()


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "重计算原理与专家不均气泡"
    foot = "抽象原理  |  重计算用计算换存储  |  专家不均用最慢卡定义一步"

    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(s1, 1, [("丢掉的是归一化和残差，", INK), ("重算的是它们的前向", RED)], foot)
    section(s1, 0.42, 0.80, "一层里，哪些激活丢掉，哪些留下")

    pipe = [
        ("层输入\nmHC 残差", RED, "丢掉"),
        ("Attention\nRMSNorm", RED, "丢掉"),
        ("投影、压缩\nindexer、注意力", TEAL, "留下"),
        ("MoE\nRMSNorm", RED, "丢掉"),
        ("专家\ng、u、h", TEAL, "留下"),
        ("HBM 放不下\n时的 g、u", RED, "改重算"),
    ]
    for i, (label, color, tag) in enumerate(pipe):
        x = 0.42 + i * 2.12
        rect(s1, x, 1.16, 1.95, 0.78, color)
        text(s1, x + 0.04, 1.20, 1.87, 0.52, label, 11, True, WHITE, PP_ALIGN.CENTER)
        text(s1, x, 1.96, 1.95, 0.24, tag, 11, True, color, PP_ALIGN.CENTER)
        if i < 5:
            arrow(s1, x + 1.96, 1.46)

    section(s1, 0.42, 2.32, "丢掉之后，反向重算什么")
    section(s1, 6.95, 2.32, "留下之后，反向直接用什么", 5.8)
    rect(s1, 0.42, 2.66, 6.20, 2.35, PALE)
    text(
        s1,
        0.56,
        2.76,
        5.95,
        2.15,
        "层输入、mHC 四路残差\n"
        "重算：残差混合和 Sinkhorn\n"
        "Attention 前、MoE 前的 RMSNorm 输入\n"
        "重算：均值、方差和归一化\n"
        "这些重放都是逐元素，不算矩阵乘",
        13,
        False,
        INK,
    )
    rect(s1, 6.95, 2.66, 5.95, 2.35, TEAL_BG)
    text(
        s1,
        7.10,
        2.76,
        5.65,
        2.15,
        "Q、KV、O 的投影输出\n"
        "压缩 KV、indexer key、TopK、LSE\n"
        "专家 gate、up 的输出 g、u\n"
        "以及由 g、u 得到的 h\n"
        "反向用这些结果算梯度，不再重做乘法",
        13,
        False,
        INK,
    )
    text(
        s1,
        0.42,
        5.12,
        12.48,
        0.95,
        "省下的存储 = 丢掉的激活字节 × 同时存活的层数\n"
        "多出来的时间 = 重放这些前向的 FLOP / 有效算力\n"
        "模型 FLOP 不增加。g、u 只有在 HBM 放不下时才从“留下”改成“重算”。",
        14,
        False,
        INK,
    )
    judgment(s1, "原理判断", "重计算丢掉的是便宜激活，重放的是产生这些激活的前向。矩阵乘输出默认不丢。")

    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(s2, 2, [("最忙的卡没算完，", INK), ("前后的通信和下一层都在等", RED)], foot)
    section(s2, 0.42, 0.78, "一层 MoE：不均把气泡传到 Dispatch、计算和 Combine")

    headers = [(1.55, "路由"), (3.10, "Dispatch"), (5.23, "专家计算"), (9.45, "Combine"), (11.15, "下一层")]
    for x, name in headers:
        text(s2, x, 1.12, 1.70, 0.24, name, 12, True, MUTED, PP_ALIGN.CENTER)

    rows = [
        ("卡 A  少", 1.42, 1.15, 1.55, TEAL),
        ("卡 B  中", 2.22, 1.55, 2.35, NAVY),
        ("卡 C  多", 3.02, 2.05, 3.35, RED),
    ]
    for name, y, disp, gemm, color in rows:
        text(s2, 0.42, y + 0.12, 1.10, 0.40, name, 12, True, INK, anchor=MSO_ANCHOR.MIDDLE)
        rect(s2, 1.55, y, 1.40, 0.58, NAVY)
        text(s2, 1.55, y + 0.12, 1.40, 0.34, "选专家", 12, True, WHITE, PP_ALIGN.CENTER)
        rect(s2, 3.10, y, disp, 0.58, color)
        text(s2, 3.10, y + 0.12, disp, 0.34, "收 token", 12, True, WHITE, PP_ALIGN.CENTER)
        rect(s2, 3.10 + disp + 0.08, y, gemm, 0.58, color)
        text(s2, 3.10 + disp + 0.08, y + 0.12, gemm, 0.34, "专家 GEMM", 12, True, WHITE, PP_ALIGN.CENTER)
        wait_x = 3.10 + disp + 0.08 + gemm + 0.08
        wait_w = 9.35 - wait_x
        if wait_w > 0.15:
            rect(s2, wait_x, y, wait_w, 0.58, "F3D6D4")
            if wait_w >= 0.85:
                text(s2, wait_x, y + 0.12, wait_w, 0.34, "气泡", 12, True, RED, PP_ALIGN.CENTER)
        rect(s2, 9.45, y, 1.55, 0.58, NAVY)
        text(s2, 9.45, y + 0.12, 1.55, 0.34, "等结果", 12, True, WHITE, PP_ALIGN.CENTER)
        rect(s2, 11.15, y, 1.70, 0.58, NAVY)
        text(s2, 11.15, y + 0.12, 1.70, 0.34, "才能开始", 12, True, WHITE, PP_ALIGN.CENTER)

    text(
        s2,
        0.42,
        3.78,
        12.48,
        0.70,
        "Combine 是集合通信：卡 A 的专家计算先结束，也要等卡 C 算完，结果才能送回去。\n"
        "下一层的路由和 Dispatch 要等 Combine 返回。卡 C 拖住的不只是自己，还有另外两张卡的下一步。",
        14,
        False,
        INK,
    )
    text(
        s2,
        0.42,
        4.55,
        12.48,
        1.50,
        "本卡专家时间 = 本卡接到的 token 数 × 每个 token 的专家 FLOP / 有效算力\n"
        "本层时间 = max(各卡专家时间)，Combine 在这个时刻才能齐\n"
        "本卡气泡 = 本层时间 − 本卡专家时间\n"
        "Dispatch 也不齐：热卡收的 token 更多，收数本身就更长，气泡从计算前就开始。",
        14,
        False,
        INK,
    )
    judgment(s2, "气泡判断", "不均先拉长热卡的 Dispatch 和专家计算，再让 Combine 和下一层一起等。空等发生在最忙的卡结束之前。")

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
