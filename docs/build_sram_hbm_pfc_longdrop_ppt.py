#!/usr/bin/env python3
"""Editable schematic: SRAM/HBM hybrid buffer and why long-haul PFC still drops."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sram-hbm-pfc-longdrop.pptx"
FONT = "Microsoft YaHei"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, GOLD_BG, BLUE_BG, RED_BG = "E7F4F3", "F8F1E4", "E8EEF5", "FDECEC"
PANEL, SOFT, SRAM_FILL, HBM_FILL = "F7F8FA", "EEF2F6", "7BC4C1", "E2C48A"
ORANGE = "C05621"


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


def rrect(slide, x, y, w, h, fill, line=NAVY, lw=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    return shape


def box(slide, x, y, w, h, value, fill, color=INK, size=11, bold=True, line=NAVY, align=PP_ALIGN.CENTER):
    shape = rrect(slide, x, y, w, h, fill, line)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(36000))
    for i, line_text in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line_text
        set_font(run, size, bold, color)
    return shape


def arrow(slide, x, y, w, h, fill, direction="right"):
    kind = {
        "right": MSO_SHAPE.RIGHT_ARROW,
        "left": MSO_SHAPE.LEFT_ARROW,
        "down": MSO_SHAPE.DOWN_ARROW,
        "up": MSO_SHAPE.UP_ARROW,
    }[direction]
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def chrome(slide, page, title, foot):
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    text(slide, 0.38, 0.14, 12.5, 0.38, title, 20, True, NAVY)
    rect(slide, 0.38, 0.54, 1.15, 0.035, RED)
    text(slide, 0.38, 7.12, 0.40, 0.24, f"{page:02d}", 12, True, RED)
    text(slide, 0.82, 7.12, 12.1, 0.24, foot, 10, False, MUTED)


def tank(slide, x, y, w, h, fill_ratio, fill, line, caption, sub):
    rrect(slide, x, y, w, h, WHITE, line, 1.5)
    inner_h = max(0.08, (h - 0.10) * fill_ratio)
    rect(slide, x + 0.06, y + h - 0.05 - inner_h, w - 0.12, inner_h, fill)
    text(slide, x, y + 0.08, w, 0.28, caption, 12, True, NAVY, PP_ALIGN.CENTER)
    text(slide, x + 0.06, y + h - 0.34, w - 0.12, 0.26, sub, 10, False, INK, PP_ALIGN.CENTER)


def slide_path(prs, blank):
    s = prs.slides.add_slide(blank)
    chrome(
        s, 1,
        "报文先进入片上 SRAM，拥塞队列才搬进外挂 HBM",
        "两级缓存分开管理。HBM 容量大，写入带宽低于交换容量。",
    )

    text(s, 0.38, 0.68, 12.5, 0.28, "多打 1 时，所有入向报文的第一落点都是 SRAM，HBM 只接收已经在片上排队的拥塞队列。", 13, False, INK)

    ports = [("入端口 1", 0.95), ("入端口 2", 1.55), ("入端口 N", 2.55)]
    for label, y in ports:
        box(s, 0.38, y, 1.55, 0.46, label, BLUE_BG, NAVY, 12, True, NAVY)
        arrow(s, 2.02, y + 0.12, 0.42, 0.22, TEAL)
    text(s, 0.38, 2.10, 1.55, 0.36, "……", 16, True, MUTED, PP_ALIGN.CENTER)
    box(s, 0.38, 3.15, 1.55, 0.70, "汇聚速率 A\n接近交换容量", RED_BG, RED, 11, True, RED)
    arrow(s, 2.02, 3.38, 0.42, 0.22, RED)

    box(s, 2.55, 0.95, 3.15, 2.90, "", TEAL_BG, TEAL, 12, True, TEAL)
    text(s, 2.70, 1.08, 2.85, 0.32, "片上 SRAM 主缓存", 15, True, TEAL, PP_ALIGN.CENTER)
    text(s, 2.70, 1.42, 2.85, 0.70, "容量 32–80 MB\n写入接近交换线速\nPFC headroom 也落在这里", 12, False, INK, PP_ALIGN.CENTER)
    tank(s, 2.85, 2.18, 2.55, 1.45, 0.42, SRAM_FILL, TEAL, "SRAM", "浅，但入口宽")

    arrow(s, 5.82, 1.85, 0.70, 0.28, GOLD)
    text(s, 5.62, 1.48, 1.10, 0.34, "拥塞外搬", 11, True, GOLD, PP_ALIGN.CENTER)
    text(s, 5.55, 2.18, 1.20, 0.50, "带宽 W\n约容量一半", 11, True, ORANGE, PP_ALIGN.CENTER)

    box(s, 6.62, 0.95, 3.15, 2.90, "", GOLD_BG, GOLD, 12, True, GOLD)
    text(s, 6.77, 1.08, 2.85, 0.32, "外挂 HBM 深缓存", 15, True, GOLD, PP_ALIGN.CENTER)
    text(s, 6.77, 1.42, 2.85, 0.70, "容量 4–8 GB\n只存超额流量\n读出还要再占一次带宽", 12, False, INK, PP_ALIGN.CENTER)
    tank(s, 6.92, 2.18, 2.55, 1.45, 0.18, HBM_FILL, GOLD, "HBM", "深，但入口窄")

    arrow(s, 9.90, 1.85, 0.55, 0.28, NAVY)
    box(s, 10.55, 1.42, 2.35, 1.18, "单出口排出  速率 E\n未拥塞：SRAM 直发\n拥塞：HBM 读回", BLUE_BG, NAVY, 12, True, NAVY)
    arrow(s, 4.00, 3.95, 0.28, 0.42, TEAL, "down")
    box(s, 2.55, 4.42, 3.15, 0.70, "未拥塞队列：SRAM 直接发出", TEAL_BG, TEAL, 12, True, TEAL)
    arrow(s, 8.05, 3.95, 0.28, 0.42, GOLD, "down")
    box(s, 6.62, 4.42, 3.15, 0.70, "拥塞队列：HBM 读回后再发出", GOLD_BG, GOLD, 12, True, GOLD)

    cards = [
        (0.38, "1  两级缓存分开", "SRAM 是主缓存，负责正常转发。\nHBM 是拥塞溢出缓存，不是并列入口。"),
        (4.62, "2  第一落点是 SRAM", "报文不能直接写入 HBM。\nSRAM 满了，准入就会丢包。"),
        (8.86, "3  容量和带宽分开", "HBM 能装下很多字节。\n每秒能搬进去的字节少得多。"),
    ]
    for x, title, body in cards:
        rrect(s, x, 5.30, 4.05, 1.62, PANEL, LINE, 0.75)
        text(s, x + 0.16, 5.42, 3.75, 0.32, title, 14, True, NAVY)
        text(s, x + 0.16, 5.80, 3.75, 0.95, body, 13, False, INK)


def slide_drop(prs, blank):
    s = prs.slides.add_slide(blank)
    chrome(
        s, 2,
        "PFC 触发后仍有一个 BDP 打入：HBM 有空位，SRAM 会先满",
        "从 PFC 发出开始算。在途数据按接近线速进入 SRAM，再以约一半带宽写入 HBM。",
    )

    steps = [
        (0.38, "t0  PFC 发出", "无损队列越过暂停阈值\n开始向上游发暂停", BLUE_BG, NAVY),
        (3.58, "t0→t1  反应窗口", "线路上还有约 1 个 BDP\n继续按接近线速打入", GOLD_BG, GOLD),
        (6.78, "t1  SRAM 先满", "HBM 写入跟不上汇聚\n片上缓存溢出并丢包", RED_BG, RED),
        (9.98, "t2  暂停才生效", "上游这时才停发\n丢包已经发生", PANEL, MUTED),
    ]
    for x, title, body, fill, color in steps:
        box(s, x, 0.70, 2.95, 0.92, f"{title}\n{body}", fill, color, 12, True, color)
    for x in (3.38, 6.58, 9.78):
        arrow(s, x, 1.02, 0.18, 0.22, MUTED)

    # Left: arriving BDP
    rrect(s, 0.38, 1.82, 3.05, 3.55, RED_BG, RED, 1.25)
    text(s, 0.52, 1.94, 2.78, 0.30, "反应窗口里的在途数据", 13, True, RED, PP_ALIGN.CENTER)
    text(s, 0.52, 2.28, 2.78, 0.70, "总量 ≈ 扇入 × 速率 × 反应时间\n多打 1 时接近 1 个汇聚 BDP", 12, False, INK, PP_ALIGN.CENTER)
    box(s, 0.62, 3.08, 2.58, 0.70, "到达速率 A\n接近交换容量", WHITE, RED, 13, True, RED)
    arrow(s, 1.62, 3.86, 0.28, 0.36, RED, "down")
    box(s, 0.62, 4.30, 2.58, 0.82, "这些字节必须先进入 SRAM\n不能直接落入 HBM", WHITE, INK, 12, True, RED)

    # Middle: SRAM filling
    rrect(s, 3.58, 1.82, 3.20, 3.55, TEAL_BG, TEAL, 1.25)
    text(s, 3.72, 1.94, 2.92, 0.30, "片上 SRAM：入口宽、容量浅", 13, True, TEAL, PP_ALIGN.CENTER)
    tank(s, 3.88, 2.32, 2.60, 1.70, 0.92, "E8A0A0", RED, "SRAM 将满", "只剩几十 MB")
    text(s, 3.72, 4.12, 2.92, 1.05, "上涨速度 ≈ A − E − W\nA 接近交换容量，W 只有一半\nSRAM 在暂停生效前就会满", 12, False, INK, PP_ALIGN.CENTER)

    arrow(s, 6.86, 3.10, 0.42, 0.24, ORANGE)
    text(s, 6.70, 2.72, 0.74, 0.36, "窄管道", 10, True, ORANGE, PP_ALIGN.CENTER)

    # Right: HBM still has space
    rrect(s, 7.36, 1.82, 3.20, 3.55, GOLD_BG, GOLD, 1.25)
    text(s, 7.50, 1.94, 2.92, 0.30, "外挂 HBM：容量深、入口窄", 13, True, GOLD, PP_ALIGN.CENTER)
    tank(s, 7.66, 2.32, 2.60, 1.70, 0.22, HBM_FILL, GOLD, "HBM 仍空", "4–8 GB 还没用完")
    text(s, 7.50, 4.12, 2.92, 1.05, "容量足以装下这个 BDP\n写入带宽 W ≈ 交换容量一半\n空位救不了进不去的报文", 12, False, INK, PP_ALIGN.CENTER)

    # Drop callout
    rrect(s, 10.72, 1.82, 2.20, 3.55, RED, RED, 1.25)
    text(s, 10.84, 2.05, 1.96, 0.70, "对外现象", 14, True, WHITE, PP_ALIGN.CENTER)
    text(s, 10.84, 2.75, 1.96, 2.20, "大缓存\n+\nPFC\n仍然丢包", 18, True, WHITE, PP_ALIGN.CENTER)

    rrect(s, 0.38, 5.52, 12.54, 1.42, PANEL, LINE, 0.75)
    text(s, 0.54, 5.64, 12.22, 0.28, "判定条件：反应窗口 T 内，SRAM 能否把超额流量及时搬进 HBM", 13, True, NAVY)
    text(
        s, 0.54, 5.98, 12.22, 0.80,
        "若 A − E > W，SRAM 持续上涨。片上还能撑住的时间 T_sram ≈ S / (A − E − W)。只要 T_sram < T，就会在 HBM 容量用尽之前丢包。\n"
        "Jericho2 量级：入向约 600 GB/s，SRAM 约 32 MB，HBM 写入按一半约 300 GB/s，出口再排走 50 GB/s，SRAM 约 128 μs 就会满。短距往返只有几微秒；数公里后反应窗口接近或超过这个时间。",
        12, False, INK,
    )


def slide_compare(prs, blank):
    s = prs.slides.add_slide(blank)
    chrome(
        s, 3,
        "短距时 BDP 还能留在 SRAM；长距时必须靠 HBM 带宽，带宽不够就丢",
        "大缓存加 PFC 只能覆盖有限距离、有限扇入、有限突发。长距多打 1 超出这个边界。",
    )

    # Short haul
    rrect(s, 0.38, 0.72, 6.20, 4.55, TEAL_BG, TEAL, 1.25)
    text(s, 0.54, 0.84, 5.88, 0.34, "短距：反应窗口短，BDP 装得进 SRAM", 15, True, TEAL)
    box(s, 0.58, 1.30, 1.70, 0.70, "PFC 发出", WHITE, NAVY, 12, True, TEAL)
    arrow(s, 2.36, 1.52, 0.36, 0.22, TEAL)
    box(s, 2.80, 1.30, 1.70, 0.70, "少量在途\n报文到达", WHITE, NAVY, 12, True, TEAL)
    arrow(s, 4.58, 1.52, 0.36, 0.22, TEAL)
    box(s, 5.02, 1.30, 1.32, 0.70, "暂停生效", WHITE, TEAL, 12, True, TEAL)

    tank(s, 0.70, 2.20, 2.40, 1.85, 0.55, SRAM_FILL, TEAL, "SRAM", "BDP 还在片上")
    tank(s, 3.70, 2.20, 2.40, 1.85, 0.08, HBM_FILL, GOLD, "HBM", "几乎不用搬")
    text(s, 0.58, 4.18, 5.80, 0.90, "机柜内往返只有几微秒。在途数据小于 SRAM 余量，报文不必在反应窗口内写入 HBM。这时大缓存加 PFC 可以不丢包。", 13, False, INK)

    # Long haul
    rrect(s, 6.76, 0.72, 6.16, 4.55, RED_BG, RED, 1.25)
    text(s, 6.92, 0.84, 5.84, 0.34, "长距：反应窗口长，BDP 必须搬进 HBM", 15, True, RED)
    box(s, 6.96, 1.30, 1.70, 0.70, "PFC 发出", WHITE, NAVY, 12, True, RED)
    arrow(s, 8.74, 1.52, 0.36, 0.22, RED)
    box(s, 9.18, 1.30, 1.70, 0.70, "一个 BDP\n按线速打入", WHITE, RED, 12, True, RED)
    arrow(s, 10.96, 1.52, 0.36, 0.22, RED)
    box(s, 11.40, 1.30, 1.32, 0.70, "SRAM 已满", WHITE, RED, 12, True, RED)

    tank(s, 7.08, 2.20, 2.40, 1.85, 0.95, "E8A0A0", RED, "SRAM", "先溢出并丢包")
    tank(s, 10.08, 2.20, 2.40, 1.85, 0.20, HBM_FILL, GOLD, "HBM", "容量还够，入口窄")
    text(s, 6.96, 4.18, 5.76, 0.90, "数公里后，在途 BDP 超过 SRAM。报文必须边到边写入 HBM。写入带宽只有交换容量一半，SRAM 在暂停生效前先满。", 13, False, INK)

    notes = [
        (0.38, "容量判断不够", "只比较 BDP 和 HBM 容量，会得出“装得下所以不丢”。真正卡住的是 SRAM 入口和 HBM 搬运带宽。"),
        (4.62, "PFC 停不住窗口内的线速", "暂停发出后，发送端还要经过反应时延才停。这段时间到达的数据就是 headroom 要接住的 BDP。"),
        (8.86, "长距多打 1 会放大缺口", "距离拉长反应窗口，扇入抬高到达速率。两者一起超过 SRAM 余量和 HBM 写入带宽，就会丢包。"),
    ]
    for x, title, body in notes:
        rrect(s, x, 5.42, 4.05, 1.52, PANEL, LINE, 0.75)
        text(s, x + 0.16, 5.52, 3.75, 0.30, title, 14, True, NAVY)
        text(s, x + 0.16, 5.86, 3.75, 0.95, body, 12, False, INK)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    slide_path(prs, blank)
    slide_drop(prs, blank)
    slide_compare(prs, blank)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
