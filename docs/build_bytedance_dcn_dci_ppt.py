#!/usr/bin/env python3
"""Two editable slides: ByteDance DCN and DCI from Force 2025 and OCP China 2026.

Native shapes, so the deck can be edited in PowerPoint.
Force 2025-12-18 is the veRoCE launch. OCP China Day 2026-07-09 is Gao Xiaojun's
megawatt rack talk. Neither event publishes a DCI router topology.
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

OUT = Path(__file__).resolve().parent / "bytedance-dcn-dci.pptx"

W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = RGBColor(0xF6, 0xF4, 0xEF)
INK = RGBColor(0x1B, 0x24, 0x30)
MUTED = RGBColor(0x5C, 0x66, 0x70)
TEAL = RGBColor(0x0F, 0x6E, 0x6B)
TEAL_SOFT = RGBColor(0xE4, 0xF2, 0xF1)
NAVY = RGBColor(0x1C, 0x31, 0x44)
CORAL = RGBColor(0xC4, 0x49, 0x3A)
GOLD = RGBColor(0x8A, 0x62, 0x18)
GOLD_SOFT = RGBColor(0xFB, 0xF3, 0xE0)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xDC, 0xD6, 0xCC)
SOFT = RGBColor(0xF3, 0xF0, 0xE8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CHIP = RGBColor(0xF7, 0xF1, 0xE4)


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
    for i, line in enumerate(text.split("\n")):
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
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    fill_frame(tf, text, size, fg, bold, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    return shape


def set_cell_border(cell, color="DCD6CC"):
    tc_pr = cell._tc.get_or_add_tcPr()
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for child in list(tc_pr):
            if child.tag == qn(f"a:{edge}"):
                tc_pr.remove(child)
        tc_pr.append(
            parse_xml(
                f'<a:{edge} xmlns:a="{ns}" w="5080" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:{edge}>'
            )
        )


def paint_cell(cell, text, size, color, fill, bold=False, align=PP_ALIGN.LEFT):
    cell.fill.solid()
    cell.fill.fore_color.rgb = fill
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.05)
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
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    for i, cw in enumerate(col_w):
        table.columns[i].width = Inches(cw)
    row_h = Inches(h / len(rows))
    for r, row in enumerate(rows):
        table.rows[r].height = row_h
        for c, val in enumerate(row):
            paint_cell(table.cell(r, c), val, size, colors[r][c], fills[r][c], bolds[r][c])
    return shape


def flow(slide, x, y, w, h, labels, fill, fg, size=10):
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


def banner(slide, x, y, w, text, fill):
    add_rect(slide, x, y, w, 0.36, fill, radius=0.04)
    add_text(slide, x + 0.14, y, w - 0.28, 0.36, text, 14, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)


def new_slide(prs, kicker, title):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    add_rect(slide, 0, 0, W, 0.06, TEAL, radius=0.0)
    add_text(slide, 0.28, 0.12, 9.2, 0.22, kicker, 12, TEAL, True)
    add_text(slide, 0.28, 0.34, 12.8, 0.36, title, 22, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    return slide


def cols():
    x0, y0, gap = 0.22, 0.82, 0.12
    cw = (W - 0.44 - 2 * gap) / 3
    return x0, y0, cw, 6.24, [x0 + i * (cw + gap) for i in range(3)]


def slide_dcn(prs):
    slide = new_slide(
        prs,
        "字节跳动 DCN  ·  Force 2025-12-18  ·  OCP 中国站 2026-07-09",
        "传输用有损多路径，机柜从铜 Scale-up 走向 NPO",
    )
    x0, y0, cw, ch, xs = cols()

    column(slide, xs[0], y0, cw, ch)
    banner(slide, xs[0], y0, cw, "1    网怎么建", TEAL)
    add_text(
        slide,
        xs[0] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.48,
        "Force 讲的是 GPU 之间的 RDMA。\nOCP 讲的是机柜里的 Scale-up。",
        12,
        INK,
        True,
    )
    flow(
        slide,
        xs[0] + 0.14,
        y0 + 1.02,
        cw - 0.28,
        0.42,
        ["XPU", "veRoCE", "以太交换", "XPU"],
        TEAL,
        WHITE,
        size=11,
    )
    add_text(
        slide,
        xs[0] + 0.14,
        y0 + 1.50,
        cw - 0.28,
        0.40,
        "多路径两条：改源端熵，或交换机喷洒。发布时是小规模试用。",
        11,
        MUTED,
    )
    racks = [
        (TEAL_SOFT, TEAL, "Rack 2.0  实践", "2 并柜 · 256 XPU · 240 kW\nScale-up 走铜缆，少光模块"),
        (GOLD_SOFT, GOLD, "Rack 3.0  方向", "2 并柜 · 576 XPU · 500 kW\nNPO、光 Shuffle、800V、全液冷"),
    ]
    for i, (bg, fg, title, body) in enumerate(racks):
        yy = y0 + 2.04 + i * 1.28
        add_rect(slide, xs[0] + 0.14, yy, cw - 0.28, 1.16, bg, radius=0.1)
        add_text(slide, xs[0] + 0.26, yy + 0.08, cw - 0.52, 0.28, title, 13, fg, True)
        add_text(slide, xs[0] + 0.26, yy + 0.40, cw - 0.52, 0.64, body, 12, INK)
    add_text(
        slide,
        xs[0] + 0.14,
        y0 + 4.68,
        cw - 0.28,
        1.30,
        "Scale-out 图上是 32 个计算托盘，经 PCIe Switch 和 RNIC 出去。\n3.0 的 Scale-up 带宽，公开整理写 46 TB/s，约 2 倍。\n两场都没画三层 Clos，也没写交换机芯片型号。",
        11,
        MUTED,
    )

    column(slide, xs[1], y0, cw, ch)
    banner(slide, xs[1], y0, cw, "2    核心创新", NAVY)
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.42,
        "veRoCE 拿掉 RoCEv2 的两处硬约束：PFC 无损，和单路径 ECMP。",
        12,
        INK,
        True,
    )
    items = [
        ("1", "乱序直写", "DDP 直接交给应用，少占网卡缓存"),
        ("2", "只补丢失包", "位图定位丢包。lazy SACK 区分乱序和真丢包"),
        ("3", "踢掉慢路径", "拥塞和可靠传输解开。按序列号找慢路径"),
        ("4", "旧网卡能回退", "verbs 不变。对端不支持时退回 RoCEv2"),
    ]
    for i, (n, title, desc) in enumerate(items):
        yy = y0 + 0.98 + i * 0.78
        add_rect(slide, xs[1] + 0.14, yy, cw - 0.28, 0.70, SOFT if i % 2 == 0 else TEAL_SOFT, radius=0.1)
        add_node(slide, xs[1] + 0.24, yy + 0.16, 0.36, 0.36, n, NAVY, WHITE, size=13, radius=0.5)
        add_text(slide, xs[1] + 0.70, yy + 0.06, cw - 1.00, 0.26, title, 13, NAVY, True)
        add_text(slide, xs[1] + 0.70, yy + 0.34, cw - 1.00, 0.30, desc, 11, INK)
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 4.20,
        cw - 0.28,
        1.70,
        "OCP 的创新在机柜，不在协议。\n2.0 用铜缆做 Scale-up，少掉一批光模块和布线故障点。\n3.0 把光 Shuffle 放进托盘，交换机改为 NPO，供电改 800V，整柜液冷。\n铜方案和光方案并行，演讲没有宣布已切换完成。",
        12,
        INK,
    )

    column(slide, xs[2], y0, cw, ch)
    banner(slide, xs[2], y0, cw, "3    训推和业务指标", CORAL)
    add_rect(slide, xs[2] + 0.14, y0 + 0.48, cw - 0.28, 0.78, GOLD_SOFT, radius=0.1)
    add_text(
        slide,
        xs[2] + 0.26,
        y0 + 0.52,
        cw - 0.52,
        0.70,
        "这两场没有定义训推一体，\n也没有定义训推混部。",
        14,
        GOLD,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 1.34,
        cw - 0.28,
        0.46,
        "Force 的指标是训练通信。OCP 的指标是机柜密度和 Scale-up 带宽。",
        12,
        INK,
        True,
    )
    tw = cw - 0.28
    rows = [
        ["指标", "数字"],
        ["LLM 训练", "128 GPU，较 RoCEv2 +11.2%"],
        ["AlltoAll", "吞吐 +48.4%"],
        ["2% 丢包", "仍约 95.7% 线速"],
        ["Scale-up", "256 XPU / 240 kW 已实践"],
        ["下一代机柜", "576 XPU · 46 TB/s · 500 kW"],
    ]
    fills = [[CORAL, CORAL]] + [[SOFT, CARD]] * 3 + [[GOLD_SOFT, GOLD_SOFT]] * 2
    colors = [[WHITE, WHITE]] + [[INK, INK]] * 5
    bolds = [[True, True]] + [[True, False]] * 5
    add_table(
        slide,
        xs[2] + 0.14,
        y0 + 1.88,
        tw,
        2.70,
        rows,
        [tw * 0.34, tw * 0.66],
        fills,
        colors,
        bolds,
        size=11,
    )
    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 4.70,
        cw - 0.28,
        1.30,
        "128 GPU 和丢包测试是 veRoCE 的典型测试，不是全网普查。\n2% 丢包时 RoCEv2 通信中断，veRoCE 还在传。\n46 TB/s 来自这场演讲的公开整理，幻灯片原文有乱码，不另取 460 TB/s。",
        11,
        MUTED,
    )
    add_text(
        slide,
        0.22,
        7.14,
        12.9,
        0.28,
        "口径：Force 2025-12-18 veRoCE 发布文；IANA 后续说明（UDP 4794）里的数公里跨机房不放在本页。OCP 中国站 2026-07-09 高晓军《兆瓦级算力系统实践》。HPN 6.0 与 102.4T 交换机不是这两场的发布。",
        9,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def slide_dci(prs):
    slide = new_slide(
        prs,
        "字节跳动 DCI  ·  仍是 Force 2025-12 与 OCP 中国站 2026-07",
        "跨长距停在传输协议，这两场没有 DCI 组网",
    )
    x0, y0, cw, ch, xs = cols()

    column(slide, xs[0], y0, cw, ch)
    banner(slide, xs[0], y0, cw, "1    为什么要跨长距", TEAL)
    add_text(
        slide,
        xs[0] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.50,
        "集群跨度变大之后，无损网本身走不远。",
        13,
        INK,
        True,
    )
    reasons = [
        ("1", "跨机房已经到数公里", "部分链路已离开一栋楼。这个距离上 PFC 用不上。"),
        ("2", "RoCEv2 在长链路掉速", "复杂流量、大规模、长距离三件事叠在一起，性能下滑。"),
        ("3", "算力要跨数据中心联", "材料把这写成需求：长距仍然要高速、低时延。"),
        ("4", "OCP 的跨不是这条", "高晓军讲的是机柜内和并柜的 Scale-up，不是城域 DCI。"),
    ]
    for i, (n, title, desc) in enumerate(reasons):
        yy = y0 + 1.04 + i * 1.18
        add_rect(slide, xs[0] + 0.14, yy, cw - 0.28, 1.06, TEAL_SOFT if i < 3 else SOFT, radius=0.1)
        add_node(slide, xs[0] + 0.24, yy + 0.14, 0.34, 0.34, n, TEAL if i < 3 else MUTED, WHITE, size=12, radius=0.5)
        add_text(slide, xs[0] + 0.68, yy + 0.10, cw - 1.00, 0.28, title, 13, TEAL if i < 3 else NAVY, True)
        add_text(slide, xs[0] + 0.68, yy + 0.42, cw - 1.00, 0.52, desc, 12, INK)

    column(slide, xs[1], y0, cw, ch)
    banner(slide, xs[1], y0, cw, "2    网怎么组", NAVY)
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.50,
        "公开组网是换传输：GPU 之间走有损以太。",
        13,
        INK,
        True,
    )
    flow(
        slide,
        xs[1] + 0.14,
        y0 + 1.06,
        cw - 0.28,
        0.48,
        ["本园 GPU", "有损以太", "数公里", "对端 GPU"],
        NAVY,
        WHITE,
        size=10,
    )
    steps = [
        ("多路径同时走", "同一条连接拆到多条路径，乱序也能直接写入。"),
        ("只重传丢失的包", "位图指出哪一个包丢了，不做整段回退。"),
        ("慢路径踢掉", "按序列号找出慢路径，连接留在快路径上。"),
    ]
    for i, (title, desc) in enumerate(steps):
        yy = y0 + 1.70 + i * 1.05
        add_rect(slide, xs[1] + 0.14, yy, cw - 0.28, 0.94, SOFT, radius=0.1)
        add_text(slide, xs[1] + 0.26, yy + 0.08, cw - 0.52, 0.28, title, 13, NAVY, True)
        add_text(slide, xs[1] + 0.26, yy + 0.40, cw - 0.52, 0.44, desc, 12, INK)
    add_text(
        slide,
        xs[1] + 0.14,
        y0 + 4.92,
        cw - 0.28,
        1.10,
        "公开材料停在端到端的有损以太。\n没有骨干角色、平面数或路由域。",
        12,
        INK,
        True,
    )

    column(slide, xs[2], y0, cw, ch)
    banner(slide, xs[2], y0, cw, "3    用什么设备", CORAL)
    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 0.44,
        cw - 0.28,
        0.42,
        "写出来的设备是网卡。路由器没有点名。",
        13,
        INK,
        True,
    )
    add_rect(slide, xs[2] + 0.14, y0 + 0.96, cw - 0.28, 1.55, TEAL_SOFT, radius=0.1)
    add_text(slide, xs[2] + 0.26, y0 + 1.04, cw - 0.52, 0.26, "正在合作验证的网卡", 13, TEAL, True)
    add_text(
        slide,
        xs[2] + 0.26,
        y0 + 1.34,
        cw - 0.52,
        1.05,
        "NVIDIA、AMD、Broadcom、\n云脉芯联、比特智路。\n400G、800G、1.6T 在逐步支持。\n部分网卡已小规模试用。",
        12,
        INK,
    )
    add_rect(slide, xs[2] + 0.14, y0 + 2.64, cw - 0.28, 1.35, GOLD_SOFT, radius=0.1)
    add_text(slide, xs[2] + 0.26, y0 + 2.72, cw - 0.52, 0.26, "这两场没写", 13, GOLD, True)
    add_text(
        slide,
        xs[2] + 0.26,
        y0 + 3.04,
        cw - 0.52,
        0.82,
        "DCI 路由器、路由芯片、\n端口速率、平面数、台数、\n波分容量。",
        12,
        INK,
    )
    add_text(
        slide,
        xs[2] + 0.14,
        y0 + 4.12,
        cw - 0.28,
        1.85,
        "另有云上产品 vRDMA：弹性网卡做 RDMA，写了跨集群和 PD 的 KV。最高 320 Gbps，时延 5 μs。TPOT 长尾相对内核 TCP 降 50%。\n出处是火山引擎产品文和 SIGCOMM 2025。",
        12,
        MUTED,
    )
    add_text(
        slide,
        0.22,
        7.14,
        12.9,
        0.28,
        "口径：veRoCE 发布文；火山引擎后续说明（跨机房数公里、跨数据中心算力互联）。OCP 2026 高晓军场次无 DCI 组网。vRDMA 单列，避免和专网混用。没有全网部署台数。",
        9,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "字节 DCN 与 DCI：Force 2025 与 OCP 2026"
    prs.core_properties.subject = "仅这两场公开口径"
    slide_dcn(prs)
    slide_dci(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
