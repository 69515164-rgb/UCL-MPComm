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


def flow(slide, items, y, width=1.46, gap=0.30, height=0.72, size=11, left=False):
    n = len(items)
    total = n * width + (n - 1) * gap
    x0 = 0.42 + (12.50 - total) / 2
    for i, (label, color) in enumerate(items):
        x = x0 + i * (width + gap)
        rect(slide, x, y, width, height, color)
        text(
            slide,
            x + 0.03,
            y + 0.04,
            width - 0.06,
            height - 0.08,
            label,
            size,
            True,
            WHITE,
            PP_ALIGN.CENTER,
            MSO_ANCHOR.MIDDLE,
        )
        if i < n - 1:
            if left:
                arrow_left(slide, x + width + (gap - 0.26) / 2, y + height / 2 - 0.07)
            else:
                arrow(slide, x + width + (gap - 0.26) / 2, y + height / 2 - 0.07)
    return x0, width, gap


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
        "一步时间 = 前向 + 后向 + 梯度同步 + 裁剪 + AdamW + 露出的通信 + 重算 + 空泡",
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
            ["前向矩阵乘、注意力、LM Head", "是", "是", "模型必须做的计算"],
            ["后向输入梯度、权重梯度", "是", "是", "训练必须做的计算"],
            ["重算", "否", "是", "同一段前向又做一遍，模型 FLOP 不增加"],
            ["梯度同步、Dispatch、Combine", "否", "是", "搬运不产生模型 FLOP"],
            ["裁剪、AdamW、空泡", "否", "是", "更新参数或等待，不增加模型 FLOP"],
        ],
        [3.30, 1.40, 1.40, 6.40],
        12,
    )
    judgment(s1, "口径判断", "前向和后向的有效计算决定分子。重算、通信和等待只拉长一步，从而降低 MFU。")

    s2 = prs.slides.add_slide(blank)
    chrome(s2, 2, [("前向从数据 Batch 算到 Loss，", INK), ("每一步都标出产生的激活", RED)], foot)
    section(s2, 0.42, 0.74, "前向主流程，以及各步产生的激活")
    x0, width, gap = flow(
        s2,
        [
            ("数据 Batch", NAVY),
            ("Embedding", NAVY),
            ("Attention", TEAL),
            ("MoE", TEAL),
            ("LM Head", TEAL),
            ("Loss", NAVY),
        ],
        1.02,
        width=1.72,
        gap=0.34,
        height=0.50,
        size=13,
    )
    produced = [
        "输入 token 编号",
        "产生隐状态 X",
        "产生 Q、K、V\n和注意力输出",
        "产生 g、u、h\n和本层输出",
        "产生 logits",
        "产生标量 Loss",
    ]
    for i, label in enumerate(produced):
        x = x0 + i * (width + gap)
        rect(s2, x, 1.58, width, 0.50, ZEBRA)
        text(s2, x + 0.04, 1.60, width - 0.08, 0.46, label, 10, False, INK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    section(s2, 0.42, 2.22, "一层内部：激活在哪一步产生。Attention 和 MoE 按层重复")
    rect(s2, 0.42, 2.52, 6.10, 1.28, TEAL_BG)
    text(s2, 0.54, 2.58, 5.86, 0.24, "Attention", 13, True, TEAL)
    text(
        s2,
        0.54,
        2.84,
        5.86,
        0.88,
        "QKV 投影 → 产生 Q、K、V\n打分 → 产生注意力分数\n加权求和 → 产生注意力结果\n输出投影和残差 → 产生进入 MoE 的隐状态",
        11,
        False,
        INK,
    )
    rect(s2, 6.72, 2.52, 6.20, 1.28, TEAL_BG)
    text(s2, 6.84, 2.58, 5.96, 0.24, "MoE", 13, True, TEAL)
    text(
        s2,
        6.84,
        2.84,
        5.96,
        0.88,
        "路由 → 产生专家编号和路由权重\nDispatch → 产生专家输入\ngate、up → 产生 g、u；激活 → 产生 h\ndown、Combine、残差 → 产生本层输出",
        11,
        False,
        INK,
    )

    table(
        s2,
        0.42,
        3.96,
        12.50,
        2.16,
        [
            ["步骤", "产生的激活", "内容", "对 MFU"],
            ["Embedding", "隐状态 X", "每个 token 的向量", "查表，计算量小"],
            ["Attention", "Q、K、V、注意力输出", "投影结果和加权后的上下文", "计入分子"],
            ["MoE", "路由、专家输入、g、u、h、本层输出", "h = SiLU(g) × u", "矩阵乘进分子，Dispatch/Combine 只进分母"],
            ["LM Head、Loss", "logits、标量 Loss", "词表分数，以及和标签的差距", "LM Head 计入分子"],
        ],
        [1.70, 3.50, 3.70, 3.60],
        11,
    )
    judgment(s2, "前向判断", "激活在 Embedding、Attention、MoE 和 LM Head 产生。矩阵乘和注意力进分子，Dispatch 和 Combine 只拉长分母。")

    s3 = prs.slides.add_slide(blank)
    chrome(s3, 3, [("后向从 Loss 回到 Embedding，", INK), ("再同步梯度并更新参数", RED)], foot)
    section(s3, 0.42, 0.76, "后向主流程")
    flow(
        s3,
        [
            ("Loss", NAVY),
            ("LM Head\n反向", TEAL),
            ("MoE 反向", TEAL),
            ("Attention\n反向", TEAL),
            ("Embedding\n梯度", NAVY),
        ],
        1.08,
        width=2.05,
        gap=0.40,
        height=0.64,
        size=13,
    )
    text(s3, 0.42, 1.80, 12.50, 0.26, "MoE 和 Attention 从最后一层往第一层回走。每个矩阵乘都要算输入梯度和权重梯度。", 12, False, MUTED)

    section(s3, 0.42, 2.12, "后向算完后的参数更新")
    flow(
        s3,
        [
            ("梯度同步", RED),
            ("梯度裁剪", NAVY),
            ("AdamW 更新", NAVY),
            ("下一 Step", NAVY),
        ],
        2.44,
        width=2.40,
        gap=0.46,
        height=0.56,
        size=13,
    )

    table(
        s3,
        0.42,
        3.20,
        12.50,
        2.92,
        [
            ["步骤", "算了什么", "需要前向留下什么", "对 MFU"],
            ["LM Head 反向", "logits 梯度和词表权重梯度", "隐状态、词表权重", "计入分子"],
            ["MoE 反向", "专家输入梯度和权重梯度；丢掉则先重算 g、u", "路由、专家输入、g、u", "梯度进分子，重算和反向通信只进分母"],
            ["Attention 反向", "投影和注意力的两份梯度", "Q、KV、注意力结果", "计入分子"],
            ["Embedding 梯度", "把梯度累加回被查到的向量", "token 编号", "计算量小"],
            ["梯度同步", "各卡梯度对齐", "本地梯度", "通信，只进分母"],
            ["裁剪和 AdamW", "限制梯度幅度，更新权重和优化器状态", "同步后的梯度", "不进模型 FLOP 分子"],
        ],
        [2.05, 4.55, 3.15, 2.75],
        11,
    )
    judgment(s3, "后向判断", "后向矩阵乘进入分子。重算、反向通信、梯度同步和 AdamW 只进入分母。")

    s4 = prs.slides.add_slide(blank)
    chrome(s4, 4, [("一步训练从 Batch 走到参数更新，", INK), ("前向、后向和更新接成一条链", RED)], foot)

    section(s4, 0.42, 0.70, "前向：数据 Batch → Embedding → Attention → MoE → LM Head → Loss")
    x0, width, gap = flow(
        s4,
        [
            ("数据 Batch", NAVY),
            ("Embedding", NAVY),
            ("Attention", TEAL),
            ("MoE", TEAL),
            ("LM Head", TEAL),
            ("Loss", NAVY),
        ],
        0.94,
        width=1.72,
        gap=0.34,
        height=0.40,
        size=12,
    )
    produced = [
        "输入 token 编号",
        "产生隐状态 X",
        "产生 Q、K、V\n和注意力输出",
        "产生 g、u、h\n和本层输出",
        "产生 logits",
        "产生标量 Loss",
    ]
    for i, label in enumerate(produced):
        x = x0 + i * (width + gap)
        rect(s4, x, 1.38, width, 0.46, ZEBRA)
        text(s4, x + 0.03, 1.39, width - 0.06, 0.44, label, 10, False, INK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    rect(s4, 0.42, 1.90, 6.10, 0.42, TEAL_BG)
    text(s4, 0.52, 1.92, 5.90, 0.38, "Attention 产生：Q、K、V；注意力分数和结果；进入 MoE 的隐状态", 10, False, INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s4, 6.72, 1.90, 6.20, 0.42, TEAL_BG)
    text(s4, 6.82, 1.92, 6.00, 0.38, "MoE 产生：路由；专家输入；g、u、h；本层输出", 10, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    section(s4, 0.42, 2.46, "后向：Loss 梯度进入后向，再回到 Embedding 梯度")
    flow(
        s4,
        [
            ("Loss", NAVY),
            ("LM Head 反向", TEAL),
            ("MoE 反向", TEAL),
            ("Attention 反向", TEAL),
            ("Embedding 梯度", NAVY),
        ],
        2.74,
        width=2.05,
        gap=0.40,
        height=0.40,
        size=12,
    )
    rect(s4, 0.42, 3.22, 6.10, 0.40, TEAL_BG)
    text(s4, 0.52, 3.24, 5.90, 0.36, "MoE 反向使用前向激活：路由、专家输入、g、u、h", 10, False, INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s4, 6.72, 3.22, 6.20, 0.40, TEAL_BG)
    text(s4, 6.82, 3.24, 6.00, 0.36, "Attention 反向使用前向激活：Q、K、V、注意力结果", 10, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    section(s4, 0.42, 3.76, "更新：各参数梯度算出后，同步、裁剪、AdamW，进入下一 Step")
    flow(
        s4,
        [
            ("梯度同步", RED),
            ("梯度裁剪", NAVY),
            ("AdamW 更新", NAVY),
            ("下一 Step", NAVY),
        ],
        4.04,
        width=2.40,
        gap=0.46,
        height=0.42,
        size=13,
    )

    rect(s4, 0.42, 4.62, 0.22, 0.16, TEAL)
    text(s4, 0.70, 4.58, 2.20, 0.24, "计入分子", 11, False, INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s4, 3.00, 4.62, 0.22, 0.16, RED)
    text(s4, 3.28, 4.58, 2.60, 0.24, "通信，只进分母", 11, False, INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s4, 6.00, 4.62, 0.22, 0.16, NAVY)
    text(s4, 6.28, 4.58, 5.40, 0.24, "数据、查表、损失、裁剪和参数更新", 11, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    table(
        s4,
        0.42,
        4.92,
        12.50,
        1.22,
        [
            ["阶段", "这一步做什么", "对 MFU"],
            ["前向和后向", "模型计算，后向每个矩阵乘算输入梯度和权重梯度", "矩阵乘、注意力、LM Head 进分子"],
            ["更新", "梯度同步、裁剪、AdamW，然后进入下一 Step", "同步、裁剪、AdamW 只进分母"],
        ],
        [1.70, 6.40, 4.40],
        11,
    )
    judgment(s4, "一步判断", "分子来自前向和后向的模型计算。通信、重算、裁剪和 AdamW 只拉长这一步。")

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
        "MoE 只统计本 token 激活的专家。注意力和 LM Head 按实际矩阵乘计入。\n"
        "重算、梯度同步、裁剪和 AdamW 不把额外计算加进分子。",
        15,
        False,
        INK,
    )
    judgment(s5, "计量判断", "分子是前向一份加后向两份。分母是做完计算、通信、更新和等待所花的一步时间。")

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
