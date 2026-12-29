#!/usr/bin/env python3
"""Chip architecture slides: CCU issues UB Memory for MegaMoE."""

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
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, RED_BG, NAVY_BG, GOLD_BG = "E7F4F3", "FDECEC", "E8EEF5", "F8F1E3"
SLATE = "EEF1F4"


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


def rrect(slide, x, y, w, h, fill, line=None, lw=1.0, radius=0.08):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    shape.adjustments[0] = radius
    return shape


def chip(slide, x, y, w, h, label, fill, fg=WHITE, size=11):
    rrect(slide, x, y, w, h, fill, radius=0.12)
    text(slide, x + 0.04, y, w - 0.08, h, label, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def box(slide, x, y, w, h, label, fill, fg, line, size=11):
    rrect(slide, x, y, w, h, fill, line, 1.15, 0.10)
    text(slide, x + 0.04, y, w - 0.08, h, label, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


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


def arrow_up(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.UP_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def header(slide, title, subtitle):
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    text(slide, 0.28, 0.10, 12.7, 0.32, title, 22, True, NAVY)
    rect(slide, 0.28, 0.44, 1.10, 0.03, RED)
    text(slide, 0.28, 0.50, 12.7, 0.22, subtitle, 12, False, MUTED)


def build_arch(slide):
    header(
        slide,
        "CCU 支持 UB MEM：芯片架构",
        "按昇腾 950 白皮书的 Die 划分。CCU 仍在 IO Die，新增 UB MEM 发射口。假设路径，仓内无实测。",
    )

    # Local package
    rrect(slide, 0.28, 0.82, 9.70, 6.22, SLATE, "C5CDD6", 1.25, 0.04)
    text(slide, 0.42, 0.90, 4.2, 0.26, "本卡  昇腾 950", 14, True, NAVY)

    # AI Die
    rrect(slide, 0.46, 1.24, 5.86, 2.92, WHITE, NAVY, 1.25, 0.05)
    text(slide, 0.58, 1.30, 2.4, 0.24, "AI Die", 13, True, NAVY)
    text(slide, 3.20, 1.30, 2.96, 0.24, "32 AIC + 64 AIV", 11, False, MUTED, PP_ALIGN.RIGHT)

    box(slide, 0.62, 1.62, 1.76, 1.10, "AIC\nLinear1 / Linear2\n读本地环缓", NAVY_BG, NAVY, NAVY, 12)
    box(slide, 2.50, 1.62, 1.76, 1.10, "AIV0\nFP4 展开\n写 L1B", GOLD_BG, GOLD, GOLD, 12)
    box(slide, 4.38, 1.62, 1.76, 1.10, "AIV1\nSwiGLU\nRMSNorm", GOLD_BG, GOLD, GOLD, 12)

    box(slide, 0.62, 2.86, 2.64, 0.56, "AIV1 Unified Buffer\n256 KB，只给计算", GOLD_BG, GOLD, GOLD, 11)
    box(slide, 3.40, 2.86, 2.74, 0.56, "L2 Cache  128 MB\n服务 AIC / AIV", NAVY_BG, NAVY, NAVY, 11)
    text(slide, 0.62, 3.50, 5.52, 0.50, "AIC 等环缓块就绪后再读。AIV1 只做本地计算和写回。", 12, False, INK)

    # GM
    rrect(slide, 0.46, 4.30, 5.86, 1.28, WHITE, NAVY, 1.25, 0.05)
    text(slide, 0.58, 4.36, 3.2, 0.22, "片上内存 / GM", 13, True, NAVY)
    chip(slide, 0.62, 4.66, 1.76, 0.74, "routed.l1_acts\nDispatch 环缓", NAVY, WHITE, 11)
    chip(slide, 2.50, 4.66, 1.76, 0.74, "routed.l2_acts\nSwiGLU 输出", GOLD, WHITE, 11)
    chip(slide, 4.38, 4.66, 1.76, 0.74, "combine_input\n元数据 / 标志", TEAL, WHITE, 11)

    # IO Die
    rrect(slide, 6.86, 1.24, 2.92, 4.34, WHITE, TEAL, 1.25, 0.05)
    text(slide, 6.98, 1.30, 2.68, 0.24, "IO Die", 13, True, TEAL)

    box(slide, 7.02, 1.60, 2.60, 0.42, "STARS  调度 CCU", NAVY_BG, NAVY, NAVY, 11)

    rrect(slide, 7.02, 2.14, 2.60, 2.20, TEAL_BG, TEAL, 1.15, 0.08)
    text(slide, 7.08, 2.18, 2.48, 0.22, "CCU", 13, True, TEAL, PP_ALIGN.CENTER)
    chip(slide, 7.12, 2.44, 1.16, 0.46, "Slice\n4 KB", TEAL, WHITE, 10)
    chip(slide, 8.36, 2.44, 1.16, 0.46, "Reduce\n8 路", TEAL, WHITE, 10)
    chip(slide, 7.12, 2.98, 1.16, 0.46, "URMA\n大块", "5C6570", WHITE, 10)
    chip(slide, 8.36, 2.98, 1.16, 0.46, "UB MEM\n新增", RED, WHITE, 10)
    chip(slide, 7.12, 3.52, 2.40, 0.36, "Gather / 在途 / Fence", TEAL, WHITE, 11)
    text(slide, 7.12, 3.92, 2.40, 0.32, "base + offsets[rank]", 11, False, INK, PP_ALIGN.CENTER)

    box(slide, 7.02, 4.46, 2.60, 0.42, "Memory Decoder", TEAL_BG, TEAL, TEAL, 12)
    box(slide, 7.02, 5.00, 2.60, 0.42, "UB Port", TEAL, WHITE, TEAL, 13)

    # GM <-> CCU
    arrow_right(slide, 6.38, 4.78, 0.42, 0.20, TEAL)
    arrow_left(slide, 6.38, 5.06, 0.42, 0.20, TEAL)
    text(slide, 6.28, 5.30, 0.62, 0.22, "GM 口", 10, True, TEAL, PP_ALIGN.CENTER)

    text(slide, 0.46, 5.74, 5.86, 1.10, "AIC / AIV 继续走本地 GM 和 L2。\n远端行由 CCU 直接读写 GM。\nAIV1 UB 只留给 SwiGLU 和 RMSNorm。", 13, False, INK)
    text(slide, 6.86, 5.74, 2.92, 1.10, "Load / Store / Atomic\n经 Decoder 出 UB Port。\nURMA 继续做大块搬运。", 13, False, INK)

    # Remote
    rrect(slide, 10.22, 1.24, 2.84, 5.80, WHITE, RED, 1.25, 0.05)
    text(slide, 10.34, 1.32, 2.60, 0.24, "对端芯片", 13, True, RED)
    box(slide, 10.40, 1.70, 2.48, 0.78, "对端 GM\ninput.acts / scale", RED_BG, RED, RED, 12)
    box(slide, 10.40, 2.62, 2.48, 0.78, "对端 GM\ncombine_input", RED_BG, RED, RED, 12)
    box(slide, 10.40, 3.54, 2.48, 0.78, "对端 GM\n元数据 / 标志", RED_BG, RED, RED, 12)
    box(slide, 10.40, 4.46, 2.48, 0.78, "对端 UMMU\n地址翻译 / 权限", WHITE, RED, RED, 12)
    text(slide, 10.34, 5.40, 2.60, 0.70, "UB Memory\n跨卡同步访存", 13, True, RED, PP_ALIGN.CENTER)
    text(slide, 10.34, 6.20, 2.60, 0.64, "Dispatch 读对端 token\nCombine 写对端结果", 12, False, INK, PP_ALIGN.CENTER)

    arrow_right(slide, 9.68, 5.10, 0.48, 0.22, TEAL)
    text(slide, 9.62, 5.36, 0.60, 0.22, "UB", 11, True, TEAL, PP_ALIGN.CENTER)

    text(slide, 0.28, 7.16, 12.7, 0.22, "白皮书：UB Memory 由 Core 或调度器发起。本图把发起方扩到 CCU。物理链路仍是 UB Port。", 11, False, MUTED)


def path_row(slide, y, title, nodes, color, note):
    text(slide, 0.28, y, 1.70, 0.70, title, 13, True, color, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    x = 2.05
    for i, (label, w) in enumerate(nodes):
        box(slide, x, y, w, 0.70, label, WHITE, color, color, 12)
        x += w
        if i < len(nodes) - 1:
            arrow_right(slide, x + 0.04, y + 0.24, 0.28, 0.20, color)
            x += 0.38
    text(slide, 2.05, y + 0.74, 10.9, 0.24, note, 11, False, MUTED)


def build_path(slide):
    header(
        slide,
        "MegaMoE 在该架构上的数据路径",
        "Dispatch 拉 FP8，Combine 回推 BF16。测试 hidden=7168 时，一行 Dispatch 已超过 4 KB MemorySlice。",
    )

    rrect(slide, 0.28, 0.84, 12.76, 1.28, TEAL_BG, "B7D9D6")
    path_row(
        slide,
        0.96,
        "Dispatch\n拉取",
        [("对端 GM\nFP8 token", 2.10), ("CCU\nUB MEM Load", 2.20), ("本地 GM\nrouted.l1_acts", 2.30), ("AIC\nLinear1", 1.80)],
        TEAL,
        "CCU 按 metadata 间接寻址。写完环缓后发布块就绪，AIC 再读。",
    )

    rrect(slide, 0.28, 2.28, 12.76, 1.28, "F8F1E3", "E2D3B0")
    path_row(
        slide,
        2.40,
        "SwiGLU\n本地",
        [("AIC FIX\nLinear1 结果", 2.10), ("AIV1 UB\n256 KB", 2.20), ("本地 GM\nrouted.l2_acts", 2.30), ("AIC\nLinear2", 1.80)],
        GOLD,
        "这条路径留在 AI Die。AIV1 只做计算和本地写回。",
    )

    rrect(slide, 0.28, 3.72, 12.76, 1.28, RED_BG, "E7B4B4")
    path_row(
        slide,
        3.84,
        "Combine\n回推",
        [("本地 GM\nLinear2 输出", 2.10), ("CCU\nUB MEM Store", 2.20), ("对端 GM\ncombine_input", 2.30), ("对端\n完成前缀", 1.80)],
        RED,
        "BF16 行宽是 Dispatch 的 2 倍。载荷写完后再写标志。",
    )

    rrect(slide, 0.28, 5.16, 12.76, 1.28, NAVY_BG, "C5D0DE")
    path_row(
        slide,
        5.28,
        "Combine\n归约",
        [("本地 GM\ncombine_input", 2.10), ("CCU\nReduce Unit", 2.20), ("本地 GM\n归约结果", 2.30), ("AIV1\nRMSNorm", 1.80)],
        NAVY,
        "测试 topk=6 加 1 个共享专家，落在 CCU 最多 8 路 ADD 内。RMSNorm 仍由 AIV1 做。",
    )

    text(slide, 0.28, 6.60, 12.76, 0.46, "AIV0 仍把 FP4 权重展开进 L1B。元数据计算可留在 AIV0，对端写记录和计数可改由 CCU 的 Store / Atomic 发出。", 12, False, INK)
    text(slide, 0.28, 7.14, 12.76, 0.22, "来源：昇腾 950 白皮书 4.6 节，CANN 9.2 通信引擎矩阵，DeepGEMM-Ascend mega_moe.hpp。", 11, False, MUTED)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    build_arch(prs.slides.add_slide(blank))
    build_path(prs.slides.add_slide(blank))
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
