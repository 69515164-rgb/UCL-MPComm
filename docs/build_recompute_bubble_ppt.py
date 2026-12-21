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
    chrome(s1, 1, [("反向要用前向结果，", INK), ("放不下就丢掉再算", RED)], foot)
    section(s1, 0.42, 0.82, "留下：占存储，反向直接读")
    section(s1, 6.95, 0.82, "重算：释放存储，反向重放前向", 5.9)

    steps_keep = [("前向", NAVY), ("激活留在 HBM", TEAL), ("反向直接读取", NAVY)]
    steps_redo = [("1  前向", NAVY), ("2  激活释放", RED), ("3  重放前向", RED), ("4  再算梯度", NAVY)]
    for i, (label, color) in enumerate(steps_keep):
        x = 0.42 + i * 2.05
        rect(s1, x, 1.28, 1.72, 0.72, color)
        text(s1, x, 1.46, 1.72, 0.36, label, 15, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 2:
            arrow(s1, x + 1.74, 1.56)
    for i, (label, color) in enumerate(steps_redo):
        x = 6.95 + (i % 2) * 2.95
        y = 1.28 + (i // 2) * 0.95
        rect(s1, x, y, 2.55, 0.72, color)
        text(s1, x, y + 0.16, 2.55, 0.40, label, 15, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    rect(s1, 0.42, 2.55, 6.15, 1.55, ZEBRA)
    text(s1, 0.58, 2.68, 5.85, 0.28, "留下的代价", 14, True, TEAL)
    text(s1, 0.58, 3.02, 5.85, 0.90, "存储 = 激活字节 × 要活过的层数\n反向时间 = 梯度计算时间", 14, False, INK)
    rect(s1, 6.95, 3.28, 5.95, 0.82, PALE)
    text(s1, 7.10, 3.38, 5.65, 0.62, "重算时间 = 重放前向的 FLOP / 有效算力\n一步变长，模型 FLOP 不增加", 14, False, INK)

    rect(s1, 0.42, 4.30, 12.48, 1.78, ZEBRA)
    text(s1, 0.58, 4.40, 12.16, 0.30, "什么时候重算", 14, True, RED)
    text(
        s1,
        0.58,
        4.76,
        12.48,
        1.25,
        "归一化、残差：字节多，重放只有逐元素运算，默认丢掉再算。\n"
        "矩阵乘的输出：重放要再做整次乘法，默认留下。\n"
        "HBM 放不下矩阵乘输出时，才把这部分改成重算；放得下就留在卡上。",
        15,
        False,
        INK,
    )
    judgment(s1, "原理判断", "重计算不是少算，是把本来只算一次的前向，在反向又算一次，用来换掉激活占用的存储。")

    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(s2, 2, [("专家接到的 token 不齐，", INK), ("空闲卡要等最忙的卡", RED)], foot)
    section(s2, 0.42, 0.82, "同一步里，三张卡的专家计算")

    cards = [("卡 A", 2.55, "少"), ("卡 B", 3.55, "中"), ("卡 C", 4.55, "多")]
    base_y = 5.55
    for i, (name, height, load) in enumerate(cards):
        x = 0.70 + i * 1.55
        rect(s2, x, base_y - height, 1.15, height, NAVY if i < 2 else RED)
        text(s2, x, base_y - height + 0.12, 1.15, 0.30, load, 13, True, WHITE, PP_ALIGN.CENTER)
        if i < 2:
            gap = 4.55 - height
            rect(s2, x, base_y - 4.55, 1.15, gap, "F3D6D4")
            text(s2, x, base_y - 4.55 + 0.08, 1.15, 0.28, "气泡", 12, True, RED, PP_ALIGN.CENTER)
        text(s2, x, 5.62, 1.15, 0.28, name, 13, True, INK, PP_ALIGN.CENTER)

    rect(s2, 5.35, 1.15, 0.012, 4.55, LINE)
    section(s2, 5.60, 0.82, "一步时间和气泡", 6.5)
    text(
        s2,
        5.60,
        1.25,
        7.20,
        2.35,
        "一步时间 = max(各卡专家时间)\n"
        "本卡气泡 = 一步时间 − 本卡专家时间\n"
        "\n"
        "卡 C 还在算时，卡 A、卡 B 已经算完。\n"
        "它们不能进入下一步，空等就是气泡。",
        16,
        False,
        INK,
    )
    rect(s2, 5.60, 3.75, 7.20, 1.85, ZEBRA)
    text(s2, 5.76, 3.88, 6.90, 0.30, "不均从哪里来", 14, True, RED)
    text(
        s2,
        5.76,
        4.24,
        6.90,
        1.20,
        "每个 token 只进少数专家。长序列里相邻 token 的选择往往相近，\n"
        "token 会堆到少数专家上。专家并行后，这些专家落在少数卡上，\n"
        "这几张卡的计算和 All-to-All 一起变长。",
        14,
        False,
        INK,
    )
    judgment(s2, "气泡判断", "气泡在路由之后就已经定了。要在选专家时把 token 摊开，计算开始后再补，补不回已经空等的时间。")

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
