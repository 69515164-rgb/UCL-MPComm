#!/usr/bin/env python3
"""Two editable slides: ByteDance DCN and DCI from Force 2025 and OCP China 2026.

Native shapes, so the deck can be edited in PowerPoint.
Force 2025-12-18 is the veRoCE launch. OCP China Day 2026-07-09 is Gao Xiaojun's
megawatt rack talk. Force discloses a transport for lossy/long-distance fabrics,
but neither event publishes the DCI routing topology.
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
        "字节跳动 DCN  ·  Force 2025 春/冬  ·  OCP 中国站 2026-07-09",
        "同套机柜接训练和推理；Scale-out 走有损多路径",
    )
    x0, y0, cw, ch, xs = cols()

    column(slide, xs[0], y0, cw, ch)
    banner(slide, xs[0], y0, cw, "1    网怎么建", TEAL)
    add_text(
        slide,
        xs[0] + 0.12,
        y0 + 0.40,
        cw - 0.24,
        0.36,
        "Scale-up 在机柜里。Scale-out 走 veRoCE。",
        13,
        INK,
        True,
    )
    tw = cw - 0.24
    rows = [
        ["", "规模", "互连"],
        ["2.0\n量产", "2 柜 256 XPU\n单柜 240 kW", "铜 Cable Tray\n单柜可装 256 张 PCIe"],
        ["3.0\n铜", "2 柜 576 XPU\n单柜 500 kW", "112G 到 224G\n双向 460 TB/s"],
        ["3.0\n光", "8 计算柜\n+ 2 网络柜", "1024 XPU\n单层大 Radix"],
    ]
    fills = [
        [NAVY, NAVY, NAVY],
        [TEAL_SOFT, TEAL_SOFT, TEAL_SOFT],
        [GOLD_SOFT, GOLD_SOFT, GOLD_SOFT],
        [SOFT, SOFT, SOFT],
    ]
    colors = [[WHITE, WHITE, WHITE]] + [[INK, INK, INK]] * 3
    bolds = [[True, True, True]] + [[True, False, False]] * 3
    add_table(
        slide,
        xs[0] + 0.12,
        y0 + 0.82,
        tw,
        2.55,
        rows,
        [tw * 0.18, tw * 0.40, tw * 0.42],
        fills,
        colors,
        bolds,
        size=10,
    )
    notes = [
        ("机柜", "宽 600 mm。前 36 个计算托盘，后 16 个交换托盘，4 组 Cable Tray。"),
        ("交换", "按带宽选 4 / 8 / 12 / 16 台。每 4 台交换一组线槽。"),
        ("光", "2U 托盘内做光 Shuffle，光纤从后面出。供电和液冷与铜柜共用。"),
    ]
    for i, (k, v) in enumerate(notes):
        yy = y0 + 3.50 + i * 0.82
        add_rect(slide, xs[0] + 0.12, yy, tw, 0.74, SOFT, radius=0.1)
        add_text(slide, xs[0] + 0.22, yy, 0.7, 0.74, k, 12, TEAL, True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, xs[0] + 0.92, yy + 0.08, tw - 0.92, 0.58, v, 11, INK)

    column(slide, xs[1], y0, cw, ch)
    banner(slide, xs[1], y0, cw, "2    核心创新", NAVY)
    add_text(
        slide,
        xs[1] + 0.12,
        y0 + 0.40,
        cw - 0.24,
        0.40,
        "veRoCE 让 RDMA 跑在有损以太网上。机柜创新是把铜的距离用尽。",
        12,
        INK,
        True,
    )
    items = [
        ("端口", "UDP 4794。RoCEv2 是 4791。对端不支持就退回。"),
        ("两个序号", "PSN 管单个包的丢和乱序。MSN 管一条消息做完。"),
        ("直写", "POETH 带字节偏移。乱序包直接写入，不等重排。"),
        ("只补洞", "SACK 带 128 bit 位图。只重传缺的 PSN。"),
        ("剪包", "拥塞时丢载荷、留包头，立刻 NAK，不等超时。"),
    ]
    for i, (title, desc) in enumerate(items):
        yy = y0 + 0.86 + i * 0.70
        add_rect(slide, xs[1] + 0.12, yy, cw - 0.24, 0.64, TEAL_SOFT if i % 2 == 0 else SOFT, radius=0.1)
        add_text(slide, xs[1] + 0.22, yy + 0.02, cw - 0.44, 0.22, title, 12, NAVY, True)
        add_text(slide, xs[1] + 0.22, yy + 0.26, cw - 0.44, 0.34, desc, 11, INK)
    add_text(
        slide,
        xs[1] + 0.12,
        y0 + 4.46,
        cw - 0.24,
        1.50,
        "200G 铜大约只够两个标准柜。再大的 Scale-up 域走 NPO。\n拥塞信号和重传解开：路径级或连接级，走 BECN，也可以单独发 CNP。",
        12,
        INK,
    )

    column(slide, xs[2], y0, cw, ch)
    banner(slide, xs[2], y0, cw, "3    训推和指标", CORAL)
    add_rect(slide, xs[2] + 0.12, y0 + 0.46, cw - 0.24, 0.70, GOLD_SOFT, radius=0.1)
    add_text(
        slide,
        xs[2] + 0.22,
        y0 + 0.48,
        cw - 0.44,
        0.66,
        "同一套机柜接训练和推理。\n套件分开，不是一张网上做潮汐。",
        13,
        GOLD,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    tw = cw - 0.24
    rows = [
        ["口径", "数字"],
        ["预训练", "万卡 HPN。MFU 60%+\nETTR 99%+。veCCL + BCC"],
        ["veRoCE", "128 GPU，LLM +11.2%\nAlltoAll +48.4%"],
        ["2% 丢包", "仍约 95.7% 线速\nRoCEv2 在此中断"],
        ["推理套件", "ServingKit\n2025 年 4 月已上线"],
        ["BCC 2.0", "400G，不改 RoCEv2\n火山 HPC 已大规模"],
    ]
    fills = [
        [CORAL, CORAL],
        [TEAL_SOFT, TEAL_SOFT],
        [SOFT, CARD],
        [SOFT, CARD],
        [GOLD_SOFT, GOLD_SOFT],
        [SOFT, CARD],
    ]
    colors = [[WHITE, WHITE]] + [[INK, INK]] * 5
    bolds = [[True, True]] + [[True, False]] * 5
    add_table(
        slide,
        xs[2] + 0.12,
        y0 + 1.26,
        tw,
        3.35,
        rows,
        [tw * 0.28, tw * 0.72],
        fills,
        colors,
        bolds,
        size=11,
    )
    add_text(
        slide,
        xs[2] + 0.12,
        y0 + 4.72,
        cw - 0.24,
        1.30,
        "BCC 2.0 是 2025 年 10 月 CNCC 上字节的分享：现有商用硬件，训练和推理都在用，并比较两者的网络差异。不是 Force 或 OCP 的讲稿。\n460 TB/s 是双向带宽。另有整理写成 46 TB/s，和 224G、576 卡对不上。",
        11,
        MUTED,
    )
    add_text(
        slide,
        0.22,
        7.14,
        12.9,
        0.28,
        "口径：Force 2025 春 TrainingKit / ServingKit；Force 2025-12-18 veRoCE 发布及协议说明；OCP 中国站 2026-07-09 与同月高晓军 OAII 演讲。HPN 6.0、102.4T 交换机不在这两场。",
        9,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def slide_dci(prs):
    slide = new_slide(
        prs,
        "字节跳动广域  ·  Force 2025 veRoCE 协议 + 2026 官方长距说明",
        "公开了长距传输层：端侧 veRoCE 穿透有损 IP；路由与光层未披露",
    )
    x0, y0, cw, ch, xs = cols()

    column(slide, xs[0], y0, cw, ch)
    banner(slide, xs[0], y0, cw, "1    为什么要跨", TEAL)
    add_text(
        slide,
        xs[0] + 0.12,
        y0 + 0.42,
        cw - 0.24,
        0.40,
        "不是为了“把一个训练 Job 随意拉到异地”。",
        13,
        INK,
        True,
    )
    blocks = [
        (
            TEAL,
            TEAL_SOFT,
            "供给和故障域",
            "单 DC 的电力、机架、GPU 供给有上限；跨机房才能继续扩容。\n"
            "跨 DC 还能做资源池化、弹性与容灾，但公开材料没有说“跨城同步训练”。",
        ),
        (
            NAVY,
            SOFT,
            "为什么必须改传输",
            "跨机房链路可到数公里，不能把 PFC 无损域一路拉长。\n"
            "长 RTT + 丢包 + 路径时差下，RoCEv2 的 Go-Back-N 会放大重传，ECMP 单路径也会浪费带宽。",
        ),
    ]
    for i, (fg, bg, title, body) in enumerate(blocks):
        yy = y0 + 0.96 + i * 2.45
        add_rect(slide, xs[0] + 0.12, yy, cw - 0.24, 2.28, bg, radius=0.1)
        add_text(slide, xs[0] + 0.24, yy + 0.10, cw - 0.48, 0.30, title, 14, fg, True)
        add_text(slide, xs[0] + 0.24, yy + 0.46, cw - 0.48, 1.68, body, 13, INK)

    column(slide, xs[1], y0, cw, ch)
    banner(slide, xs[1], y0, cw, "2    长距怎么走", NAVY)
    add_text(
        slide,
        xs[1] + 0.12,
        y0 + 0.42,
        cw - 0.24,
        0.36,
        "端点改协议；中间仍是可 ECMP 的 IP / 以太网络。",
        12,
        INK,
        True,
    )
    flow(
        slide,
        xs[1] + 0.12,
        y0 + 0.86,
        cw - 0.24,
        0.44,
        ["GPU / RNIC", "ECMP / 喷洒", "有损长距 IP", "RNIC / GPU"],
        NAVY,
        WHITE,
        size=11,
    )
    steps = [
        ("多路径 + DDP", "源端改 UDP 源端口走 ECMP，或交换机逐包喷洒；POETH 按偏移直写，乱序不用先重排。"),
        ("PSN / MSN + SACK", "包级与消息级分开；128 bit 位图只补丢洞。实际接收位图可更大，128 bit 不是窗口上限。"),
        ("RTT + 路径级 CC", "四时间戳探测每条路径；源端可分路径限速和剔除慢路径。交换机喷洒时只能做连接级 CC。"),
        ("可选 Packet Trimming", "拥塞点裁 payload、留包头，接收端立刻 Drop NAK。必须端点与交换机共同支持，不是任意 WAN 都能用。"),
    ]
    for i, (title, desc) in enumerate(steps):
        yy = y0 + 1.44 + i * 0.92
        add_rect(slide, xs[1] + 0.12, yy, cw - 0.24, 0.84, SOFT, radius=0.1)
        add_text(slide, xs[1] + 0.22, yy + 0.06, cw - 0.44, 0.26, title, 13, NAVY, True)
        add_text(slide, xs[1] + 0.22, yy + 0.34, cw - 0.44, 0.44, desc, 12, INK)
    add_text(
        slide,
        xs[1] + 0.12,
        y0 + 5.18,
        cw - 0.24,
        0.85,
        "本质：用选择性恢复和端侧多路径，避免长 RTT 下“等超时 + 整窗回退”。传播时延不会消失。",
        12,
        INK,
        True,
    )

    column(slide, xs[2], y0, cw, ch)
    banner(slide, xs[2], y0, cw, "3    设备与公开边界", CORAL)
    cards = [
        (
            TEAL_SOFT,
            TEAL,
            "端点 / 交换机",
            "veRoCE RNIC / DPU 做 DDP、SACK、RTT、拥塞控制。\n普通 ECMP 可承载；喷洒、剪包需要交换机额外能力。",
        ),
        (
            GOLD_SOFT,
            GOLD,
            "兼容不是“旧卡自动支持”",
            "用 UDP 4791 做连接协商，不匹配则回退 RoCEv2；数据走 4794。\nP0—P3 Profile 决定双方共同能力。",
        ),
        (
            SOFT,
            NAVY,
            "Force 没披露",
            "DCI 路由器 / 芯片 / 端口、IGP/BGP/SRv6 控制面、光层容量、平面和台数。\n不能据此复原一张字节 DCI 拓扑。",
        ),
    ]
    for i, (bg, fg, title, body) in enumerate(cards):
        yy = y0 + 0.46 + i * 1.28
        add_rect(slide, xs[2] + 0.12, yy, cw - 0.24, 1.18, bg, radius=0.1)
        add_text(slide, xs[2] + 0.22, yy + 0.06, cw - 0.44, 0.24, title, 13, fg, True)
        add_text(slide, xs[2] + 0.22, yy + 0.32, cw - 0.44, 0.78, body, 12, INK)
    add_text(
        slide,
        xs[2] + 0.12,
        y0 + 4.36,
        cw - 0.24,
        1.65,
        "落地状态：2025-12 发布时为“部分网卡验证 / 小规模试用”，400G、800G、1.6T 在推进；2026 官方称多个业务已实测、规模化部署推进中。\n"
        "vRDMA 的 320 Gbps、5 μs 是 VPC 产品指标，不是跨 DC 长距指标；PD 分离 KV 的 TPOT 长尾 −50% 也不能反推 DCI 台数。",
        12,
        MUTED,
    )
    add_text(
        slide,
        0.22,
        7.14,
        12.9,
        0.28,
        "口径：Force 2025-12-18《ByteDance veRoCE Transport Protocol》给出协议；“数公里 / 跨数据中心”来自 2026 IANA 端口后续官方说明。IANA 分配端口不等于 IETF / IBTA 标准，也不证明异厂商已量产互通。",
        9,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "字节 DCN 与 DCI：Force 2025 与 OCP 2026"
    prs.core_properties.subject = "Force 2025、OCP 中国站 2026，旁注 CNCC 与 vRDMA"
    slide_dcn(prs)
    slide_dci(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
