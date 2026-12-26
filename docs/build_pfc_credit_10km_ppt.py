#!/usr/bin/env python3
"""One-slide minimal schematic: 10 km PFC loss and credit throughput shortfall."""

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


def rrect(slide, x, y, w, h, fill, line=NAVY, lw=1.15):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(lw)
    return shape


def box(slide, x, y, w, h, value, fill, color=INK, size=12, bold=True, line=NAVY):
    shape = rrect(slide, x, y, w, h, fill, line, 1.0)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(24000))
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
    kind = MSO_SHAPE.RIGHT_ARROW if direction == "right" else MSO_SHAPE.LEFT_ARROW
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    rect(s, 0, 0, 13.333, 7.5, WHITE)
    text(s, 0.38, 0.16, 12.5, 0.38, "10 km：PFC 会丢包，credit 会欠吞吐", 22, True, NAVY)
    rect(s, 0.38, 0.56, 1.15, 0.035, RED)
    text(s, 0.38, 0.66, 12.5, 0.28, "光纤 5 μs/km，往返 100 μs。400 Gb/s 单端口，一个往返约 5 MB。", 14, False, INK)

    # PFC
    rrect(s, 0.38, 1.10, 6.20, 5.55, RED_BG, RED, 1.25)
    text(s, 0.54, 1.22, 5.88, 0.32, "PFC：暂停发出后，数据还在涌入", 16, True, RED)

    box(s, 0.58, 1.70, 1.55, 0.72, "发送端\n仍在发", WHITE, NAVY, 12, True, NAVY)
    arrow(s, 2.22, 1.94, 0.36, 0.22, RED)
    box(s, 2.66, 1.70, 1.70, 0.72, "10 km\n100 μs 往返", WHITE, GOLD, 12, True, GOLD)
    arrow(s, 4.46, 1.94, 0.36, 0.22, RED)
    box(s, 4.90, 1.70, 1.42, 0.72, "接收端\n发出暂停", WHITE, RED, 12, True, RED)

    text(s, 0.58, 2.58, 5.80, 0.26, "暂停发出后的 100 μs", 13, True, NAVY)
    rect(s, 0.58, 2.92, 2.85, 0.40, "F6E2B8")
    rect(s, 3.43, 2.92, 2.85, 0.40, "F3D6D2")
    text(s, 0.58, 2.96, 2.85, 0.32, "前 50 μs 仍在发", 12, True, GOLD, PP_ALIGN.CENTER)
    text(s, 3.43, 2.96, 2.85, 0.32, "后 50 μs 继续到达", 12, True, RED, PP_ALIGN.CENTER)

    box(s, 0.58, 3.52, 5.70, 0.70, "这 100 μs 还要再收约 5 MB", WHITE, RED, 14, True, RED)
    text(s, 0.58, 4.28, 5.70, 0.26, "headroom 装不下", 13, True, RED, PP_ALIGN.CENTER)
    box(s, 0.58, 4.62, 5.70, 0.78, "后来的报文被丢掉\nPFC 已经发出，仍然丢包", RED, WHITE, 15, True, RED)

    text(s, 0.58, 5.58, 5.80, 0.80, "PFC 停得住发送端，停不住已经上路的数据。\n10 km 把这份在途数据放大到约 5 MB。", 13, False, INK)

    # Credit
    rrect(s, 6.76, 1.10, 6.16, 5.55, BLUE_BG, NAVY, 1.25)
    text(s, 6.92, 1.22, 5.84, 0.32, "Credit：窗口用完后，停下来等", 16, True, NAVY)

    box(s, 6.96, 1.70, 1.62, 0.72, "发送端\n窗口 0.5 MB", WHITE, NAVY, 12, True, NAVY)
    arrow(s, 8.66, 1.94, 0.32, 0.22, NAVY)
    box(s, 9.06, 1.70, 1.78, 0.72, "10 km\ncredit 还在路上", WHITE, GOLD, 12, True, GOLD)
    arrow(s, 10.92, 1.94, 0.32, 0.22, NAVY)
    box(s, 11.32, 1.70, 1.36, 0.72, "接收端\n尚未归还", WHITE, NAVY, 12, True, NAVY)

    text(s, 6.96, 2.58, 5.76, 0.26, "一个往返 100 μs 里", 13, True, NAVY)
    rect(s, 6.96, 2.92, 1.20, 0.40, NAVY)
    rect(s, 8.16, 2.92, 4.46, 0.40, "D9DDE3")
    text(s, 6.96, 2.96, 1.20, 0.32, "发送", 12, True, WHITE, PP_ALIGN.CENTER)
    text(s, 8.16, 2.96, 4.46, 0.32, "空等 credit 返回", 12, True, NAVY, PP_ALIGN.CENTER)

    box(s, 6.96, 3.52, 5.70, 0.70, "0.5 MB 发完，窗口空了", WHITE, NAVY, 14, True, NAVY)
    text(s, 6.96, 4.28, 5.70, 0.26, "credit 还没回来", 13, True, NAVY, PP_ALIGN.CENTER)
    box(s, 6.96, 4.62, 5.70, 0.78, "链路空闲\n吞吐约 40 Gb/s，打不满 400 Gb/s", NAVY, WHITE, 15, True, NAVY)

    text(s, 6.96, 5.58, 5.76, 0.80, "打满条件：窗口 ≥ 5 MB。\n窗口小于带宽时延积，链路就会周期性空闲。", 13, False, INK)

    text(s, 0.38, 6.82, 12.5, 0.28, "PFC 约束接收缓存，不够就丢包。Credit 约束发送窗口，不够就欠吞吐。", 14, True, NAVY)
    text(s, 0.38, 7.14, 12.5, 0.22, "示意口径：10 km、400 Gb/s、往返 100 μs。", 11, False, MUTED)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
