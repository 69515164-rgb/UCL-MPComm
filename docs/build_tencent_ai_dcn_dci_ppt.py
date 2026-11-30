#!/usr/bin/env python3
"""Build two editable slides on Tencent AI DCN and long-distance DCI."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "tencent-ai-dcn-dci.pptx"
W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = RGBColor(0xF4, 0xF7, 0xFA)
INK = RGBColor(0x18, 0x25, 0x33)
MUTED = RGBColor(0x58, 0x68, 0x78)
BLUE = RGBColor(0x00, 0x63, 0xD6)
BLUE_DARK = RGBColor(0x0C, 0x36, 0x67)
BLUE_SOFT = RGBColor(0xE7, 0xF1, 0xFF)
CYAN = RGBColor(0x00, 0xA5, 0xC8)
CYAN_SOFT = RGBColor(0xE5, 0xF7, 0xFA)
GREEN = RGBColor(0x10, 0x7C, 0x68)
GREEN_SOFT = RGBColor(0xE8, 0xF5, 0xF1)
ORANGE = RGBColor(0xD7, 0x68, 0x13)
ORANGE_SOFT = RGBColor(0xFE, 0xF0, 0xE3)
RED = RGBColor(0xC5, 0x3B, 0x3B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xD6, 0xE0, 0xE9)
SOFT = RGBColor(0xEE, 0xF2, 0xF6)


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


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=11,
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
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = anchor
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = p.space_after = Pt(0)
        p.line_spacing = 1.0
        r = p.add_run()
        r.text = line
        style_run(r, size, color, bold)
    return box


def add_rect(slide, x, y, w, h, fill=CARD, line=None, radius=0.08, line_pt=0.8):
    sh = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_pt)
    return sh


def node(slide, x, y, w, h, text, fill, fg=WHITE, size=10, line=None):
    sh = add_rect(slide, x, y, w, h, fill, line, radius=0.16)
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Inches(0.03)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.clear()
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.space_before = p.space_after = Pt(0)
        r = p.add_run()
        r.text = ln
        style_run(r, size, fg, True)
    return sh


def connector(slide, x1, y1, x2, y2, color=BLUE, width=1.8, dash=False):
    ln = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    if dash:
        ln.line.dash_style = 4
    return ln


def card(slide, x, y, w, h, title, body, accent=BLUE, fill=CARD, body_size=10.5):
    add_rect(slide, x, y, w, h, fill, LINE, radius=0.06)
    add_rect(slide, x, y, 0.07, h, accent, radius=0.0)
    add_text(slide, x + 0.18, y + 0.10, w - 0.28, 0.24, title, 12, accent, True)
    add_text(slide, x + 0.18, y + 0.38, w - 0.28, h - 0.45, body, body_size, INK)


def metric(slide, x, y, w, h, value, label, fill=BLUE_SOFT, color=BLUE, value_size=17):
    add_rect(slide, x, y, w, h, fill, None, radius=0.12)
    add_text(slide, x, y + 0.05, w, 0.30, value, value_size, color, True, PP_ALIGN.CENTER)
    add_text(slide, x + 0.05, y + 0.39, w - 0.10, h - 0.43, label, 9.2, INK, False, PP_ALIGN.CENTER)


def title(slide, kicker, heading, takeaway):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    add_rect(slide, 0, 0, W, 0.06, BLUE, radius=0.0)
    add_text(slide, 0.28, 0.14, 12.6, 0.20, kicker, 10.5, BLUE, True)
    add_text(slide, 0.28, 0.36, 12.7, 0.38, heading, 22, INK, True)
    add_rect(slide, 9.45, 0.13, 3.55, 0.48, BLUE_DARK, None, radius=0.18)
    add_text(
        slide,
        9.62,
        0.15,
        3.20,
        0.42,
        takeaway,
        10.5,
        WHITE,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )


def section(slide, x, y, w, text, color=BLUE_DARK):
    add_rect(slide, x, y, w, 0.35, color, None, radius=0.05)
    add_text(slide, x + 0.12, y, w - 0.24, 0.35, text, 12, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)


def slide_dcn(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    title(
        s,
        "腾讯 AI DCN  |  星脉 / IHN / Astral  |  生产与规划口径分开",
        "同轨多层网络 + 端网协同；底座训推一体，任务分池与分时",
        "核心不是“更大 Clos”\n而是让通信知道拓扑",
    )

    y, h = 0.88, 5.98
    xs = [0.22, 4.50, 8.78]
    cw = 4.08
    for x in xs:
        add_rect(s, x, y, cw, h, CARD, LINE, radius=0.04, line_pt=1.0)

    section(s, xs[0], y, cw, "1  网怎么建：8轨同号互联")
    node(s, xs[0] + 0.15, y + 0.56, 0.72, 0.52, "GPU\n1…8", BLUE_DARK, size=10)
    node(s, xs[0] + 1.13, y + 0.56, 0.82, 0.52, "8×NIC\n400G", BLUE, size=10)
    node(s, xs[0] + 2.22, y + 0.56, 0.72, 0.52, "ToR\n同轨", CYAN, size=10)
    node(s, xs[0] + 3.20, y + 0.56, 0.70, 0.52, "Agg /\nCore", GREEN, size=10)
    connector(s, xs[0] + 0.87, y + 0.82, xs[0] + 1.13, y + 0.82)
    connector(s, xs[0] + 1.95, y + 0.82, xs[0] + 2.22, y + 0.82)
    connector(s, xs[0] + 2.94, y + 0.82, xs[0] + 3.20, y + 0.82)
    add_text(
        s,
        xs[0] + 0.18,
        y + 1.22,
        cw - 0.36,
        0.48,
        "同一序号NIC进入同一Rail；每张双口NIC分别接不同ToR，兼顾最短路径和故障隔离。",
        11,
        INK,
        True,
    )
    card(
        s,
        xs[0] + 0.14,
        y + 1.80,
        cw - 0.28,
        0.90,
        "节点 / 交换",
        "单节点1.6T / 3.2T；单GPU 200G / 400G。25.6T / 51.2T自研交换机。",
        BLUE,
        BLUE_SOFT,
    )
    card(
        s,
        xs[0] + 0.14,
        y + 2.82,
        cw - 0.28,
        0.90,
        "块与规模",
        "Astral：1024 GPU为Block。已部署口径为2个Pod、128K GPU；512K是数据中心架构目标。",
        CYAN,
        CYAN_SOFT,
    )
    card(
        s,
        xs[0] + 0.14,
        y + 3.84,
        cw - 0.28,
        0.90,
        "协议",
        "RoCEv2 + PFC + 动态ECN / DCQCN。当前生产仍选逐流ECMP，优先兼容旧NIC和故障定位。",
        GREEN,
        GREEN_SOFT,
    )
    add_rect(s, xs[0] + 0.14, y + 4.88, cw - 0.28, 0.84, SOFT, None, radius=0.10)
    add_text(
        s,
        xs[0] + 0.27,
        y + 4.98,
        cw - 0.54,
        0.64,
        "边界：512K是架构容量，不等于已建成512K；也不等于这些GPU都跨园区训练。",
        10.5,
        MUTED,
        True,
    )

    section(s, xs[1], y, cw, "2  核心创新：通信库 × 控制器")
    innovations = [
        ("TCCL", "感知并行策略和物理拓扑；确定性QP规划，优先同轨、最短路径。", BLUE, BLUE_SOFT),
        ("GOR", "任务启动前预规划；运行中根据Telemetry换路，避免哈希极化。", CYAN, CYAN_SOFT),
        ("TiTa", "端网协同拥塞控制，把业务流、QP与网络路径放到同一闭环。", GREEN, GREEN_SOFT),
        ("GOM / GOA", "QP级观测、端网关联和故障自愈；从“设备正常”提升到“算效正常”。", ORANGE, ORANGE_SOFT),
    ]
    for i, (k, b, a, f) in enumerate(innovations):
        card(s, xs[1] + 0.14, y + 0.53 + i * 1.02, cw - 0.28, 0.90, k, b, a, f, 10.5)
    add_rect(s, xs[1] + 0.14, y + 4.67, cw - 0.28, 1.05, BLUE_DARK, None, radius=0.10)
    add_text(
        s,
        xs[1] + 0.29,
        y + 4.76,
        cw - 0.58,
        0.85,
        "设计取舍\n不追逐包喷洒的理论最优：旧CX-6不能乱序；CX-7/BF-3也并非支持所有常用RDMA语义。",
        11,
        WHITE,
        True,
    )

    section(s, xs[2], y, cw, "3  训推关系与业务指标", ORANGE)
    add_rect(s, xs[2] + 0.14, y + 0.53, cw - 0.28, 1.00, ORANGE_SOFT, None, radius=0.10)
    add_text(s, xs[2] + 0.28, y + 0.61, cw - 0.56, 0.24, "底座训推一体 ≠ 单任务混跑", 13, ORANGE, True)
    add_text(
        s,
        xs[2] + 0.28,
        y + 0.89,
        cw - 0.56,
        0.55,
        "Astral同时承载训练与推理；白天推理高峰、夜间训练填谷。网络实例和任务仍可隔离、分池。",
        10.8,
        INK,
    )
    metric(s, xs[2] + 0.14, y + 1.68, 1.19, 1.00, "+25%", "集合通信\n带宽", BLUE_SOFT, BLUE)
    metric(s, xs[2] + 1.43, y + 1.68, 1.19, 1.00, "−80%", "流量冲突\n拥塞", CYAN_SOFT, CYAN)
    metric(s, xs[2] + 2.72, y + 1.68, 1.19, 1.00, "90%", "链路带宽\n利用率", GREEN_SOFT, GREEN)
    card(
        s,
        xs[2] + 0.14,
        y + 2.85,
        cw - 0.28,
        0.84,
        "训练实测",
        "64台H800类GPT：TCCL较NCCL每轮迭代平均节省约2.5%。",
        BLUE,
        BLUE_SOFT,
        10.5,
    )
    card(
        s,
        xs[2] + 0.14,
        y + 3.81,
        cw - 0.28,
        0.84,
        "路由实测",
        "GOR将拥塞时间缩短90%+；千卡路径规划少于1秒，拥塞恢复少于3分钟。",
        CYAN,
        CYAN_SOFT,
        10.5,
    )
    card(
        s,
        xs[2] + 0.14,
        y + 4.77,
        cw - 0.28,
        0.95,
        "推理流量变化",
        "DeepSeek类Decode约7KB小消息；256专家带来Token组波，网络从大流训练转向大小流并存。",
        ORANGE,
        ORANGE_SOFT,
        10.5,
    )
    add_text(
        s,
        0.24,
        7.08,
        12.86,
        0.27,
        "来源：腾讯云IHN产品页（2025-04）；腾讯《星脉网络》论文（2025-04）；SIGCOMM’25 Astral。百分比来自不同测试，不应相乘。",
        8.5,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def slide_dci(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    title(
        s,
        "腾讯 AI DCI  |  120 km实验网 / MegaScaleOut / DTS-IPoDWDM",
        "不是把传统DCI加宽：DR承担算力网关，训练框架也必须跨域感知",
        "主战场：同区域\n百公里级多园区",
    )
    y, h = 0.88, 5.98
    xs = [0.22, 4.50, 8.78]
    cw = 4.08
    for x in xs:
        add_rect(s, x, y, cw, h, CARD, LINE, radius=0.04, line_pt=1.0)

    section(s, xs[0], y, cw, "1  为什么跨：供给矛盾，不是网络炫技")
    motives = [
        ("电力 / 土地", "十万卡以上很难装进单一园区；供电、散热和土地先到上限。", BLUE, BLUE_SOFT),
        ("GPU碎片", "不同批次、部门、卡型散落多个园区；置换卡只能延后，不能根治。", CYAN, CYAN_SOFT),
        ("多模态混训", "H800、H20等卡型各有最优任务，需要组合多个资源池。", GREEN, GREEN_SOFT),
        ("投资与故障域", "3～4个子园区共建集群，降低单点扩建和供应风险。", ORANGE, ORANGE_SOFT),
    ]
    for i, (k, b, a, f) in enumerate(motives):
        card(s, xs[0] + 0.14, y + 0.53 + i * 0.94, cw - 0.28, 0.82, k, b, a, f, 10.3)
    add_rect(s, xs[0] + 0.14, y + 4.39, cw - 0.28, 1.34, BLUE_DARK, None, radius=0.10)
    add_text(s, xs[0] + 0.28, y + 4.50, cw - 0.56, 0.26, "准确边界", 12.5, WHITE, True)
    add_text(
        s,
        xs[0] + 0.28,
        y + 4.81,
        cw - 0.56,
        0.82,
        "“必须长距”主要成立于百公里级资源池化。数百至数千公里不适合高频PP；公开材料也未证明腾讯已做跨城PD分离生产部署。",
        10.7,
        WHITE,
    )

    section(s, xs[1], y, cw, "2  怎么组：DCN—DR—光层—DR—DCN")
    node(s, xs[1] + 0.12, y + 0.56, 0.67, 0.54, "GPU\n园区A", BLUE_DARK, size=9.5)
    node(s, xs[1] + 0.94, y + 0.56, 0.64, 0.54, "GPULA /\nGPULC", BLUE, size=9)
    node(s, xs[1] + 1.73, y + 0.56, 0.55, 0.54, "DR", CYAN, size=10)
    node(s, xs[1] + 2.43, y + 0.56, 0.82, 0.54, "DTS /\nIPoDWDM", GREEN, size=8.8)
    node(s, xs[1] + 3.40, y + 0.56, 0.55, 0.54, "DR", CYAN, size=10)
    for a, b in [(0.79, 0.94), (1.58, 1.73), (2.28, 2.43), (3.25, 3.40)]:
        connector(s, xs[1] + a, y + 0.83, xs[1] + b, y + 0.83)
    add_text(
        s,
        xs[1] + 0.18,
        y + 1.23,
        cw - 0.36,
        0.27,
        "2024-09 实验网：两个GPU园区 · 120 km · 8×400G = 3.2T",
        11,
        BLUE_DARK,
        True,
        PP_ALIGN.CENTER,
    )
    card(
        s,
        xs[1] + 0.14,
        y + 1.62,
        cw - 0.28,
        0.90,
        "DR：算力网关",
        "400G大端口 + 大缓存；把跨域拥塞集中在园区边界，避免污染园区内部。",
        CYAN,
        CYAN_SOFT,
    )
    card(
        s,
        xs[1] + 0.14,
        y + 2.64,
        cw - 0.28,
        0.90,
        "DTS：IP + DWDM + OAM",
        "相干模块、Pre-FEC健康度、无损切换和多路径自愈；当前400G，下一代800G。",
        GREEN,
        GREEN_SOFT,
    )
    card(
        s,
        xs[1] + 0.14,
        y + 3.66,
        cw - 0.28,
        0.90,
        "OCS / 微光学",
        "64×64 OCS原型用于容量按需和快速恢复；光放大等功能下沉到可插拔模块。",
        ORANGE,
        ORANGE_SOFT,
    )
    add_rect(s, xs[1] + 0.14, y + 4.68, cw - 0.28, 1.05, SOFT, None, radius=0.10)
    add_text(
        s,
        xs[1] + 0.26,
        y + 4.77,
        cw - 0.52,
        0.84,
        "设备口径：ODCC快速CNP原型为新华三12508CR + Broadcom J2C+，并与NVIDIA CX互通；不能反推120 km实验网全部采用该设备。",
        10.2,
        MUTED,
        True,
    )

    section(s, xs[2], y, cw, "3  端—网—光—算联合优化", ORANGE)
    rows = [
        ("窗口", "DCN约1 Mbit；跨DCI约100 Mbit，接近BDP。"),
        ("CNP", "DR硬件直发，正文实测首包1 ms → 240 μs。"),
        ("负载", "UDP源端口高位选DR出口，低位选DCN ECMP；GOR逐流规划。"),
        ("框架", "TP留本地；PP或DP按任务选择；ZeRO-3改ZeRO-1。"),
    ]
    for i, (k, b) in enumerate(rows):
        add_rect(s, xs[2] + 0.14, y + 0.53 + i * 0.82, cw - 0.28, 0.72, SOFT, None, radius=0.08)
        add_text(s, xs[2] + 0.25, y + 0.60 + i * 0.82, 0.64, 0.22, k, 11.5, ORANGE, True)
        add_text(s, xs[2] + 0.91, y + 0.59 + i * 0.82, cw - 1.16, 0.53, b, 10.1, INK)
    metric(s, xs[2] + 0.14, y + 3.92, 1.19, 0.90, "9%→<2%", "7B PP\n算力损失", BLUE_SOFT, BLUE, 15)
    metric(s, xs[2] + 1.43, y + 3.92, 1.19, 0.90, "10–15→<5%", "千亿模型\n综合损失", CYAN_SOFT, CYAN, 12.5)
    metric(s, xs[2] + 2.72, y + 3.92, 1.19, 0.90, "20×", "256MB消息\n时延改善", GREEN_SOFT, GREEN)
    add_rect(s, xs[2] + 0.14, y + 4.96, cw - 0.28, 0.77, ORANGE_SOFT, None, radius=0.10)
    add_text(
        s,
        xs[2] + 0.26,
        y + 5.04,
        cw - 0.52,
        0.58,
        "规划：MegaScaleOut推进长距无损协议、800G DTS、OCS Mesh与异构集合通信；“百万GPU”是生态目标，不是已建成规模。",
        10.2,
        ORANGE,
        True,
    )
    add_text(
        s,
        0.24,
        7.08,
        12.86,
        0.27,
        "来源：ODCC MegaScaleOut（2025-02/04）；腾讯《长距高性能网络关键技术研究》（2026-06）；Astral附录B。12.8T/3.2T=4:1，而2026论文另写16:1，保留为不同版本/口径。",
        8.3,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "腾讯AI场景DCN与DCI洞察"
    prs.core_properties.subject = "星脉、Astral、MegaScaleOut与长距高性能网络"
    prs.core_properties.author = "Cursor"
    slide_dcn(prs)
    slide_dci(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
