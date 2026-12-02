#!/usr/bin/env python3
"""Editable deck: checkpoint/recovery losses and network optimization at 200K/400K GPUs.

All visuals are native PowerPoint shapes and tables.  The deck intentionally
separates published measurements, proxy assumptions, and extrapolations.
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


OUT = Path(__file__).resolve().parent / "network-checkpoint-goodput.pptx"

W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = "F6F4EF"
WHITE = "FFFFFF"
INK = "18232E"
MUTED = "5E6872"
NAVY = "18344D"
BLUE = "22688D"
TEAL = "087A75"
TEAL_SOFT = "E5F2F0"
CORAL = "C64D3B"
CORAL_SOFT = "FBEAE6"
GOLD = "956A1D"
GOLD_SOFT = "FAF1DD"
SOFT = "EEF1F2"
LINE = "D8D4CC"
GREEN = "30805D"


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16))


def style_run(run, size: float, color: str, bold: bool = False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = rpr.makeelement(qn(tag), {})
            rpr.append(el)
        el.set("typeface", FONT)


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
    for i, line in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        r = p.add_run()
        r.text = line
        style_run(r, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill=WHITE, line=None, radius=0.08, line_width=0.8):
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


def label(slide, x, y, w, value, fill=TEAL, fg=WHITE, size=11):
    s = rect(slide, x, y, w, 0.30, fill, radius=0.15)
    tf = s.text_frame
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    r = p.add_run()
    r.text = value
    style_run(r, size, fg, True)
    return s


def new_slide(prs, page, title_value, kicker, total=8):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    top = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(W), Inches(0.07)
    )
    top.fill.solid()
    top.fill.fore_color.rgb = rgb(TEAL)
    top.line.fill.background()
    text(slide, 0.38, 0.15, 10.8, 0.25, kicker, 11, TEAL, True)
    text(slide, 0.38, 0.42, 12.2, 0.42, title_value, 24, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 11.7, 0.17, 1.1, 0.24, f"{page} / {total}", 10, MUTED, align=PP_ALIGN.RIGHT)
    return slide


def footer(slide, source):
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.38), Inches(7.12), Inches(12.55), Inches(0.01)
    )
    rule.fill.solid()
    rule.fill.fore_color.rgb = rgb(LINE)
    rule.line.fill.background()
    text(slide, 0.38, 7.17, 12.55, 0.20, source, 8.5, MUTED, anchor=MSO_ANCHOR.MIDDLE)


def card(slide, x, y, w, h, title_value, body, accent=TEAL, fill=WHITE, body_size=12):
    rect(slide, x, y, w, h, fill, LINE, radius=0.06)
    rect(slide, x, y, 0.07, h, accent, radius=0.03)
    text(slide, x + 0.18, y + 0.12, w - 0.30, 0.27, title_value, 13, accent, True)
    text(slide, x + 0.18, y + 0.46, w - 0.30, h - 0.56, body, body_size, INK)


def set_cell_border(cell, color=LINE):
    tc_pr = cell._tc.get_or_add_tcPr()
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for child in list(tc_pr):
            if child.tag == qn(f"a:{edge}"):
                tc_pr.remove(child)
        tc_pr.append(
            parse_xml(
                f'<a:{edge} xmlns:a="{ns}" w="6350" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:{edge}>'
            )
        )


def table(slide, x, y, widths, heights, rows, row_kinds, size=11):
    shape = slide.shapes.add_table(
        len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights))
    )
    tab = shape.table
    for i, width in enumerate(widths):
        tab.columns[i].width = Inches(width)
    styles = {
        "head": (NAVY, WHITE, True),
        "body": (WHITE, INK, False),
        "soft": (SOFT, INK, False),
        "key": (TEAL_SOFT, NAVY, True),
        "warn": (GOLD_SOFT, INK, False),
    }
    for r, (values, height, kind) in enumerate(zip(rows, heights, row_kinds)):
        tab.rows[r].height = Inches(height)
        fill, fg, bold = styles[kind]
        for c, value in enumerate(values):
            cell = tab.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(fill)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.clear()
            tf.word_wrap = True
            for i, line in enumerate(str(value).split("\n")):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.LEFT
                p.space_before = Pt(0)
                p.space_after = Pt(0)
                run = p.add_run()
                run.text = line
                style_run(run, size, fg if c else (fg if kind == "head" else NAVY), bold or c == 0)
            set_cell_border(cell)
    return shape


def metric(slide, x, y, w, label_value, value, note, accent=TEAL):
    rect(slide, x, y, w, 1.22, WHITE, LINE, radius=0.06)
    text(slide, x + 0.16, y + 0.12, w - 0.32, 0.24, label_value, 10, MUTED, True)
    text(slide, x + 0.16, y + 0.40, w - 0.32, 0.38, value, 23, accent, True)
    text(slide, x + 0.16, y + 0.89, w - 0.32, 0.20, note, 9, MUTED)


def slide_1(prs):
    slide = new_slide(prs, 1, "网络故障消除：20万 / 40万卡的 Goodput 与 MFU 收益", "结论页  ·  统一采用“状态恢复事件”口径")
    label(slide, 0.38, 0.98, 2.0, "中心假设")
    text(
        slide,
        2.55,
        0.94,
        10.1,
        0.45,
        "54,000 GPU·h / 次中断  ·  网络占23.3%–32.3%  ·  78%涉及重新调度  ·  单次等效无效GPU时间1分钟",
        12,
        INK,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    table(
        slide,
        0.38,
        1.52,
        [2.56, 2.00, 2.16, 2.08, 2.05, 1.72],
        [0.54, 0.80, 0.80],
        [
            ["规模", "普通中断", "网络重调度", "Goodput提升", "MFU提升", "新墙钟MFU"],
            ["20万卡", "16.2分钟/次", "64–89分钟/次", "+1.12–1.56点", "+0.46–0.64点", "35.31%–35.49%"],
            ["40万卡", "8.1分钟/次", "32–45分钟/次", "+2.25–3.11点", "+0.92–1.28点", "35.77%–36.13%"],
        ],
        ["head", "key", "key"],
        11,
    )

    card(
        slide,
        0.38,
        4.00,
        4.02,
        2.68,
        "1  多久一次 checkpoint？",
        "周期性持久化：100 step ≈ 33.3分钟。\n网络相关备卡调度 / 状态恢复：\n20万卡约64–89分钟一次；\n40万卡约32–45分钟一次。",
        TEAL,
        WHITE,
        13,
    )
    card(
        slide,
        4.56,
        4.00,
        4.02,
        2.68,
        "2  单次损失怎么算？",
        "无效GPU时间 = 重复计算 + 拉起等效损失。\nPAFT中心值：20秒重做当前step\n+ 约40秒等效降配损失\n= 约1分钟。",
        BLUE,
        WHITE,
        13,
    )
    card(
        slide,
        8.74,
        4.00,
        4.20,
        2.68,
        "3  关键判断",
        "收益不是“所有网络事件 × 全局回滚”。\n主口径是单replica状态恢复；\n若真走durable checkpoint，单次损失可达27–42分钟，但发生频率必须远低于普通中断。",
        CORAL,
        WHITE,
        13,
    )
    footer(slide, "结论为推算值。公开事实与代理假设在第2–5页拆开；Goodput基线85%，健康迭代MFU基线41%。")


def slide_2(prs):
    slide = new_slide(prs, 2, "完整训练任务：字节与Meta公开过重启 / 回滚次数", "公开账本  ·  先区分机器重启、代码回滚与中断")
    table(
        slide,
        0.38,
        1.04,
        [2.02, 2.10, 1.70, 2.28, 2.30, 2.16],
        [0.48, 0.74, 0.74, 0.74, 0.74, 0.74],
        [
            ["公司 / 任务", "规模与周期", "基础设施重启", "其他事件", "checkpoint口径", "完整性"],
            ["字节 ByteRobust\nDense 70B+", "9,600 GPU\n3个月", "143次", "12次代码回滚\n20次热更新", "每step备份\n开销 <0.9%", "完整生产任务"],
            ["字节 ByteRobust\nMoE 200B+", "9,600 GPU\n1个月", "80次", "14次代码回滚\n31次热更新", "每step备份\n跨并行组", "完整生产任务"],
            ["字节 MegaScale", ">10,000 GPU\n数周", ">100次训练重启", ">90%自动恢复", "从最新checkpoint\n15分钟内追平", "完整生产任务\n周期未精确"],
            ["Meta OPT-175B", "992 A100\n约2个月", "70+自动重启", "35+人工重启", "日志明确从最近\ncheckpoint恢复", "完整训练日志"],
            ["Meta Llama 3", "16,384 H100\n54天快照", "未披露", "419次意外中断", "没有逐次说明\n是否durable回滚", "训练快照"],
        ],
        ["head", "key", "key", "body", "body", "warn"],
        10.5,
    )
    rect(slide, 0.38, 5.34, 12.56, 0.68, TEAL_SOFT, radius=0.05)
    text(
        slide,
        0.58,
        5.45,
        12.1,
        0.46,
        "最直接证据：ByteRobust的两个完整任务分别发生143次和80次“机器驱逐 + 训练重启”；这比把Llama 3的419次中断全部当作checkpoint回滚更可靠。",
        12,
        TEAL,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    rect(slide, 0.38, 6.18, 12.56, 0.67, GOLD_SOFT, radius=0.05)
    text(
        slide,
        0.58,
        6.27,
        12.1,
        0.48,
        "仍不能直接倒推网络收益：这些任务没有同时披露每次重启的根因、等效GPU损失和总线/Scale-out占比，必须再引入FT-HSDP故障分类。",
        11.5,
        GOLD,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    footer(slide, "来源：ByteRobust arXiv:2509.16293 Table 4；MegaScale NSDI'24；OPT-175B Logbook；The Llama 3 Herd of Models。")


def slide_google(prs):
    slide = new_slide(prs, 3, "Google没有公布次数，但公开了整个Gemini 2.5训练的损失账本", "跨公司证据  ·  Google给时间占比，OpenAI未给定量次数")
    metric(slide, 0.38, 1.04, 2.86, "硬件中断频率", "每小时多次", "Gemini 2.5训练规模", TEAL)
    metric(slide, 3.41, 1.04, 2.86, "弹性重配置损失", "几十秒 / 次", "无弹性时为10分钟以上", BLUE)
    metric(slide, 6.44, 1.04, 2.86, "执行TPU计算时间", "93.4%", "余下6.6%约各半", GREEN)
    metric(slide, 9.47, 1.04, 3.47, "调试重放 / 回滚", "4.5% steps", "另有0.25%疑似SDC重放", CORAL)

    card(
        slide,
        0.38,
        2.53,
        6.06,
        3.52,
        "Google Gemini 2.5：为什么有价值",
        "• 局部故障后减少TPU slice，恢复期间约保持97%吞吐。\n"
        "• 每次重配置只损失几十秒，支持本报告W_local≈1分钟的中心假设。\n"
        "• 6.6%非计算时间约一半是弹性重配置，一半是弹性失败的长尾。\n"
        "• 4.5% computed steps是模型调试干预造成的replay/rollback，不等于硬件checkpoint恢复。",
        TEAL,
        WHITE,
        12.5,
    )
    card(
        slide,
        6.66,
        2.53,
        6.28,
        3.52,
        "OpenAI与其他公司：公开边界",
        "OpenAI：确认MPI成员死亡会使作业停止，并从最近checkpoint恢复；GPT-3仅称“每几天或更频繁”故障，GPT-4只称训练异常稳定，没有官方次数。\n\n"
        "BLOOM：每周1–2次GPU故障、每3小时checkpoint，平均损失约1.5小时，但没有完整回滚总数。\n"
        "Anthropic、xAI：未找到完整训练任务的官方回滚账本。",
        BLUE,
        WHITE,
        12.5,
    )
    rect(slide, 0.38, 6.31, 12.56, 0.55, NAVY, radius=0.04)
    text(
        slide,
        0.58,
        6.39,
        12.16,
        0.38,
        "证据组合：字节给“发生多少次”，Google给“每次与全程损失多少”，Meta给“网络/总线故障占多少”。",
        12,
        WHITE,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    footer(slide, "来源：Gemini 2.5 Technical Report §2.3；OpenAI Scaling Kubernetes to 7,500 nodes；BLOOM Megatron-DeepSpeed训练总结。")


def slide_3(prs):
    slide = new_slide(prs, 4, "“checkpoint”必须拆成两条恢复路径", "损失模型  ·  本地状态恢复 ≠ 全局持久化回滚")

    label(slide, 0.38, 1.00, 2.45, "A  备卡 / 单replica恢复", TEAL)
    rect(slide, 0.38, 1.43, 6.05, 4.89, WHITE, LINE, radius=0.05)
    steps = [
        ("故障检测", "隔离故障slice"),
        ("备卡接管", "从健康replica取最新状态"),
        ("重做当前step", "其他replica继续或只重复一步"),
        ("重新加入", "短时降配运行"),
    ]
    for i, (a, b) in enumerate(steps):
        yy = 1.73 + i * 0.80
        label(slide, 0.68, yy, 1.35, f"{i+1}", TEAL, WHITE, 12)
        text(slide, 2.20, yy - 0.01, 1.45, 0.28, a, 12, NAVY, True)
        text(slide, 3.55, yy - 0.01, 2.45, 0.42, b, 11, MUTED)
    rect(slide, 0.68, 5.16, 5.46, 0.85, TEAL_SOFT, radius=0.05)
    text(slide, 0.88, 5.29, 5.06, 0.55, "W_local = 当前step重算 + 降配等效损失\n中心值：20秒 + 约40秒 ≈ 1分钟", 13, TEAL, True)

    label(slide, 6.76, 1.00, 2.72, "B  全系统 durable 回滚", CORAL)
    rect(slide, 6.76, 1.43, 6.18, 4.89, WHITE, LINE, radius=0.05)
    text(slide, 7.06, 1.74, 5.58, 0.52, "周期性写入：100 step × 20秒 ≈ 33.3分钟", 14, NAVY, True)
    rect(slide, 7.06, 2.42, 2.56, 1.23, GOLD_SOFT, radius=0.05)
    text(slide, 7.22, 2.57, 2.24, 0.24, "平均重复计算", 11, MUTED, True)
    text(slide, 7.22, 2.91, 2.24, 0.42, "33.3 / 2\n= 16.7分钟", 17, GOLD, True)
    text(slide, 9.79, 2.76, 0.45, 0.45, "+", 24, CORAL, True, PP_ALIGN.CENTER)
    rect(slide, 10.40, 2.42, 2.23, 1.23, CORAL_SOFT, radius=0.05)
    text(slide, 10.56, 2.57, 1.91, 0.24, "全局拉起", 11, MUTED, True)
    text(slide, 10.56, 2.91, 1.91, 0.42, "10–25分钟", 17, CORAL, True)
    rect(slide, 7.06, 3.93, 5.57, 0.98, CORAL_SOFT, radius=0.05)
    text(slide, 7.27, 4.08, 5.16, 0.65, "W_durable = 16.7 + 10–25\n= 26.7–41.7分钟", 16, CORAL, True)
    text(
        slide,
        7.06,
        5.17,
        5.57,
        0.82,
        "只有故障跨越全部内存副本、控制面或更大故障域时才使用。不能按普通中断频率计算。",
        12,
        MUTED,
        True,
    )

    rect(slide, 0.38, 6.49, 12.56, 0.43, NAVY, radius=0.04)
    text(
        slide,
        0.58,
        6.54,
        12.16,
        0.30,
        "本报告的网络收益采用路径A；路径B用于解释为什么“每8分钟全局回滚一次”与85% Goodput不可能同时成立。",
        11,
        WHITE,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    footer(slide, "FT-HSDP：常规恢复从健康replica/主机内存取最新状态；persistent checkpoint每100 step写一次，仅用于full-system reboot。")


def slide_4(prs):
    slide = new_slide(prs, 5, "网络引起状态恢复的比例：18.2%–25.2%", "故障构成  ·  总线域 + Scale-out域 + 重新调度")

    # editable stacked visual
    text(slide, 0.38, 1.03, 5.6, 0.28, "FT-HSDP 32K训练中断分类（678次）", 13, NAVY, True)
    x, y, total_w = 0.38, 1.49, 7.10
    pieces = [
        (18.0, "PCIe\n18.0%", CORAL),
        (5.3, "交换机/线缆\n5.3%", TEAL),
        (9.0, "NCCL timeout\n9.0%", BLUE),
        (67.7, "其他中断\n67.7%", SOFT),
    ]
    cursor = x
    for pct, title_value, color in pieces:
        ww = total_w * pct / 100
        rect(slide, cursor, y, ww, 0.90, color, WHITE if color != SOFT else LINE, radius=0.02)
        text(
            slide,
            cursor + 0.03,
            y + 0.12,
            max(ww - 0.06, 0.2),
            0.66,
            title_value,
            9.5 if pct < 10 else 11,
            WHITE if color != SOFT else MUTED,
            True,
            PP_ALIGN.CENTER,
            MSO_ANCHOR.MIDDLE,
        )
        cursor += ww

    card(
        slide,
        0.38,
        2.72,
        3.42,
        2.16,
        "窄口径",
        "总线域PCIe 18.0%\n+ 明确Scale-out 5.3%\n= 23.3%",
        TEAL,
        WHITE,
        14,
    )
    card(
        slide,
        4.06,
        2.72,
        3.42,
        2.16,
        "宽口径上界",
        "窄口径23.3%\n+ 全部NCCL timeout 9.0%\n= 32.3%",
        BLUE,
        WHITE,
        14,
    )

    rect(slide, 7.78, 1.03, 5.16, 3.85, GOLD_SOFT, LINE, radius=0.05)
    label(slide, 8.08, 1.32, 2.02, "代理假设", GOLD)
    text(slide, 8.08, 1.79, 4.56, 0.56, "涉及重新调度的比例 r = 78%", 18, GOLD, True)
    text(
        slide,
        8.08,
        2.46,
        4.56,
        1.06,
        "78%来自FT-HSDP/Llama 3中“硬件相关中断”的统计。\n它不是Meta公布的条件概率，只用于容量规划。",
        12,
        INK,
    )
    rect(slide, 8.08, 3.69, 4.56, 0.82, WHITE, radius=0.05)
    text(slide, 8.27, 3.81, 4.18, 0.56, "23.3%–32.3% × 78%\n= 18.2%–25.2%", 17, CORAL, True)

    table(
        slide,
        0.38,
        5.20,
        [2.36, 2.35, 2.35, 2.50, 2.98],
        [0.52, 0.72, 0.72],
        [
            ["数据口径", "总线域", "Scale-out域", "网络合计", "× 重新调度78%"],
            ["明确故障", "PCIe 18.0%", "交换机/线缆 5.3%", "23.3%", "18.2%"],
            ["宽口径上界", "PCIe 18.0%", "+ NCCL timeout 9.0%", "32.3%", "25.2%"],
        ],
        ["head", "body", "key"],
        11,
    )
    footer(slide, "注意：NCCL timeout并不等于网络硬件故障；PCIe是总线域代理，Prometheus没有单列NVLink故障比例。")


def slide_5(prs):
    slide = new_slide(prs, 6, "从中断率倒推：消除网络状态恢复可提升多少 Goodput", "规模推算  ·  中心值 W_local = 1分钟")

    rect(slide, 0.38, 1.02, 12.56, 0.72, NAVY, radius=0.04)
    text(
        slide,
        0.62,
        1.16,
        12.06,
        0.43,
        "普通中断间隔 = 54,000 GPU·h / GPU数    ·    网络恢复间隔 = 普通中断间隔 / 18.2%–25.2%",
        13,
        WHITE,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    table(
        slide,
        0.38,
        2.03,
        [2.28, 2.20, 2.52, 2.44, 3.12],
        [0.54, 0.78, 0.78],
        [
            ["规模", "普通中断", "网络重调度", "54天事件数", "消除后Goodput提升"],
            ["20万卡", "16.2分钟/次", "64–89分钟/次", "约874–1,210次", "+1.12–1.56点"],
            ["40万卡", "8.1分钟/次", "32–45分钟/次", "约1,747–2,419次", "+2.25–3.11点"],
        ],
        ["head", "key", "key"],
        12,
    )

    text(slide, 0.38, 4.18, 5.70, 0.28, "计算示例：20万卡", 14, NAVY, True)
    rect(slide, 0.38, 4.56, 5.82, 1.47, TEAL_SOFT, radius=0.05)
    text(
        slide,
        0.64,
        4.77,
        5.30,
        1.05,
        "ΔGoodput = W_local / MTBI × 网络重调度比例\n= 1 / 16.2 × 18.2%–25.2%\n= 1.12–1.56个百分点",
        14,
        TEAL,
        True,
    )

    text(slide, 6.52, 4.18, 6.42, 0.28, "恢复代价敏感性：结论由W_local线性缩放", 14, NAVY, True)
    table(
        slide,
        6.52,
        4.56,
        [2.25, 2.02, 2.15],
        [0.38, 0.42, 0.42, 0.42],
        [
            ["单次等效损失", "20万卡", "40万卡"],
            ["20秒", "+0.37–0.52点", "+0.75–1.04点"],
            ["1分钟（中心）", "+1.12–1.56点", "+2.25–3.11点"],
            ["3.6分钟（上界）", "+4.0–5.6点", "+8.1–11.2点"],
        ],
        ["head", "body", "key", "warn"],
        10.5,
    )
    rect(slide, 0.38, 6.30, 12.56, 0.57, CORAL_SOFT, radius=0.04)
    text(
        slide,
        0.58,
        6.39,
        12.14,
        0.34,
        "3.6分钟长期存在会与Prometheus >85% Goodput矛盾：意味着实际重新调度比例更低，或PAFT已把平均等效损失压到约1分钟以内。",
        11,
        CORAL,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    footer(slide, "54天事件数采用Prometheus 54,000 GPU·h/次规划值；Llama 3实测约50,600 GPU·h/次，结果会略高约7%。")


def slide_6(prs):
    slide = new_slide(prs, 8, "Goodput换算到MFU：40万卡约可回收1个MFU点", "最终答案  ·  健康迭代MFU 41%，当前Goodput 85%")

    rect(slide, 0.38, 1.03, 12.56, 0.76, NAVY, radius=0.04)
    text(
        slide,
        0.64,
        1.17,
        12.02,
        0.45,
        "墙钟MFU = 健康迭代MFU × Goodput    →    当前墙钟MFU = 41% × 85% = 34.85%",
        16,
        WHITE,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    table(
        slide,
        0.38,
        2.12,
        [2.12, 2.25, 2.34, 2.30, 3.22],
        [0.55, 0.84, 0.84],
        [
            ["规模", "Goodput提升", "MFU提升", "新Goodput", "新墙钟MFU"],
            ["20万卡", "+1.12–1.56点", "+0.46–0.64点", "86.12%–86.56%", "35.31%–35.49%"],
            ["40万卡", "+2.25–3.11点", "+0.92–1.28点", "87.25%–88.11%", "35.77%–36.13%"],
        ],
        ["head", "key", "key"],
        12,
    )

    card(
        slide,
        0.38,
        4.20,
        3.88,
        2.35,
        "最可信的公开事实",
        "字节完整任务：3个月143次、\n1个月80次基础设施重启；\nGoogle局部恢复只损失几十秒。",
        TEAL,
        WHITE,
        12.5,
    )
    card(
        slide,
        4.46,
        4.20,
        3.88,
        2.35,
        "最大不确定性",
        "P(重新调度 | 网络故障)\n和单次恢复的等效GPU时间。\n78%与1分钟都是可替换参数。",
        GOLD,
        WHITE,
        12.5,
    )
    card(
        slide,
        8.54,
        4.20,
        4.40,
        2.35,
        "工程含义",
        "网络价值不只是不丢包；\n更重要的是把网络故障从\n“全局durable回滚”降级成\n“单replica无阻塞恢复”。",
        CORAL,
        WHITE,
        12.5,
    )
    rect(slide, 0.38, 6.72, 12.56, 0.24, TEAL, radius=0.04)
    footer(
        slide,
        "来源：ByteRobust；MegaScale；Gemini 2.5；Meta Llama 3 / Inside Prometheus；FT-HSDP；ReCoVer。",
    )


def slide_rollback_cost(prs):
    slide = new_slide(
        prs,
        7,
        "从完整任务倒推：网络触发回滚的代价上界",
        "ByteRobust实测锚点  ·  回滚次数 + 总训练时间 + 总事件数 + ETTR",
    )
    table(
        slide,
        0.38,
        1.03,
        [2.10, 1.72, 1.72, 1.72, 2.44, 2.86],
        [0.48, 0.76, 0.76],
        [
            ["完整任务", "训练时间", "总事件", "基础设施重启", "网络触发重启\n23.3%–32.3%", "ETTR / checkpoint"],
            ["Dense 70B+", "90天", "175次", "143次", "约33–46次", "ETTR最高97%\n每step备份 <0.9%"],
            ["MoE 200B+", "30天", "125次", "80次", "约19–26次", "ETTR最高97%\n每step跨组备份"],
        ],
        ["head", "key", "key"],
        11,
    )

    text(slide, 0.38, 3.25, 6.00, 0.27, "上界分摊方法", 14, NAVY, True)
    rect(slide, 0.38, 3.63, 6.03, 2.24, TEAL_SOFT, radius=0.05)
    text(
        slide,
        0.64,
        3.82,
        5.52,
        1.85,
        "把最多3%的非生产时间平均分给全部事件：\n"
        "Dense：90天 × 3% / 175 = 22.2分钟 / 次\n"
        "MoE：30天 × 3% / 125 = 10.4分钟 / 次\n\n"
        "这是“检测 + 定位 + 拉起 + 重算”的等效GPU时间上界，\n"
        "不是论文直接测得的checkpoint加载时间。",
        12.5,
        TEAL,
        True,
    )

    text(slide, 6.68, 3.25, 6.26, 0.27, "网络免回滚：在9,600卡任务上的可回收量", 14, NAVY, True)
    table(
        slide,
        6.68,
        3.63,
        [1.58, 1.84, 1.60, 1.60],
        [0.43, 0.58, 0.58],
        [
            ["任务", "网络回滚GPU时间", "Goodput", "MFU（×41%）"],
            ["Dense", "12.3–17.1小时", "+0.57–0.79点", "+0.23–0.32点"],
            ["MoE", "3.2–4.5小时", "+0.45–0.62点", "+0.18–0.25点"],
        ],
        ["head", "key", "key"],
        10.5,
    )
    rect(slide, 6.68, 5.35, 6.26, 0.76, GOLD_SOFT, radius=0.05)
    text(
        slide,
        6.90,
        5.45,
        5.82,
        0.53,
        "机械线性外推：20万卡 +9.3–16.5 Goodput / +3.8–6.8 MFU点\n"
        "40万卡 +18.6–33.0 Goodput / +7.6–13.5 MFU点",
        11,
        GOLD,
        True,
    )

    rect(slide, 0.38, 6.18, 12.56, 0.69, CORAL_SOFT, radius=0.04)
    text(
        slide,
        0.59,
        6.28,
        12.12,
        0.48,
        "线性上界无法与85% Goodput长期共存，说明20万/40万卡必须把全局回滚降级为约1分钟的局部恢复；可兑现中心收益仍采用第6页：20万卡 +1.12–1.56，40万卡 +2.25–3.11 Goodput点。",
        11.2,
        CORAL,
        True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    footer(slide, "来源：ByteRobust arXiv:2509.16293 Table 4、§8.1.3。网络比例借用FT-HSDP 23.3%–32.3%；等成本分摊是假设。")


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "20万/40万卡：网络故障、Checkpoint、Goodput与MFU"
    prs.core_properties.subject = "基于Llama 3、Prometheus、FT-HSDP与ReCoVer的证据分层推算"
    prs.core_properties.author = "Cursor"
    slide_1(prs)
    slide_2(prs)
    slide_google(prs)
    slide_3(prs)
    slide_4(prs)
    slide_5(prs)
    slide_rollback_cost(prs)
    slide_6(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
