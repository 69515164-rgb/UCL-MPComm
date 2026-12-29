#!/usr/bin/env python3
"""One-slide compare: MegaMoE AS IS AIV UB MEM vs TO BE CCU UB MEM."""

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


def rrect(slide, x, y, w, h, fill, line=NAVY, lw=1.15):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(lw)
    try:
        shape.adjustments[0] = 0.08
    except Exception:
        pass
    return shape


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 7.5, WHITE)

    text(s, 0.32, 0.12, 12.6, 0.34, "MegaMoE：AIV UB MEM 与 CCU UB MEM", 22, True, NAVY)
    rect(s, 0.32, 0.48, 1.20, 0.035, RED)
    text(
        s,
        0.32,
        0.54,
        12.6,
        0.24,
        "DeepGEMM-Ascend fd5d22d · 32 AIC + 64 AIV · mix(1,2) · 每 AIV UB 256 KB · Dispatch 拉 FP8，Combine 回推 BF16",
        12,
        False,
        MUTED,
    )

    rrect(s, 0.32, 0.86, 6.28, 0.40, RED, RED, 1.0)
    text(s, 0.32, 0.90, 6.28, 0.32, "AS IS    AIV 做 UB MEM", 16, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    rrect(s, 6.74, 0.86, 6.28, 0.40, TEAL, TEAL, 1.0)
    text(s, 6.74, 0.90, 6.28, 0.32, "TO BE    CCU 做 UB MEM", 16, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    text(s, 0.32, 1.36, 1.15, 0.26, "占核", 14, True, NAVY)
    rrect(s, 0.32, 1.64, 6.28, 1.58, RED_BG, "E7B4B4", 1.0)
    rrect(s, 6.74, 1.64, 6.28, 1.58, TEAL_BG, "B7D9D6", 1.0)
    text(s, 0.48, 1.74, 5.95, 0.28, "融合核占满 32 AIC + 64 AIV", 14, True, RED)
    text(s, 0.48, 2.06, 5.95, 1.02, "AIV1 在同一循环里做 SwiGLU、Dispatch 拉取和 Combine 回推。\nAIV0 做元数据、路由 FP4 展开，大批量时还做提前归约。\n通信没有单独占核，但 AIV1 不能同时做计算和通信。", 12, False, INK)
    text(s, 6.90, 1.74, 5.95, 0.28, "通信离开 AIV，计算核仍做原来的计算", 14, True, TEAL)
    text(s, 6.90, 2.06, 5.95, 1.02, "CCU 做 Dispatch、Combine 回推和 Combine 归约。\nAIV1 做 SwiGLU；传入 rms_weight 时再做 RMSNorm。\nAIV0 仍把路由 FP4 展开到 L1B。AIC 仍做 GEMM。", 12, False, INK)

    text(s, 0.32, 3.34, 2.40, 0.26, "占在途", 14, True, NAVY)
    rrect(s, 0.32, 3.62, 6.28, 1.42, RED_BG, "E7B4B4", 1.0)
    rrect(s, 6.74, 3.62, 6.28, 1.42, TEAL_BG, "B7D9D6", 1.0)
    text(s, 0.48, 3.72, 5.95, 0.26, "Dispatch 在途停在 AIV1 的 3 级 UB", 13, True, RED)
    text(s, 0.48, 4.04, 5.95, 0.86, "每级只放 1 行 FP8 token。32 个 AIV1 合计最多 96 行。\n大批量且打开提前归约时，Combine 回推也只有 3 级。\nAIV1 去做 SwiGLU 时，下一块拉取会停住。", 12, False, INK)
    text(s, 6.90, 3.72, 5.95, 0.26, "远端在途改由 CCU 维持", 13, True, TEAL)
    text(s, 6.90, 4.04, 5.95, 0.86, "Dispatch 和 Combine 的在途不再占 AIV1 的 3 级 UB。\nAIV1 的 UB 留给 SwiGLU 和可选的 RMSNorm。\n仓内没有 CCU 实测，在途深度不写成具体笔数。", 12, False, INK)

    text(s, 0.32, 5.16, 3.40, 0.26, "计算与通访存冲突", 14, True, NAVY)
    rrect(s, 0.32, 5.44, 6.28, 1.28, RED_BG, "E7B4B4", 1.0)
    rrect(s, 6.74, 5.44, 6.28, 1.28, TEAL_BG, "B7D9D6", 1.0)

    box_y = 5.56
    for i, (lab, col) in enumerate((("对端 GM", NAVY), ("AIV1 UB", RED), ("本地环缓", NAVY))):
        x = 0.48 + i * 1.85
        rrect(s, x, box_y, 1.55, 0.32, WHITE, col, 1.0)
        text(s, x, box_y, 1.55, 0.32, lab, 11, True, col, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 2:
            text(s, x + 1.52, box_y, 0.32, 0.32, "→", 14, True, RED, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 0.48, 5.96, 5.95, 0.64, "Dispatch 经 MTE2 进 UB，再经 MTE3 写本地。Combine 回推反向走同一块 UB。SwiGLU 也用这块 UB。", 12, False, INK)

    for i, (lab, col) in enumerate((("对端 GM", NAVY), ("CCU", TEAL), ("本地环缓", NAVY))):
        x = 6.90 + i * 1.85
        rrect(s, x, box_y, 1.55, 0.32, WHITE, col, 1.0)
        text(s, x, box_y, 1.55, 0.32, lab, 11, True, col, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 2:
            text(s, x + 1.52, box_y, 0.32, 0.32, "→", 14, True, TEAL, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 6.90, 5.96, 5.95, 0.64, "CCU 按 UB MEM 读写对称内存。AIV1 的 UB 不再给远端拷贝中转。链路字节数不变，回推仍是拉取的 2 倍。", 12, False, INK)

    text(
        s,
        0.32,
        6.84,
        12.70,
        0.22,
        "刷新依据是 MegaMoE 源码路径。CCU 支持 UB MEM 仍是假设，不是当前仓库里的实现。",
        13,
        True,
        NAVY,
    )
    text(
        s,
        0.32,
        7.10,
        12.70,
        0.28,
        "AS IS：AIV1 用 MTE2/MTE3 直接读写对端对称内存。TO BE：CCU 接手 Dispatch、Combine 回推和归约。物理搬运仍在。",
        11,
        False,
        MUTED,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
