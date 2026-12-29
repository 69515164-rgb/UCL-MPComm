#!/usr/bin/env python3
"""One-slide visual compare: MegaMoE AIV UB MEM vs CCU UB MEM."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ccu-ubmem-vs-aiv.pptx"
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, RED_BG, GRAY_BG = "E7F4F3", "FDECEC", "F4F6F8"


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
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(0))
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)
    return box


def rect(slide, x, y, w, h, fill, line=None, lw=0.75):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    return shape


def rrect(slide, x, y, w, h, fill, line=None, lw=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    shape.adjustments[0] = 0.08
    return shape


def chip(slide, x, y, w, h, label, fill, fg=WHITE, size=11):
    rrect(slide, x, y, w, h, fill)
    text(slide, x + 0.03, y, w - 0.06, h, label, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 7.5, WHITE)

    text(s, 0.32, 0.10, 12.6, 0.32, "MegaMoE：AIV UB MEM 与 CCU UB MEM", 22, True, NAVY)
    rect(s, 0.32, 0.44, 1.10, 0.03, RED)
    text(s, 0.32, 0.50, 12.6, 0.22, "32 AIC + 64 AIV    ·    Dispatch 拉 FP8    ·    Combine 回推 BF16，宽度是拉取的 2 倍", 12, False, MUTED)

    rrect(s, 0.32, 0.80, 6.28, 0.36, RED, RED)
    text(s, 0.32, 0.80, 6.28, 0.36, "AS IS    AIV 做 UB MEM", 15, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    rrect(s, 6.74, 0.80, 6.28, 0.36, TEAL, TEAL)
    text(s, 6.74, 0.80, 6.28, 0.36, "TO BE    CCU 做 UB MEM", 15, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # 占核
    text(s, 0.32, 1.26, 1.2, 0.24, "占核", 14, True, NAVY)
    rrect(s, 0.32, 1.52, 6.28, 1.78, RED_BG, "E7B4B4")
    rrect(s, 6.74, 1.52, 6.28, 1.78, TEAL_BG, "B7D9D6")

    def lane(x, y, name, chips):
        text(s, x, y, 0.62, 0.30, name, 11, True, INK, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
        cx = x + 0.64
        for label, fill, w in chips:
            chip(s, cx, y, w, 0.30, label, fill, WHITE, 10)
            cx += w + 0.06

    lane(0.46, 1.64, "AIC", [("GEMM", NAVY, 1.15)])
    lane(0.46, 2.04, "AIV0", [("元数据", RED, 1.05), ("FP4", GOLD, 0.85), ("归约", TEAL, 0.85)])
    lane(0.46, 2.44, "AIV1", [("SwiGLU", GOLD, 1.05), ("Dispatch", RED, 1.20), ("回推", RED, 0.85)])
    text(s, 0.46, 2.86, 5.95, 0.28, "AIV1 同一时刻只做其中一件", 11, False, MUTED)

    lane(6.88, 1.62, "CCU", [("Dispatch", RED, 1.20), ("回推", RED, 0.85), ("归约", TEAL, 0.85)])
    lane(6.88, 2.00, "AIC", [("GEMM", NAVY, 1.15)])
    lane(6.88, 2.38, "AIV0", [("FP4", GOLD, 0.85)])
    lane(6.88, 2.76, "AIV1", [("SwiGLU", GOLD, 1.05), ("RMSNorm", GOLD, 1.15)])

    # 在途
    text(s, 0.32, 3.42, 1.2, 0.24, "在途", 14, True, NAVY)
    rrect(s, 0.32, 3.68, 6.28, 1.28, RED_BG, "E7B4B4")
    rrect(s, 6.74, 3.68, 6.28, 1.28, TEAL_BG, "B7D9D6")

    text(s, 0.48, 3.78, 2.2, 0.24, "AIV1  pull UB", 12, True, RED)
    for i in range(3):
        chip(s, 0.48 + i * 1.15, 4.10, 1.02, 0.36, f"行 {i + 1}", RED, WHITE, 12)
    text(s, 3.95, 4.10, 2.40, 0.36, "× 32 核\n最多 96 行", 12, True, INK, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    text(s, 0.48, 4.54, 5.90, 0.28, "SwiGLU 占用 AIV1 时，拉取停住", 11, False, MUTED)

    text(s, 6.90, 3.78, 2.4, 0.24, "CCU 远端在途", 12, True, TEAL)
    rect(s, 6.90, 4.14, 5.90, 0.28, TEAL)
    text(s, 6.90, 4.14, 5.90, 0.28, "Dispatch 与 Combine 由 CCU 维持", 12, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 6.90, 4.54, 5.90, 0.28, "深度未实测    ·    AIV1 UB 留给 SwiGLU", 11, False, MUTED)

    # 路径
    text(s, 0.32, 5.08, 1.6, 0.24, "数据路径", 14, True, NAVY)
    rrect(s, 0.32, 5.34, 6.28, 1.52, RED_BG, "E7B4B4")
    rrect(s, 6.74, 5.34, 6.28, 1.52, TEAL_BG, "B7D9D6")

    def path(x, y, nodes, arrow_color):
        for i, (lab, col) in enumerate(nodes):
            nx = x + i * 1.95
            rrect(s, nx, y, 1.62, 0.36, WHITE, col, 1.1)
            text(s, nx, y, 1.62, 0.36, lab, 12, True, col, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
            if i < len(nodes) - 1:
                text(s, nx + 1.58, y, 0.38, 0.36, "→", 16, True, arrow_color, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    path(0.48, 5.48, [("对端 GM", NAVY), ("AIV1 UB", RED), ("本地环缓", NAVY)], RED)
    chip(s, 2.43, 5.96, 1.62, 0.30, "SwiGLU 共用", GOLD, WHITE, 11)
    text(s, 0.48, 6.36, 5.90, 0.36, "Combine 回推反向走同一块 UB", 12, False, INK)

    path(6.90, 5.48, [("对端 GM", NAVY), ("CCU", TEAL), ("本地环缓", NAVY)], TEAL)
    chip(s, 8.85, 5.96, 1.62, 0.30, "AIV1 UB", GOLD, WHITE, 11)
    text(s, 10.55, 5.96, 2.20, 0.30, "只给 SwiGLU", 12, False, INK, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    text(s, 6.90, 6.36, 5.90, 0.36, "链路字节数不变", 12, False, INK)

    text(s, 0.32, 7.00, 12.70, 0.28, "CCU 支持 UB MEM 是假设路径，仓内无实测。物理搬运仍在。", 12, False, MUTED)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
