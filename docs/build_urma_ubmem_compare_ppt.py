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


def arrow(slide, x, y, w, h, fill, left=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.LEFT_ARROW if left else MSO_SHAPE.RIGHT_ARROW,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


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
    text(slide, 0.58, 0.16, 11.4, 0.34, "URMA 与 UB Memory：收发交互与优劣势", size=22, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.58, 0.50, 12.2, 0.22, "上图按时间向下画出发送端和对端的交互。下表从通信步骤、时延开销、吞吐、资源占用、可用性比较。", size=12, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)

    def panel(x, title, fill, left_name, right_name):
        rrect(slide, x, 0.80, 6.22, 3.18, WHITE, fill, 1.15)
        rect(slide, x, 0.80, 6.22, 0.30, fill)
        text(slide, x + 0.12, 0.80, 5.98, 0.30, title, size=13, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        chip(slide, x + 0.28, 1.18, 1.70, 0.28, left_name, fill, WHITE, 10)
        chip(slide, x + 4.24, 1.18, 1.70, 0.28, right_name, NAVY, WHITE, 10)
        rect(slide, x + 1.10, 1.46, 0.015, 2.36, LINE)
        rect(slide, x + 5.06, 1.46, 0.015, 2.36, LINE)

    def msg(x, y, label, fill, left=False):
        arrow(slide, x + 1.18, y, 3.80, 0.16, fill, left=left)
        text(slide, x + 1.28, y - 0.18, 3.60, 0.18, label, size=9, bold=True, color=INK, align=PP_ALIGN.CENTER)

    panel(0.38, "URMA    Write 路径", RED, "发送端", "接收端")
    text(slide, 0.48, 1.50, 1.28, 0.34, "写 SQE\n敲 Doorbell", size=9, color=INK, align=PP_ALIGN.CENTER)
    msg(0.38, 1.98, "Write 数据写入对端内存", RED)
    msg(0.38, 2.40, "Notify 或立即数，可选", GOLD)
    msg(0.38, 2.82, "CQE 回到发送端", TEAL, left=True)
    text(slide, 4.55, 3.08, 1.85, 0.36, "对端核按通知\n或标志读取", size=9, color=INK, align=PP_ALIGN.CENTER)
    text(slide, 0.50, 3.50, 2.50, 0.28, "提交后发送端可继续计算", size=9, color=MUTED)

    panel(6.74, "UB Memory    Store 路径", TEAL, "发起端", "对端内存")
    text(slide, 6.84, 1.52, 1.40, 0.28, "发出 Store", size=9, color=INK, align=PP_ALIGN.CENTER)
    msg(6.74, 2.08, "Decoder 解析后写入对端内存", TEAL)
    msg(6.74, 2.56, "访问完成，Store 返回", NAVY, left=True)
    text(slide, 10.95, 2.92, 1.85, 0.40, "对端核不必接收\n普通写不带通知", size=9, color=INK, align=PP_ALIGN.CENTER)
    text(slide, 6.86, 3.42, 2.60, 0.28, "发起端等到这次写完成", size=9, color=MUTED)

    text(slide, 0.38, 4.08, 3.2, 0.22, "优劣势对比", size=14, bold=True, color=NAVY)
    headers = ["角度", "URMA 优势", "URMA 劣势", "UB Memory 优势", "UB Memory 劣势"]
    rows = [
        ("主从通信步骤", "提交和完成分开，发送端提交后可离开", "步骤多：SQE、Doorbell、搬运、CQE；Send 还要先挂接收", "发起端一步发出 Load / Store / Atomic", "数据到达和对端可见要另做标志同步"),
        ("时延开销", "搬运时延不必堵在提交动作上", "每次都有队列、Doorbell、CQE 开销，小消息更明显", "没有队列提交和 CQE 往返", "远端访问时延落在发起指令上，完成前不返回"),
        ("吞吐", "可连续提交多笔在途请求，适合大块搬运", "在途深度受队列和完成处理限制", "细粒度访问不必为每段数据建描述符", "同步逐笔等待会限制在途深度，大块吞吐吃亏"),
        ("资源占用", "搬运由 URMA 硬件执行，计算核提交后可离开", "占用 Jetty、完成队列和工作区", "不占用 Jetty 和完成队列", "占用发起核的执行流和在途访存"),
        ("可用性", "RTP 可端到端重传；Notify 让对端知道完成；可走 UBoE", "CTP 无端到端重传；依赖队列和已注册内存", "权限检查后即可按地址访问共享内存", "白皮书未单列与 RTP 对等的重传；普通写无到达通知"),
    ]
    col_w = [1.42, 2.28, 2.42, 2.48, 2.35]
    x0, y0, rh = 0.38, 4.34, 0.52
    rect(slide, x0, y0, sum(col_w), 0.28, NAVY)
    xx = x0
    for w, label in zip(col_w, headers):
        text(slide, xx + 0.04, y0, w - 0.06, 0.28, label, size=10, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        xx += w
    for r, row in enumerate(rows):
        y = y0 + 0.28 + r * rh
        rect(slide, x0, y, sum(col_w), rh, WHITE if r % 2 == 0 else GRAY_BG, LINE, 0.5)
        xx = x0
        for c, (w, val) in enumerate(zip(col_w, row)):
            text(slide, xx + 0.04, y, w - 0.06, rh, val, size=9, bold=(c == 0), color=INK, anchor=MSO_ANCHOR.MIDDLE)
            xx += w

    rect(slide, 0.38, 7.18, 12.55, 0.01, LINE)
    text(slide, 0.38, 7.22, 10.6, 0.22, "依据昇腾 950 架构白皮书 4.6 节。时延和吞吐只比较开销来源，不给实测数字。", size=10, color=MUTED)
    text(slide, 10.6, 7.22, 2.3, 0.22, "2 / 2", size=10, color=MUTED, align=PP_ALIGN.RIGHT)


if __name__ == "__main__":
    build()
