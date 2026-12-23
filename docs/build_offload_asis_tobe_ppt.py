#!/usr/bin/env python3
"""One editable slide: activation offload and parameter offload, AS IS vs TO BE."""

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
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "344659"
WHITE, MUTED = "FFFFFF", "5C6570"
TEAL, GOLD, BLUE = "0E7A76", "7A541C", "344659"
TEAL_BG, GOLD_BG, BLUE_BG = "E7F4F3", "F8F1E4", "E8EEF5"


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


def text(slide, x, y, w, h, value, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def rrect(slide, x, y, w, h, fill, line=NAVY):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(0.75)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    return shape


def label_shape(shape, value, size, bold, color):
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = value
    set_font(run, size, bold, color)


def bar(slide, x, y, w, h, fill, value, size=9):
    shape = rrect(slide, x, y, w, h, fill, fill)
    label_shape(shape, value, size, True, WHITE)
    return shape


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    text(s, 0.32, 0.10, 12.4, 0.36, "激活卸载与参数卸载：AS IS / TO BE", 22, True, NAVY)
    rect(s, 0.32, 0.48, 1.15, 0.035, RED)
    text(s, 0.32, 0.54, 12.6, 0.28, "EP=512。左图看激活取回时序，右图看参数 AllGather 时序。", 12, False, MUTED)

    rect(s, 0.22, 0.90, 6.40, 6.05, "F7F8FA")
    rect(s, 6.74, 0.90, 6.38, 6.05, "F7F8FA")
    text(s, 0.36, 0.96, 6.0, 0.28, "激活卸载", 16, True, NAVY)
    text(s, 6.88, 0.96, 6.0, 0.28, "参数卸载", 16, True, NAVY)

    # Left AS IS
    text(s, 0.36, 1.28, 6.0, 0.24, "AS IS  时序", 13, True, RED)
    text(s, 0.36, 1.52, 1.15, 0.22, "反向计算", 10, True, NAVY)
    bar(s, 1.55, 1.52, 3.30, 0.24, TEAL, "HCA 反向窗口")
    text(s, 0.36, 1.82, 1.15, 0.22, "H2D 取回", 10, True, GOLD)
    bar(s, 1.55, 1.82, 4.55, 0.24, GOLD, "160 GB/s，超出窗口")
    text(s, 0.36, 2.14, 6.05, 0.40, "HCA 分数需要 1186 GB/s，MoE 中间量需要 226 GB/s。\n160 GB/s 盖不住，这两项改为重计算。", 11, False, INK)

    # Left TO BE
    text(s, 0.36, 2.60, 6.0, 0.24, "TO BE  时序与搬移", 13, True, TEAL)
    text(s, 0.36, 2.88, 1.15, 0.22, "反向计算", 10, True, NAVY)
    bar(s, 1.55, 2.88, 3.30, 0.24, TEAL, "同一反向窗口")
    text(s, 0.36, 3.18, 1.15, 0.22, "取回", 10, True, GOLD)
    bar(s, 1.55, 3.18, 2.15, 0.24, TEAL, "落在窗口内")
    text(s, 0.36, 3.50, 6.05, 0.36, "取回带宽按 D2D 4 TB/s × 80% = 3200 GB/s。\n1186 GB/s 低于 3200 GB/s，激活保留，不再重计算。", 11, False, INK)

    hops = [
        (0.40, "L1.5\nDDR 池", GOLD_BG, GOLD),
        (2.45, "交换机\n在网 CACHE", BLUE_BG, NAVY),
        (4.50, "NPU 卡\nHBM", TEAL_BG, TEAL),
    ]
    for x, label, fill, color in hops:
        shape = rrect(s, x, 4.00, 1.55, 0.62, fill)
        label_shape(shape, label, 11, True, color)
    text(s, 1.95, 4.12, 0.48, 0.36, "→", 16, True, RED, PP_ALIGN.CENTER)
    text(s, 4.00, 4.12, 0.48, 0.36, "→", 16, True, RED, PP_ALIGN.CENTER)
    text(s, 0.36, 4.72, 6.05, 0.70, "冷激活留在 L1.5 DDR 池。\n即将消费的激活先进入交换机在网 CACHE，再搬到本卡 HBM。\nHBM 只保留当前窗口和取回缓冲。", 11, False, INK)
    text(s, 0.36, 5.55, 6.05, 0.55, "对比：AS IS 用重计算换带宽；TO BE 用在网 CACHE 把取回带宽提到 3200 GB/s。", 11, True, NAVY)

    # Right AS IS
    text(s, 6.88, 1.28, 6.0, 0.24, "AS IS  时序", 13, True, RED)
    text(s, 6.88, 1.54, 1.20, 0.22, "前向计算", 10, True, NAVY)
    bar(s, 8.10, 1.54, 2.40, 0.22, TEAL, "前端 attention 1.4 ms")
    bar(s, 8.10, 1.80, 3.55, 0.22, GOLD, "跨超节点 AG 18.7 ms")
    text(s, 6.88, 2.08, 1.20, 0.22, "反向计算", 10, True, NAVY)
    bar(s, 8.10, 2.08, 2.55, 0.22, TEAL, "HCA 反向 43.6 ms")
    bar(s, 8.10, 2.34, 4.55, 0.22, GOLD, "跨超节点 AG + 同步 105.6 ms")
    text(s, 6.88, 2.64, 6.05, 0.55, "AG 的对端在其他超节点，走参数面 160 GB/s。\n前向短窗口盖不住 AG；反向窗口还要做梯度同步，也盖不住。", 11, False, INK)

    shape = rrect(s, 6.95, 3.24, 1.70, 0.48, GOLD_BG, GOLD)
    label_shape(shape, "其他超节点", 11, True, GOLD)
    shape = rrect(s, 9.55, 3.24, 1.70, 0.48, GOLD_BG, GOLD)
    label_shape(shape, "本超节点", 11, True, GOLD)
    text(s, 8.65, 3.30, 0.90, 0.36, "AG →", 12, True, RED, PP_ALIGN.CENTER)
    text(s, 6.88, 3.78, 6.05, 0.24, "参数分片在其他超节点，汇聚必须跨超节点。", 11, False, INK)

    # Right TO BE
    text(s, 6.88, 4.10, 6.0, 0.24, "TO BE  时序与搬移", 13, True, TEAL)
    text(s, 6.88, 4.38, 1.20, 0.22, "前向计算", 10, True, NAVY)
    bar(s, 8.10, 4.38, 2.40, 0.22, TEAL, "attention 窗口")
    bar(s, 8.10, 4.64, 1.15, 0.22, TEAL, "AG 0.9 ms")
    text(s, 6.88, 4.92, 1.20, 0.22, "反向计算", 10, True, NAVY)
    bar(s, 8.10, 4.92, 2.55, 0.22, TEAL, "反向窗口")
    bar(s, 8.10, 5.18, 1.15, 0.22, TEAL, "AG 0.9 ms")

    hops_r = [
        (6.95, "L1.5\nDDR 池", GOLD_BG, GOLD),
        (8.85, "交换机\n在网 CACHE", BLUE_BG, NAVY),
        (10.75, "NPU 卡\nHBM", TEAL_BG, TEAL),
    ]
    for x, label, fill, color in hops_r:
        shape = rrect(s, x, 5.52, 1.45, 0.58, fill)
        label_shape(shape, label, 10, True, color)
    text(s, 8.38, 5.62, 0.46, 0.36, "→", 16, True, RED, PP_ALIGN.CENTER)
    text(s, 10.28, 5.62, 0.46, 0.36, "→", 16, True, RED, PP_ALIGN.CENTER)
    text(s, 6.88, 6.18, 6.05, 0.62, "参数先放在 L1.5 DDR 池，再进入交换机在网 CACHE，最后到本卡 HBM。\n这条路径不跨超节点。前向和反向计算都可以盖住 AG。", 11, False, INK)

    text(s, 0.32, 7.08, 0.40, 0.26, "01", 12, True, RED)
    text(s, 0.78, 7.08, 10.4, 0.26, "激活卸载与参数卸载    ·    AS IS / TO BE    ·    可编辑", 10, False, MUTED)
    if LOGO.exists():
        s.shapes.add_picture(str(LOGO), Inches(11.85), Inches(7.05), Inches(1.05), Inches(0.24))

    prs.save(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    build()
