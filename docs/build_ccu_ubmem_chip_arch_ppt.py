#!/usr/bin/env python3
"""Huawei-template slides: CCU Load/Store via UB Memory Decoder, data lands in HBM."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ccu-ubmem-chip-arch.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
AI_BG, IO_BG, GM_BG = "E8EEF5", "F4F6F8", "D9E6F5"
D2D_BG, HILINK, MS_BG = "F8E8C8", "D6EAF8", "FFF6E8"
PALE, TEAL_BG, RED_BG = "F8F1F1", "E7F4F3", "FDECEC"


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
    rrect(slide, x, y, w, h, fill, line, 1.05)
    text(slide, x + 0.03, y, w - 0.06, h, value, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def arrow_right(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def arrow_left(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def arrow_down(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def chrome(slide, page, title_left, title_red, foot):
    rich(slide, 0.38, 0.10, 12.5, 0.36, [(title_left, 20, True, INK), (title_red, 20, True, RED)])
    rect(slide, 0.38, 0.50, 0.86, 0.04, RED)
    rect(slide, 0.38, 6.92, 12.55, 0.012, LINE)
    text(slide, 0.38, 7.02, 0.42, 0.28, f"{page:02d}", 12, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.84, 7.02, 10.6, 0.28, foot, 11, False, MUTED, anchor=MSO_ANCHOR.MIDDLE)
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.94), Inches(1.05), Inches(0.24))


def judgment(slide, line1, line2):
    rect(slide, 0.38, 6.22, 0.08, 0.58, RED)
    rect(slide, 0.46, 6.22, 12.47, 0.58, PALE)
    text(slide, 0.62, 6.24, 12.2, 0.54, f"{line1}\n{line2}", 12, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def legend(slide, x, y):
    rect(slide, x, y + 0.06, 0.22, 0.10, RED)
    text(slide, x + 0.28, y, 0.70, 0.22, "请求", 11, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, x + 1.05, y + 0.06, 0.22, 0.10, TEAL)
    text(slide, x + 1.33, y, 0.70, 0.22, "数据", 11, True, TEAL, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, x + 2.10, y + 0.06, 0.22, 0.10, GOLD)
    text(slide, x + 2.38, y, 0.90, 0.22, "归约", 11, True, GOLD, anchor=MSO_ANCHOR.MIDDLE)


def slide_arch(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    chrome(
        slide, 1,
        "CCU 向 Decoder 发请求，",
        "大块数据直接落本卡 HBM",
        "方案图    ·    最优实现    ·    一侧示意，另一侧对称    ·    MemorySlice 只给归约",
    )
    legend(slide, 0.40, 0.60)

    rrect(slide, 0.28, 0.92, 8.95, 5.10, "F7F9FB", "D5DCE3", 1.0)
    text(slide, 0.42, 0.98, 1.40, 0.22, "本卡", 12, True, MUTED)

    label_box(slide, 0.48, 2.55, 1.32, 1.70, "HBM", GM_BG, NAVY, NAVY, 16)
    text(slide, 0.48, 4.30, 1.32, 0.20, "Memory IF", 10, True, TEAL, PP_ALIGN.CENTER)

    rrect(slide, 2.10, 2.05, 1.88, 2.55, AI_BG, NAVY, 1.15)
    text(slide, 2.16, 2.12, 1.76, 0.22, "AI Die", 12, True, NAVY, PP_ALIGN.CENTER)
    label_box(slide, 2.24, 2.44, 1.60, 0.85, "NoC", WHITE, NAVY, NAVY, 16)
    label_box(slide, 2.24, 3.42, 1.60, 0.70, "计算核", WHITE, MUTED, "C5CDD6", 13)

    rect(slide, 4.28, 2.70, 0.50, 1.20, D2D_BG, GOLD, 1.0)
    text(slide, 4.28, 2.70, 0.50, 1.20, "D2D", 12, True, GOLD, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    rrect(slide, 5.00, 1.22, 4.02, 4.55, IO_BG, "B7C0CA", 1.15)
    text(slide, 5.12, 1.28, 1.40, 0.22, "IO Die", 12, True, NAVY)

    rrect(slide, 5.16, 1.56, 3.70, 1.28, RED_BG, RED, 1.1)
    text(slide, 5.24, 1.60, 0.70, 0.22, "CCU", 12, True, RED)
    label_box(slide, 5.24, 1.86, 1.70, 0.40, "请求引擎", WHITE, RED, RED, 12)
    label_box(slide, 7.04, 1.86, 1.70, 0.40, "在途表", WHITE, RED, RED, 12)
    label_box(slide, 5.24, 2.34, 1.70, 0.40, "Fence / Event", WHITE, RED, RED, 11)
    label_box(slide, 7.04, 2.34, 1.70, 0.40, "token", WHITE, RED, RED, 12)

    label_box(slide, 5.16, 3.20, 1.70, 0.95, "Decoder", MS_BG, GOLD, GOLD, 14)
    label_box(slide, 7.16, 3.20, 1.70, 0.95, "Port", HILINK, NAVY, NAVY, 14)
    label_box(slide, 5.16, 4.40, 3.70, 0.70, "MemorySlice 4 KB    仅归约", WHITE, GOLD, GOLD, 13)

    # request drops from CCU into Decoder, then to Port
    arrow_down(slide, 5.90, 2.88, 0.18, 0.28, RED)
    arrow_right(slide, 6.90, 3.52, 0.22, 0.16, RED)

    # data stays on one horizontal line: HBM -> AI Die -> D2D -> Decoder -> Port
    arrow_right(slide, 1.84, 3.52, 0.24, 0.18, TEAL)
    arrow_right(slide, 4.00, 3.52, 0.26, 0.18, TEAL)
    arrow_right(slide, 4.80, 3.52, 0.32, 0.18, TEAL)
    arrow_right(slide, 6.90, 3.72, 0.22, 0.16, TEAL)

    rrect(slide, 9.42, 0.92, 3.58, 5.10, "F7F9FB", "D5DCE3", 1.0)
    text(slide, 9.56, 0.98, 1.40, 0.22, "对端", 12, True, MUTED)
    label_box(slide, 9.64, 3.20, 1.42, 0.95, "Port", HILINK, NAVY, NAVY, 14)
    label_box(slide, 11.32, 3.20, 1.46, 0.95, "UMMU", MS_BG, GOLD, GOLD, 14)
    label_box(slide, 10.30, 4.55, 1.85, 1.15, "对端 HBM", GM_BG, NAVY, NAVY, 15)
    arrow_right(slide, 11.10, 3.55, 0.18, 0.16, TEAL)
    arrow_down(slide, 11.90, 4.20, 0.18, 0.30, TEAL)

    arrow_right(slide, 9.08, 3.55, 0.30, 0.18, TEAL)
    text(slide, 8.98, 3.78, 0.50, 0.20, "UB", 10, True, TEAL, PP_ALIGN.CENTER)

    judgment(
        slide,
        "CCU 发出带地址、长度和 token 的 Load/Store。Decoder 解析目的节点。",
        "数据在本卡 HBM 与 Port 之间直达。MemorySlice 只给归约。",
    )


def lane(slide, y, tag, nodes, color, reverse=False):
    text(slide, 0.42, y, 0.70, 0.42, tag, 12, True, color, anchor=MSO_ANCHOR.MIDDLE)
    n = len(nodes)
    left, right = 1.18, 12.85
    gap = 0.28
    box_w = (right - left - gap * (n - 1)) / n
    x = left
    seq = list(reversed(nodes)) if reverse else list(nodes)
    for i, name in enumerate(seq):
        label_box(slide, x, y, box_w, 0.42, name, WHITE, color, color, 12)
        x += box_w
        if i != n - 1:
            if reverse:
                arrow_left(slide, x + 0.03, y + 0.13, 0.22, 0.16, color)
            else:
                arrow_right(slide, x + 0.03, y + 0.13, 0.22, 0.16, color)
            x += gap


def slide_path(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    chrome(
        slide, 2,
        "Store 和 Load 都以本卡 HBM 为落点，",
        "归约才进 MemorySlice",
        "方案图    ·    请求与数据分开    ·    一行 token 按整行搬运",
    )

    rrect(slide, 0.28, 0.68, 12.76, 1.70, RED_BG, "E7B4B4", 1.0)
    text(slide, 0.42, 0.74, 1.40, 0.24, "Store", 14, True, RED)
    lane(slide, 1.06, "请求", ["CCU", "Decoder", "Port", "对端"], RED, False)
    lane(slide, 1.58, "数据", ["本卡 HBM", "AI Die", "D2D", "Decoder", "Port", "UMMU", "对端 HBM"], RED, False)

    rrect(slide, 0.28, 2.54, 12.76, 1.70, TEAL_BG, "B7D9D6", 1.0)
    text(slide, 0.42, 2.60, 1.40, 0.24, "Load", 14, True, TEAL)
    lane(slide, 2.92, "请求", ["CCU", "Decoder", "Port", "对端"], TEAL, False)
    lane(slide, 3.44, "数据", ["本卡 HBM", "AI Die", "D2D", "Decoder", "Port", "UMMU", "对端 HBM"], TEAL, True)

    rrect(slide, 0.28, 4.40, 12.76, 1.62, "FFF8EE", "E2D3B0", 1.0)
    text(slide, 0.42, 4.48, 1.40, 0.24, "归约", 14, True, GOLD)
    nodes = ["本卡 HBM", "LocalCopy", "MS 4 KB", "Reduce", "本卡 HBM"]
    n = len(nodes)
    left, right = 1.18, 12.85
    gap = 0.36
    box_w = (right - left - gap * (n - 1)) / n
    x = left
    for i, name in enumerate(nodes):
        label_box(slide, x, 4.92, box_w, 0.50, name, WHITE, GOLD, GOLD, 13)
        x += box_w
        if i != n - 1:
            arrow_right(slide, x + 0.06, 5.07, 0.24, 0.18, GOLD)
            x += gap
    text(slide, 1.18, 5.52, 11.5, 0.32, "多路数据进入 MemorySlice，Reduce 后写回本卡 HBM。", 12, False, INK)

    judgment(
        slide,
        "大块 token 行由 CCU 直接以本卡 HBM 为源或目的，向 Decoder 发请求。",
        "归约路径：本卡 HBM 经 LocalCopy 进入 MemorySlice，Reduce 后再写回 HBM。",
    )


def build():
    if not LOGO.exists():
        raise SystemExit(f"missing Huawei logo: {LOGO}")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide_arch(prs)
    slide_path(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
