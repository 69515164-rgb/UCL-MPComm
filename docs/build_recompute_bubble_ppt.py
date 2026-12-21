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


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(50000)
    cell.margin_right = Emu(40000)
    cell.margin_top = Emu(20000)
    cell.margin_bottom = Emu(20000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def table(slide, x, y, w, h, rows, widths, size=11):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(widths):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            header = r == 0
            fill = (RED if c == 0 else NAVY) if header else (WHITE if r % 2 else ZEBRA)
            set_cell(tbl.cell(r, c), value, size, header or c == 0, WHITE if header else INK, fill)
    return shape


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
    chrome(s1, 1, [("前向算出激活给本层用，", INK), ("超过 HBM 才丢掉，反向再重算", RED)], foot)

    section(s1, 0.42, 0.78, "前向")
    fwd = [(0.42, NAVY, "算出激活"), (3.55, TEAL, "本层接着用"), (6.68, RED, "超过 HBM"), (9.81, RED, "丢掉")]
    for i, (x, color, label) in enumerate(fwd):
        rect(s1, x, 1.10, 2.55, 0.58, color)
        text(s1, x, 1.20, 2.55, 0.38, label, 15, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 3:
            arrow(s1, x + 2.62, 1.30)

    section(s1, 0.42, 1.82, "反向")
    bwd = [(0.42, RED, "重算同一份激活"), (4.55, NAVY, "用它计算梯度")]
    for i, (x, color, label) in enumerate(bwd):
        rect(s1, x, 2.14, 3.35, 0.58, color)
        text(s1, x, 2.24, 3.35, 0.38, label, 15, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 1:
            arrow(s1, x + 3.48, 2.34)

    section(s1, 0.42, 2.88, "三类激活分别算什么、用于什么、何时丢掉、反向重算什么")
    table(
        s1,
        0.42,
        3.22,
        12.50,
        2.90,
        [
            ["类别", "前向算了什么", "前向用于什么", "什么时候丢掉", "反向重算什么", "反向用于什么"],
            ["残差", "层输入\nmHC 四路残差", "作为本层\nAttention 的输入", "本层用完\n且超过 HBM", "层输入\n和残差混合", "算层输入梯度"],
            ["归一化", "RMSNorm 输出", "作为投影或\n专家 GEMM 输入", "该 GEMM 用完\n且超过 HBM", "同一份\nRMSNorm 输出", "算归一化\n输入的梯度"],
            ["专家 g、u", "gate、up\n两次矩阵乘", "算 h，再做\ndown 投影", "默认不丢\n超过 HBM 才丢", "gate、up\n两次矩阵乘", "算 g、u 梯度\n和权重梯度"],
        ],
        [1.35, 2.15, 2.15, 2.15, 2.25, 2.45],
        11,
    )
    judgment(s1, "原理判断", "前向结果先给本层下一步用。用完且超过 HBM 才丢掉。反向重算的是同一份结果，用来计算梯度。")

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
