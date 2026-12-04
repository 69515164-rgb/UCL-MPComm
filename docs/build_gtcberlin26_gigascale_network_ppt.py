#!/usr/bin/env python3
"""Build an editable insight deck for NVIDIA GTC Berlin 2026 session SB61148.

The deck separates measured benchmarks, product specifications, architectural
projections, and analyst deductions. All diagrams and charts are native
PowerPoint shapes.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "gtcberlin26-gigascale-network-insight.pptx"

W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = "F4F6F4"
BLACK = "0B0D0C"
INK = "18201C"
MUTED = "647068"
WHITE = "FFFFFF"
GREEN = "76B900"
GREEN_DARK = "477600"
GREEN_SOFT = "EAF4DD"
TEAL = "007C78"
TEAL_SOFT = "E2F3F1"
BLUE = "276A9B"
BLUE_SOFT = "E4EFF7"
ORANGE = "C85B22"
ORANGE_SOFT = "F9EADF"
RED = "B33A3A"
RED_SOFT = "F8E7E7"
GOLD = "9A741E"
GOLD_SOFT = "F7F0DA"
GRAY = "E7EBE8"
LINE = "CED5D0"


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16))


def style_run(run, size: float, color: str, bold: bool = False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def text(
    slide,
    x,
    y,
    w,
    h,
    value,
    size=12,
    color=INK,
    bold=False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, margin, Emu(0))
    for i, line_value in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        run = p.add_run()
        run.text = line_value
        style_run(run, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill=WHITE, line=None, radius=0.07, line_width=0.8):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    return shape


def plain_rect(slide, x, y, w, h, fill=WHITE, line=None, line_width=0.8):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    return shape


def line(slide, x1, y1, x2, y2, color=MUTED, width=1.5, dash=None):
    shape = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    if dash:
        shape.line.dash_style = dash
    return shape


def arrow(slide, x, y, w, h, fill=GREEN):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.CHEVRON, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def tag(slide, x, y, value, kind="insight", width=None):
    styles = {
        "measured": (TEAL, WHITE, "公开实测"),
        "spec": (BLUE, WHITE, "产品指标"),
        "model": (ORANGE, WHITE, "架构推演"),
        "insight": (GREEN_DARK, WHITE, "洞察"),
        "caveat": (RED, WHITE, "边界"),
    }
    fill, fg, default = styles[kind]
    label = value or default
    width = width or max(0.66, len(label) * 0.18 + 0.20)
    shape = rect(slide, x, y, width, 0.27, fill, radius=0.16)
    text(
        slide,
        x,
        y,
        width,
        0.27,
        label,
        9,
        fg,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )
    return shape


def new_slide(prs, page, title_value, subtitle="", total=13):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    plain_rect(slide, 0, 0, W, 0.07, GREEN)
    text(slide, 0.38, 0.18, 11.6, 0.38, title_value, 23, BLACK, True)
    if subtitle:
        text(slide, 0.39, 0.58, 11.8, 0.24, subtitle, 10.5, MUTED)
    text(slide, 12.15, 0.20, 0.78, 0.25, f"{page}/{total}", 9.5, MUTED, True, PP_ALIGN.RIGHT)
    return slide


def footer(slide, source):
    plain_rect(slide, 0.38, 7.08, 12.56, 0.01, LINE)
    text(slide, 0.38, 7.15, 12.55, 0.17, source, 7.4, MUTED, anchor=MSO_ANCHOR.MIDDLE)


def card(slide, x, y, w, h, title_value, body, accent=GREEN, fill=WHITE, body_size=11):
    rect(slide, x, y, w, h, fill, LINE, radius=0.05)
    plain_rect(slide, x, y, 0.06, h, accent)
    text(slide, x + 0.17, y + 0.12, w - 0.28, 0.26, title_value, 12.5, accent, True)
    text(slide, x + 0.17, y + 0.45, w - 0.29, h - 0.55, body, body_size, INK)


def metric(slide, x, y, w, value, label_value, kind="spec", note=""):
    fill = {"measured": TEAL_SOFT, "spec": BLUE_SOFT, "model": ORANGE_SOFT, "insight": GREEN_SOFT}[kind]
    accent = {"measured": TEAL, "spec": BLUE, "model": ORANGE, "insight": GREEN_DARK}[kind]
    rect(slide, x, y, w, 1.02, fill, None, radius=0.06)
    text(slide, x + 0.12, y + 0.10, w - 0.24, 0.37, value, 21, accent, True)
    text(slide, x + 0.12, y + 0.50, w - 0.24, 0.23, label_value, 10.2, INK, True)
    if note:
        text(slide, x + 0.12, y + 0.77, w - 0.24, 0.15, note, 7.8, MUTED)


def node(slide, x, y, w, h, label_value, fill=BLACK, fg=WHITE, size=10, line_color=None):
    rect(slide, x, y, w, h, fill, line_color, radius=0.08)
    text(slide, x + 0.05, y + 0.03, w - 0.10, h - 0.06, label_value, size, fg, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def bullet_list(slide, x, y, w, items, size=11, color=INK, bullet_color=GREEN):
    cursor_y = y
    for item in items:
        plain_rect(slide, x, cursor_y + 0.08, 0.07, 0.07, bullet_color)
        text(slide, x + 0.18, cursor_y, w - 0.18, 0.38, item, size, color)
        cursor_y += 0.43


def slide_1(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BLACK)
    plain_rect(slide, 0, 0, 0.13, H, GREEN)
    tag(slide, 0.62, 0.48, "GTC BERLIN 2026 · SB61148", "spec", 2.45)
    text(slide, 0.62, 1.04, 11.7, 0.78, "百万GPU AI Factory：网络已经成为系统架构", 31, WHITE, True)
    text(
        slide,
        0.64,
        1.96,
        11.7,
        0.54,
        "Architecting Networks at Gigascale · Gilad Shainer, NVIDIA SVP Networking",
        14,
        "B7C0BA",
    )
    text(
        slide,
        0.64,
        2.65,
        11.2,
        0.62,
        "核心不是再造一张“更快的以太网”，而是把AI工厂拆成五张专用网络，\n并把拓扑、可靠性、光功耗、安全和运维共同纳入Goodput设计。",
        17,
        WHITE,
        True,
    )
    metrics = [
        ("512K", "Rubin GPU目标规模", "model"),
        ("1.6T", "每GPU Scale-Out", "spec"),
        ("2.68 ms", "故障检测", "spec"),
        ("5×", "CPO光功耗改善", "spec"),
    ]
    for i, (value, label_value, kind) in enumerate(metrics):
        x = 0.64 + i * 3.03
        fill = {"spec": "18231E", "model": "252017"}[kind]
        accent = GREEN if kind == "spec" else "F0A94A"
        rect(slide, x, 4.12, 2.68, 1.35, fill, "364139", radius=0.05)
        text(slide, x + 0.18, 4.28, 2.32, 0.44, value, 26, accent, True)
        text(slide, x + 0.18, 4.82, 2.32, 0.25, label_value, 10.5, WHITE, True)
        text(slide, x + 0.18, 5.12, 2.32, 0.18, "产品指标" if kind == "spec" else "架构目标", 8.5, "9DA8A1")
    text(slide, 0.64, 6.28, 11.6, 0.50, "洞察版 · 完整视频 41:40 + 官方讲义 26页交叉核对", 11.5, "B7C0BA")
    text(slide, 11.56, 7.11, 1.12, 0.18, "2026-12-04", 8.5, "8A948E", align=PP_ALIGN.RIGHT)


def slide_2(prs):
    slide = new_slide(
        prs,
        2,
        "一页结论：百万卡的第一约束从“峰值带宽”转向“持续有效算力”",
        "Network is the architecture：规模、故障、电力和运维共同决定可兑现的GPU小时",
    )
    left = [
        ("01", "五网分治", "Scale-Up / Out / Across / In / Context Scale分别解决不同瓶颈，不能用一张通用Fabric包打天下。"),
        ("02", "Goodput优先", "百万组件下瞬态故障是常态；网络必须在故障期间继续承载，而不是等待软件收敛。"),
        ("03", "电力就是容量", "光互联功耗约等于计算功耗的10%；降低网络功耗等价于释放GPU部署预算。"),
        ("04", "运维进入闭环", "五张网络叠加后，人工作业无法定界；Minerva把计算、网络、软件遥测放入同一AIOps栈。"),
    ]
    for i, (num, title_value, body) in enumerate(left):
        y = 1.06 + i * 1.16
        node(slide, 0.42, y, 0.58, 0.58, num, GREEN, WHITE, 12)
        text(slide, 1.16, y, 2.10, 0.25, title_value, 13, BLACK, True)
        text(slide, 1.16, y + 0.31, 5.36, 0.60, body, 10.8, INK)
    rect(slide, 7.06, 1.05, 5.83, 4.72, BLACK, None, radius=0.04)
    text(slide, 7.36, 1.32, 5.20, 0.30, "从链路指标到AI Factory经济指标", 15, WHITE, True)
    stages = [
        ("Line rate", "1.6T / GPU", BLUE),
        ("Fabric", "低抖动 · 多平面", TEAL),
        ("Resilience", "故障时保留90%带宽", ORANGE),
        ("Goodput", "有效训练时间 1.6×", GREEN),
    ]
    for i, (name, value, accent) in enumerate(stages):
        y = 1.92 + i * 0.82
        rect(slide, 7.42, y, 1.42, 0.52, "202522", "3D463F", radius=0.08)
        text(slide, 7.51, y, 1.24, 0.52, name, 10, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        arrow(slide, 8.95, y + 0.10, 0.44, 0.31, accent)
        rect(slide, 9.50, y, 2.84, 0.52, "121613", None, radius=0.08)
        text(slide, 9.62, y, 2.60, 0.52, value, 11.2, accent, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    tag(slide, 7.36, 5.02, "", "caveat")
    text(slide, 8.21, 5.01, 4.15, 0.46, "“百万GPU”是架构阈值与路线目标；本次展示的明确拓扑规模是512K Rubin GPU。", 9.4, WHITE, True)
    rect(slide, 0.42, 6.05, 12.47, 0.70, GREEN_SOFT, None, radius=0.06)
    text(slide, 0.63, 6.15, 11.98, 0.48, "判断：演讲真正的新意不是某个单点速率，而是用Multiplane + Photonics + DPU + AIOps把网络变成可扩展、可带伤运行的系统。", 13, GREEN_DARK, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 视频 00:00–04:29、37:50–41:40；官方讲义第3、25页。")


def slide_3(prs):
    slide = new_slide(
        prs,
        3,
        "五张专用网络：每个域的“等待原因”不同",
        "最后一页指标是产品矩阵汇总，不应视作同一工作负载下的横向Benchmark",
    )
    domains = [
        ("Scale-In", "BlueField-4 DPU", "外部用户 / Agent进入AI工厂", "1.2× tokens\n2× storage accel.", GREEN),
        ("Scale-Up", "NVLink", "GPU间细粒度、低时延协同", "10× packet rate\n3× lower latency", BLUE),
        ("Scale-Out", "Spectrum-X", "跨节点训练通信与多租户抖动", "1.6× RDMA BW\n1.3× lower jitter", TEAL),
        ("Scale-Across", "Spectrum-XGS", "跨园区长RTT与大BDP", "1.9× multi-site", ORANGE),
        ("Context Scale", "Vera BlueField-4", "训练 / 推理上下文与存储供给", "5× token throughput\n5× power efficiency", GOLD),
    ]
    for i, (name, product, role, metric_value, accent) in enumerate(domains):
        x = 0.35 + i * 2.57
        rect(slide, x, 1.10, 2.33, 4.86, WHITE, LINE, radius=0.05)
        plain_rect(slide, x, 1.10, 2.33, 0.08, accent)
        text(slide, x + 0.15, 1.35, 2.03, 0.31, name, 15, BLACK, True, PP_ALIGN.CENTER)
        text(slide, x + 0.15, 1.72, 2.03, 0.34, product, 10, accent, True, PP_ALIGN.CENTER)
        node(slide, x + 0.51, 2.25, 1.31, 0.76, name.replace("Scale-", ""), BLACK, WHITE, 11)
        text(slide, x + 0.17, 3.28, 1.99, 0.77, role, 10.5, INK, True, PP_ALIGN.CENTER)
        rect(slide, x + 0.15, 4.31, 2.03, 0.96, BG, None, radius=0.05)
        text(slide, x + 0.23, 4.44, 1.87, 0.58, metric_value, 12, accent, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        text(slide, x + 0.19, 5.52, 1.95, 0.20, "官方总表口径", 8.5, MUTED, True, PP_ALIGN.CENTER)
    rect(slide, 0.42, 6.22, 12.47, 0.55, BLACK, None, radius=0.05)
    text(slide, 0.62, 6.22, 12.05, 0.55, "系统含义：任一域短板都会让其他域的峰值能力失效；“只升级Scale-Out交换机”无法构成百万卡AI Factory。", 12, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 官方讲义第3、25页；视频00:00–04:29、37:50–41:40。")


def slide_4(prs):
    slide = new_slide(
        prs,
        4,
        "本次发布的四个增量：从链路器件一直覆盖到运维闭环",
        "同一场演讲混合了新标准、已部署硬件、拓扑设计与软件发布，需要分层理解",
    )
    items = [
        ("USFP", "400G / lane", "联合定义新型小封装；32条电通道、初始6.4T容量，为1.6T网络提高密度。", "spec", "器件 / 标准"),
        ("Multiplane", "64× scale", "SuperNIC跨平面连接，硬件全局自适应路由；目标512K Rubin GPU。", "model", "拓扑 / 路由"),
        ("Spectrum-X Photonics", "5× lower power", "3D堆叠硅光与CPO进入部署，减少激光器和可插拔光学功耗。", "spec", "光电 / 功耗"),
        ("Minerva", "Full-stack AIOps", "统一计算、网络、软件和调度遥测，面向MTTR、MTBI和自动化。", "spec", "软件 / 运维"),
    ]
    for i, (name, headline, body, kind, layer) in enumerate(items):
        x = 0.42 + (i % 2) * 6.30
        y = 1.13 + (i // 2) * 2.42
        fill = {"spec": BLUE_SOFT, "model": ORANGE_SOFT}[kind]
        accent = {"spec": BLUE, "model": ORANGE}[kind]
        rect(slide, x, y, 5.98, 2.12, fill, None, radius=0.05)
        tag(slide, x + 0.20, y + 0.18, layer, kind, 1.15)
        text(slide, x + 1.53, y + 0.17, 2.40, 0.30, name, 15, BLACK, True)
        text(slide, x + 4.00, y + 0.15, 1.72, 0.36, headline, 16, accent, True, PP_ALIGN.RIGHT)
        text(slide, x + 0.20, y + 0.73, 5.55, 0.93, body, 11.3, INK)
        text(slide, x + 0.20, y + 1.75, 5.50, 0.20, "成熟度：" + ("架构模型 / 规模目标" if kind == "model" else "产品规格 / 发布口径"), 8.8, MUTED, True)
    rect(slide, 0.42, 6.08, 12.48, 0.68, GREEN_SOFT, None, radius=0.06)
    text(slide, 0.66, 6.20, 11.98, 0.43, "洞察：四个增量分别解除“端口密度、拓扑规模、光功耗、运维复杂度”四道上限；任何单项都不能独立兑现百万卡。", 12.2, GREEN_DARK, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 视频16:16–28:50、35:16–37:50；官方讲义第9–18、23–24页。")


def slide_5(prs):
    slide = new_slide(
        prs,
        5,
        "Spectrum-X的价值不是峰值，而是隔离多租户网络噪声",
        "DeepSeek V3公开图表：独占场景1.2×，多任务并发场景1.9×；基线均为OTS Ethernet",
    )
    tag(slide, 0.42, 1.02, "", "measured")
    text(slide, 1.26, 1.00, 5.75, 0.29, "多租户环境下的真实训练Step Time", 13, TEAL, True)
    # Editable benchmark bars
    labels = [("单任务", 1.2, BLUE), ("多任务", 1.9, TEAL)]
    for i, (name, gain, accent) in enumerate(labels):
        y = 1.66 + i * 1.08
        text(slide, 0.58, y + 0.08, 0.84, 0.24, name, 11, INK, True)
        rect(slide, 1.52, y, 2.30, 0.46, GRAY, None, radius=0.10)
        text(slide, 1.63, y, 2.08, 0.46, "OTS Ethernet  1.0×", 9.5, MUTED, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        rect(slide, 3.98, y, 2.30 * gain / 1.9, 0.46, accent, None, radius=0.10)
        text(slide, 4.10, y, 2.03, 0.46, f"Spectrum-X  {gain:.1f}×", 10, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(slide, 0.58, 3.88, 5.55, 0.43, "注意：这是相对训练性能，不是链路带宽倍数；官方未公开完整集群规模和原始数据点。", 9.5, RED, True)
    rect(slide, 6.67, 1.02, 6.22, 3.62, BLACK, None, radius=0.05)
    text(slide, 6.95, 1.30, 5.66, 0.28, "Victim flow的传播链", 14, WHITE, True)
    chain = [
        ("租户A", "微突发", ORANGE),
        ("共享队列", "缓存积压", RED),
        ("反压扩散", "无关流受阻", GOLD),
        ("租户B", "Step抖动", TEAL),
    ]
    for i, (top, bottom, accent) in enumerate(chain):
        x = 6.96 + i * 1.39
        node(slide, x, 1.92, 1.02, 0.50, top, "202522", WHITE, 10, "38423B")
        text(slide, x, 2.54, 1.02, 0.24, bottom, 9, accent, True, PP_ALIGN.CENTER)
        if i < len(chain) - 1:
            arrow(slide, x + 1.07, 2.04, 0.25, 0.24, accent)
    text(slide, 6.96, 3.05, 5.52, 0.63, "标准以太网中，单租户拥塞会沿共享队列和反压链扩散；Spectrum-X将自适应路由、拥塞控制和流隔离放到端网硬件闭环。", 10.4, WHITE)
    card(slide, 0.42, 4.94, 3.91, 1.50, "全局自适应路由", "根据实时负载选择路径，不把ECMP哈希冲突留给训练尾延迟。", GREEN, WHITE, 10.5)
    card(slide, 4.56, 4.94, 3.91, 1.50, "端网协同拥塞控制", "SuperNIC和Switch共同控制速率，降低微突发、反压和PFC传播。", TEAL, WHITE, 10.5)
    card(slide, 8.70, 4.94, 4.19, 1.50, "开放传输生态", "支持RoCE、Meta RoCE、Google Falcon和OAI MRC；不是封闭单协议网络。", BLUE, WHITE, 10.5)
    footer(slide, "来源：NVIDIA SB61148 视频04:29–16:16；官方讲义第5–8页。图中倍数为NVIDIA公开Benchmark口径。")


def slide_6(prs):
    slide = new_slide(
        prs,
        6,
        "Multiplane：用“网卡跨平面”换掉传统多级Clos的扩展税",
        "官方设计点：512K Rubin GPU · 1.6T Scale-Out / GPU · 100T交换机 · 512×200G · 8 planes · 4 rails",
    )
    # Traditional
    rect(slide, 0.42, 1.08, 4.16, 4.86, WHITE, LINE, radius=0.05)
    text(slide, 0.66, 1.32, 3.65, 0.28, "传统 Multi-Tier / Single-Rail", 14, BLACK, True, PP_ALIGN.CENTER)
    for i in range(3):
        node(slide, 0.92 + i * 1.07, 2.04, 0.72, 0.46, f"Spine\n{i+1}", MUTED, WHITE, 8.5)
    for i in range(5):
        node(slide, 0.62 + i * 0.73, 3.06, 0.55, 0.42, "Leaf", BLUE, WHITE, 8)
        line(slide, 0.90 + i * 0.73, 3.06, 1.28 + (i % 3) * 1.07, 2.50, LINE, 0.8)
    for i in range(8):
        node(slide, 0.60 + i * 0.46, 4.05, 0.31, 0.34, "G", BLACK, WHITE, 7)
        line(slide, 0.76 + i * 0.46, 4.05, 0.90 + (i // 2) * 0.73, 3.48, LINE, 0.7)
    text(slide, 0.72, 4.78, 3.56, 0.63, "每扩一层都增加交换机、跳数、功耗和故障收敛路径。", 10.3, MUTED, True, PP_ALIGN.CENTER)
    tag(slide, 1.56, 5.48, "更多层级", "caveat", 1.85)
    arrow(slide, 4.76, 2.92, 0.55, 0.48, GREEN)
    # Multiplane
    rect(slide, 5.44, 1.08, 7.45, 4.86, BLACK, None, radius=0.05)
    text(slide, 5.73, 1.32, 6.84, 0.28, "Spectrum-X 8-Multiplane / 4-Rail", 14, WHITE, True, PP_ALIGN.CENTER)
    plane_colors = [GREEN, TEAL, BLUE, ORANGE, GOLD, "8C5DA5", "4C8B57", "5C6E78"]
    for i, color in enumerate(plane_colors):
        x = 5.76 + i * 0.82
        node(slide, x, 2.03, 0.55, 0.42, f"P{i+1}", color, WHITE, 8)
    for i in range(4):
        y = 3.00 + i * 0.52
        node(slide, 5.76, y, 0.72, 0.36, f"Rail {i+1}", "202522", WHITE, 8.5, "39433D")
        for j in range(8):
            line(slide, 6.55, y + 0.18, 6.03 + j * 0.82, 2.45, plane_colors[j], 0.7)
        node(slide, 11.72, y, 0.75, 0.36, "SuperNIC", "202522", WHITE, 8, "39433D")
        line(slide, 11.72, y + 0.18, 6.55, y + 0.18, "526059", 0.7)
    text(slide, 6.09, 5.38, 6.06, 0.36, "NIC可跨平面选择容量，硬件在全局范围重平衡路径。", 10.4, GREEN, True, PP_ALIGN.CENTER)
    metric(slide, 0.42, 6.12, 3.78, "64×", "AI Factory规模扩展", "model", "官方架构推演")
    metric(slide, 4.52, 6.12, 3.78, "1.7×", "更少Scale-Out交换机", "model", "同目标规模对比")
    metric(slide, 8.62, 6.12, 4.27, "512K", "Rubin GPU设计点", "model", "不是已部署百万卡")
    footer(slide, "来源：NVIDIA SB61148 视频19:08–22:20；官方讲义第10–12页。64×、1.7×为特定拓扑参数下的架构推演。")


def slide_7(prs):
    slide = new_slide(
        prs,
        7,
        "故障恢复：从“掉到0再收敛”变为“保留90%并快速补齐”",
        "百万卡规模下，毫秒级瞬态也会累计成可观GPU小时；Goodput比峰值Throughput更有经济意义",
    )
    tag(slide, 0.42, 1.02, "故障时间线", "spec", 1.05)
    # OTS timeline
    text(slide, 0.50, 1.55, 1.20, 0.24, "OTS Ethernet", 11.5, RED, True)
    line(slide, 1.70, 1.72, 12.55, 1.72, LINE, 1.0)
    plain_rect(slide, 1.70, 1.45, 1.72, 0.42, GREEN)
    plain_rect(slide, 3.42, 1.45, 4.17, 0.42, RED)
    plain_rect(slide, 7.59, 1.49, 3.96, 0.34, ORANGE)
    plain_rect(slide, 11.55, 1.45, 1.00, 0.42, TEAL)
    text(slide, 1.92, 1.49, 1.25, 0.20, "100%", 9, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 4.15, 1.49, 2.70, 0.20, "0% · 检测1080 ms", 9, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 8.18, 1.51, 2.80, 0.20, "恢复1080 ms", 9, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 11.66, 1.49, 0.78, 0.20, "90%", 9, WHITE, True, PP_ALIGN.CENTER)
    # SPX timeline
    text(slide, 0.50, 2.42, 1.20, 0.24, "SPX Multiplane", 11.5, TEAL, True)
    line(slide, 1.70, 2.59, 12.55, 2.59, LINE, 1.0)
    plain_rect(slide, 1.70, 2.32, 1.72, 0.42, GREEN)
    plain_rect(slide, 3.42, 2.36, 0.32, 0.34, ORANGE)
    plain_rect(slide, 3.74, 2.36, 2.06, 0.34, TEAL)
    plain_rect(slide, 5.80, 2.32, 6.75, 0.42, GREEN)
    text(slide, 1.92, 2.36, 1.25, 0.20, "100%", 9, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 3.25, 2.82, 1.02, 0.20, "2.68 ms", 8.5, ORANGE, True, PP_ALIGN.CENTER)
    text(slide, 4.15, 2.40, 1.24, 0.20, "90%", 9, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 4.14, 2.82, 1.30, 0.20, "恢复100 ms", 8.5, TEAL, True, PP_ALIGN.CENTER)
    text(slide, 8.35, 2.36, 1.46, 0.20, "100%", 9, WHITE, True, PP_ALIGN.CENTER)
    metrics = [
        ("400×", "故障检测更快", "1080 / 2.68", "spec"),
        ("11×", "恢复更快", "1080 / 100", "spec"),
        ("1.6×", "AI Factory Goodput", "模型化结果", "model"),
    ]
    for i, (value, label_value, note, kind) in enumerate(metrics):
        metric(slide, 0.50 + i * 2.90, 3.45, 2.62, value, label_value, kind, note)
    rect(slide, 9.38, 3.45, 3.50, 2.13, BLACK, None, radius=0.05)
    text(slide, 9.66, 3.70, 2.94, 0.27, "为什么能保留带宽？", 13, WHITE, True)
    bullet_list(
        slide,
        9.66,
        4.14,
        2.83,
        ["Switch + SuperNIC硬件检测", "全局可见剩余平面容量", "绕开CPU / OS / 软件收敛"],
        9.8,
        WHITE,
        GREEN,
    )
    rect(slide, 0.50, 5.88, 12.38, 0.78, RED_SOFT, None, radius=0.06)
    tag(slide, 0.70, 6.13, "", "caveat")
    text(slide, 1.55, 6.01, 11.05, 0.54, "1.6×不是单次故障瞬时带宽，而是把故障频率、检测、恢复和训练有效时间合并后的Goodput结果；演讲未披露完整模型参数。", 10.7, RED, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 视频22:20–24:40；官方讲义第13–14页。2.68 ms不是“亚毫秒”。")


def slide_8(prs):
    slide = new_slide(
        prs,
        8,
        "单平面降容时，瓶颈不是总容量，而是最弱平面",
        "All-to-All案例：一个平面出现20%容量损失；传统方案被最小平面拖到80%，SPX做全局重平衡",
    )
    # capacity bars
    text(slide, 0.50, 1.03, 5.60, 0.28, "8个平面的可用容量", 14, BLACK, True)
    for i in range(8):
        x = 0.62 + i * 0.65
        height = 2.00 if i != 5 else 1.60
        y = 3.55 - height
        color = TEAL if i != 5 else ORANGE
        plain_rect(slide, x, y, 0.42, height, color)
        text(slide, x - 0.05, 3.67, 0.52, 0.19, f"P{i+1}", 8.5, MUTED, True, PP_ALIGN.CENTER)
        text(slide, x - 0.06, y - 0.25, 0.54, 0.20, "100%" if i != 5 else "80%", 8.5, color, True, PP_ALIGN.CENTER)
    line(slide, 0.49, 3.56, 6.12, 3.56, MUTED, 1.0)
    text(slide, 0.58, 4.12, 5.44, 0.48, "训练通信通常受最慢路径约束；“总端口带宽还很多”不等于集合通信还能跑满。", 10.5, MUTED, True)
    # two outcomes
    rect(slide, 6.47, 1.06, 2.92, 4.10, RED_SOFT, None, radius=0.05)
    text(slide, 6.71, 1.33, 2.46, 0.31, "OTS 8-Multiplane", 14, RED, True, PP_ALIGN.CENTER)
    node(slide, 7.29, 2.02, 1.32, 0.72, "最弱平面\n决定全局", RED, WHITE, 10)
    text(slide, 6.87, 3.03, 2.12, 0.51, "所有平面均受限于\n80%最小容量", 11, INK, True, PP_ALIGN.CENTER)
    text(slide, 6.82, 4.04, 2.22, 0.51, "结果：A2A带宽\n≈ 80%", 16, RED, True, PP_ALIGN.CENTER)
    arrow(slide, 9.55, 2.73, 0.54, 0.49, GREEN)
    rect(slide, 10.24, 1.06, 2.64, 4.10, GREEN_SOFT, None, radius=0.05)
    text(slide, 10.46, 1.33, 2.20, 0.31, "SPX Multiplane", 14, GREEN_DARK, True, PP_ALIGN.CENTER)
    node(slide, 10.91, 2.02, 1.32, 0.72, "全局路由\n重分配", GREEN_DARK, WHITE, 10)
    text(slide, 10.55, 3.03, 2.00, 0.51, "将流量迁移到\n其余可用平面", 11, INK, True, PP_ALIGN.CENTER)
    text(slide, 10.54, 4.04, 2.02, 0.51, "相对A2A带宽\n1.2×", 16, GREEN_DARK, True, PP_ALIGN.CENTER)
    rect(slide, 0.50, 5.58, 12.38, 0.88, BLACK, None, radius=0.05)
    tag(slide, 0.72, 5.88, "", "insight")
    text(slide, 1.57, 5.70, 10.98, 0.62, "Multiplane的核心收益不是“多铺几张网”，而是让端网硬件共同看见跨平面的剩余容量；否则多平面仍会被木桶效应锁死。", 11.8, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 视频24:40–25:37；官方讲义第15页。1.2×仅适用于演示中的单平面20%降容场景。")


def slide_9(prs):
    slide = new_slide(
        prs,
        9,
        "光互联成为电力墙：USFP解决密度，CPO解决功耗与可靠性",
        "两条路线是互补关系：高密度可插拔用于生态与维护，CPO用于极致功耗和规模",
    )
    rect(slide, 0.42, 1.05, 3.12, 5.36, BLACK, None, radius=0.05)
    text(slide, 0.70, 1.35, 2.56, 0.29, "电力机会成本", 14, WHITE, True, PP_ALIGN.CENTER)
    # power bar
    plain_rect(slide, 1.04, 2.08, 1.84, 2.60, "253028")
    plain_rect(slide, 1.04, 4.42, 1.84, 0.26, GREEN)
    text(slide, 1.20, 2.52, 1.52, 0.73, "Compute\nPower", 18, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 1.19, 4.00, 1.54, 0.25, "100%", 11, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 1.14, 4.46, 1.64, 0.19, "Optics ≈ 10%", 9, BLACK, True, PP_ALIGN.CENTER)
    text(slide, 0.72, 5.12, 2.52, 0.66, "官方原话是“等于计算功耗的10%”，不等于数据中心总电力的10%。", 9.8, "C7D0CA", True, PP_ALIGN.CENTER)
    rect(slide, 3.82, 1.05, 4.35, 5.36, BLUE_SOFT, None, radius=0.05)
    tag(slide, 4.08, 1.33, "可插拔", "spec", 0.90)
    text(slide, 5.12, 1.31, 2.68, 0.31, "USFP · 400G / lane", 15, BLUE, True)
    node(slide, 4.32, 2.08, 3.35, 0.72, "32 electrical lanes\n6.4T initial capacity", BLUE, WHITE, 11)
    metric(slide, 4.15, 3.15, 1.76, "1.3×", "功耗效率", "spec", "vs 200G SerDes")
    metric(slide, 6.10, 3.15, 1.76, "4×", "带宽密度", "spec", "解锁1.6T")
    text(slide, 4.16, 4.58, 3.66, 0.82, "联合Cisco及生态定义多源规格；价值在封装密度、互操作和可维护性。", 10.8, INK, True, PP_ALIGN.CENTER)
    rect(slide, 8.46, 1.05, 4.43, 5.36, GREEN_SOFT, None, radius=0.05)
    tag(slide, 8.72, 1.33, "CPO", "spec", 0.70)
    text(slide, 9.59, 1.31, 2.95, 0.31, "Spectrum-X Photonics", 15, GREEN_DARK, True)
    node(slide, 9.00, 2.08, 3.35, 0.72, "3D silicon photonics\nTSMC COUPE process", GREEN_DARK, WHITE, 11)
    metric(slide, 8.79, 3.15, 1.19, "5×", "更低功耗", "spec")
    metric(slide, 10.09, 3.15, 1.19, "4×", "更少激光器", "spec")
    metric(slide, 11.39, 3.15, 1.19, "10×", "更高MTBI", "spec")
    text(slide, 8.86, 4.58, 3.60, 0.82, "把交换芯片与光引擎共封装，缩短高速电通道；官方称已进入部署。", 10.8, INK, True, PP_ALIGN.CENTER)
    text(slide, 0.54, 6.58, 12.10, 0.28, "洞察：在电力受限园区，网络每节省1 MW，理论上都能转化为更多GPU和更高Token产出；可靠性收益还会进一步提高Goodput。", 11.2, GREEN_DARK, True, PP_ALIGN.CENTER)
    footer(slide, "来源：NVIDIA SB61148 视频16:16–19:08、25:37–28:50；官方讲义第9、16–18页。MTBI为平均中断间隔。")


def slide_10(prs):
    slide = new_slide(
        prs,
        10,
        "Scale-In：Agent时代的安全边界必须移出宿主CPU/GPU",
        "BlueField-4把网络、存储和安全控制放在独立DPU上，形成应用域之外的硬件强制执行面",
    )
    # threat chain
    text(slide, 0.46, 1.06, 12.10, 0.28, "风险链：Agent拥有工具、数据和代码执行权；一旦被恶意Prompt驱动，宿主内的软件防线可能同时失守", 12.2, RED, True)
    chain = [
        ("User / Prompt", BLUE),
        ("AI Agent", ORANGE),
        ("Tools / Data", GOLD),
        ("Host CPU / GPU", RED),
        ("AI Factory", BLACK),
    ]
    for i, (label_value, accent) in enumerate(chain):
        x = 0.52 + i * 2.48
        node(slide, x, 1.70, 1.78, 0.64, label_value, accent, WHITE, 10.5)
        if i < len(chain) - 1:
            arrow(slide, x + 1.88, 1.88, 0.38, 0.28, RED if i >= 2 else MUTED)
    rect(slide, 0.50, 2.75, 12.38, 0.63, BLACK, None, radius=0.05)
    text(slide, 0.72, 2.75, 12.00, 0.63, "BlueField-4 DPU：独立CPU + ConnectX-9网络 + 带外监控，在Host之外执行策略、隔离与数据保护", 12, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    products = [
        ("DOCA Argus", "Threat Detection", "持续带外监控\n识别异常行为", RED),
        ("DOCA Tower", "Security Gateway", "硬件执行策略\n毫秒级隔离", TEAL),
        ("DOCA Vault", "Data Protection", "存储与密钥保护\n阻断数据外泄", BLUE),
    ]
    for i, (name, role, body, accent) in enumerate(products):
        x = 0.52 + i * 4.16
        rect(slide, x, 3.79, 3.88, 1.83, WHITE, LINE, radius=0.05)
        node(slide, x + 0.18, 4.00, 1.27, 0.44, name, accent, WHITE, 9.5)
        text(slide, x + 1.61, 4.04, 1.99, 0.25, role, 11.5, accent, True, PP_ALIGN.RIGHT)
        text(slide, x + 0.28, 4.72, 3.32, 0.59, body, 10.5, INK, True, PP_ALIGN.CENTER)
    rect(slide, 0.50, 5.96, 12.38, 0.72, GREEN_SOFT, None, radius=0.05)
    text(slide, 0.72, 6.07, 11.96, 0.46, "洞察：Scale-In不是“前端管理网”，而是AI Factory的零信任入口；安全控制必须在Agent无法修改的独立硬件域内。", 11.6, GREEN_DARK, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 视频28:50–35:16；官方讲义第19–21页。BlueField-4规格：64核Arm、800G网络、最高128GB LPDDR5x。")


def slide_11(prs):
    slide = new_slide(
        prs,
        11,
        "Minerva：百万卡运维的核心是跨层关联，而不是再加一套网络监控",
        "把应用、调度、计算、DPU、NVLink、Spectrum-X、存储和Scale-In遥测放到同一数据面",
    )
    sources = [
        ("Training / Inference", GREEN),
        ("Schedulers / DSX OS", BLUE),
        ("GPU · CPU · DPU", ORANGE),
        ("NVLink · SuperNIC", TEAL),
        ("Scale-Out / Across", GOLD),
        ("Storage / Scale-In", RED),
    ]
    for i, (label_value, accent) in enumerate(sources):
        y = 1.18 + i * 0.71
        node(slide, 0.50, y, 2.30, 0.47, label_value, accent, WHITE, 9.5)
        arrow(slide, 2.98, y + 0.10, 0.45, 0.28, accent)
    rect(slide, 3.63, 1.16, 3.22, 4.13, BLACK, None, radius=0.05)
    text(slide, 3.91, 1.46, 2.66, 0.34, "NVIDIA Minerva", 18, GREEN, True, PP_ALIGN.CENTER)
    layers = [
        ("Full-stack telemetry", "采集"),
        ("Correlation / insight", "关联"),
        ("Debugging / automation", "闭环"),
        ("DSX OS integration", "执行"),
    ]
    for i, (name, action) in enumerate(layers):
        y = 2.11 + i * 0.70
        rect(slide, 4.03, y, 2.42, 0.46, "1B211D", "3E4A43", radius=0.08)
        text(slide, 4.18, y, 1.70, 0.46, name, 9.5, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
        tag(slide, 5.91, y + 0.09, action, "insight", 0.44)
    arrow(slide, 7.11, 2.99, 0.59, 0.47, GREEN)
    outcomes = [
        ("↑ Uptime", "更少停机"),
        ("↓ MTTR", "更快修复"),
        ("↑ MTBI", "更长中断间隔"),
        ("↑ Insight", "更强诊断"),
    ]
    for i, (value, label_value) in enumerate(outcomes):
        x = 7.93 + (i % 2) * 2.40
        y = 1.46 + (i // 2) * 1.55
        rect(slide, x, y, 2.12, 1.19, GREEN_SOFT if i != 1 else BLUE_SOFT, None, radius=0.05)
        text(slide, x + 0.16, y + 0.18, 1.80, 0.32, value, 16, GREEN_DARK if i != 1 else BLUE, True, PP_ALIGN.CENTER)
        text(slide, x + 0.16, y + 0.67, 1.80, 0.22, label_value, 10, INK, True, PP_ALIGN.CENTER)
    rect(slide, 7.93, 4.60, 4.53, 1.00, ORANGE_SOFT, None, radius=0.05)
    tag(slide, 8.16, 4.82, "", "caveat")
    text(slide, 9.01, 4.72, 3.16, 0.62, "演讲给出能力框架，没有公开Minerva的检测准确率、误报率或MTTR实测。", 9.8, ORANGE, True, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 0.50, 5.91, 12.38, 0.72, BLACK, None, radius=0.05)
    text(slide, 0.72, 6.02, 11.95, 0.46, "洞察：当网络被拆成五个域，故障也跨域传播；AIOps的真正价值是把“症状发生处”和“根因所在层”重新关联起来。", 11.4, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    footer(slide, "来源：NVIDIA SB61148 视频35:16–37:50；官方讲义第23–24页。")


def slide_12(prs):
    slide = new_slide(
        prs,
        12,
        "证据审计：哪些数字可以直接用，哪些只能当方向",
        "避免把实测、规格和架构模型混在一起，是解读这场发布的关键",
    )
    headers = ["指标", "证据类型", "可以得出的结论", "不能得出的结论"]
    rows = [
        ("DeepSeek 1.9×", "公开图表", "多任务噪声下训练性能优势明显", "任意模型、任意规模均提升1.9×"),
        ("64× / 1.7×", "架构推演", "Multiplane改善规模与交换机数量", "已经部署512K或百万GPU"),
        ("2.68 ms / 100 ms", "产品测试", "硬件检测与重平衡显著快于软件", "所有故障均保持90%带宽"),
        ("1.6× Goodput", "模型化结果", "可靠性可转化为训练有效时间", "单次链路故障吞吐立即提升1.6×"),
        ("5× power / 10× MTBI", "产品指标", "CPO缓解光功耗和可靠性墙", "整个数据中心功耗下降5×"),
        ("五网末页倍数", "产品矩阵", "各域都有独立优化目标", "这些倍数来自同一Benchmark并可相乘"),
    ]
    col_x = [0.42, 2.58, 4.29, 8.44]
    col_w = [2.16, 1.71, 4.15, 4.45]
    for i, header in enumerate(headers):
        plain_rect(slide, col_x[i], 1.08, col_w[i], 0.48, BLACK)
        text(slide, col_x[i] + 0.10, 1.08, col_w[i] - 0.20, 0.48, header, 10.5, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    for r, row in enumerate(rows):
        y = 1.56 + r * 0.74
        fill = WHITE if r % 2 == 0 else GRAY
        for c, value in enumerate(row):
            plain_rect(slide, col_x[c], y, col_w[c], 0.74, fill, LINE)
            color = RED if c == 3 else (TEAL if c == 1 else INK)
            text(slide, col_x[c] + 0.11, y + 0.06, col_w[c] - 0.22, 0.62, value, 9.2, color, c == 0, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    rect(slide, 0.42, 6.19, 12.47, 0.55, GREEN_SOFT, None, radius=0.05)
    text(slide, 0.64, 6.19, 12.02, 0.55, "最稳健的结论：网络创新的价值在“减少等待与中断”，而不是简单提高标称带宽；最终应以Step Time分布、Goodput、GPU小时和功耗验证。", 11.4, GREEN_DARK, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    footer(slide, "证据分类依据：SB61148视频讲述方式、官方讲义数据呈现及是否披露测试条件。")


def slide_13(prs):
    slide = new_slide(
        prs,
        13,
        "落地建议：先建立Goodput账本，再决定交换、光与运维投资",
        "面向20万卡以上集群，建议用同一套指标把网络工程与GPU产出连接起来",
    )
    priorities = [
        ("P0", "测量", "按租户记录Step Time P50/P99、拥塞传播、故障期间带宽和恢复时间。", TEAL),
        ("P1", "拓扑", "验证rail / plane故障下的全局重平衡，避免只看无故障NCCL峰值。", BLUE),
        ("P2", "光功耗", "把每Tb/s功耗、激光器数量、MTBI和可维护性纳入TCO，而非只看端口价格。", GREEN),
        ("P3", "闭环运维", "打通GPU、DPU、NVLink、Scale-Out、存储和调度遥测，计算网络归因的GPU小时。", ORANGE),
    ]
    for i, (p, title_value, body, accent) in enumerate(priorities):
        y = 1.06 + i * 1.13
        node(slide, 0.50, y, 0.62, 0.58, p, accent, WHITE, 11)
        text(slide, 1.34, y + 0.01, 1.05, 0.25, title_value, 13, accent, True)
        text(slide, 2.42, y, 5.14, 0.62, body, 10.8, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 7.95, 1.05, 4.93, 4.50, BLACK, None, radius=0.05)
    text(slide, 8.25, 1.33, 4.34, 0.30, "建议统一的AI Factory收益公式", 14, WHITE, True, PP_ALIGN.CENTER)
    formulas = [
        ("Goodput", "有效训练Token / 墙钟时间"),
        ("故障损失", "故障频率 × 影响卡数 × 恢复时间"),
        ("网络收益", "基线GPU小时损失 − 优化后损失"),
        ("电力收益", "网络节省MW → 可部署GPU → Token产出"),
    ]
    for i, (name, formula) in enumerate(formulas):
        y = 2.00 + i * 0.76
        tag(slide, 8.28, y + 0.08, name, "insight", 0.88)
        text(slide, 9.33, y, 3.15, 0.49, formula, 10.5, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 0.50, 5.88, 12.38, 0.83, GREEN, None, radius=0.05)
    text(slide, 0.75, 5.98, 11.88, 0.57, "最终判断：NVIDIA的路线不是“用网络弥补GPU”，而是让昂贵GPU在多租户、故障和电力受限条件下仍持续产出Token。", 13, BLACK, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    footer(slide, "主来源：https://www.nvidia.cn/on-demand/session/gtcberlin26-sb61148/ · 完整视频41:40 · 官方讲义26页。")


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "百万GPU AI Factory网络架构洞察"
    prs.core_properties.subject = "NVIDIA GTC Berlin 2026 SB61148完整视频与官方讲义洞察"
    prs.core_properties.author = "Cursor"
    prs.core_properties.keywords = "NVIDIA, GTC Berlin, Spectrum-X, Multiplane, USFP, Photonics, Minerva, BlueField-4"
    slide_1(prs)
    slide_2(prs)
    slide_3(prs)
    slide_4(prs)
    slide_5(prs)
    slide_6(prs)
    slide_7(prs)
    slide_8(prs)
    slide_9(prs)
    slide_10(prs)
    slide_11(prs)
    slide_12(prs)
    slide_13(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
