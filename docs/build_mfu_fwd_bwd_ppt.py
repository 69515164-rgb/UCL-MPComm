#!/usr/bin/env python3
"""Training forward and backward flow, from the MFU accounting view."""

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
OUT = ROOT / "mfu-forward-backward.pptx"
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


def arrow(slide, x, y):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(0.26), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(RED)
    shape.line.fill.background()


def arrow_left(slide, x, y):
    shape = slide.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(x), Inches(y), Inches(0.26), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(RED)
    shape.line.fill.background()


def arrow_down(slide, x, y):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(0.14), Inches(0.22))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(RED)
    shape.line.fill.background()


def section(slide, x, y, title, width=8.0):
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


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(50000)
    cell.margin_right = Emu(40000)
    cell.margin_top = Emu(18000)
    cell.margin_bottom = Emu(18000)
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


def flow(slide, items, y):
    n = len(items)
    width = 1.46
    gap = 0.30
    total = n * width + (n - 1) * gap
    x0 = 0.42 + (12.50 - total) / 2
    for i, (label, color) in enumerate(items):
        x = x0 + i * (width + gap)
        rect(slide, x, y, width, 0.72, color)
        text(slide, x + 0.03, y + 0.08, width - 0.06, 0.56, label, 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < n - 1:
            arrow(slide, x + width + 0.02, y + 0.29)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "从 MFU 看训练前向和后向"
    blank = prs.slide_layouts[6]
    foot = "MFU 口径  |  分子只计模型 FLOP  |  分母计一步墙钟时间"

    s1 = prs.slides.add_slide(blank)
    chrome(s1, 1, [("MFU 只把模型计算算进分子，", INK), ("一步时间全部算进分母", RED)], foot)
    section(s1, 0.42, 0.80, "定义")
    rect(s1, 0.42, 1.14, 12.50, 1.15, ZEBRA)
    text(
        s1,
        0.58,
        1.26,
        12.20,
        0.92,
        "MFU = 模型 FLOP / (设备数 × 单设备峰值算力 × 一步时间)\n"
        "一步时间 = 前向时间 + 后向时间 + 露出的通信 + 重算 + 空泡",
        16,
        True,
        INK,
    )
    section(s1, 0.42, 2.48, "分子和分母分别收什么")
    table(
        s1,
        0.42,
        2.84,
        12.50,
        3.20,
        [
            ["项目", "进分子", "进分母", "原因"],
            ["前向矩阵乘、注意力", "是", "是", "模型必须做的计算"],
            ["后向输入梯度、权重梯度", "是", "是", "训练必须做的计算"],
            ["重算", "否", "是", "同一段前向又做一遍，模型 FLOP 不增加"],
            ["露出的通信", "否", "是", "搬运不产生模型 FLOP"],
            ["专家不均、流水空泡", "否", "是", "卡在等待，没有计算"],
        ],
        [3.30, 1.40, 1.40, 6.40],
        12,
    )
    judgment(s1, "口径判断", "前向和后向的有效计算决定分子。重算、通信和等待只拉长一步，从而降低 MFU。")

    s2 = prs.slides.add_slide(blank)
    chrome(s2, 2, [("前向按层往前算，", INK), ("每层都留下后向要用的结果", RED)], foot)
    section(s2, 0.42, 0.78, "一层前向的主流程")
    flow(
        s2,
        [
            ("层输入", NAVY),
            ("Attention", TEAL),
            ("残差", NAVY),
            ("路由", RED),
            ("Dispatch", RED),
            ("专家 FFN", TEAL),
            ("Combine", RED),
        ],
        1.16,
    )
    table(
        s2,
        0.42,
        2.12,
        12.50,
        3.95,
        [
            ["步骤", "算了什么", "留下什么给后向", "对 MFU"],
            ["Attention", "投影、打分、加权求和", "Q、KV、注意力结果", "计入分子"],
            ["路由", "每个 token 选哪些专家", "专家编号和权重", "计算量小，计入分子"],
            ["Dispatch", "把 token 送到专家所在卡", "不产生新激活", "通信，只进分母"],
            ["专家 FFN", "gate、up、激活、down", "g、u，或放不下时只留输入", "计入分子"],
            ["Combine", "把专家输出送回并加权合并", "本层输出", "通信，只进分母"],
            ["层输出", "残差相加，交给下一层", "下一层的输入", "计算量小，计入分子"],
        ],
        [1.70, 3.70, 4.30, 2.80],
        12,
    )
    judgment(s2, "前向判断", "前向的矩阵乘和注意力进入分子。Dispatch 和 Combine 不增加分子，只可能拉长分母。")

    s3 = prs.slides.add_slide(blank)
    chrome(s3, 3, [("后向按层往回走，", INK), ("每个矩阵乘都要算两份梯度", RED)], foot)
    section(s3, 0.42, 0.78, "一层后向的主流程")
    flow(
        s3,
        [
            ("输出梯度", NAVY),
            ("Combine 反向", RED),
            ("专家反向", TEAL),
            ("Dispatch 反向", RED),
            ("Attention 反向", TEAL),
            ("输入梯度", NAVY),
        ],
        1.16,
    )
    table(
        s3,
        0.42,
        2.12,
        12.50,
        3.95,
        [
            ["步骤", "算了什么", "需要前向留下什么", "对 MFU"],
            ["Combine 反向", "把输出梯度送回专家卡", "路由权重", "通信，只进分母"],
            ["专家反向", "down、激活、gate、up 的梯度", "专家输入，以及 g、u 或重算结果", "计入分子"],
            ["重算 g、u", "若前向丢掉，先重做 gate、up", "专家输入", "不进分子，只进分母"],
            ["Dispatch 反向", "把输入梯度送回 token 所在卡", "路由编号", "通信，只进分母"],
            ["Attention 反向", "投影和注意力的输入梯度、权重梯度", "Q、KV、注意力结果", "计入分子"],
            ["传到上一层", "本层输入梯度成为上一层输出梯度", "无", "计算量小，计入分子"],
        ],
        [2.05, 4.15, 3.70, 2.60],
        12,
    )
    judgment(s3, "后向判断", "后向矩阵乘进入分子，而且通常比前向更长。重算和反向通信只进入分母。")

    s4 = prs.slides.add_slide(blank)
    chrome(s4, 4, [("一层训练把前向和后向接成闭环，", INK), ("后向沿前向原路往回算", RED)], foot)
    section(s4, 0.42, 0.76, "前向往前走，后向往回走")
    text(s4, 0.42, 1.18, 0.70, 0.50, "前向", 12, True, TEAL, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s4, 0.42, 2.28, 0.70, 0.50, "后向", 12, True, RED, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    cols = [
        ("层输入", "输入梯度", NAVY, NAVY),
        ("Attention", "Attention\n反向", TEAL, TEAL),
        ("路由", "路由回传", TEAL, TEAL),
        ("Dispatch", "Dispatch\n反向", RED, RED),
        ("专家 FFN", "专家反向", TEAL, TEAL),
        ("Combine", "Combine\n反向", RED, RED),
        ("层输出", "输出梯度", NAVY, NAVY),
    ]
    width = 1.38
    gap = 0.28
    total = len(cols) * width + (len(cols) - 1) * gap
    x0 = 1.18
    for i, (fwd, bwd, fwd_color, bwd_color) in enumerate(cols):
        x = x0 + i * (width + gap)
        rect(s4, x, 1.12, width, 0.58, fwd_color)
        text(s4, x + 0.03, 1.16, width - 0.06, 0.50, fwd, 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        rect(s4, x, 2.24, width, 0.58, bwd_color)
        text(s4, x + 0.03, 2.28, width - 0.06, 0.50, bwd, 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < len(cols) - 1:
            arrow(s4, x + width + 0.01, 1.34)
            arrow_left(s4, x + width + 0.01, 2.46)
    last_x = x0 + (len(cols) - 1) * (width + gap)
    arrow_down(s4, last_x + width / 2 - 0.07, 1.78)
    text(s4, last_x - 0.72, 1.76, 0.64, 0.26, "损失", 11, True, MUTED, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)

    rect(s4, 1.18, 2.96, 0.22, 0.16, TEAL)
    text(s4, 1.46, 2.92, 2.40, 0.24, "计入分子", 11, False, INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s4, 3.90, 2.96, 0.22, 0.16, RED)
    text(s4, 4.18, 2.92, 2.80, 0.24, "通信，只进分母", 11, False, INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s4, 7.10, 2.96, 0.22, 0.16, NAVY)
    text(s4, 7.38, 2.92, 3.20, 0.24, "一层的入口和出口", 11, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    table(
        s4,
        0.42,
        3.26,
        12.50,
        2.92,
        [
            ["环节", "前向做什么", "交给后向", "后向做什么", "对 MFU"],
            ["Attention", "投影、打分、加权求和", "Q、KV、注意力结果", "算输入梯度和权重梯度", "前后都进分子"],
            ["路由", "为每个 token 选专家", "专家编号和权重", "按同一路由回传梯度", "计算小，进分子"],
            ["Dispatch", "把 token 送到专家卡", "路由编号", "把输入梯度送回", "通信，只进分母"],
            ["专家 FFN", "gate、up、激活、down", "输入；g、u 或重算", "两份梯度；丢掉则先重算", "梯度进分子，重算只进分母"],
            ["Combine", "送回并加权合并", "路由权重、本层输出", "把输出梯度送回专家卡", "通信，只进分母"],
        ],
        [1.55, 2.70, 2.55, 3.15, 2.55],
        11,
    )
    judgment(s4, "闭环判断", "前向留下激活和路由，后向沿同一条路算梯度。矩阵乘和注意力进分子，通信和重算只拉长一步。")

    s5 = prs.slides.add_slide(blank)
    chrome(s5, 5, [("一次矩阵乘，训练要算三遍，", INK), ("MFU 的分子按这三遍计", RED)], foot)
    section(s5, 0.42, 0.80, "一个线性层 Y = X × W")
    table(
        s5,
        0.42,
        1.16,
        12.50,
        2.35,
        [
            ["阶段", "计算", "FLOP", "需要的输入"],
            ["前向", "Y = X × W", "2 × M × K × N", "X、W"],
            ["后向输入梯度", "dX = dY × W 的转置", "2 × M × K × N", "dY、W"],
            ["后向权重梯度", "dW = X 的转置 × dY", "2 × M × K × N", "X、dY"],
        ],
        [2.40, 3.50, 3.20, 3.40],
        13,
    )
    section(s5, 0.42, 3.68, "因此训练 FLOP 是前向的 3 倍")
    rect(s5, 0.42, 4.04, 12.50, 2.05, ZEBRA)
    text(
        s5,
        0.58,
        4.18,
        12.20,
        1.75,
        "前向一份 + 后向两份 = 3 × 前向 FLOP\n"
        "稠密层按 6 × 参数量 × token 数估算，因为一次乘法按 2 次浮点运算计。\n"
        "MoE 只统计本 token 激活的专家。注意力按实际执行的点积和加权求和计入。\n"
        "重算若发生，只重复前向那一份，不把这份额外计算加进分子。",
        15,
        False,
        INK,
    )
    judgment(s5, "计量判断", "分子是前向一份加后向两份。分母是做完这些计算、通信和等待所花的一步时间。")

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
