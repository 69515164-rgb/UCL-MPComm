#!/usr/bin/env python3
"""10T training recomputation steps, in the scale-across deck layout."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

OUT = Path(__file__).resolve().parent / "10t-recompute-steps.pptx"
FONT = "Microsoft YaHei"
INK = "181C23"
RED = "C7000B"
WHITE = "FFFFFF"
MUTED = "5C6570"
LINE = "D5DCE3"
ZEBRA = "F4F6F8"
PALE = "F8EEEE"

H, I, ACT, LAYERS = 7168, 3072, 7, 61


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def font(run, size, bold, color):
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
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        font(run, size, bold, color)
    return box


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def hline(slide, x, y, w):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.01))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(LINE)
    shape.line.fill.background()
    return shape


def set_cell(cell, value, size, bold, color, fill, align=PP_ALIGN.LEFT):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(70000)
    cell.margin_right = Emu(60000)
    cell.margin_top = Emu(28000)
    cell.margin_bottom = Emu(28000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        font(run, size, bold, color)


def table(slide, x, y, w, h, rows, widths, size=11):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(widths):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            header = r == 0
            set_cell(
                tbl.cell(r, c),
                value,
                size,
                header or c == 0,
                WHITE if header else INK,
                RED if header else (WHITE if r % 2 else ZEBRA),
            )
    return shape


def chrome(slide, page, title, section, foot):
    text(slide, 0.41, 0.12, 12.58, 0.58, title, 22, True, INK)
    rect(slide, 0.42, 0.78, 0.045, 0.20, RED)
    text(slide, 0.54, 0.74, 12.2, 0.28, section, 14, True, INK)
    text(slide, 0.40, 6.98, 0.40, 0.30, f"{page:02d}", 13, True, RED)
    text(slide, 0.92, 6.98, 11.8, 0.30, foot, 11, False, MUTED)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "10T 训练：重计算步骤、代价与卸载选择"
    blank = prs.slide_layouts[6]
    foot = "10T 沿用 V4-Pro 骨架：隐藏 7168，专家中间维 3072，每 token 激活 6 个路由专家加 1 个共享专家  ·  激活按 BF16"

    s1 = prs.slides.add_slide(blank)
    chrome(
        s1,
        1,
        "默认只重算归一化和残差，专家的 g、u 默认留下",
        "步骤、归属、默认是否重算、计算或存储代价    ·    代价按每 token、每层",
        foot,
    )
    table(
        s1,
        0.42,
        1.16,
        12.50,
        5.55,
        [
            ["步骤", "归属", "默认是否重算", "计算 / 存储代价"],
            ["层间隐藏状态", "共用", "重算", "存 14,336 B；重算约 2.5 FLOP/B"],
            ["mHC 四路残差", "共用", "重算", "存 57,344 B；Sinkhorn 计算量小"],
            ["注意力前 RMSNorm 输入", "Attention", "重算", "存 14,336 B；重算约 2.5 FLOP/B"],
            ["MoE 前 RMSNorm 输入", "FFN", "重算", "存 14,336 B；重算约 2.5 FLOP/B"],
            ["Q、KV、O 投影输出", "Attention", "不重算", "Q 存 131,072 B/token/层；重算是矩阵乘"],
            ["压缩 KV 与 indexer key", "Attention", "不重算", "CSA：KV 256 B，indexer key 64 B"],
            ["TopK 索引与 LSE", "Attention", "不重算", "索引 4,096 B，LSE 512 B"],
            ["专家 g、u", "FFN", "默认不重算", "存 86,016 B；重算 6.166 亿 FLOP"],
            ["专家 h", "FFN", "可由 g、u 重算", "存 43,008 B；由 g、u 逐元素得到"],
        ],
        [3.15, 1.45, 1.85, 6.05],
        12,
    )

    s2 = prs.slides.add_slide(blank)
    chrome(
        s2,
        2,
        "g、u 每保存 1 字节，可避免 7,168 次浮点运算",
        "存储公式和重算公式，按每 token、每层",
        foot,
    )
    rect(s2, 0.42, 1.16, 6.15, 3.85, ZEBRA)
    text(s2, 0.58, 1.28, 5.85, 0.30, "存储", 15, True, RED)
    text(
        s2,
        0.58,
        1.68,
        5.85,
        3.15,
        "隐藏状态 = 7168 × 2 = 14,336 B\n"
        "mHC 残差 = 4 × 7168 × 2 = 57,344 B\n"
        "单个专家的 g 或 u = 3072 × 2 = 6,144 B\n"
        "7 个专家的 g + u = 7 × 12,288 = 86,016 B\n"
        "7 个专家的 h = 7 × 6,144 = 43,008 B\n"
        "Q = 128 × 512 × 2 = 131,072 B\n"
        "CSA 压缩 KV = 512 × 2 / 4 = 256 B\n"
        "indexer key = 128 × 2 / 4 = 64 B\n"
        "TopK 索引 = 1024 × 4 = 4,096 B",
        15,
        False,
        INK,
    )
    rect(s2, 6.78, 1.16, 6.14, 3.85, PALE)
    text(s2, 6.94, 1.28, 5.82, 0.30, "重算", 15, True, RED)
    text(
        s2,
        6.94,
        1.68,
        5.82,
        3.15,
        "一次矩阵乘 = 2 × 7168 × 3072\n"
        "重算 g、u = 4 × 7168 × 3072\n"
        "            = 88,080,384 FLOP/专家\n"
        "7 个专家 = 616,562,688 FLOP\n"
        "\n"
        "每字节避免的计算\n"
        "= 88,080,384 / 12,288\n"
        "= 7,168 FLOP/B\n"
        "\n"
        "RMSNorm 约 5 × 7168 次运算，\n"
        "每字节约 2.5 FLOP，所以默认重算。",
        15,
        False,
        INK,
    )
    text(
        s2,
        0.42,
        5.20,
        12.5,
        0.85,
        "以上都是每 token、每层。61 层要再乘 61。一个流水段只有 2 层或 3 层，段内同时留下的激活按该段层数计。\n"
        "g、u 按 BF16。若只保存 h，反向仍要重算 g、u，因为 SiLU 的梯度依赖 g 和 u。",
        13,
        False,
        MUTED,
    )

    s3 = prs.slides.add_slide(blank)
    chrome(
        s3,
        3,
        "HBM 放得下就留下；放不下时，往返短于重算才卸载",
        "重算和卸载的选择依据",
        foot,
    )
    table(
        s3,
        0.42,
        1.16,
        12.50,
        2.35,
        [
            ["判断顺序", "条件", "选择"],
            ["1  容量", "本段激活放得进 HBM", "留在 HBM，不重算也不卸载"],
            ["2  时间", "放不下，且 2 × 字节 / 带宽 < 重算 FLOP / 算力", "卸载"],
            ["3  时间", "放不下，且往返时间不短于重算时间", "重算"],
            ["4  重叠", "往返能被同段计算盖住", "卸载，不增加一步时间"],
        ],
        [2.20, 6.70, 3.60],
        13,
    )
    text(s3, 0.42, 3.68, 12.5, 0.30, "代入 10T 的 g、u", 15, True, RED)
    text(
        s3,
        0.42,
        4.08,
        12.5,
        2.55,
        "重算时间 = 616,562,688 / 有效算力\n"
        "卸载时间 = 2 × 86,016 / 卸载带宽\n"
        "两者相等时，带宽 / 算力 = 2 / 7,168\n"
        "\n"
        "隐藏状态、RMSNorm、mHC：每字节约 2.5 FLOP，重算优于卸载。\n"
        "g、u：每字节 7,168 FLOP。带宽不够、又盖不住往返时，重算更短。\n"
        "一个流水段只有 2 层或 3 层，比较的是这一段的激活，不是全部 61 层。\n"
        "\n"
        "判断用的是这一段放不下的那部分字节，不是全部激活。已经放进 HBM 的部分不进入上面的比较。",
        14,
        False,
        INK,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
