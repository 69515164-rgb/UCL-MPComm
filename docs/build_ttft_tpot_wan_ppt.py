#!/usr/bin/env python3
"""One-slide deck: client TTFT/TPOT path across the WAN to an inference cluster."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ttft-tpot-wan-path.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK = "181C23"
RED = "C7000B"
NAVY = "344659"
WHITE = "FFFFFF"
MUTED = "5C6570"
LINE = "D5DCE3"
ZEBRA = "F4F6F8"
PALE = "F8EEEE"
TEAL = "0E7A76"
TEAL_BG = "E7F4F3"


def rgb(value: str) -> RGBColor:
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


def text(slide, x, y, w, h, value, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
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


def rich_title(slide, parts):
    box = slide.shapes.add_textbox(Inches(0.41), Inches(0.10), Inches(12.58), Inches(0.46))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    p = frame.paragraphs[0]
    for value, color in parts:
        run = p.add_run()
        run.text = value
        set_font(run, 20, True, color)


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def arrow(slide, x, y, left=False):
    kind = MSO_SHAPE.LEFT_ARROW if left else MSO_SHAPE.RIGHT_ARROW
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(0.28), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(RED)
    shape.line.fill.background()


def section(slide, x, y, title, width=10.0):
    rect(slide, x, y, 0.045, 0.18, RED)
    text(slide, x + 0.12, y - 0.03, width, 0.24, title, 13, True, INK)


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(45000)
    cell.margin_right = Emu(36000)
    cell.margin_top = Emu(12000)
    cell.margin_bottom = Emu(12000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def table(slide, x, y, w, h, rows, widths, size=10):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(widths):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            header = r == 0
            fill = (RED if c == 0 else NAVY) if header else (WHITE if r % 2 else ZEBRA)
            set_cell(tbl.cell(r, c), value, size, header or c == 0, WHITE if header else INK, fill)
    return shape


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "客户端 TTFT 和 TPOT：广域路径、公式和体验因素"
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    rich_title(slide, [("客户端 API 经广域到达推理集群，", INK), ("首 token 和后续 token 再沿原路返回", RED)])
    text(slide, 0.40, 6.97, 0.36, 0.30, "01", 13, True, RED)
    rect(slide, 0.78, 7.08, 0.01, 0.16, LINE)
    text(slide, 0.92, 6.97, 10.4, 0.30, "客户端口径  |  TTFT / TPOT 含路径上的传输  |  公式为纯文本", 11, False, MUTED)
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.92), Inches(1.05), Inches(0.24))

    section(slide, 0.42, 0.58, "请求上行：客户端 API → 广域网 → API 接入 → 推理集群")

    boxes = [
        (0.42, "客户端 API", NAVY),
        (3.62, "广域网", RED),
        (6.82, "API 接入", NAVY),
        (10.02, "推理集群", TEAL),
    ]
    for x, label, color in boxes:
        rect(slide, x, 0.84, 2.20, 0.40, color)
        text(slide, x, 0.86, 2.20, 0.36, label, 13, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    arrow(slide, 2.98, 0.97)
    arrow(slide, 6.18, 0.97)
    arrow(slide, 9.38, 0.97)
    text(slide, 2.62, 1.26, 1.00, 0.36, "TCP+TLS\nHTTPS", 9, True, INK, PP_ALIGN.CENTER)
    text(slide, 5.82, 1.26, 1.00, 0.36, "HTTPS", 9, True, INK, PP_ALIGN.CENTER)
    text(slide, 9.02, 1.26, 1.00, 0.36, "HTTP/2\n或 gRPC", 9, True, INK, PP_ALIGN.CENTER)
    text(slide, 0.42, 1.26, 2.20, 0.32, "先解析 DNS：UDP/53 或 DoH", 9, False, MUTED, PP_ALIGN.CENTER)

    rect(slide, 0.42, 1.66, 12.50, 0.62, TEAL_BG)
    text(slide, 0.54, 1.70, 12.26, 0.24, "集群内：Prefill 产生首 token    →    Decode 逐个产生后续 token", 12, True, TEAL)
    text(
        slide,
        0.54,
        1.96,
        12.26,
        0.26,
        "集群内协议：调度走 HTTP/2 或 gRPC；KV 传递和集合通信常见 RDMA（RoCEv2 或 InfiniBand），部分路径仍用 TCP。",
        10,
        False,
        INK,
    )

    section(slide, 0.42, 2.38, "流式返回：推理集群 → API 接入 → 广域网 → 客户端 API")
    for x, label, color in (
        (10.02, "推理集群", TEAL),
        (6.82, "API 接入", NAVY),
        (3.62, "广域网", RED),
        (0.42, "客户端 API", NAVY),
    ):
        rect(slide, x, 2.64, 2.20, 0.38, color)
        text(slide, x, 2.66, 2.20, 0.34, label, 13, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    arrow(slide, 9.38, 2.76, left=True)
    arrow(slide, 6.18, 2.76, left=True)
    arrow(slide, 2.98, 2.76, left=True)
    text(slide, 9.02, 3.04, 1.00, 0.22, "SSE", 9, True, INK, PP_ALIGN.CENTER)
    text(slide, 5.82, 3.04, 1.00, 0.22, "HTTPS 流", 9, True, INK, PP_ALIGN.CENTER)
    text(slide, 2.62, 3.04, 1.00, 0.22, "TCP+TLS", 9, True, INK, PP_ALIGN.CENTER)
    text(slide, 0.42, 3.26, 12.50, 0.22, "首 token 和后续 token 走同一条流式连接。常见实现是 SSE over HTTPS，少数接口改用 WebSocket。", 10, False, MUTED)

    section(slide, 0.42, 3.52, "客户端可感受的计算公式")
    rect(slide, 0.42, 3.76, 12.50, 1.16, ZEBRA)
    text(
        slide,
        0.56,
        3.82,
        12.22,
        1.04,
        "TTFT = 收到首个非空 token 的时刻 − 发出请求的时刻\n"
        "TTFT = DNS + TCP 建连 + TLS 握手 + 广域上行 + 接入与排队 + Prefill + 首 token 回传\n"
        "TPOT = (收到最后一个 token 的时刻 − 收到首个 token 的时刻) / (输出 token 数 − 1)\n"
        "整段等待 E2E = TTFT + (输出 token 数 − 1) × TPOT。连接复用后，DNS、TCP、TLS 不再重复计入。",
        12,
        False,
        INK,
    )

    section(slide, 0.42, 5.02, "影响用户体验的因素")
    table(
        slide,
        0.42,
        5.28,
        12.50,
        0.92,
        [
            ["用户感受", "对应指标", "主要影响因素"],
            ["多久看到第一个字", "TTFT", "广域往返、建连、输入长度、缓存命中、排队、是否先思考"],
            ["后面出字是否跟手、是否卡顿", "TPOT", "Decode 速度、并发 batch、投机解码、流式缓冲、链路抖动"],
        ],
        [3.30, 1.50, 7.70],
        10,
    )

    rect(slide, 0.42, 6.28, 12.50, 0.52, PALE)
    rect(slide, 0.42, 6.28, 0.06, 0.52, RED)
    text(slide, 0.60, 6.38, 1.45, 0.32, "口径判断", 13, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 2.10, 6.36, 10.60, 0.36, "客户端 TTFT 含广域往返。TPOT 主要看出字间隔，广域抖动和代理缓冲仍会进入客户端感受。", 12, True, INK, anchor=MSO_ANCHOR.MIDDLE)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
