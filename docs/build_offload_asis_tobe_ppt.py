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


def slide_activation(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(
        s, 1,
        "激活卸载：在网 CACHE 用 ",
        "3200 GB/s 换掉重计算",
        "在网 CACHE 价值    ·    激活以存代算    ·    EP=512    ·    可编辑",
    )
    section(s, 0.38, 0.74, 6.0, "AS IS    主机 H2D，反向窗口盖不住")
    section(s, 6.90, 0.74, 6.0, "TO BE    L1.5 → Scale-up CACHE → HBM")

    # AS IS network
    rect(s, 0.38, 1.10, 6.20, 3.18, PANEL)
    box(s, 0.70, 1.20, 3.20, 0.40, "Scale-out 交换机    不参与取回", SOFT, MUTED, 10, True, MUTED)
    supernode_frame(s, 0.54, 1.70, 3.55, 2.40, "超节点    Scale-up 4 TB/s")
    box(s, 0.74, 2.00, 3.16, 0.52, "Scale-up 交换机    无在网 CACHE", SOFT, MUTED, 11, True, MUTED)
    vline(s, 1.50, 2.52, 0.22, MUTED)
    vline(s, 2.80, 2.52, 0.22, MUTED)
    draw_npu(s, 1.04, 2.76)
    draw_npu(s, 2.34, 2.76)
    box(s, 4.28, 1.78, 2.08, 0.62, "主机 DRAM", GOLD_BG, GOLD, 12)
    hline(s, 3.26, 3.00, 1.02, GOLD)
    arrow_left(s, 3.26, 2.94, GOLD)
    text(s, 4.22, 2.52, 2.20, 0.40, "H2D 取回\n160 GB/s", 11, True, GOLD, PP_ALIGN.CENTER)
    box(s, 4.28, 3.28, 2.08, 0.70, "重计算\nHCA 分数 / MoE 中间量", RED_BG, RED, 11)

    # TO BE network
    rect(s, 6.90, 1.10, 6.05, 3.18, PANEL)
    box(s, 8.40, 1.20, 3.00, 0.40, "Scale-out 交换机    本路径不经过", SOFT, MUTED, 10, True, MUTED)
    supernode_frame(s, 7.06, 1.70, 5.72, 2.40, "超节点    Scale-up 交换机带在网 CACHE")
    box(s, 7.24, 2.10, 1.55, 0.70, "L1.5\nDDR 池", GOLD_BG, GOLD, 11)
    arrow_right(s, 8.86, 2.36, TEAL)
    box(s, 9.14, 2.04, 1.78, 0.82, "Scale-up\n在网 CACHE", BLUE_BG, NAVY, 11)
    arrow_right(s, 11.00, 2.36, TEAL)
    box(s, 11.28, 2.10, 1.28, 0.70, "NPU 卡\nHBM", TEAL_BG, TEAL, 11)
    text(s, 7.24, 3.00, 5.30, 0.42, "冷激活留在 L1.5，热窗口经 CACHE 进入 HBM。取回 3200 GB/s。", 11, False, INK)
    text(s, 7.24, 3.42, 5.30, 0.42, "HCA 分数峰值 1186 GB/s，低于 3200 GB/s。", 11, True, TEAL)

    # Timing
    section(s, 0.38, 4.40, 6.0, "时序    取回超出反向窗口")
    section(s, 6.90, 4.40, 6.0, "时序    取回落在反向窗口内")
    timing_row(s, 0.38, 4.76, "反向计算", 3.10, TEAL, "HCA 反向窗口")
    timing_row(s, 0.38, 5.06, "H2D 取回", 4.55, GOLD, "160 GB/s，超出窗口")
    text(s, 0.38, 5.38, 6.10, 0.42, "峰值需求 1186 GB/s、226 GB/s，160 GB/s 盖不住。", 12, False, INK)
    timing_row(s, 6.90, 4.76, "反向计算", 3.10, TEAL, "同一反向窗口")
    timing_row(s, 6.90, 5.06, "CACHE 取回", 2.05, TEAL, "落在窗口内")
    text(s, 6.90, 5.38, 6.00, 0.42, "激活保留，HCA 分数和 MoE 中间量不再重计算。", 12, False, INK)

    judge(s, "在网 CACHE 的价值：以存代算。激活从 L1.5 经 Scale-up CACHE 回到 HBM，MFU 从 29.8% 提到 34.6%。")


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
