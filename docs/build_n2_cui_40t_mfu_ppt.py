#!/usr/bin/env python3
"""Editable four-slide deck: absolute MFU for the N+2(cui) 40T case."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "N+2 CUI 40T绝对MFU.pptx"
W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = "F7F5F1"
INK = "1C2430"
MUTED = "5E6872"
WHITE = "FFFFFF"
BLACK = "142033"
BLUE = "1F4E79"
GREEN = "1F7A4D"
GOLD = "8A6A12"
RED = "A33B32"
LINE = "DDD6CC"
BLUE_SOFT = "E8F0F8"
GREEN_SOFT = "E5F4EC"
GOLD_SOFT = "FBF3D8"
RED_SOFT = "F8E8E4"


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16))


def style_run(run, size: float, color: str, bold: bool = False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def text(slide, x, y, w, h, value, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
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
        style_run(run, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.08
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape


def set_cell(cell, value, size=11, bold=False, color=INK, fill=None, align=PP_ALIGN.LEFT):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    if fill:
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(fill)
    else:
        cell.fill.background()
    p = cell.text_frame.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = str(value)
    style_run(run, size, color, bold)
    for margin in ("margin_left", "margin_right"):
        setattr(cell, margin, Emu(80000))


def table(slide, x, y, w, h, rows, col_w, header=True):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(col_w):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            set_cell(
                tbl.cell(r, c), value, 11, r == 0 and header, WHITE if r == 0 and header else INK,
                BLUE if r == 0 and header else (WHITE if r % 2 else "F3F6F8"),
            )
    return shape


def blank(prs, page, title, subtitle):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = rgb(GREEN)
    bar.line.fill.background()
    text(slide, 0.38, 0.18, 11.4, 0.38, title, 24, BLACK, True)
    text(slide, 0.40, 0.58, 11.2, 0.28, subtitle, 13, MUTED)
    text(slide, 12.15, 0.22, 0.8, 0.28, f"{page}/4", 12, MUTED, align=PP_ALIGN.RIGHT)
    return slide


def color_pie(chart, colors):
    series = chart.series[0]
    for index, color in enumerate(colors):
        point = series.points[index]
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = rgb(color)
        solid = point.format.fill._xPr.solidFill
        srgb = solid.srgbClr
        alpha = srgb.makeelement(qn("a:alpha"), {"val": "100000"})
        srgb.append(alpha)


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "N+2 CUI 40T 绝对MFU"
    prs.core_properties.author = "Cursor"

    slide = blank(prs, 1, "40T 训练：模型、切分和 N+2(cui)", "按绝对 MFU 最高选定精度、优化器和并行。分母是 MXFP8 标称 13.82 PFLOP/s。")
    table(slide, 0.32, 1.05, 6.35, 2.55, [
        ["模型", "取值"],
        ["隐藏维 / 层数", "12288 / 64"],
        ["路由专家 / 激活专家", "4096 / 74"],
        ["专家中间维", "4096"],
        ["激活参数", "800B，已含 indexer 参数"],
        ["输入", "8,388,608 token"],
        ["注意力", "31 层 CSA + 33 层 HCA"],
    ], [2.15, 4.20])
    table(slide, 6.85, 1.05, 6.15, 2.55, [
        ["放置", "MFU 最优"],
        ["EP / PP / DP", "4096 / 1 / 256"],
        ["一张卡", "每层 1 个专家，共 64 个"],
        ["一条序列", "分到 4096 张卡，每卡 2048 token"],
        ["精度", "核心矩阵乘和 indexer 用 MXFP8"],
        ["BF16 锚点", "LM-Head、Norm，以及 g、u"],
        ["优化器", "大参数用 Muon，主权重 FP32"],
    ], [1.70, 4.45])
    table(slide, 0.32, 3.78, 12.68, 2.15, [
        ["基础设施", "标称", "效率", "仿真使用"],
        ["MXFP8 算力", "13.82 PFLOP/s", "70%", "9.674 PFLOP/s"],
        ["HBM", "384 GB，38.4 TB/s", "带宽 80%", "384 GB，30.72 TB/s"],
        ["总线 / 参数面 / H2D", "3.6 TB/s，1.6 Tb/s，1.6 Tb/s", "80%，50%，线速", "2.88 TB/s，100 GB/s，200 GB/s"],
        ["在网缓存", "14.59 / 29.18 TB", "可用 70%", "10.2 / 20.4 TB，每卡约 10 / 20 GB"],
    ], [2.35, 3.55, 2.55, 4.23])
    text(slide, 0.38, 6.15, 12.5, 1.05, "通信和计算同时访问 HBM 时，30.72 TB/s 对半分，每类 15.36 TB/s。\n最优放置下专家 GEMM 仍然由算力决定，不由对半后的 HBM 带宽决定。indexer 反向按全部压缩块回传。", 14, MUTED)

    slide = blank(prs, 2, "基线：激活放进 HBM，绝对 MFU 70%", "一步 1.693 秒。EP 和梯度同步都落在计算窗口里面。")
    data = CategoryChartData()
    data.categories = ["线性层 1.017 秒", "indexer 点积 0.676 秒"]
    data.add_series("关键路径", (1.017, 0.676))
    chart = slide.shapes.add_chart(XL_CHART_TYPE.PIE, Inches(0.25), Inches(1.05), Inches(6.5), Inches(5.3), data).chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.name = FONT
    chart.legend.font.size = Pt(12)
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.font.name = FONT
    plot.data_labels.font.size = Pt(12)
    plot.data_labels.font.bold = True
    plot.data_labels.position = XL_LABEL_POSITION.BEST_FIT
    color_pie(chart, ["1F4E79", "2E8B57"])
    rect(slide, 6.85, 1.15, 6.05, 1.15, BLUE)
    text(slide, 7.05, 1.28, 5.7, 0.35, "绝对 MFU  70.0%", 26, WHITE, True)
    text(slide, 7.05, 1.72, 5.7, 0.40, "计算窗口 1.693 秒，没有暴露等待", 14, WHITE)
    rect(slide, 6.85, 2.50, 6.05, 3.55, WHITE, LINE)
    text(slide, 7.05, 2.66, 5.7, 0.30, "被计算盖住的部分", 15, BLUE, True)
    text(slide, 7.05, 3.08, 5.7, 2.75, "EP dispatch 和 combine：0.165 秒\n跨 256 个副本的梯度同步：0.385 秒\n重计算：0 秒\n流水线空泡：0 秒\n\n每卡激活 169 GB，HBM 预算 335 GB。\n因此基线不需要卸载，也不需要重算 g、u。", 15)

    slide = blank(prs, 3, "H2D 卸载：用单独链路换掉专家重算", "只在激活超出 HBM 时改变 MFU。最优放置本身没有溢出。")
    rect(slide, 0.32, 1.05, 12.68, 1.55, WHITE, LINE)
    text(slide, 0.50, 1.18, 12.3, 0.30, "原理", 15, BLUE, True)
    text(slide, 0.50, 1.52, 12.3, 0.90, "前向把本卡放不下的 g、u 写到主机，反向使用前再读回。H2D 是每卡 200 GB/s 的独立链路，不占用 2.88 TB/s 总线。\n往返时间短于该步计算时间时，重算时间从关键路径消失，绝对 MFU 回到该精度的 70% 上限。", 15)
    table(slide, 0.32, 2.85, 12.68, 2.35, [
        ["放置", "溢出", "处理", "一步", "绝对 MFU"],
        ["EP=4096，最优", "0 GB/卡", "保持在 HBM", "1.693 秒", "70.0%"],
        ["EP=1024，单超节点", "428 GB/卡", "重算 67% 的 g、u", "7.586 秒", "62.5%"],
        ["EP=1024，单超节点", "428 GB/卡", "H2D 往返 4.28 秒", "6.771 秒", "70.0%"],
    ], [2.55, 1.70, 3.15, 2.55, 2.73])
    text(slide, 0.38, 5.45, 12.5, 1.55, "单超节点的计算窗口是 6.771 秒，H2D 往返 4.28 秒可以完全重叠。绝对 MFU 从 62.5% 升到 70.0%，增加 7.5 个百分点。\n有效 H2D 若降到 159 GB/s 以下，往返就会长于计算加重算，MFU 不再高于直接重算。最优的 EP=4096 没有溢出，H2D 不改变 70.0%。", 15, MUTED)

    slide = blank(prs, 4, "在网缓存：只能收下很小一块重算", "缓存每卡约 10 GB 或 20 GB。单超节点溢出是 428 GB/卡。")
    rect(slide, 0.32, 1.05, 12.68, 1.45, WHITE, LINE)
    text(slide, 0.50, 1.18, 12.3, 0.28, "原理", 15, BLUE, True)
    text(slide, 0.50, 1.50, 12.3, 0.82, "把最值得留下的激活放到 scale-up 交换机的 HBM，反向时按总线有效带宽 2.88 TB/s 读回。\n它和 H2D 一样用存储换重算，但容量只有溢出量的约 2% 到 5%，所以大部分 g、u 仍要重算。", 15)
    table(slide, 0.32, 2.70, 12.68, 2.35, [
        ["方案", "缓存收走", "仍重算", "一步", "绝对 MFU"],
        ["EP=4096，最优", "0", "0", "1.693 秒", "70.0%"],
        ["EP=1024，重算基线", "0", "67.3% 的 g、u", "7.586 秒", "62.5%"],
        ["EP=1024，96 GB 档", "10.2 GB/卡", "65.7% 的 g、u", "7.567 秒", "62.6%"],
        ["EP=1024，192 GB 档", "20.4 GB/卡", "64.1% 的 g、u", "7.547 秒", "62.8%"],
    ], [3.15, 2.15, 2.55, 2.35, 2.48])
    text(slide, 0.38, 5.25, 12.5, 1.75, "96 GB 档把单超节点绝对 MFU 从 62.5% 抬到 62.6%，192 GB 档抬到 62.8%。增加不到 0.4 个百分点。\n索引、压缩 KV 和 LSE 合计约 1.4 GB/卡，缓存和本卡都放得下；真正决定 MFU 的是 428 GB/卡的 g、u。最优放置把每卡激活降到 169 GB 后，缓存不再提供额外 MFU。", 15, MUTED)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
