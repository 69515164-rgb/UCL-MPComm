#!/usr/bin/env python3
"""One-page compare: URMA vs UB Memory on Ascend 950."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "urma-ubmem-compare.pptx"
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, RED_BG, BLUE_BG, GOLD_BG = "E7F4F3", "FDECEC", "E8EEF5", "F8F1E3"
GRAY_BG = "F4F6F8"
SLIDE_W, SLIDE_H = 13.333, 7.5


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


def chip(slide, x, y, w, h, label, fill, fg=WHITE, size=10):
    rrect(slide, x, y, w, h, fill)
    text(slide, x + 0.03, y, w - 0.06, h, label, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def build():
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    rect(slide, 0, 0, SLIDE_W, 0.08, RED)
    rect(slide, 0.38, 0.22, 0.08, 0.30, RED)
    text(slide, 0.58, 0.16, 10.8, 0.34, "URMA 与 UB Memory 对比", size=22, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.58, 0.50, 12.2, 0.22, "两者都走昇腾 950 的 UB 端口。URMA 是异步队列语义，UB Memory 是同步 Load/Store 语义。", size=12, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)

    # Principle
    text(slide, 0.38, 0.82, 2.2, 0.24, "原理", size=14, bold=True, color=NAVY)

    rrect(slide, 0.38, 1.10, 6.22, 2.18, WHITE, RED, 1.15)
    rect(slide, 0.38, 1.10, 6.22, 0.36, RED)
    text(slide, 0.52, 1.12, 5.9, 0.32, "URMA    异步远程访存", size=14, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.54, 1.54, 5.9, 0.52, "AI Core、AI CPU 或 STARS 把请求写入 Jetty 队列，再敲 Doorbell。硬件按描述符搬运，提交方可以继续做别的事。", size=11, color=INK)
    steps = [("写 SQE", RED), ("Doorbell", GOLD), ("URMA 搬运", NAVY), ("CQE 完成", TEAL)]
    for i, (label, fill) in enumerate(steps):
        x = 0.54 + i * 1.48
        chip(slide, x, 2.16, 1.28, 0.32, label, fill, WHITE, 10)
        if i < 3:
            text(slide, x + 1.26, 2.16, 0.24, 0.32, "→", size=12, bold=True, color=MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.54, 2.58, 5.9, 0.56, "完成看完成队列。Write with Notify 可通知对端。UMMU 负责地址翻译和权限检查。", size=11, color=INK)

    rrect(slide, 6.74, 1.10, 6.22, 2.18, WHITE, TEAL, 1.15)
    rect(slide, 6.74, 1.10, 6.22, 0.36, TEAL)
    text(slide, 6.88, 1.12, 5.9, 0.32, "UB Memory    同步访存", size=14, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 6.90, 1.54, 5.9, 0.52, "Core 或调度器直接向 UB 端口发出 Load、Store 或 Atomic。这次访问完成前，这条同步操作不返回。", size=11, color=INK)
    steps = [("发出访存", TEAL), ("Memory Decoder", GOLD), ("对端 UMMU", NAVY), ("读写完成", RED)]
    for i, (label, fill) in enumerate(steps):
        x = 6.90 + i * 1.48
        chip(slide, x, 2.16, 1.28, 0.32, label, fill, WHITE, 10)
        if i < 3:
            text(slide, x + 1.26, 2.16, 0.24, 0.32, "→", size=12, bold=True, color=MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 6.90, 2.58, 5.9, 0.56, "Memory Decoder 解析目标节点和地址。对端 UMMU 做地址翻译和权限检查后，直接访问对端内存。", size=11, color=INK)

    # Table
    text(slide, 0.38, 3.40, 3.2, 0.24, "分维度对比", size=14, bold=True, color=NAVY)
    headers = ["维度", "URMA", "UB Memory"]
    rows = [
        ("访问语义", "异步。提交和完成分开。", "同步。一次 Load / Store / Atomic 做完才返回。"),
        ("编程入口", "Jetty 队列，SQE 提交，CQE 完成。", "直接对远端地址做读写和原子操作。"),
        ("发起单元", "AI Core、AI CPU、STARS。", "AI Core、AI CPU，以及芯片上的调度器。"),
        ("支持操作", "Write、Read、Send、FetchAdd、CAS；Write 可带立即数或 Notify。", "Write、Read、AtomicStore、AtomicLoad、AtomicSwap、CAS。"),
        ("完成方式", "本端轮询或等待 CQE。对端可靠通知要靠 Notify 或立即数。", "发起这次访存的执行流等到访问完成。"),
        ("数据形态", "按描述符做一段内存搬运或消息。", "按地址做细粒度读写，也可做原子更新。"),
        ("传输与组网", "RTP 可靠传输，最多 4 个 Port；CTP 简易传输，最多 9 个 Port。异步访问可经 UBoE 走以太网。", "走 UB 同步访存路径。白皮书把它用于 Host-Device、Device-Device 共享访问。"),
        ("可靠性", "RTP 支持端到端重传。CTP 不支持端到端重传。链路层另有重传。", "依赖 UB 链路和权限检查。白皮书未单列与 RTP 对等的端到端重传模式。"),
        ("更合适的用法", "大块数据搬运，以及需要提交后继续计算的通信。CCU 的搬运用 URMA。", "细粒度共享访问、标志位和原子同步。当前 MegaMoE 由 AIV 按映射地址直接读写对端内存。"),
    ]
    col_w = [1.55, 5.45, 5.55]
    x0, y0, rh = 0.38, 3.68, 0.34
    rect(slide, x0, y0, sum(col_w), 0.30, NAVY)
    xx = x0
    for w, label in zip(col_w, headers):
        text(slide, xx + 0.08, y0, w - 0.12, 0.30, label, size=11, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        xx += w
    for r, row in enumerate(rows):
        y = y0 + 0.30 + r * rh
        rect(slide, x0, y, sum(col_w), rh, WHITE if r % 2 == 0 else GRAY_BG, LINE, 0.5)
        xx = x0
        for c, (w, val) in enumerate(zip(col_w, row)):
            text(slide, xx + 0.08, y, w - 0.12, rh, val, size=9, bold=(c == 0), color=INK, anchor=MSO_ANCHOR.MIDDLE)
            xx += w

    rect(slide, 0.38, 7.18, 12.55, 0.01, LINE)
    text(slide, 0.38, 7.22, 10.4, 0.22, "依据昇腾 950 架构白皮书 4.6 节。同步指指令语义，远端访问仍经过 UB 链路。", size=10, color=MUTED)
    text(slide, 10.6, 7.22, 2.3, 0.22, "1 / 2", size=10, color=MUTED, align=PP_ALIGN.RIGHT)

    add_endpoint_slide(prs)

    prs.save(OUT)
    print(OUT)


def add_endpoint_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    rect(slide, 0, 0, SLIDE_W, 0.08, RED)
    rect(slide, 0.38, 0.22, 0.08, 0.30, RED)
    text(slide, 0.58, 0.16, 11.2, 0.34, "URMA 与 UB Memory：收发两端与优劣势", size=22, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.58, 0.50, 12.2, 0.22, "发送端负责发起。接收端在 Write 和 Store 路径上主要是内存被访问，核不必亲自搬运。", size=12, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)

    text(slide, 0.38, 0.80, 2.4, 0.22, "收发两端", size=14, bold=True, color=NAVY)

    rrect(slide, 0.38, 1.06, 6.22, 2.42, WHITE, RED, 1.15)
    rect(slide, 0.38, 1.06, 6.22, 0.32, RED)
    text(slide, 0.52, 1.06, 5.9, 0.32, "URMA", size=14, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.52, 1.44, 1.1, 0.22, "发送端", size=12, bold=True, color=RED)
    text(slide, 1.60, 1.44, 4.8, 0.70, "填写源地址、目的地址、长度和操作，写入 Jetty 后敲 Doorbell。提交后发送端可以继续计算，完成时本端看到 CQE。", size=11, color=INK)
    text(slide, 0.52, 2.18, 1.1, 0.22, "接收端", size=12, bold=True, color=RED)
    text(slide, 1.60, 2.18, 4.8, 1.16, "Write 把数据写入对端内存，对端核不必参与搬运。Write with Notify 或立即数用来通知对端。Send 是消息语义，接收端要先准备接收。Read 由发起端取回数据，对端只提供内存。", size=11, color=INK)

    rrect(slide, 6.74, 1.06, 6.22, 2.42, WHITE, TEAL, 1.15)
    rect(slide, 6.74, 1.06, 6.22, 0.32, TEAL)
    text(slide, 6.88, 1.06, 5.9, 0.32, "UB Memory", size=14, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 6.88, 1.44, 1.1, 0.22, "发起端", size=12, bold=True, color=TEAL)
    text(slide, 7.96, 1.44, 4.8, 0.70, "Core 发出 Load、Store 或 Atomic。Memory Decoder 解析目标节点和地址，这次访问完成前，发起端的这条操作不返回。", size=11, color=INK)
    text(slide, 6.88, 2.18, 1.1, 0.22, "对端", size=12, bold=True, color=TEAL)
    text(slide, 7.96, 2.18, 4.8, 1.16, "对端 UMMU 做地址翻译和权限检查后，直接读写对端内存。对端核不必发起接收。普通 Store 不会自动通知对端；对端要知道数据到达，还要再看标志或原子变量。", size=11, color=INK)

    text(slide, 0.38, 3.58, 3.2, 0.22, "优劣势对比", size=14, bold=True, color=NAVY)
    headers = ["维度", "URMA 优势", "URMA 劣势", "UB Memory 优势", "UB Memory 劣势"]
    rows = [
        ("发起端", "提交后可以继续计算", "要管理队列、Doorbell 和未完成请求", "按地址直接读写，路径短", "这次访存完成前，发起操作不返回"),
        ("接收端", "Notify 可明确告诉对端数据已到", "Send 要求接收端先准备接收", "对端核不必参与搬运", "普通写不带到达通知，对端要自己观察"),
        ("完成同步", "CQE 把提交和完成分开，便于批量等待", "软件要轮询或等待完成队列", "完成点清楚，就是这次访存返回", "远端时延落在发起这条指令的执行流上"),
        ("数据粒度", "一段描述符适合大块搬运", "很小的读写也要走队列提交", "适合标志位、原子量和细粒度访问", "每次访问都要等远端返回，单次开销相对更高"),
        ("可靠性组网", "RTP 可端到端重传；异步访问可走 UBoE", "CTP 不提供端到端重传，Port 能力也不同", "权限检查后直接访问共享地址空间", "白皮书未单列与 RTP 对等的端到端重传模式"),
        ("更合适场景", "大块通信，以及提交后还要继续计算", "队列和完成处理带来额外软件步骤", "细粒度共享、标志同步、原子更新", "发起端会被远端访问时延拖住"),
    ]
    col_w = [1.28, 2.28, 2.42, 2.55, 2.42]
    x0, y0, rh = 0.38, 3.84, 0.50
    rect(slide, x0, y0, sum(col_w), 0.30, NAVY)
    xx = x0
    for w, label in zip(col_w, headers):
        text(slide, xx + 0.05, y0, w - 0.08, 0.30, label, size=10, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        xx += w
    for r, row in enumerate(rows):
        y = y0 + 0.30 + r * rh
        rect(slide, x0, y, sum(col_w), rh, WHITE if r % 2 == 0 else GRAY_BG, LINE, 0.5)
        xx = x0
        for c, (w, val) in enumerate(zip(col_w, row)):
            text(slide, xx + 0.05, y, w - 0.08, rh, val, size=9, bold=(c == 0), color=INK, anchor=MSO_ANCHOR.MIDDLE)
            xx += w

    rect(slide, 0.38, 7.18, 12.55, 0.01, LINE)
    text(slide, 0.38, 7.22, 10.6, 0.22, "依据昇腾 950 架构白皮书 4.6 节。优劣势按语义和操作集合归纳，不是实测时延或带宽。", size=10, color=MUTED)
    text(slide, 10.6, 7.22, 2.3, 0.22, "2 / 2", size=10, color=MUTED, align=PP_ALIGN.RIGHT)


if __name__ == "__main__":
    build()
