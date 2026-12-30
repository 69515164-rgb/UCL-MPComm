#!/usr/bin/env python3
"""Huawei-template slide: Ascend 950 chiplet dies and named interfaces."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ascend950-chip-arch.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
AI_BG, IO_BG, GM_BG = "E8EEF5", "F4F6F8", "D9E6F5"
D2D_BG, MI_BG, HILINK = "F8E8C8", "E7F4F3", "D6EAF8"
PALE = "F8F1F1"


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


def rich(slide, x, y, w, h, parts):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(0))
    p = frame.paragraphs[0]
    for value, size, bold, color in parts:
        run = p.add_run()
        run.text = value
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


def label_box(slide, x, y, w, h, value, fill, fg, line, size=11):
    rrect(slide, x, y, w, h, fill, line, 1.0)
    text(slide, x + 0.02, y, w - 0.04, h, value, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def arrow_v(slide, x, y, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.UP_DOWN_ARROW, Inches(x), Inches(y), Inches(0.14), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def chrome(slide):
    rich(
        slide, 0.38, 0.12, 12.5, 0.36,
        [("昇腾 950 合封 2 个 AI Die 和 2 个 IO Die，", 20, True, INK), ("Die 间走 D2D Clink", 20, True, RED)],
    )
    rect(slide, 0.38, 0.52, 0.86, 0.04, RED)
    rect(slide, 0.38, 6.92, 12.55, 0.012, LINE)
    text(slide, 0.38, 7.02, 0.42, 0.28, "01", 12, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(
        slide, 0.84, 7.02, 10.6, 0.28,
        "依据《昇腾 950 NPU 架构白皮书》图 3-1    ·    950PR 合封 8 个内存模块    ·    950DT 合封 4 个",
        11, False, MUTED, anchor=MSO_ANCHOR.MIDDLE,
    )
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.94), Inches(1.05), Inches(0.24))


def d2d_bridge(slide, x, y, h):
    rect(slide, x, y, 0.46, h, D2D_BG, GOLD, 1.0)
    text(slide, x, y, 0.46, h, "D2D\nClink", 10, True, GOLD, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def draw_io(slide, x, y, w, h, title, hilink_left):
    rect(slide, x, y, w, h, IO_BG, "B7C0CA", 1.15)
    text(slide, x + 0.06, y + 0.06, w - 0.12, 0.26, title, 13, True, NAVY, PP_ALIGN.CENTER)
    if hilink_left:
        rect(slide, x + 0.08, y + 0.42, 0.62, h - 0.56, HILINK, NAVY, 0.9)
        text(slide, x + 0.08, y + 0.42, 0.62, h - 0.56, "HiLink", 11, True, NAVY, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        bx = x + 0.78
    else:
        rect(slide, x + w - 0.70, y + 0.42, 0.62, h - 0.56, HILINK, NAVY, 0.9)
        text(slide, x + w - 0.70, y + 0.42, 0.62, h - 0.56, "HiLink", 11, True, NAVY, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        bx = x + 0.10
    bw = w - 0.88
    label_box(slide, bx, y + 0.46, bw, 0.70, "PCIe 5.0 CTRL", WHITE, INK, "C5CDD6", 11)
    label_box(slide, bx, y + 1.32, bw, 0.70, "Security Core", WHITE, INK, "C5CDD6", 11)
    label_box(slide, bx, y + 2.18, bw, 0.70, "UB CTRL", WHITE, INK, "C5CDD6", 11)
    text(slide, bx, y + 3.05, bw, 0.70, "9 个 x4 Port\n片内可转发", 11, False, MUTED, PP_ALIGN.CENTER)


def draw_ai(slide, x, y, w, h, title, mirror):
    rect(slide, x, y, w, h, AI_BG, NAVY, 1.25)
    text(slide, x + 0.10, y + 0.06, w - 0.20, 0.24, title, 14, True, NAVY, PP_ALIGN.CENTER)

    label_box(slide, x + 0.18, y + 0.36, 1.35, 0.30, "Memory IF", MI_BG, TEAL, TEAL, 11)
    label_box(slide, x + w - 1.53, y + 0.36, 1.35, 0.30, "Memory IF", MI_BG, TEAL, TEAL, 11)
    label_box(slide, x + 0.18, y + 0.72, w - 0.36, 0.28, "L2 Cache", "D6E4F5", NAVY, NAVY, 12)

    side = 0.70
    if not mirror:
        label_box(slide, x + 0.16, y + 1.20, side, 0.62, "DVPP", "E5F4EA", TEAL, TEAL, 11)
        label_box(slide, x + 0.16, y + 2.55, side, 0.62, "DVPP", "E5F4EA", TEAL, TEAL, 11)
        label_box(slide, x + w - 0.16 - side, y + 1.78, side, 0.70, "STARS", "FDECEC", RED, RED, 11)
        cpu_x = x + w - 1.55
    else:
        label_box(slide, x + w - 0.16 - side, y + 1.20, side, 0.62, "DVPP", "E5F4EA", TEAL, TEAL, 11)
        label_box(slide, x + w - 0.16 - side, y + 2.55, side, 0.62, "DVPP", "E5F4EA", TEAL, TEAL, 11)
        label_box(slide, x + 0.16, y + 1.78, side, 0.70, "STARS", "FDECEC", RED, RED, 11)
        cpu_x = x + 0.98

    label_box(slide, x + 0.98, y + 1.28, w - 1.96, 1.55, "AI Core\nCube + 2 Vector", WHITE, NAVY, NAVY, 13)
    label_box(slide, cpu_x, y + 2.98, 1.20, 0.46, "Linx816 CPU", WHITE, INK, "C5CDD6", 11)

    label_box(slide, x + 0.18, y + h - 0.72, w - 0.36, 0.28, "L2 Cache", "D6E4F5", NAVY, NAVY, 12)
    label_box(slide, x + 0.18, y + h - 0.38, 1.35, 0.28, "Memory IF", MI_BG, TEAL, TEAL, 11)
    label_box(slide, x + w - 1.53, y + h - 0.38, 1.35, 0.28, "Memory IF", MI_BG, TEAL, TEAL, 11)


def build():
    if not LOGO.exists():
        raise SystemExit(f"missing Huawei logo: {LOGO}")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    chrome(slide)

    # One Global Memory bar above and below each AI Die, matching figure 3-1
    label_box(slide, 2.80, 0.66, 3.55, 0.32, "Global Memory", GM_BG, NAVY, NAVY, 12)
    label_box(slide, 6.92, 0.66, 3.55, 0.32, "Global Memory", GM_BG, NAVY, NAVY, 12)
    label_box(slide, 2.80, 5.52, 3.55, 0.32, "Global Memory", GM_BG, NAVY, NAVY, 12)
    label_box(slide, 6.92, 5.52, 3.55, 0.32, "Global Memory", GM_BG, NAVY, NAVY, 12)

    die_y, die_h = 1.16, 4.18
    draw_io(slide, 0.22, die_y, 2.05, die_h, "IO Die 0", True)
    d2d_bridge(slide, 2.30, die_y + 1.15, 1.85)
    draw_ai(slide, 2.80, die_y, 3.55, die_h, "AI Die 0", False)
    d2d_bridge(slide, 6.40, die_y + 1.15, 1.85)
    draw_ai(slide, 6.92, die_y, 3.55, die_h, "AI Die 1", True)
    d2d_bridge(slide, 10.52, die_y + 1.15, 1.85)
    draw_io(slide, 11.04, die_y, 2.05, die_h, "IO Die 1", False)

    for x in (3.40, 5.40, 7.52, 9.52):
        arrow_v(slide, x, 0.98, 0.18, TEAL)
        arrow_v(slide, x, 5.34, 0.18, TEAL)

    text(slide, 0.22, 0.92, 2.05, 0.20, "对外 HiLink", 11, True, NAVY, PP_ALIGN.CENTER)
    text(slide, 11.04, 0.92, 2.05, 0.20, "对外 HiLink", 11, True, NAVY, PP_ALIGN.CENTER)

    rect(slide, 0.38, 6.22, 0.08, 0.58, RED)
    rect(slide, 0.46, 6.22, 12.47, 0.58, PALE)
    text(
        slide, 0.62, 6.24, 12.2, 0.54,
        "D2D Clink：IO Die 与 AI Die、两个 AI Die 之间。    Memory Interface：AI Die 与 Global Memory。    HiLink：IO Die 对外，整芯片 72 lane、18 个 x4 Port。\n"
        "整芯片是 UMA：地址统一，可跨 Die 访问 L2，一致性由硬件维护。STARS 用 HSCB 调度 AI Core。",
        11, True, INK, anchor=MSO_ANCHOR.MIDDLE,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
