#!/usr/bin/env python3
"""Editable schematic: 10 km PFC loss and credit-window throughput shortfall."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "pfc-credit-10km.pptx"
FONT = "Microsoft YaHei"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, GOLD_BG, RED_BG, BLUE_BG = "E7F4F3", "F8F1E4", "FDECEC", "E8EEF5"
PANEL = "F7F8FA"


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
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(lw)
    return shape


def box(slide, x, y, w, h, value, fill, color=INK, size=12, bold=True, line=NAVY):
    shape = rrect(slide, x, y, w, h, fill, line)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(28000))
    for i, line_text in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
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
    }[direction]
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def chrome(slide, page, title, foot):
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    text(slide, 0.38, 0.14, 12.5, 0.36, title, 20, True, NAVY)
    rect(slide, 0.38, 0.52, 1.15, 0.035, RED)
    text(slide, 0.38, 7.14, 0.40, 0.22, f"{page:02d}", 12, True, RED)
    text(slide, 0.82, 7.14, 12.1, 0.22, foot, 11, False, MUTED)


def slide_pfc(prs, blank):
    s = prs.slides.add_slide(blank)
    chrome(
        s, 1,
        "10 km 上，PFC 发出后仍有一个往返的数据在飞，缓存不够就会丢包",
        "口径：光纤 5 μs/km，10 km 单向 50 μs，往返 100 μs。400 Gb/s 端口往返在途约 5 MB。",
    )

    box(s, 0.38, 0.72, 2.20, 0.85, "发送端\n收到暂停前仍在发", BLUE_BG, NAVY, 13, True, NAVY)
    arrow(s, 2.68, 1.00, 0.42, 0.24, TEAL)
    box(s, 3.20, 0.72, 6.90, 0.85, "10 km 光纤：单向 50 μs\n暂停帧过去 50 μs，已上路的数据再回来 50 μs", GOLD_BG, GOLD, 13, True, GOLD)
    arrow(s, 10.20, 1.00, 0.42, 0.24, TEAL)
    box(s, 10.72, 0.72, 2.20, 0.85, "接收端\n队列越过暂停阈值", RED_BG, RED, 13, True, RED)

    steps = [
        (0.38, "1  接收端发暂停", "本地缓存越过阈值\n向上游发出 PFC", BLUE_BG, NAVY),
        (3.58, "2  暂停还在路上", "这 50 μs 里发送端\n仍按线速继续发", GOLD_BG, GOLD),
        (6.78, "3  发送端才停住", "停住后，线上数据\n还要再走 50 μs", GOLD_BG, GOLD),
        (9.98, "4  接收端继续收", "暂停生效前还要再收\n约一个往返的数据", RED_BG, RED),
    ]
    for x, title, body, fill, color in steps:
        box(s, x, 1.78, 2.95, 1.05, f"{title}\n{body}", fill, color, 12, True, color)
    for x in (3.38, 6.58, 9.78):
        arrow(s, x, 2.16, 0.18, 0.22, MUTED)

    # Timeline bar
    text(s, 0.38, 3.02, 12.5, 0.26, "从 PFC 发出到真正停住，接收端还要接住的数据", 13, True, NAVY)
    rect(s, 0.38, 3.40, 12.54, 0.42, "F3D6D2")
    rect(s, 0.38, 3.40, 6.27, 0.42, "F6E2B8")
    text(s, 0.50, 3.46, 5.90, 0.30, "前 50 μs：暂停帧飞向发送端，发送端仍在发", 12, True, GOLD)
    text(s, 6.80, 3.46, 5.90, 0.30, "后 50 μs：发送端已停，线上数据继续到达", 12, True, RED)

    cards = [
        (0.38, "要接住多少", "400 Gb/s × 100 μs\n= 5 MB / 端口\n多打 1 时再乘扇入", RED_BG, RED),
        (3.58, "缓存够时", "headroom 能装下这 5 MB\n暂停生效前不丢包\n代价是队列变深", TEAL_BG, TEAL),
        (6.78, "缓存不够时", "headroom 或片上 SRAM 先满\n后来的报文被丢掉\nPFC 已经发出也会丢", RED_BG, RED),
        (9.98, "10 km 难在哪", "短距往返只有几微秒\n10 km 往返 100 μs\n同样线速，在途数据大几十倍", GOLD_BG, GOLD),
    ]
    for x, title, body, fill, color in cards:
        rrect(s, x, 4.08, 2.95, 1.70, fill, color, 1.0)
        text(s, x + 0.14, 4.18, 2.68, 0.30, title, 14, True, color)
        text(s, x + 0.14, 4.52, 2.68, 1.12, body, 13, False, INK)

    rrect(s, 0.38, 5.96, 12.54, 1.02, PANEL, LINE, 0.75)
    text(s, 0.54, 6.08, 12.22, 0.26, "丢包条件", 13, True, NAVY)
    text(s, 0.54, 6.38, 12.22, 0.48, "PFC 能停住发送端，但停不住已经上路的数据。10 km、400 Gb/s 时，单端口要预留约 5 MB headroom。预留不够，或者多打 1 把这份在途数据再放大，暂停发出后仍然丢包。", 13, False, INK)


def slide_credit(prs, blank):
    s = prs.slides.add_slide(blank)
    chrome(
        s, 2,
        "Credit 窗口小于带宽时延积时，发送端会停下来等回执，吞吐上不去",
        "口径同上：10 km 往返 100 μs，400 Gb/s 要打满，窗口至少约 5 MB。",
    )

    text(s, 0.38, 0.68, 12.5, 0.28, "Credit 流控的规则：发送端手里有多少 credit，就最多还能发多少数据。credit 用完，必须等接收端把 credit 送回来。", 13, False, INK)

    # Two columns
    rrect(s, 0.38, 1.10, 6.20, 3.55, TEAL_BG, TEAL, 1.25)
    text(s, 0.54, 1.22, 5.88, 0.30, "窗口够大：管子一直是满的", 15, True, TEAL)
    box(s, 0.58, 1.64, 1.70, 0.70, "发送端\n窗口 ≥ 5 MB", WHITE, TEAL, 12, True, TEAL)
    arrow(s, 2.38, 1.86, 0.36, 0.22, TEAL)
    box(s, 2.84, 1.64, 1.70, 0.70, "10 km\n数据在飞", WHITE, TEAL, 12, True, TEAL)
    arrow(s, 4.64, 1.86, 0.36, 0.22, TEAL)
    box(s, 5.10, 1.64, 1.24, 0.70, "接收端\n归还 credit", WHITE, TEAL, 12, True, TEAL)

    rect(s, 0.70, 2.58, 5.55, 0.36, TEAL)
    text(s, 0.70, 2.60, 5.55, 0.30, "发送中    发送中    发送中    发送中", 12, True, WHITE, PP_ALIGN.CENTER)
    text(s, 0.58, 3.08, 5.80, 0.70, "credit 回来之前，窗口里还有数据可发。\n链路不空，吞吐接近 400 Gb/s。", 13, False, INK)
    text(s, 0.58, 3.82, 5.80, 0.60, "条件：credit 窗口 ≥ 速率 × 往返时延\n也就是窗口至少覆盖一个带宽时延积。", 13, True, TEAL)

    rrect(s, 6.76, 1.10, 6.16, 3.55, RED_BG, RED, 1.25)
    text(s, 6.92, 1.22, 5.84, 0.30, "窗口不够：发一阵，停一阵", 15, True, RED)
    box(s, 6.96, 1.64, 1.62, 0.70, "发送端\n窗口 0.5 MB", WHITE, RED, 12, True, RED)
    arrow(s, 8.66, 1.86, 0.32, 0.22, RED)
    box(s, 9.06, 1.64, 1.78, 0.70, "10 km\ncredit 还在路上", WHITE, RED, 12, True, RED)
    arrow(s, 10.92, 1.86, 0.32, 0.22, RED)
    box(s, 11.32, 1.64, 1.36, 0.70, "接收端\n尚未归还", WHITE, RED, 12, True, RED)

    rect(s, 7.08, 2.58, 1.35, 0.36, RED)
    rect(s, 8.43, 2.58, 3.95, 0.36, "F3D6D2")
    text(s, 7.08, 2.60, 1.35, 0.30, "发送", 12, True, WHITE, PP_ALIGN.CENTER)
    text(s, 8.43, 2.60, 3.95, 0.30, "空等 credit 返回", 12, True, RED, PP_ALIGN.CENTER)
    text(s, 6.96, 3.08, 5.76, 0.70, "0.5 MB 很快发完，随后停住。\n要等约 100 μs，credit 才回来。", 13, False, INK)
    text(s, 6.96, 3.82, 5.76, 0.60, "有效吞吐 ≈ 窗口 / 往返时延\n0.5 MB / 100 μs ≈ 40 Gb/s，远低于 400 Gb/s。", 13, True, RED)

    # Formula row
    items = [
        (0.38, "打满条件", "窗口 ≥ 400 Gb/s × 100 μs\n窗口 ≥ 5 MB"),
        (3.58, "窗口不够时", "吞吐 ≈ 窗口 / 100 μs\n窗口减半，吞吐近似减半"),
        (6.78, "和 PFC 的差别", "PFC 是暂停后仍有数据涌入\ncredit 是窗口耗尽后主动停发"),
        (9.98, "10 km 为什么明显", "短距往返短，小窗口也能打满\n10 km 往返长，小窗口填不满链路"),
    ]
    for x, title, body in items:
        rrect(s, x, 4.84, 2.95, 1.18, PANEL, LINE, 0.75)
        text(s, x + 0.12, 4.92, 2.70, 0.26, title, 13, True, NAVY)
        text(s, x + 0.12, 5.22, 2.70, 0.70, body, 12, False, INK)

    rrect(s, 0.38, 6.18, 12.54, 0.82, PANEL, LINE, 0.75)
    text(s, 0.54, 6.28, 12.22, 0.24, "欠吞吐的本质", 13, True, NAVY)
    text(s, 0.54, 6.54, 12.22, 0.36, "不是链路坏了，而是 credit 还在 10 km 路上，发送端已经把窗口用完。窗口小于带宽时延积，链路就会周期性空闲。", 13, False, INK)


def slide_compare(prs, blank):
    s = prs.slides.add_slide(blank)
    chrome(
        s, 3,
        "同一段 10 km：PFC 怕的是停不住的在途数据，credit 怕的是窗口填不满往返",
        "两种机制都受带宽时延积约束。PFC 约束接收缓存，credit 约束发送窗口。",
    )

    headers = ["", "PFC 流控", "Credit 流控"]
    rows = [
        ["谁先动作", "接收端缓存越过阈值，发暂停", "发送端 credit 用完，停止发送"],
        ["10 km 关键时间", "暂停往返约 100 μs", "credit 返回约 100 μs"],
        ["这 100 μs 里发生什么", "发送端停住前，数据仍在涌入", "发送端已经停住，链路空闲"],
        ["400 Gb/s 单端口量级", "还要再收约 5 MB", "窗口小于 5 MB 就打不满"],
        ["失败现象", "headroom 不够就丢包", "不丢包，但吞吐掉下来"],
        ["要配够的资源", "接收端 headroom / 缓存", "发送端 credit 窗口"],
    ]

    table = s.shapes.add_table(len(rows) + 1, 3, Inches(0.38), Inches(0.74), Inches(12.54), Inches(4.55)).table
    widths = [2.30, 5.12, 5.12]
    for i, width in enumerate(widths):
        table.columns[i].width = Inches(width)

    def paint(cell, value, fill, color, bold=False, size=12):
        cell.text = ""
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(fill)
        cell.margin_left = Emu(50000)
        cell.margin_right = Emu(40000)
        cell.margin_top = Emu(4000)
        cell.margin_bottom = Emu(4000)
        p = cell.text_frame.paragraphs[0]
        run = p.add_run()
        run.text = value
        set_font(run, size, bold, color)

    for c, value in enumerate(headers):
        paint(table.cell(0, c), value, NAVY, WHITE, True, 13)
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row):
            fill = PANEL if r % 2 else WHITE
            paint(table.cell(r, c), value, fill, INK, c == 0, 12)

    notes = [
        (0.38, "PFC 丢包", "缓存按短距来留，10 km 的在途数据会把 headroom 打穿。"),
        (4.62, "Credit 欠吞吐", "窗口按短距来配，10 km 上 credit 还没回来，发送端已经停住。"),
        (8.86, "共同前提", "距离一长，带宽时延积变大。流控参数不跟着放大，就会丢包或欠吞吐。"),
    ]
    for x, title, body in notes:
        rrect(s, x, 5.50, 4.05, 1.42, PANEL, LINE, 0.75)
        text(s, x + 0.16, 5.62, 3.75, 0.30, title, 14, True, NAVY)
        text(s, x + 0.16, 5.98, 3.75, 0.78, body, 13, False, INK)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    slide_pfc(prs, blank)
    slide_credit(prs, blank)
    slide_compare(prs, blank)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
