#!/usr/bin/env python3
"""10T recomputation deck, laid out like ott-scale-across-v3-full."""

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
OUT = ROOT / "10t-recompute-steps.pptx"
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
    frame.word_wrap = False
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


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(60000)
    cell.margin_right = Emu(50000)
    cell.margin_top = Emu(24000)
    cell.margin_bottom = Emu(24000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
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


def chrome(slide, page, title_parts, foot):
    rich_title(slide, title_parts)
    text(slide, 0.40, 6.97, 0.36, 0.30, f"{page:02d}", 13, True, RED)
    rect(slide, 0.78, 7.08, 0.01, 0.16, LINE)
    text(slide, 0.92, 6.97, 10.4, 0.30, foot, 11, False, MUTED)
    slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.92), Inches(1.05), Inches(0.24))


def section(slide, x, y, title):
    rect(slide, x, y, 0.045, 0.20, RED)
    text(slide, x + 0.12, y - 0.04, 6.2, 0.28, title, 14, True, INK)


def judgment(slide, label, sentence):
    rect(slide, 0.42, 6.28, 12.50, 0.52, PALE)
    rect(slide, 0.42, 6.28, 0.06, 0.52, RED)
    text(slide, 0.60, 6.38, 1.35, 0.32, label, 13, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 1.95, 6.38, 10.75, 0.32, sentence, 13, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "10T 训练：重计算步骤、代价与卸载选择"
    blank = prs.slide_layouts[6]
    foot = "10T 沿用 V4-Pro 骨架  |  激活按 BF16  |  代价按每 token、每层"

    s1 = prs.slides.add_slide(blank)
    chrome(
        s1,
        1,
        [("默认只重算归一化和残差，", INK), ("专家 g、u 默认留下", RED)],
        foot,
    )
    section(s1, 0.42, 0.82, "步骤、归属、默认是否重算、计算或存储代价")
    table(
        s1,
        0.42,
        1.18,
        12.50,
        4.95,
        [
            ["步骤", "归属", "默认是否重算", "计算 / 存储代价"],
            ["层间隐藏状态", "共用", "重算", "存储 14,336 B；重算约 2.5 FLOP/B"],
            ["mHC 四路残差", "共用", "重算", "存储 57,344 B；Sinkhorn 计算量小"],
            ["注意力前 RMSNorm 输入", "Attention", "重算", "存储 14,336 B；重算约 2.5 FLOP/B"],
            ["MoE 前 RMSNorm 输入", "FFN", "重算", "存储 14,336 B；重算约 2.5 FLOP/B"],
            ["Q、KV、O 投影输出", "Attention", "不重算", "Q 存储 131,072 B；重算是矩阵乘"],
            ["压缩 KV 与 indexer key", "Attention", "不重算", "CSA 的 KV 256 B，indexer key 64 B"],
            ["TopK 索引与 LSE", "Attention", "不重算", "索引 4,096 B，LSE 512 B"],
            ["专家 g、u", "FFN", "默认不重算", "存储 86,016 B；重算 6.166 亿 FLOP"],
            ["专家 h", "FFN", "可由 g、u 重算", "存储 43,008 B；由 g、u 逐元素得到"],
        ],
        [3.15, 1.45, 1.90, 6.00],
        12,
    )
    judgment(s1, "布局判断", "Attention 和 FFN 默认只重算入口归一化。会拉长一步的，是容量不够时重算专家 g、u。")

    s2 = prs.slides.add_slide(blank)
    chrome(
        s2,
        2,
        [("每保存 1 字节 g、u，可避免 ", INK), ("7,168 次浮点运算", RED)],
        foot,
    )
    section(s2, 0.42, 0.80, "符号")
    table(
        s2,
        0.42,
        1.12,
        12.50,
        1.28,
        [
            ["符号", "含义", "取值", "符号", "含义", "取值"],
            ["H", "隐藏维", "7168", "Nq", "查询头数", "128"],
            ["I", "专家中间维", "3072", "d", "注意力头维", "512"],
            ["K", "每 token 激活专家数", "7", "m", "CSA 压缩比", "4"],
            ["b", "BF16 每元素字节", "2", "c", "indexer 维度", "128"],
        ],
        [1.15, 2.55, 1.35, 1.15, 2.55, 1.35],
        11,
    )
    section(s2, 0.42, 2.54, "存储公式")
    table(
        s2,
        0.42,
        2.88,
        6.20,
        3.22,
        [
            ["对象", "公式", "结果"],
            ["隐藏状态", "S_hid = H × b", "14,336 B"],
            ["mHC 残差", "S_mhc = 4 × H × b", "57,344 B"],
            ["专家 g + u", "S_gu = K × 2 × I × b", "86,016 B"],
            ["专家 h", "S_act = K × I × b", "43,008 B"],
            ["查询 Q", "S_Q = Nq × d × b", "131,072 B"],
            ["CSA 压缩 KV", "S_kv = d × b / m", "256 B"],
            ["indexer key", "S_idx = c × b / m", "64 B"],
            ["TopK 索引", "S_top = 1024 × 4", "4,096 B"],
        ],
        [1.70, 2.85, 1.65],
        11,
    )
    rect(s2, 6.78, 2.52, 0.012, 3.58, LINE)
    section(s2, 7.02, 2.54, "重算公式")
    table(
        s2,
        7.02,
        2.88,
        5.90,
        3.22,
        [
            ["对象", "公式", "结果"],
            ["一次矩阵乘", "F_mm = 2 × H × I", "44,040,192"],
            ["重算一个专家的 g、u", "F_one = 2 × F_mm", "88,080,384"],
            ["重算 7 个专家", "F_gu = K × F_one", "616,562,688"],
            ["g、u 每字节", "ρ = F_gu / S_gu = H", "7,168 FLOP/B"],
            ["RMSNorm", "F_norm ≈ 5 × H", "35,840 FLOP"],
            ["RMSNorm 每字节", "ρ_norm = F_norm / S_hid", "约 2.5 FLOP/B"],
        ],
        [2.15, 2.35, 1.40],
        11,
    )
    judgment(s2, "公式判断", "ρ = H，因为 g、u 的字节数和重算 FLOP 都随 K、I 线性增长，相除后只剩隐藏维。")

    s3 = prs.slides.add_slide(blank)
    chrome(
        s3,
        3,
        [("放不下时，卸载带宽要高于 ", INK), ("2C / 7,168", RED)],
        foot,
    )
    section(s3, 0.42, 0.80, "判断公式")
    table(
        s3,
        0.42,
        1.14,
        7.35,
        2.55,
        [
            ["量", "公式", "含义"],
            ["重算时间", "T_re = F_re / C", "重算这些字节要多久"],
            ["卸载时间", "T_io = 2 × S / B", "写出再读回要多久"],
            ["卸载更优", "T_io < T_re", "往返短于重算"],
            ["带宽门槛", "B > 2 × S × C / F_re", "由上一行展开"],
            ["相对门槛", "B / C > 2 / ρ", "ρ = F_re / S"],
        ],
        [1.55, 3.15, 2.65],
        12,
    )
    rect(s3, 7.95, 0.82, 0.012, 2.90, LINE)
    section(s3, 8.18, 0.80, "符号")
    table(
        s3,
        8.18,
        1.14,
        4.74,
        2.55,
        [
            ["符号", "含义"],
            ["C", "重算有效算力，FLOP/s"],
            ["B", "卸载有效带宽，B/s"],
            ["S", "放不下的字节数"],
            ["F_re", "重算这些字节的 FLOP"],
            ["ρ", "每字节重算量，FLOP/B"],
        ],
        [1.15, 3.59],
        12,
    )
    section(s3, 0.42, 3.88, "代入两类张量")
    table(
        s3,
        0.42,
        4.22,
        12.50,
        1.88,
        [
            ["张量", "ρ", "卸载条件", "默认选择"],
            ["隐藏状态、RMSNorm、mHC", "约 2.5 FLOP/B", "B / C > 2 / 2.5，带宽门槛高", "重算"],
            ["专家 g、u", "7,168 FLOP/B", "B / C > 2 / 7,168", "带宽够或往返能重叠则卸载"],
        ],
        [3.40, 2.20, 4.15, 2.75],
        12,
    )
    judgment(s3, "选择判断", "先看本段 HBM 能否放下。放不下时，只比较放不下的字节。往返能被同段计算盖住，卸载不增加一步时间。")

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
