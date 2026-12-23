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
TEAL, GOLD = "0E7A76", "7A541C"
TEAL_BG, GOLD_BG, BLUE_BG = "E7F4F3", "F8F1E4", "E8EEF5"
PANEL, TRACK = "F7F8FA", "E6EAEF"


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
    return box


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
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(20000))
    return shape


def label_shape(shape, value, size, bold, color):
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


def bar(slide, x, y, w, h, fill, value, size=9):
    shape = rrect(slide, x, y, w, h, fill, fill)
    label_shape(shape, value, size, True, WHITE)
    return shape


def track(slide, x, y, w, h):
    return rect(slide, x, y, w, h, TRACK)


def hops(slide, items, y, h, size=10):
    for x, w, label, fill, color in items:
        shape = rrect(slide, x, y, w, h, fill, color)
        label_shape(shape, label, size, True, color)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    text(s, 0.32, 0.10, 12.4, 0.34, "激活卸载与参数卸载：AS IS / TO BE", 22, True, NAVY)
    rect(s, 0.32, 0.46, 1.15, 0.035, RED)
    text(
        s, 0.32, 0.52, 12.6, 0.26,
        "EP=512。左边用时序对比激活取回，右边用时序对比参数 AllGather。",
        12, False, MUTED,
    )

    rect(s, 0.20, 0.84, 6.42, 6.12, PANEL)
    rect(s, 6.72, 0.84, 6.40, 6.12, PANEL)
    text(s, 0.34, 0.90, 6.10, 0.28, "激活卸载", 16, True, NAVY)
    text(s, 6.86, 0.90, 6.10, 0.28, "参数卸载", 16, True, NAVY)

    # Left AS IS: reload timing versus the backward window.
    text(s, 0.34, 1.22, 6.10, 0.22, "AS IS  时序", 13, True, RED)
    text(s, 0.34, 1.48, 1.18, 0.22, "反向计算", 10, True, NAVY)
    track(s, 1.54, 1.48, 4.80, 0.24)
    bar(s, 1.54, 1.48, 3.20, 0.24, TEAL, "HCA 反向窗口")
    text(s, 0.34, 1.78, 1.18, 0.22, "H2D 取回", 10, True, GOLD)
    track(s, 1.54, 1.78, 4.80, 0.24)
    bar(s, 1.54, 1.78, 4.80, 0.24, GOLD, "160 GB/s，超出窗口")
    text(
        s, 0.34, 2.08, 6.10, 0.40,
        "HCA 分数需要 1186 GB/s，MoE 中间量需要 226 GB/s。\n"
        "160 GB/s 盖不住，这两项改为重计算。",
        11, False, INK,
    )

    # Left TO BE: same window, faster reload, plus the three-hop path.
    text(s, 0.34, 2.52, 6.10, 0.22, "TO BE  时序与搬移", 13, True, TEAL)
    text(s, 0.34, 2.78, 1.18, 0.22, "反向计算", 10, True, NAVY)
    track(s, 1.54, 2.78, 4.80, 0.24)
    bar(s, 1.54, 2.78, 3.20, 0.24, TEAL, "同一反向窗口")
    text(s, 0.34, 3.08, 1.18, 0.22, "取回", 10, True, TEAL)
    track(s, 1.54, 3.08, 4.80, 0.24)
    bar(s, 1.54, 3.08, 2.10, 0.24, TEAL, "落在窗口内")
    text(
        s, 0.34, 3.38, 6.10, 0.38,
        "取回带宽按 D2D 4 TB/s × 80% = 3200 GB/s。\n"
        "1186 GB/s 低于 3200 GB/s，激活保留，不再重计算。",
        11, False, INK,
    )

    hops(
        s,
        [
            (0.40, 1.55, "L1.5\nDDR 池", GOLD_BG, GOLD),
            (2.48, 1.70, "交换机\n在网 CACHE", BLUE_BG, NAVY),
            (4.70, 1.55, "NPU 卡\nHBM", TEAL_BG, TEAL),
        ],
        3.84, 0.64, 11,
    )
    text(s, 1.95, 3.96, 0.52, 0.36, "→", 18, True, RED, PP_ALIGN.CENTER)
    text(s, 4.18, 3.96, 0.52, 0.36, "→", 18, True, RED, PP_ALIGN.CENTER)
    text(
        s, 0.34, 4.58, 6.10, 0.62,
        "冷激活留在 L1.5 DDR 池。\n"
        "即将消费的激活先进入交换机在网 CACHE，再搬到本卡 HBM。\n"
        "HBM 只保留当前窗口和取回缓冲。",
        11, False, INK,
    )
    text(
        s, 0.34, 5.28, 6.10, 0.70,
        "对比：AS IS 用重计算换带宽；\n"
        "TO BE 用在网 CACHE 把取回带宽提到 3200 GB/s，\n"
        "反向窗口可以盖住取回。",
        12, True, NAVY,
    )

    # Right AS IS: cross-supernode AG cannot be hidden by forward or backward.
    text(s, 6.86, 1.22, 6.10, 0.22, "AS IS  时序", 13, True, RED)
    text(s, 6.86, 1.46, 1.18, 0.20, "前向计算", 10, True, NAVY)
    track(s, 8.08, 1.46, 4.80, 0.20)
    bar(s, 8.08, 1.46, 1.35, 0.20, TEAL, "attention 1.4 ms", 8)
    text(s, 6.86, 1.70, 1.18, 0.20, "跨超 AG", 10, True, GOLD)
    track(s, 8.08, 1.70, 4.80, 0.20)
    bar(s, 8.08, 1.70, 4.80, 0.20, GOLD, "跨超节点 AG 18.7 ms，盖不住", 8)
    text(s, 6.86, 1.94, 1.18, 0.20, "反向计算", 10, True, NAVY)
    track(s, 8.08, 1.94, 4.80, 0.20)
    bar(s, 8.08, 1.94, 2.40, 0.20, TEAL, "HCA 反向 43.6 ms", 8)
    text(s, 6.86, 2.18, 1.18, 0.20, "AG+同步", 10, True, GOLD)
    track(s, 8.08, 2.18, 4.80, 0.20)
    bar(s, 8.08, 2.18, 4.80, 0.20, GOLD, "跨超节点 AG + 同步 105.6 ms，盖不住", 8)
    text(
        s, 6.86, 2.42, 6.10, 0.38,
        "AG 的对端在其他超节点，走参数面 160 GB/s。\n"
        "前向短窗口盖不住 AG；反向还要做梯度同步，也盖不住。",
        11, False, INK,
    )

    shape = rrect(s, 6.96, 2.84, 1.70, 0.42, GOLD_BG, GOLD)
    label_shape(shape, "其他超节点", 11, True, GOLD)
    shape = rrect(s, 10.00, 2.84, 1.70, 0.42, GOLD_BG, GOLD)
    label_shape(shape, "本超节点", 11, True, GOLD)
    text(s, 8.66, 2.88, 1.34, 0.32, "跨超 AG →", 11, True, RED, PP_ALIGN.CENTER)
    text(s, 6.86, 3.30, 6.10, 0.22, "参数分片在其他超节点，汇聚必须跨超节点。", 11, False, INK)

    # Right TO BE: local three-hop AG, hidden by forward and backward compute.
    text(s, 6.86, 3.56, 6.10, 0.22, "TO BE  时序与搬移", 13, True, TEAL)
    text(s, 6.86, 3.80, 1.18, 0.20, "前向计算", 10, True, NAVY)
    track(s, 8.08, 3.80, 4.80, 0.20)
    bar(s, 8.08, 3.80, 3.20, 0.20, TEAL, "attention 窗口", 8)
    text(s, 6.86, 4.04, 1.18, 0.20, "本地 AG", 10, True, TEAL)
    track(s, 8.08, 4.04, 4.80, 0.20)
    bar(s, 8.08, 4.04, 1.20, 0.20, TEAL, "AG 0.9 ms", 8)
    text(s, 6.86, 4.28, 1.18, 0.20, "反向计算", 10, True, NAVY)
    track(s, 8.08, 4.28, 4.80, 0.20)
    bar(s, 8.08, 4.28, 3.20, 0.20, TEAL, "反向窗口", 8)
    text(s, 6.86, 4.52, 1.18, 0.20, "本地 AG", 10, True, TEAL)
    track(s, 8.08, 4.52, 4.80, 0.20)
    bar(s, 8.08, 4.52, 1.20, 0.20, TEAL, "AG 0.9 ms", 8)

    hops(
        s,
        [
            (6.96, 1.50, "L1.5\nDDR 池", GOLD_BG, GOLD),
            (8.90, 1.62, "交换机\n在网 CACHE", BLUE_BG, NAVY),
            (10.96, 1.50, "NPU 卡\nHBM", TEAL_BG, TEAL),
        ],
        4.82, 0.58, 10,
    )
    text(s, 8.42, 4.92, 0.48, 0.34, "→", 16, True, RED, PP_ALIGN.CENTER)
    text(s, 10.50, 4.92, 0.48, 0.34, "→", 16, True, RED, PP_ALIGN.CENTER)
    text(
        s, 6.86, 5.48, 6.10, 0.70,
        "参数先放在 L1.5 DDR 池，再进入交换机在网 CACHE，最后到本卡 HBM。\n"
        "这条路径不跨超节点。前向和反向计算都可以盖住 AG。",
        11, False, INK,
    )
    text(
        s, 6.86, 6.22, 6.10, 0.52,
        "对比：AS IS 的 AG 跨超节点，前向和反向都盖不住；\n"
        "TO BE 的 AG 走本地三级搬移，前向和反向都可以盖住。",
        12, True, NAVY,
    )

    text(s, 0.32, 7.08, 0.40, 0.26, "01", 12, True, RED)
    text(s, 0.78, 7.08, 10.4, 0.26, "激活卸载与参数卸载    ·    AS IS / TO BE    ·    可编辑", 10, False, MUTED)
    if LOGO.exists():
        s.shapes.add_picture(str(LOGO), Inches(11.85), Inches(7.05), Inches(1.05), Inches(0.24))

    prs.save(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    build()
