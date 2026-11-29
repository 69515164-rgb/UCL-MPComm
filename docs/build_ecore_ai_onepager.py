#!/usr/bin/env python3
"""One editable slide: AI-scenario eCore — why long-haul, how it is built, why SRv6.

Native shapes and a table, so the deck can be edited in PowerPoint.
Sources are the public talks only: OCP 2025 (Dennis Cai for Roy Jiang),
OCP 2026 (Yuanchao Su / Clarence Filsfils), Cisco's 2026-10-12 quote,
and Clarence's 2026-11-09 note.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

OUT = Path(__file__).resolve().parent / "ecore-ai-onepager.pptx"

W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = RGBColor(0xF6, 0xF4, 0xEF)
INK = RGBColor(0x1B, 0x24, 0x30)
MUTED = RGBColor(0x5C, 0x66, 0x70)
TEAL = RGBColor(0x0F, 0x6E, 0x6B)
TEAL_SOFT = RGBColor(0xE4, 0xF2, 0xF1)
TEAL_MID = RGBColor(0x1A, 0x8A, 0x86)
NAVY = RGBColor(0x1C, 0x31, 0x44)
NAVY_SOFT = RGBColor(0xE7, 0xEC, 0xF1)
CORAL = RGBColor(0xC4, 0x49, 0x3A)
GOLD = RGBColor(0x8A, 0x62, 0x18)
GOLD_SOFT = RGBColor(0xFB, 0xF3, 0xE0)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xDC, 0xD6, 0xCC)
SOFT = RGBColor(0xF3, 0xF0, 0xE8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CHIP = RGBColor(0xF7, 0xF1, 0xE4)


def rgb(c: RGBColor) -> str:
    return f"{c[0]:02X}{c[1]:02X}{c[2]:02X}"


def style_run(run, size, color, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = rpr.makeelement(qn(tag), {})
            rpr.append(el)
        el.set("typeface", FONT)


def _zero_para(p, align):
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)


def fill_frame(tf, text, size, color, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE):
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        _zero_para(p, align)
        run = p.add_run()
        run.text = line
        style_run(run, size, color, bold)


def add_rect(slide, x, y, w, h, fill, line=None, radius=0.08, line_pt=0.75):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_pt)
    return shape


def add_text(slide, x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    fill_frame(tf, text, size, color, bold, align, anchor)
    return box


def add_node(slide, x, y, w, h, text, fill, fg, size=10, bold=True, radius=0.18):
    shape = add_rect(slide, x, y, w, h, fill, radius=radius)
    tf = shape.text_frame
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    fill_frame(tf, text, size, fg, bold, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    return shape


def set_cell_border(cell, color="DCD6CC", width_emu=5080):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for child in list(tc_pr):
            if child.tag == qn(f"a:{edge}"):
                tc_pr.remove(child)
        tc_pr.append(
            parse_xml(
                f'<a:{edge} xmlns:a="{ns}" w="{width_emu}" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:{edge}>'
            )
        )


def paint_cell(cell, text, size, color, fill, bold=False, align=PP_ALIGN.LEFT):
    cell.fill.solid()
    cell.fill.fore_color.rgb = fill
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.06)
    cell.margin_right = Inches(0.04)
    cell.margin_top = Inches(0.02)
    cell.margin_bottom = Inches(0.02)
    tf = cell.text_frame
    tf.word_wrap = True
    lines = text.split("\n")
    p = tf.paragraphs[0]
    _zero_para(p, align)
    run = p.add_run()
    run.text = lines[0]
    style_run(run, size, color, bold)
    for extra in lines[1:]:
        p2 = tf.add_paragraph()
        _zero_para(p2, align)
        r2 = p2.add_run()
        r2.text = extra
        style_run(r2, size, color, bold)
    set_cell_border(cell)


def add_table(slide, x, y, w, h, rows, col_w, fills, colors, bolds, size=10):
    n_r, n_c = len(rows), len(rows[0])
    shape = slide.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    for i, cw in enumerate(col_w):
        table.columns[i].width = Inches(cw)
    row_h = Inches(h / n_r)
    for r in range(n_r):
        table.rows[r].height = row_h
        for c in range(n_c):
            paint_cell(
                table.cell(r, c),
                rows[r][c],
                size,
                colors[r][c],
                fills[r][c],
                bolds[r][c],
                PP_ALIGN.LEFT if c else PP_ALIGN.CENTER,
            )
    return shape


def flow(slide, x, y, w, h, labels, fill, fg, size=9):
    n = len(labels)
    gap = 0.16
    bw = (w - gap * (n - 1)) / n
    for i, label in enumerate(labels):
        add_node(slide, x + i * (bw + gap), y, bw, h, label, fill, fg, size=size, radius=0.2)
        if i < n - 1:
            add_text(
                slide,
                x + i * (bw + gap) + bw,
                y,
                gap,
                h,
                "›",
                12,
                fill,
                True,
                PP_ALIGN.CENTER,
                MSO_ANCHOR.MIDDLE,
            )


def column(slide, x, y, w, h):
    return add_rect(slide, x, y, w, h, CARD, LINE, radius=0.04, line_pt=1.0)


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "AI 场景 eCore：动因、组网、SRv6"
    prs.core_properties.subject = "阿里云 eCore 公开演讲口径，一页洞察"
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG

    add_rect(slide, 0, 0, W, 0.06, TEAL, radius=0.0)

    add_text(slide, 0.28, 0.12, 8.2, 0.24, "阿里云 eCore  ·  AI 场景", 12, TEAL, True)
    add_text(
        slide,
        8.4,
        0.12,
        4.65,
        0.24,
        "公开口径  2025-10  →  2026-11",
        11,
        MUTED,
        False,
        PP_ALIGN.RIGHT,
    )
    add_text(
        slide,
        0.28,
        0.36,
        12.8,
        0.36,
        "电力把作业拆到多园；两张专网都用盒式；SRv6 把路径写进地址",
        22,
        INK,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    x0, y0, gap = 0.22, 0.84, 0.12
    cw = (W - 0.44 - 2 * gap) / 3
    ch = 6.22
    xs = [x0 + i * (cw + gap) for i in range(3)]

    # ---------- 1. why long-haul ----------
    column(slide, xs[0], y0, cw, ch)
    add_rect(slide, xs[0], y0, cw, 0.36, TEAL, radius=0.04)
    add_text(slide, xs[0] + 0.14, y0, cw - 0.28, 0.36, "1    为什么一定要跨园", 14, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(
        slide,
        xs[0] + 0.14,
        y0 + 0.42,
        cw - 0.28,
        0.52,
        "算力跟着电力走。\n同一个作业、同一份 KV，都要离开本园区。",
        12,
        INK,
        True,
        anchor=MSO_ANCHOR.TOP,
    )

    reasons = [
        ("1", "电力上限", "一个园区放不下这批加速器"),
        ("2", "拆到区域网", "集群分散，拓扑不对称，带宽稀缺"),
        ("3", "作业跨站", "拥塞、时延、恢复直接打到算力利用率"),
        ("4", "Token 要池化", "PD 与 KV 的生成、传输、消费分开"),
    ]
    ry = y0 + 0.96
    rh, rgap = 0.58, 0.08
    for i, (n, title, desc) in enumerate(reasons):
        yy = ry + i * (rh + rgap)
        add_rect(slide, xs[0] + 0.14, yy, cw - 0.28, rh, TEAL_SOFT, radius=0.12)
        add_node(slide, xs[0] + 0.22, yy + 0.12, 0.34, 0.34, n, TEAL, WHITE, size=12, radius=0.5)
        add_text(slide, xs[0] + 0.66, yy + 0.06, cw - 0.92, 0.24, title, 13, TEAL, True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, xs[0] + 0.66, yy + 0.30, cw - 0.92, 0.22, desc, 11, INK, anchor=MSO_ANCHOR.MIDDLE)

    by = y0 + 3.62
    add_text(slide, xs[0] + 0.14, by, cw - 0.28, 0.24, "网络各自管一段", 11, MUTED, True)
    bands = [
        (SOFT, MUTED, "园区内", "HPN / TPN，不出园区"),
        (TEAL_SOFT, TEAL, "跨园", "eCore，区域网上的作业路径"),
        (GOLD_SOFT, GOLD, "考核", "TTFT · TPOT · TPS，专网、单租户"),
    ]
    for i, (bg, fg, k, v) in enumerate(bands):
        yy = by + 0.28 + i * 0.62
        add_rect(slide, xs[0] + 0.14, yy, cw - 0.28, 0.54, bg, radius=0.12)
        add_text(slide, xs[0] + 0.26, yy, 0.85, 0.54, k, 12, fg, True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, xs[0] + 1.12, yy, cw - 1.42, 0.54, v, 12, INK, anchor=MSO_ANCHOR.MIDDLE)

    add_rect(slide, xs[0] + 0.14, y0 + 5.78, cw - 0.28, 0.34, TEAL, radius=0.1)
    add_text(
        slide,
        xs[0] + 0.22,
        y0 + 5.78,
        cw - 0.44,
        0.34,
        "这一跳在区域网：Region 对 Region",
        12,
        WHITE,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )

    # ---------- 2. topology and boxes ----------
    column(slide, xs[1], y0, cw, ch)
    add_rect(slide, xs[1], y0, cw, 0.36, NAVY, radius=0.04)
    add_text(slide, xs[1] + 0.14, y0, cw - 0.28, 0.36, "2    两张网，同一类盒式", 14, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.42,
        "AI 网把全国核心收成一层；公有云仍保留 EC 平面。",
        12,
        INK,
        True,
    )

    add_text(slide, xs[1] + 0.14, y0 + 0.90, 2.3, 0.22, "AI  Scale-across", 12, TEAL, True)
    add_text(slide, xs[1] + 2.2, y0 + 0.90, cw - 2.36, 0.22, "64×800GE", 11, TEAL, False, PP_ALIGN.RIGHT)
    flow(
        slide,
        xs[1] + 0.14,
        y0 + 1.16,
        cw - 0.28,
        0.42,
        ["AZ", "eSR ×16", "核心收成", "对端"],
        TEAL,
        WHITE,
        size=10,
    )
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 1.62,
        cw - 0.28,
        0.36,
        "链路 400/800G。eSR 与核心之间是 EAR ×16。单租户。",
        10,
        MUTED,
    )

    add_text(slide, xs[1] + 0.14, y0 + 2.04, 2.4, 0.22, "公有云  eCore", 12, NAVY, True)
    add_text(slide, xs[1] + 2.2, y0 + 2.04, cw - 2.36, 0.22, "128×100/400GE", 11, NAVY, False, PP_ALIGN.RIGHT)
    flow(
        slide,
        xs[1] + 0.14,
        y0 + 2.30,
        cw - 0.28,
        0.42,
        ["DC", "ESR ×16", "EC 平面", "对端"],
        NAVY,
        WHITE,
        size=10,
    )
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 2.76,
        cw - 0.28,
        0.40,
        "链路 100/400G。IS-IS 只在该平面的 EC 之间，域约传统的 1/100。一平面 4–8 台盒式。",
        10,
        MUTED,
    )

    dev_y = y0 + 3.26
    dev_w = cw - 0.28
    dev_rows = [
        ["代", "盒子", "状态"],
        ["一代", "Q200\n12.8T 盒式", "2023 起量\nDCI 跑 SONiC"],
        ["二代", "P200 Quantum Cat\n128×400 或 64×800", "2026-10 大规模\n自研系统 + SONiC"],
        ["下一档", "102.4T", "幻灯片标为未来"],
    ]
    dev_fills = [
        [NAVY, NAVY, NAVY],
        [SOFT, SOFT, SOFT],
        [GOLD_SOFT, GOLD_SOFT, GOLD_SOFT],
        [CARD, CARD, CARD],
    ]
    dev_colors = [
        [WHITE, WHITE, WHITE],
        [INK, INK, INK],
        [INK, INK, INK],
        [MUTED, MUTED, MUTED],
    ]
    dev_bolds = [
        [True, True, True],
        [True, False, False],
        [True, True, True],
        [True, False, False],
    ]
    add_table(
        slide,
        xs[1] + 0.14,
        dev_y,
        dev_w,
        2.05,
        dev_rows,
        [dev_w * 0.16, dev_w * 0.44, dev_w * 0.40],
        dev_fills,
        dev_colors,
        dev_bolds,
        size=10,
    )
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 5.40,
        cw - 0.28,
        0.68,
        "2023 内层核心，Clarence 记为 IOS XR；DCI 与二代为 SONiC。AI 网用 64×800GE。另有博通商用盒备选。",
        10,
        MUTED,
    )

    # ---------- 3. why SRv6 ----------
    column(slide, xs[2], y0, cw, ch)
    add_rect(slide, xs[2], y0, cw, 0.36, CORAL, radius=0.04)
    add_text(slide, xs[2] + 0.14, y0, cw - 0.28, 0.36, "3    为什么用 SRv6", 14, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.42,
        "路径写进 128 位地址。白盒只留 SRv6 和 BGP。",
        12,
        INK,
        True,
    )

    cmp_rows = [
        ["", "旧 AGN", "eCore"],
        ["协议", "MPLS，多套信令", "只留 SRv6 + BGP"],
        ["选路", "约 64 个 DSCP\n绑在区分服务上", "128 位 SID\n按前缀或按作业"],
        ["谁指定", "边缘按 DSCP 引流", "控制器下发 SID\n端点只带这个地址"],
        ["交付", "大框半年到两年", "团队 <10 人\n开发天级，发布周级"],
    ]
    cmp_fills = [
        [SOFT, SOFT, CORAL],
        [SOFT, CARD, TEAL_SOFT],
        [SOFT, CARD, TEAL_SOFT],
        [SOFT, CARD, TEAL_SOFT],
        [SOFT, CARD, TEAL_SOFT],
    ]
    cmp_colors = [
        [MUTED, MUTED, WHITE],
        [INK, MUTED, INK],
        [INK, MUTED, INK],
        [INK, MUTED, INK],
        [INK, MUTED, INK],
    ]
    cmp_bolds = [
        [True, True, True],
        [True, False, True],
        [True, False, True],
        [True, False, True],
        [True, False, True],
    ]
    cmp_w = cw - 0.24
    add_table(
        slide,
        xs[2] + 0.12,
        y0 + 0.94,
        cmp_w,
        2.55,
        cmp_rows,
        [cmp_w * 0.16, cmp_w * 0.40, cmp_w * 0.44],
        cmp_fills,
        cmp_colors,
        cmp_bolds,
        size=10,
    )

    add_text(slide, xs[2] + 0.14, y0 + 3.58, cw - 0.28, 0.22, "AI 网上的一条作业", 11, CORAL, True)
    flow(
        slide,
        xs[2] + 0.12,
        y0 + 3.84,
        cw - 0.24,
        0.46,
        ["作业", "BTH/BSID", "uA·uN", "BFD"],
        CORAL,
        WHITE,
        size=10,
    )
    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 4.34,
        cw - 0.28,
        0.52,
        "网络把 BSID 展开成主路径。echo BFD 盯这条路径，备份路径另备。P200 / Q4D 支持。",
        10,
        MUTED,
    )

    chips = [
        ("CAPEX −50%", "2025 结果页"),
        ("特性约 10×", "周级交付"),
        ("IGP 域 1/100", "只缩 EC 平面"),
        ("故障域 O(10)", "2026 AI 网"),
    ]
    chip_w = (cw - 0.28 - 0.08 * 3) / 4
    for i, (a, b) in enumerate(chips):
        cx = xs[2] + 0.14 + i * (chip_w + 0.08)
        add_rect(slide, cx, y0 + 4.92, chip_w, 0.62, CHIP, radius=0.15)
        add_text(slide, cx + 0.04, y0 + 4.94, chip_w - 0.08, 0.32, a, 9, GOLD, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        add_text(slide, cx + 0.04, y0 + 5.22, chip_w - 0.08, 0.28, b, 8, MUTED, False, PP_ALIGN.CENTER, MSO_ANCHOR.TOP)

    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 5.62,
        cw - 0.28,
        0.48,
        "公有云 SID 带 VPN 和 TE 等级。\nAI 专网的 SID 只表作业路径。",
        11,
        INK,
        True,
    )

    add_text(
        slide,
        0.22,
        7.14,
        12.9,
        0.28,
        "口径：OCP 2025-10 Dennis Cai 代 Roy Jiang；OCP 2026-10 苏远超 / Clarence；思科 2026-10-12 Dennis 引语；Clarence 2026-11-09。×16、O(10)、大规模、CAPEX 与 10× 均为演讲数字，不是全网普查。传输墙速率不计入。",
        9,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
