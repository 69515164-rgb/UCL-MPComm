#!/usr/bin/env python3
"""Editable two-slide insight deck for Tencent's long-distance network paper."""

from pathlib import Path

from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from build_tencent_ai_dcn_dci_ppt import (
    BG,
    BLUE,
    BLUE_DARK,
    BLUE_SOFT,
    CARD,
    CYAN,
    CYAN_SOFT,
    GREEN,
    GREEN_SOFT,
    H,
    INK,
    LINE,
    MUTED,
    ORANGE,
    ORANGE_SOFT,
    RED,
    SOFT,
    W,
    WHITE,
    add_rect,
    add_text,
    card,
    connector,
    metric,
    node,
    section,
    title,
)


OUT = Path(__file__).resolve().parent / "tencent-long-distance-network-insight.pptx"


def problem_card(slide, x, y, w, h, number, title_text, evidence, accent):
    add_rect(slide, x, y, w, h, CARD, LINE, radius=0.06)
    add_rect(slide, x + 0.10, y + 0.12, 0.42, 0.42, accent, None, radius=0.18)
    add_text(
        slide,
        x + 0.10,
        y + 0.12,
        0.42,
        0.42,
        number,
        13,
        WHITE,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )
    add_text(slide, x + 0.62, y + 0.12, w - 0.74, 0.24, title_text, 12, accent, True)
    add_text(slide, x + 0.62, y + 0.39, w - 0.74, h - 0.48, evidence, 10.1, INK)


def solution_row(slide, x, y, w, label, mechanism, effect, accent, fill):
    add_rect(slide, x, y, w, 0.87, fill, None, radius=0.08)
    add_rect(slide, x + 0.10, y + 0.10, 0.76, 0.67, accent, None, radius=0.12)
    add_text(
        slide,
        x + 0.10,
        y + 0.10,
        0.76,
        0.67,
        label,
        11,
        WHITE,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )
    add_text(slide, x + 0.98, y + 0.10, w * 0.56, 0.67, mechanism, 10.2, INK, True)
    add_text(
        slide,
        x + w * 0.70,
        y + 0.10,
        w * 0.27,
        0.67,
        effect,
        10.2,
        accent,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )


def slide_one(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    title(
        s,
        "腾讯论文洞察  | 《长距高性能网络关键技术研究》|  2026-06",
        "跨园区训练：DCN参数、DCI哈希、ZeRO会同时失效",
        "对象：训练\n不是跨城PD推理",
    )

    y = 0.88
    add_rect(s, 0.22, y, 3.35, 5.98, CARD, LINE, radius=0.04, line_pt=1.0)
    add_rect(s, 3.69, y, 4.28, 5.98, CARD, LINE, radius=0.04, line_pt=1.0)
    add_rect(s, 8.09, y, 5.02, 5.98, CARD, LINE, radius=0.04, line_pt=1.0)

    section(s, 0.22, y, 3.35, "1  业务动因：为什么必须跨")
    card(
        s,
        0.36,
        y + 0.53,
        3.07,
        1.00,
        "单园区装不下",
        "20万张H100总功耗接近吉瓦级；供电、散热、土地先成为约束。",
        BLUE,
        BLUE_SOFT,
        10.8,
    )
    card(
        s,
        0.36,
        y + 1.66,
        3.07,
        1.00,
        "GPU已经碎片化",
        "卡分配给不同部门、散落多个园区；停卡置换成本高，最终仍会“换无可换”。",
        CYAN,
        CYAN_SOFT,
        10.6,
    )
    card(
        s,
        0.36,
        y + 2.79,
        3.07,
        1.00,
        "多模态混训",
        "腾讯2024年实验网用于探索跨园区多模态混训，目标是把GPU孤岛重新组成大任务。",
        GREEN,
        GREEN_SOFT,
        10.6,
    )
    add_rect(s, 0.36, y + 3.94, 3.07, 1.61, BLUE_DARK, None, radius=0.10)
    add_text(s, 0.52, y + 4.06, 2.75, 0.26, "核心经济指标：算力损失", 13, WHITE, True)
    add_text(
        s,
        0.52,
        y + 4.39,
        2.75,
        1.02,
        "GPU在跨园区通信期间等待，利用率下降。\n论文目标不是“零时延”，而是把跨域损失压到可接受范围。",
        11,
        WHITE,
    )

    section(s, 3.69, y, 4.28, "2  实验网：把拥塞集中到DR")
    node(s, 3.86, y + 0.60, 0.70, 0.56, "GPU\nA卡", BLUE_DARK, size=9.5)
    node(s, 4.73, y + 0.60, 0.70, 0.56, "GPULA", BLUE, size=9.5)
    node(s, 5.60, y + 0.60, 0.70, 0.56, "GPULC", CYAN, size=9.5)
    node(s, 6.47, y + 0.60, 0.55, 0.56, "DR", GREEN, size=10)
    node(s, 7.19, y + 0.60, 0.61, 0.56, "长距\n光纤", ORANGE, size=9)
    for a, b in [(4.56, 4.73), (5.43, 5.60), (6.30, 6.47), (7.02, 7.19)]:
        connector(s, a, y + 0.88, b, y + 0.88)
    add_text(
        s,
        3.90,
        y + 1.30,
        3.86,
        0.42,
        "两端对称：DR—长距链路—DR—GPULC—GPULA—GPU",
        10.7,
        BLUE_DARK,
        True,
        PP_ALIGN.CENTER,
    )
    card(
        s,
        3.86,
        y + 1.82,
        3.94,
        0.86,
        "论文正文口径",
        "百公里级光纤、400G级大端口、两个GPU园区；DR—GPULC带宽为DR—DR的16倍。",
        BLUE,
        BLUE_SOFT,
        10.3,
    )
    card(
        s,
        3.86,
        y + 2.82,
        3.94,
        0.86,
        "设计意图",
        "园区内部尽量不拥塞，让跨域流量“一路畅通”到DR；拥塞控制聚焦DCI瓶颈。",
        CYAN,
        CYAN_SOFT,
        10.3,
    )
    card(
        s,
        3.86,
        y + 3.82,
        3.94,
        0.86,
        "ODCC补充口径",
        "2025材料写120 km、8×400G=3.2T、DR—GPULC 12.8T，即4:1；与论文16:1不合并。",
        ORANGE,
        ORANGE_SOFT,
        10.1,
    )
    add_rect(s, 3.86, y + 4.82, 3.94, 0.73, SOFT, None, radius=0.08)
    add_text(
        s,
        4.00,
        y + 4.92,
        3.66,
        0.51,
        "设备品牌、DR芯片和光层方案未在论文中披露。",
        10.5,
        MUTED,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )

    section(s, 8.09, y, 5.02, "3  未优化时：四个系统性失配", ORANGE)
    problem_card(
        s,
        8.25,
        y + 0.53,
        4.70,
        1.06,
        "1",
        "窗口太小：带宽吃不满",
        "RTT 10 μs→约1 ms，BDP 1 Mbit→100 Mbit；DCN窗口导致JCT增加10～100倍。",
        BLUE,
    )
    problem_card(
        s,
        8.25,
        y + 1.73,
        4.70,
        1.06,
        "2",
        "反馈太慢：先丢包再降速",
        "DCQCN反馈滞后1 ms以上，缓存溢出；实验链路利用率低于理论带宽80%。",
        CYAN,
    )
    problem_card(
        s,
        8.25,
        y + 2.93,
        4.70,
        1.06,
        "3",
        "流太少：随机哈希失灵",
        "训练仅约千至万条低熵流；端口负载差异20%+，不像传统DCI百万流可自然均衡。",
        GREEN,
    )
    problem_card(
        s,
        8.25,
        y + 4.13,
        4.70,
        1.06,
        "4",
        "框架不感知：ZeRO-3放大小消息",
        "DP本应低频，却因All-Gather参数产生大量跨园区通信，7B实测算力损失10%～15%。",
        ORANGE,
    )
    add_text(
        s,
        0.24,
        7.08,
        12.86,
        0.27,
        "论文核心判断：长距问题不是单点网络参数，而是窗口、拥塞闭环、路径分配与训练框架同时失配。",
        8.7,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def slide_two(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    title(
        s,
        "腾讯论文洞察  |  端—网—算联合优化与实测结果",
        "四层方案分别解决BDP、反馈时延、低熵大流和框架通信放大",
        "综合目标\n算力损失 <5%",
    )

    y = 0.88
    add_rect(s, 0.22, y, 7.28, 5.98, CARD, LINE, radius=0.04, line_pt=1.0)
    add_rect(s, 7.62, y, 5.49, 5.98, CARD, LINE, radius=0.04, line_pt=1.0)
    section(s, 0.22, y, 7.28, "1  四层解法：每层只修一个失配")
    solution_row(
        s,
        0.38,
        y + 0.54,
        6.96,
        "流控",
        "DCN小窗口；跨DCI窗口接近100 Mbit BDP，并配合大缓存。",
        "16MB：7×\n256MB：20×",
        BLUE,
        BLUE_SOFT,
    )
    solution_row(
        s,
        0.38,
        y + 1.55,
        6.96,
        "拥塞",
        "CM建链学习QPN映射；DR ASIC检测队列并直接向发送QP生成CNP。",
        "1 ms→240 μs\n吞吐+20%",
        CYAN,
        CYAN_SOFT,
    )
    solution_row(
        s,
        0.38,
        y + 2.56,
        6.96,
        "路径",
        "GOR预计算；UDP源端口高位选DCI出口，低位控制DCN ECMP。",
        "JCT −20%\n端口差→0",
        GREEN,
        GREEN_SOFT,
    )
    solution_row(
        s,
        0.38,
        y + 3.57,
        6.96,
        "框架",
        "TP留园区内；PP/DP按通信量与频率切分；ZeRO-3改ZeRO-1。",
        "DP损失\n12%→<2%",
        ORANGE,
        ORANGE_SOFT,
    )
    add_rect(s, 0.38, y + 4.67, 6.96, 0.88, BLUE_DARK, None, radius=0.10)
    add_text(s, 0.56, y + 4.78, 1.22, 0.24, "关键创新", 12.5, WHITE, True)
    add_text(
        s,
        1.78,
        y + 4.75,
        5.32,
        0.58,
        "把长RTT闭环拆短：连接关系由控制面预学习，拥塞发生后由DR数据面就地反馈。",
        11.2,
        WHITE,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    section(s, 7.62, y, 5.49, "2  结果、边界与可复制性", ORANGE)
    metric(s, 7.79, y + 0.55, 1.55, 1.03, "9%→<2%", "7B · PP\n网络优化", BLUE_SOFT, BLUE, 16)
    metric(s, 9.45, y + 0.55, 1.55, 1.03, "12%→<2%", "7B · DP\nZeRO-1", CYAN_SOFT, CYAN, 16)
    metric(s, 11.11, y + 0.55, 1.55, 1.03, "98%→95%", "千卡混训\n效率", GREEN_SOFT, GREEN, 15)
    card(
        s,
        7.79,
        y + 1.76,
        4.87,
        0.89,
        "快速CNP：不仅少丢包，也减少振荡",
        "100G网卡对25G瓶颈：平均吞吐20.42→24.51 Gbit/s，瞬时速率稳定在25G附近。",
        CYAN,
        CYAN_SOFT,
        10.4,
    )
    card(
        s,
        7.79,
        y + 2.78,
        4.87,
        0.89,
        "综合结果",
        "论文结论：千亿参数模型跨园区训练算力损失由10%～15%压到5%以内。",
        BLUE,
        BLUE_SOFT,
        10.6,
    )
    card(
        s,
        7.79,
        y + 3.80,
        4.87,
        0.89,
        "不能外推",
        "不同结果来自30 km基础测试、7B小规模、百/千卡混训等不同环境，不能叠加成一个SLA。",
        ORANGE,
        ORANGE_SOFT,
        10.4,
    )
    add_rect(s, 7.79, y + 4.82, 4.87, 0.73, SOFT, None, radius=0.08)
    add_text(
        s,
        7.95,
        y + 4.91,
        4.55,
        0.52,
        "工程含义：需要可编程DR、CM可见性、GOR和训练框架协同；普通DCI扩容不能直接复刻。",
        10.4,
        MUTED,
        True,
        PP_ALIGN.CENTER,
        MSO_ANCHOR.MIDDLE,
    )
    add_text(
        s,
        0.24,
        7.08,
        12.86,
        0.27,
        "来源：王亚晨、杨峰、耿竞一，《长距高性能网络关键技术研究》，中兴通讯技术，2026-06。全文数字按正文测试章节取值。",
        8.6,
        MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "腾讯《长距高性能网络关键技术研究》洞察"
    prs.core_properties.subject = "跨园区AI训练网络、快速CNP、逐流调度与ZeRO优化"
    prs.core_properties.author = "Cursor"
    slide_one(prs)
    slide_two(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
