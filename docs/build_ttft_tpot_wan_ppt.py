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


def chrome(slide, page, title_parts, foot):
    rich_title(slide, title_parts)
    text(slide, 0.40, 6.97, 0.36, 0.30, f"{page:02d}", 13, True, RED)
    rect(slide, 0.78, 7.08, 0.01, 0.16, LINE)
    text(slide, 0.92, 6.97, 10.4, 0.30, foot, 11, False, MUTED)
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(6.92), Inches(1.05), Inches(0.24))


def judgment(slide, sentence):
    rect(slide, 0.42, 6.28, 12.50, 0.52, PALE)
    rect(slide, 0.42, 6.28, 0.06, 0.52, RED)
    text(slide, 0.60, 6.38, 1.45, 0.32, "协议判断", 13, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 2.10, 6.36, 10.60, 0.36, sentence, 12, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def protocol_slide(prs, page, title_parts, principle, process_rows, format_rows, sentence):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(slide, page, title_parts, "协议洞察  |  原理、通信过程、协议格式")
    section(slide, 0.42, 0.62, "原理")
    rect(slide, 0.42, 0.88, 12.50, 0.78, ZEBRA)
    text(slide, 0.56, 0.96, 12.22, 0.62, principle, 13, False, INK)
    section(slide, 0.42, 1.78, "通信过程")
    table(slide, 0.42, 2.04, 12.50, 1.78, process_rows, [1.20, 2.40, 8.90], 11)
    section(slide, 0.42, 3.94, "协议格式")
    table(slide, 0.42, 4.20, 12.50, 1.96, format_rows, [3.00, 3.50, 6.00], 11)
    judgment(slide, sentence)
    return slide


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
    prs.core_properties.title = "客户端 TTFT 和 TPOT，以及 HTTP/2、gRPC、WebSocket、TCP+TLS"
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

    protocol_slide(
        prs,
        2,
        [("HTTP/2 用二进制帧在一条连接上并行多个流，", INK), ("流式响应可持续送出 DATA", RED)],
        "HTTP/2 把请求和响应拆成二进制帧，在一条 TCP 连接上用 Stream 并行传输。头部用 HPACK 压缩。它解决了 HTTP/1.1 同一连接上请求必须排队的问题，但 TCP 丢包仍会堵住这条连接上的所有流。",
        [
            ["步骤", "方向", "做什么"],
            ["1", "双方", "先完成 TCP 连接，HTTPS 场景再完成 TLS 握手"],
            ["2", "客户端", "发送连接前言 PRI * HTTP/2.0，随后双方交换 SETTINGS"],
            ["3", "客户端", "用 HEADERS 帧打开一个 Stream，请求体放在后续 DATA 帧"],
            ["4", "服务端", "用 HEADERS 返回状态，再用 DATA 帧持续送出响应"],
            ["5", "双方", "用 END_STREAM 结束该流，或用 RST_STREAM 中止；连接本身可继续复用"],
        ],
        [
            ["字段", "长度", "含义"],
            ["Length", "24 bit", "帧载荷长度，不含这 9 字节帧头"],
            ["Type / Flags", "8 bit + 8 bit", "帧类型和标志，例如 END_STREAM、END_HEADERS"],
            ["R + Stream ID", "1 bit + 31 bit", "保留位和流编号；0 号流用于连接控制"],
            ["Payload", "Length 字节", "帧内容。常见类型：DATA、HEADERS、SETTINGS、WINDOW_UPDATE、PING、GOAWAY"],
        ],
        "HTTP/2 的流式 DATA 可以承载后续 token。首次 TTFT 仍要先付 TCP 和 TLS 建连时间。",
    )

    protocol_slide(
        prs,
        3,
        [("gRPC 跑在 HTTP/2 上，", INK), ("一次调用占用一个 Stream，消息带长度前缀", RED)],
        "gRPC 用 HTTP/2 传输。一次 RPC 对应一个 Stream。消息前面有 1 字节压缩标志和 4 字节长度，载荷常见为 Protobuf。服务端流适合模型连续返回 token：先回头，再连续送 DATA，最后用 Trailer 给出 grpc-status。",
        [
            ["步骤", "方向", "做什么"],
            ["1", "双方", "建立 HTTP/2 连接，通常外面再套 TLS"],
            ["2", "客户端", "HEADERS 带 :method=POST、:path=/服务/方法、content-type=application/grpc"],
            ["3", "客户端", "DATA 帧发送一条长度前缀消息；客户端流可以连续发送多条"],
            ["4", "服务端", "先回 HEADERS，再按服务端流连续发送 DATA 消息"],
            ["5", "服务端", "用 Trailer 返回 grpc-status 和 grpc-message，结束这次 RPC"],
        ],
        [
            ["字段", "长度", "含义"],
            ["Compressed-Flag", "1 byte", "0 表示未压缩，1 表示消息已压缩"],
            ["Message-Length", "4 byte", "后面消息的字节数，大端序"],
            ["Message", "Message-Length", "一条 RPC 消息，常见为 Protobuf 编码"],
            ["承载方式", "HTTP/2 帧", "上述消息放在 DATA 帧里；状态码放在结束时的 Trailer HEADERS"],
        ],
        "gRPC 的服务端流可以连续返回 token。它不替代 HTTP/2，而是在 HTTP/2 帧里再封装一层消息。",
    )

    protocol_slide(
        prs,
        4,
        [("WebSocket 先用 HTTP 升级，", INK), ("之后变成可双向推送的帧通道", RED)],
        "WebSocket 先走一次 HTTP 升级握手，成功后不再按一问一答传输，而是双方随时发送帧。适合服务端持续推送 token。客户端发出的帧必须掩码，服务端发出的帧不掩码。加密版本是 WSS，外面仍是 TLS。",
        [
            ["步骤", "方向", "做什么"],
            ["1", "双方", "完成 TCP 连接；WSS 再完成 TLS 握手"],
            ["2", "客户端", "发送 HTTP GET，带 Upgrade: websocket、Connection: Upgrade、Sec-WebSocket-Key"],
            ["3", "服务端", "返回 101 Switching Protocols，并带回 Sec-WebSocket-Accept"],
            ["4", "双方", "之后直接交换 WebSocket 帧，文本帧或二进制帧都可承载 token"],
            ["5", "双方", "用 Ping/Pong 保活，用 Close 帧关闭通道"],
        ],
        [
            ["字段", "长度", "含义"],
            ["FIN + Opcode", "1 byte", "FIN 表示是否为消息最后一帧；Opcode 区分文本、二进制、Close、Ping、Pong"],
            ["MASK + 长度", "1 byte", "MASK 表示是否带掩码；长度 126 或 127 时后面还有扩展长度"],
            ["扩展长度", "0 / 2 / 8 byte", "载荷不超过 125 字节时没有这一段"],
            ["Masking-key + Payload", "0 或 4 byte + 载荷", "客户端帧带 4 字节掩码键，随后是载荷"],
        ],
        "WebSocket 升级完成后，首 token 和后续 token 都可以由服务端主动推送，不必每个 token 再发一次 HTTP 请求。",
    )

    protocol_slide(
        prs,
        5,
        [("TCP 提供可靠字节流，", INK), ("TLS 在其上完成加密、校验和身份认证", RED)],
        "TCP 负责把字节可靠、按序送到对端。TLS 在 TCP 之上加密应用数据，并校验证书。HTTPS、HTTP/2、gRPC 和 WSS 都建立在 TCP+TLS 上。TLS 1.3 的完整握手通常是 1 个往返，会话恢复可以做到 0 个往返。",
        [
            ["步骤", "方向", "做什么"],
            ["1", "客户端 → 服务端", "TCP SYN"],
            ["2", "服务端 → 客户端", "TCP SYN-ACK，客户端再回 ACK，连接建立"],
            ["3", "客户端 → 服务端", "TLS ClientHello，带上支持的版本、密码套件和密钥份额"],
            ["4", "服务端 → 客户端", "TLS 1.3 返回 ServerHello，以及加密后的证书和 Finished"],
            ["5", "双方", "客户端回 Finished 后开始传输加密应用数据；结束时先发 close_notify，再走 TCP 关闭"],
        ],
        [
            ["字段", "长度", "含义"],
            ["TCP 端口和序号", "2+2+4+4 字节", "源端口、目的端口、序号、确认号，保证字节按序到达"],
            ["TCP 标志和窗口", "标志位 + 窗口 2 字节", "SYN、ACK、FIN 控制连接；窗口做流量控制。TCP 头最少 20 字节"],
            ["TLS 记录头", "类型 1 + 版本 2 + 长度 2", "一条 TLS 记录的外层头，后面是记录内容"],
            ["TLS 记录内容", "长度字段指定", "握手消息或加密后的应用数据。TLS 1.3 外层类型通常写成 23"],
        ],
        "首次请求的 TTFT 包含 TCP 三次握手和 TLS 握手。连接复用后，这两段不再重复计入。",
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
