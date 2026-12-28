#!/usr/bin/env python3
"""One-slide compare: AS IS AIV UB MEM vs TO BE CCU UB MEM."""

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
TEAL_BG, RED_BG, BLUE_BG = "E7F4F3", "FDECEC", "E8EEF5"
CORE_OFF = "E6E8EC"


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


def rrect(slide, x, y, w, h, fill, line=NAVY, lw=1.15):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(lw)
    # tighten corner
    try:
        shape.adjustments[0] = 0.08
    except Exception:
        pass
    return shape


def cores(slide, x, y, taken, taken_fill, free_fill, cols=12, size=0.105, gap=0.028):
    for i in range(72):
        cx = x + (i % cols) * (size + gap)
        cy = y + (i // cols) * (size + gap)
        rect(slide, cx, cy, size, size, taken_fill if i < taken else free_fill)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 7.5, WHITE)

    text(s, 0.32, 0.12, 12.6, 0.36, "UB MEM：百 ns 留下，核、在途和访存还给计算", 22, True, NAVY)
    rect(s, 0.32, 0.50, 1.20, 0.035, RED)
    text(
        s,
        0.32,
        0.56,
        12.6,
        0.24,
        "950DT · 72 Vector · Vector FP16 60 TFLOPS · UB 单向 1008 GB/s · CANN 9.2.5",
        12,
        False,
        MUTED,
    )

    # column headers
    rrect(s, 0.32, 0.88, 6.28, 0.46, RED, RED, 1.0)
    text(s, 0.32, 0.94, 6.28, 0.34, "AS IS    AIV UB MEM", 16, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    rrect(s, 6.74, 0.88, 6.28, 0.46, TEAL, TEAL, 1.0)
    text(s, 6.74, 0.94, 6.28, 0.34, "TO BE    CCU UB MEM", 16, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # ----- row 1: cores -----
    text(s, 0.32, 1.44, 1.15, 0.28, "占核", 14, True, NAVY)
    rrect(s, 0.32, 1.74, 6.28, 1.72, RED_BG, "E7B4B4", 1.0)
    rrect(s, 6.74, 1.74, 6.28, 1.72, TEAL_BG, "B7D9D6", 1.0)

    cores(s, 0.48, 1.88, 64, RED, TEAL)
    text(s, 2.20, 1.86, 4.20, 0.30, "EP64 AlltoAll    64 / 72 核", 14, True, RED)
    text(s, 2.20, 2.16, 4.20, 0.46, "剩 8 核 · 6.7 TFLOPS\nVector 只剩 11%", 12, False, INK)
    text(s, 0.48, 2.78, 5.95, 0.52, "红核给通信，青核才留给计算。TP8 OneShot 也要 9 核。", 11, False, MUTED)

    cores(s, 6.90, 1.88, 0, RED, TEAL)
    text(s, 8.62, 1.86, 4.20, 0.30, "通信占核    0 / 72", 14, True, TEAL)
    text(s, 8.62, 2.16, 4.20, 0.46, "72 核全给计算\nVector 60 TFLOPS 都在", 12, False, INK)
    text(s, 6.90, 2.78, 5.95, 0.52, "72 核全部留给计算，通信不再切走算力。", 11, False, MUTED)

    # ----- row 2: OTSD -----
    text(s, 0.32, 3.56, 2.40, 0.26, "占 OTSD  在途", 14, True, NAVY)
    rrect(s, 0.32, 3.84, 6.28, 1.42, RED_BG, "E7B4B4", 1.0)
    rrect(s, 6.74, 3.84, 6.28, 1.42, TEAL_BG, "B7D9D6", 1.0)

    text(s, 0.48, 3.94, 5.95, 0.26, "打满 1008 GB/s，往返 100 ns", 12, True, RED)
    # inflight bar
    rect(s, 0.48, 4.26, 5.95, 0.28, "F3D6D2")
    rect(s, 0.48, 4.26, 5.95, 0.28, RED)
    text(s, 0.48, 4.26, 5.95, 0.28, "在途至少 101 KB", 12, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 0.48, 4.60, 5.95, 0.52, "4 KB 事务约 25 笔，64 B 约 1575 笔。\n在途由 Vector 核发出：加在途就要加核。", 12, False, INK)

    text(s, 6.90, 3.94, 5.95, 0.26, "同样要 101 KB 在途", 12, True, TEAL)
    rect(s, 6.90, 4.26, 5.95, 0.28, TEAL)
    text(s, 6.90, 4.26, 5.95, 0.28, "Loop 68  ·  Channel 120", 12, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 6.90, 4.60, 5.95, 0.52, "在途由 CCU 并发扛住。\nVector 核自己的在途留给计算。", 12, False, INK)

    # ----- row 3: memory conflict -----
    text(s, 0.32, 5.36, 3.20, 0.26, "计算–通信访存冲突", 14, True, NAVY)
    rrect(s, 0.32, 5.64, 6.28, 1.22, RED_BG, "E7B4B4", 1.0)
    rrect(s, 6.74, 5.64, 6.28, 1.22, TEAL_BG, "B7D9D6", 1.0)

    # left path
    box_y = 5.76
    for i, (lab, col) in enumerate((("GM", NAVY), ("UB", RED), ("远端", NAVY))):
        x = 0.48 + i * 1.15
        rrect(s, x, box_y, 0.92, 0.36, WHITE, col, 1.0)
        text(s, x, box_y, 0.92, 0.36, lab, 11, True, col, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 2:
            text(s, x + 0.90, box_y, 0.28, 0.36, "→", 14, True, RED, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 3.95, 5.74, 2.45, 0.40, "AllReduce n=8\n28 次访问", 12, True, RED, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    text(s, 0.48, 6.20, 5.95, 0.54, "每笔经 256 KB UB 中转。软同步反复把 flag 拷进 UB。\n通信和计算抢 HBM，也抢同一块 UB。", 11, False, INK)

    for i, (lab, col) in enumerate((("远端", NAVY), ("MS 4KB", TEAL), ("HBM", NAVY))):
        x = 6.90 + i * 1.20
        rrect(s, x, box_y, 0.98, 0.36, WHITE, col, 1.0)
        text(s, x, box_y, 0.98, 0.36, lab, 11, True, col, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 2:
            text(s, x + 0.96, box_y, 0.26, 0.36, "→", 14, True, TEAL, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 10.50, 5.74, 2.30, 0.40, "同一 AllReduce\n9 次访问", 12, True, TEAL, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    text(s, 6.90, 6.20, 5.95, 0.54, "归约落在片上 MemorySlice。\n官方口径：AllReduce 访存约降一个数量级。", 11, False, INK)

    text(
        s,
        0.32,
        6.96,
        12.70,
        0.22,
        "AIV 用核、用在途、用 UB 换百 ns。CCU 接上 UB MEM 后，百 ns 还在，这三样还给计算。",
        13,
        True,
        NAVY,
    )
    text(
        s,
        0.32,
        7.20,
        12.70,
        0.22,
        "示意口径：往返按百 ns 取 100 ns。当前基线 CCU 仅 UB_CTP；TO BE 指 CCU 支持 UB MEM。CCU 仍受 Channel 120、AlltoAllV 建议 ≤16P 约束。",
        10,
        False,
        MUTED,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
