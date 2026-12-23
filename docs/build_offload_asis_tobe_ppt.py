#!/usr/bin/env python3
"""Two Huawei-template slides: in-network CACHE value for activation and parameter offload."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "activation-param-offload-asis-tobe.pptx"
TEMPLATE = Path("/tmp/ott-template.pptx")
LOGO = Path("/tmp/huawei-logo.png")
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, GOLD_BG, BLUE_BG, RED_BG = "E7F4F3", "F8F1E4", "E8EEF5", "FDECEC"
PANEL, SOFT = "F7F8FA", "EEF2F6"


def rgb(value):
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


def text(slide, x, y, w, h, value, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)
    return box


def rich(slide, x, y, w, h, parts, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    p = frame.paragraphs[0]
    p.alignment = align
    for value, size, bold, color in parts:
        run = p.add_run()
        run.text = value
        set_font(run, size, bold, color)
    return box


def rect(slide, x, y, w, h, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(0.75)
    return shape


def rrect(slide, x, y, w, h, fill, line=NAVY):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(1.0)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(18000))
    return shape


def label(shape, value, size, bold, color):
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def box(slide, x, y, w, h, value, fill, line, size=11, bold=True, color=None):
    shape = rrect(slide, x, y, w, h, fill, line)
    label(shape, value, size, bold, color or line)
    return shape


def vline(slide, x, y, h, color, thick=1.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.025), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def hline(slide, x, y, w, color, thick=1.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.025))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def arrow_down(slide, x, y, color=RED):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(0.16), Inches(0.20))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def arrow_right(slide, x, y, color=RED):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(0.22), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def arrow_left(slide, x, y, color=RED):
    shape = slide.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(x), Inches(y), Inches(0.22), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def clear_slides(prs):
    sld_id_lst = prs.slides._sldIdLst
    for sld_id in list(sld_id_lst):
        r_id = sld_id.get(qn("r:id"))
        prs.part.drop_rel(r_id)
        sld_id_lst.remove(sld_id)


def hide_placeholders(slide):
    for shape in slide.placeholders:
        if shape.has_text_frame:
            shape.text_frame.clear()


def chrome(slide, page, title_left, title_red, foot):
    hide_placeholders(slide)
    rich(
        slide, 0.38, 0.16, 12.5, 0.42,
        [(title_left, 22, True, INK), (title_red, 22, True, RED)],
        anchor=MSO_ANCHOR.MIDDLE,
    )
    rect(slide, 0.38, 0.62, 0.86, 0.045, RED)
    rect(slide, 0.38, 6.92, 12.55, 0.012, LINE)
    text(slide, 0.38, 7.02, 0.42, 0.28, f"{page:02d}", 12, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.84, 7.02, 9.6, 0.28, foot, 11, False, MUTED, anchor=MSO_ANCHOR.MIDDLE)


def section(slide, x, y, w, title):
    rect(slide, x, y + 0.04, 0.06, 0.20, RED)
    text(slide, x + 0.14, y, w, 0.28, title, 13, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def timing_row(slide, x, y, name, width, fill, caption, track=4.55):
    text(slide, x, y, 1.15, 0.22, name, 10, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, x + 1.18, y, track, 0.22, SOFT)
    bar = rrect(slide, x + 1.18, y, width, 0.22, fill, fill)
    label(bar, caption, 9, True, WHITE)


def judge(slide, value):
    rect(slide, 0.38, 6.42, 0.08, 0.40, RED)
    rect(slide, 0.46, 6.42, 12.47, 0.40, "F8F1F1")
    text(slide, 0.62, 6.42, 12.2, 0.40, value, 13, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def supernode_frame(slide, x, y, w, h, title):
    rect(slide, x, y, w, h, WHITE, LINE)
    text(slide, x + 0.08, y + 0.04, w - 0.16, 0.22, title, 10, True, MUTED)


def draw_npu(slide, x, y, caption="NPU\nHBM"):
    return box(slide, x, y, 0.92, 0.58, caption, TEAL_BG, TEAL, 10)


def gantt(slide, x, y, name, bars, track=10.55):
    text(slide, x, y, 1.20, 0.24, name, 11, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, x + 1.24, y, track, 0.24, SOFT)
    for offset, width, fill, caption in bars:
        bar = rrect(slide, x + 1.24 + offset, y, width, 0.24, fill, fill)
        label(bar, caption, 9, True, WHITE)


def slide_activation(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(
        s, 1,
        "激活卸载：全部重计算，换成 ",
        "在网 CACHE 以存代算",
        "在网 CACHE 价值    ·    激活以存代算    ·    基线为全部重计算    ·    可编辑",
    )

    # AS IS: full recompute, forward then backward.
    section(s, 0.38, 0.72, 12.4, "AS IS    全部重计算")
    rect(s, 0.38, 1.04, 12.55, 1.42, PANEL)
    gantt(s, 0.52, 1.16, "前向", [(0.00, 2.64, TEAL, "前向计算  3.15 s")])
    gantt(s, 0.52, 1.48, "反向", [
        (2.72, 2.64, RED, "重计算  3.15 s"),
        (5.44, 5.05, TEAL, "反向计算  6.31 s"),
    ])
    text(
        s, 0.52, 1.82, 12.20, 0.50,
        "前向算完即丢弃激活，只留残差。反向按层先重算前向，再求梯度。重计算与前向同量，一步多出 3.15 s。基线 MFU 27.6%。",
        12, False, INK,
    )

    # TO BE: keep activations, reload inside the backward window.
    section(s, 0.38, 2.56, 12.4, "TO BE    前向卸载，反向取回，不再重计算")
    rect(s, 0.38, 2.88, 12.55, 1.58, PANEL)
    gantt(s, 0.52, 3.00, "前向", [(0.00, 2.64, TEAL, "前向计算  3.15 s")])
    gantt(s, 0.52, 3.30, "卸载", [(1.20, 1.44, GOLD, "写入 L1.5")])
    gantt(s, 0.52, 3.60, "取回", [(2.72, 1.55, TEAL, "CACHE 取回")])
    gantt(s, 0.52, 3.90, "反向", [(2.72, 5.05, TEAL, "反向计算  6.31 s")])
    text(
        s, 0.52, 4.20, 12.20, 0.20,
        "卸载与后续前向重叠，取回与上一层反向重叠。反向只做求导，不再重计算。",
        12, False, INK,
    )

    # Movement under the TO BE timing: forward offload and backward reload.
    section(s, 0.38, 4.56, 7.4, "搬移    前向卸载，反向取回")
    rect(s, 0.38, 4.88, 8.05, 1.44, PANEL)
    text(s, 0.52, 4.96, 1.30, 0.28, "前向卸载", 11, True, GOLD, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 1.85, 4.94, 1.55, 0.50, "NPU 卡\nHBM", TEAL_BG, TEAL, 10)
    arrow_right(s, 3.48, 5.10, GOLD)
    box(s, 3.78, 4.94, 1.85, 0.50, "Scale-up\n在网 CACHE", BLUE_BG, NAVY, 10)
    arrow_right(s, 5.71, 5.10, GOLD)
    box(s, 6.01, 4.94, 1.55, 0.50, "L1.5\nDDR 池", GOLD_BG, GOLD, 10)
    text(s, 0.52, 5.54, 1.30, 0.28, "反向取回", 11, True, TEAL, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 1.85, 5.52, 1.55, 0.50, "L1.5\nDDR 池", GOLD_BG, GOLD, 10)
    arrow_right(s, 3.48, 5.68, TEAL)
    box(s, 3.78, 5.52, 1.85, 0.50, "Scale-up\n在网 CACHE", BLUE_BG, NAVY, 10)
    arrow_right(s, 5.71, 5.68, TEAL)
    box(s, 6.01, 5.52, 1.55, 0.50, "NPU 卡\nHBM", TEAL_BG, TEAL, 10)

    rect(s, 8.58, 4.88, 4.35, 1.44, PANEL)
    text(s, 8.74, 4.96, 4.05, 1.28,
         "Scale-up 交换机上的在网 CACHE 提供 3200 GB/s。\n"
         "HCA 分数峰值 1186 GB/s，取回落在反向窗口内。\n"
         "HBM 只保留当前窗口和取回缓冲，冷激活留在 L1.5。",
         12, False, INK)

    judge(s, "在网 CACHE 的价值：以存代算。基线全部重计算 MFU 27.6%，激活经 CACHE 取回后提到 34.6%。")


def slide_parameter(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(
        s, 2,
        "参数卸载：在网 CACHE 让 AllGather ",
        "留在超节点内",
        "在网 CACHE 价值    ·    参数以存代传    ·    EP=512    ·    可编辑",
    )
    section(s, 0.38, 0.74, 6.0, "AS IS    AG 穿过 Scale-out，前向反向盖不住")
    section(s, 6.90, 0.74, 6.0, "TO BE    AG 走 Scale-up CACHE，计算可以盖住")

    # AS IS network: two supernodes + scale-out
    rect(s, 0.38, 1.10, 6.20, 3.18, PANEL)
    box(s, 1.45, 1.20, 4.00, 0.42, "Scale-out 交换机    参数面 160 GB/s", GOLD_BG, GOLD, 11)
    vline(s, 1.90, 1.62, 0.28, GOLD)
    vline(s, 4.95, 1.62, 0.28, GOLD)
    supernode_frame(s, 0.54, 1.92, 2.80, 2.18, "本超节点")
    supernode_frame(s, 3.52, 1.92, 2.86, 2.18, "其他超节点")
    box(s, 0.72, 2.22, 2.44, 0.46, "Scale-up 交换机", SOFT, MUTED, 11, True, MUTED)
    box(s, 3.72, 2.22, 2.46, 0.46, "Scale-up 交换机", GOLD_BG, GOLD, 11)
    vline(s, 1.84, 2.68, 0.14, TEAL)
    vline(s, 4.90, 2.68, 0.14, GOLD)
    draw_npu(s, 1.40, 2.82, "NPU\n等权重")
    box(s, 4.20, 2.82, 1.50, 0.58, "参数分片", GOLD_BG, GOLD, 11)
    arrow_left(s, 3.22, 2.36, GOLD)
    text(s, 2.95, 3.48, 1.10, 0.40, "← AG", 12, True, GOLD, PP_ALIGN.CENTER)
    text(s, 0.64, 3.48, 2.55, 0.42, "权重从其他超节点汇聚回来", 10, True, GOLD, PP_ALIGN.CENTER)

    # TO BE network
    rect(s, 6.90, 1.10, 6.05, 3.18, PANEL)
    box(s, 8.40, 1.20, 3.00, 0.40, "Scale-out 交换机    本路径不经过", SOFT, MUTED, 10, True, MUTED)
    supernode_frame(s, 7.06, 1.70, 5.72, 2.40, "超节点    完整层权重留在本域")
    box(s, 7.24, 2.10, 1.55, 0.70, "L1.5\nDDR 池", GOLD_BG, GOLD, 11)
    arrow_right(s, 8.86, 2.36, TEAL)
    box(s, 9.14, 2.04, 1.78, 0.82, "Scale-up\n在网 CACHE", BLUE_BG, NAVY, 11)
    arrow_right(s, 11.00, 2.36, TEAL)
    box(s, 11.28, 2.10, 1.28, 0.70, "NPU 卡\nHBM", TEAL_BG, TEAL, 11)
    text(s, 7.24, 3.00, 5.30, 0.42, "参数先放在 L1.5，再进入 CACHE，最后到本卡 HBM。", 11, False, INK)
    text(s, 7.24, 3.42, 5.30, 0.42, "AG 走 3200 GB/s，MoE 汇聚从 18.7 ms 降到 0.9 ms。", 11, True, TEAL)

    # Timing
    section(s, 0.38, 4.40, 6.0, "时序    跨超节点 AG 盖不住")
    section(s, 6.90, 4.40, 6.0, "时序    本地 AG 被计算盖住")
    timing_row(s, 0.38, 4.74, "前向计算", 1.20, TEAL, "1.4 ms", track=4.55)
    timing_row(s, 0.38, 5.02, "跨超 AG", 4.55, GOLD, "18.7 ms，盖不住", track=4.55)
    timing_row(s, 0.38, 5.30, "反向计算", 2.20, TEAL, "43.6 ms", track=4.55)
    timing_row(s, 0.38, 5.58, "AG+同步", 4.55, GOLD, "105.6 ms，盖不住", track=4.55)
    timing_row(s, 6.90, 4.74, "前向计算", 3.10, TEAL, "attention 窗口", track=4.55)
    timing_row(s, 6.90, 5.02, "本地 AG", 1.15, TEAL, "0.9 ms", track=4.55)
    timing_row(s, 6.90, 5.30, "反向计算", 3.10, TEAL, "反向窗口", track=4.55)
    timing_row(s, 6.90, 5.58, "本地 AG", 1.15, TEAL, "0.9 ms", track=4.55)

    judge(s, "在网 CACHE 的价值：以存代传。参数不再反复穿越 Scale-out，前向和反向计算都可以盖住 AG。MFU 从 34.6% 提到 38.0%。")


def build():
    if not TEMPLATE.exists():
        raise SystemExit(f"missing Huawei template: {TEMPLATE}")
    prs = Presentation(str(TEMPLATE))
    clear_slides(prs)
    slide_activation(prs)
    slide_parameter(prs)
    prs.save(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    build()
