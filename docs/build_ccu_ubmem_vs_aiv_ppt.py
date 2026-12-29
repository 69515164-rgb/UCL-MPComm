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
TEAL_BG, RED_BG = "E7F4F3", "FDECEC"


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


def node(slide, x, y, w, h, label, color):
    rrect(slide, x, y, w, h, WHITE, color, 1.1)
    text(slide, x, y, w, h, label, 12, True, color, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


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

    def lane(x, y, name, chips):
        text(s, x, y, 0.62, 0.30, name, 11, True, INK, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
        cx = x + 0.64
        for label, fill, w in chips:
            chip(s, cx, y, w, 0.30, label, fill, WHITE, 10)
            cx += w + 0.06

    # 占核
    text(s, 0.32, 1.26, 1.2, 0.24, "占核", 14, True, NAVY)
    rrect(s, 0.32, 1.52, 6.28, 1.62, RED_BG, "E7B4B4")
    rrect(s, 6.74, 1.52, 6.28, 1.62, TEAL_BG, "B7D9D6")
    lane(0.46, 1.62, "AIC", [("GEMM", NAVY, 1.15)])
    lane(0.46, 2.00, "AIV0", [("元数据", RED, 1.05), ("FP4", GOLD, 0.85), ("归约", TEAL, 0.85)])
    lane(0.46, 2.38, "AIV1", [("SwiGLU", GOLD, 1.05), ("Dispatch", RED, 1.20), ("回推", RED, 0.85)])
    text(s, 0.46, 2.78, 5.95, 0.24, "AIV1 同一时刻只做其中一件", 11, False, MUTED)

    lane(6.88, 1.60, "CCU", [("Dispatch", RED, 1.20), ("回推", RED, 0.85), ("归约", TEAL, 0.85)])
    lane(6.88, 1.96, "AIC", [("GEMM", NAVY, 1.15)])
    lane(6.88, 2.32, "AIV0", [("FP4", GOLD, 0.85)])
    lane(6.88, 2.68, "AIV1", [("SwiGLU", GOLD, 1.05), ("RMSNorm", GOLD, 1.15)])

    # 在途
    text(s, 0.32, 3.26, 1.2, 0.24, "在途", 14, True, NAVY)
    rrect(s, 0.32, 3.52, 6.28, 1.10, RED_BG, "E7B4B4")
    rrect(s, 6.74, 3.52, 6.28, 1.10, TEAL_BG, "B7D9D6")
    text(s, 0.48, 3.60, 2.2, 0.22, "AIV1  pull UB", 12, True, RED)
    for i in range(3):
        chip(s, 0.48 + i * 1.15, 3.88, 1.02, 0.32, f"行 {i + 1}", RED, WHITE, 12)
    text(s, 3.95, 3.88, 2.40, 0.32, "× 32 核\n最多 96 行", 12, True, INK, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    text(s, 0.48, 4.28, 5.90, 0.24, "SwiGLU 占用 AIV1 时，拉取停住", 11, False, MUTED)

    text(s, 6.90, 3.60, 2.4, 0.22, "CCU 远端在途", 12, True, TEAL)
    rect(s, 6.90, 3.90, 5.90, 0.28, TEAL)
    text(s, 6.90, 3.90, 5.90, 0.28, "Dispatch 与 Combine 由 CCU 维持", 12, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 6.90, 4.28, 5.90, 0.24, "深度未实测    ·    AIV1 UB 留给计算", 11, False, MUTED)

    # 访存冲突：只保留 UB / 管道 / 路径 三处重点
    text(s, 0.32, 4.76, 1.8, 0.24, "访存冲突", 14, True, NAVY)
    rrect(s, 0.32, 5.02, 6.28, 1.90, RED_BG, "E7B4B4")
    rrect(s, 6.74, 5.02, 6.28, 1.90, TEAL_BG, "B7D9D6")

    text(s, 0.46, 5.16, 0.70, 0.34, "UB", 13, True, RED, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    chip(s, 1.16, 5.16, 1.20, 0.34, "SwiGLU", GOLD, WHITE, 12)
    chip(s, 2.42, 5.16, 1.10, 0.34, "拉取", RED, WHITE, 12)
    chip(s, 3.58, 5.16, 1.10, 0.34, "回推", RED, WHITE, 12)
    chip(s, 4.74, 5.16, 1.10, 0.34, "归约", TEAL, WHITE, 12)
    text(s, 5.90, 5.16, 0.58, 0.34, "共用", 12, True, RED, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

    text(s, 0.46, 5.60, 0.70, 0.34, "管道", 13, True, RED, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    chip(s, 1.16, 5.60, 2.20, 0.34, "MTE2 读共用", RED, WHITE, 12)
    chip(s, 3.46, 5.60, 2.38, 0.34, "MTE3 写共用", RED, WHITE, 12)

    text(s, 0.46, 6.04, 0.70, 0.36, "路径", 13, True, RED, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    node(s, 1.16, 6.04, 1.42, 0.36, "对端 GM", NAVY)
    text(s, 2.56, 6.04, 0.28, 0.36, "→", 16, True, RED, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    node(s, 2.84, 6.04, 1.42, 0.36, "AIV1 UB", RED)
    text(s, 4.24, 6.04, 0.28, 0.36, "→", 16, True, RED, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    node(s, 4.52, 6.04, 1.42, 0.36, "本地环缓", NAVY)
    text(s, 0.46, 6.48, 5.95, 0.32, "AIC FIX 也写入这块 UB    ·    Combine 回推反向走同一套资源", 12, False, INK)

    text(s, 6.88, 5.16, 0.70, 0.34, "UB", 13, True, TEAL, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    chip(s, 7.58, 5.16, 1.30, 0.34, "SwiGLU", GOLD, WHITE, 12)
    chip(s, 8.96, 5.16, 1.40, 0.34, "RMSNorm", GOLD, WHITE, 12)
    text(s, 10.46, 5.16, 2.30, 0.34, "只给计算", 12, True, TEAL, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

    text(s, 6.88, 5.60, 0.70, 0.34, "管道", 13, True, TEAL, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    chip(s, 7.58, 5.60, 2.40, 0.34, "MTE2 只读计算", TEAL, WHITE, 12)
    chip(s, 10.08, 5.60, 2.50, 0.34, "MTE3 只写计算", TEAL, WHITE, 12)

    text(s, 6.88, 6.04, 0.70, 0.36, "路径", 13, True, TEAL, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    node(s, 7.58, 6.04, 1.42, 0.36, "对端 GM", NAVY)
    text(s, 8.98, 6.04, 0.28, 0.36, "→", 16, True, TEAL, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    node(s, 9.26, 6.04, 1.42, 0.36, "CCU", TEAL)
    text(s, 10.66, 6.04, 0.28, 0.36, "→", 16, True, TEAL, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    node(s, 10.94, 6.04, 1.42, 0.36, "本地环缓", NAVY)
    text(s, 6.88, 6.48, 5.95, 0.32, "远端读写走 CCU    ·    AIV1 UB 留给 SwiGLU 和 RMSNorm", 12, False, INK)

    text(s, 0.32, 7.04, 12.70, 0.28, "CCU 支持 UB MEM 是假设路径，仓内无实测。物理搬运仍在。", 12, False, MUTED)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
