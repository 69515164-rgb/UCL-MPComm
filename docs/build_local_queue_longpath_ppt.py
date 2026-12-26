#!/usr/bin/env python3
"""Minimal editable schematic: local queue depth is not enough on unequal long paths."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "local-queue-longpath.pptx"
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


def oval(slide, x, y, w, h, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(0.75)
    return shape


def queue_bar(slide, x, y, filled, total, fill, empty="E6EBF0"):
    w, h, gap = 0.16, 0.28, 0.04
    for i in range(total):
        rect(slide, x + i * (w + gap), y, w, h, fill if i < filled else empty, LINE, 0.6)


def packets_on_path(slide, x, y, length, count, color):
    rect(slide, x, y + 0.10, length, 0.045, color)
    if count <= 0:
        return
    span = max(length - 0.22, 0.2)
    for i in range(count):
        px = x + 0.08 + (span * i / max(count - 1, 1) if count > 1 else span / 2)
        oval(slide, px, y, 0.18, 0.18, color)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    rect(s, 0, 0, 13.333, 7.5, WHITE)
    text(s, 0.38, 0.16, 12.5, 0.38, "只看本地队列，会选错长距路径", 22, True, NAVY)
    rect(s, 0.38, 0.56, 1.15, 0.035, RED)
    text(s, 0.38, 0.66, 12.5, 0.30, "交换机多端口选路只看见本地队列深度。长距路径的距离和飞行报文数并不一致。", 14, False, INK)

    # Switch
    rrect(s, 0.38, 1.20, 2.35, 4.55, BLUE_BG, NAVY, 1.25)
    text(s, 0.50, 1.34, 2.10, 0.32, "交换机", 16, True, NAVY, PP_ALIGN.CENTER)
    text(s, 0.50, 1.68, 2.10, 0.50, "选路只感知\n本地队列深度", 13, False, INK, PP_ALIGN.CENTER)

    paths = [
        {
            "name": "路径 A",
            "y": 2.30,
            "local": 2,
            "flight": 8,
            "fiber": 6.15,
            "dist": "10 km",
            "queue_fill": TEAL,
            "path_color": RED,
            "tag": "本地最浅，交换机会选它",
            "tag_fill": RED_BG,
            "tag_color": RED,
        },
        {
            "name": "路径 B",
            "y": 3.45,
            "local": 4,
            "flight": 3,
            "fiber": 3.70,
            "dist": "4 km",
            "queue_fill": GOLD,
            "path_color": GOLD,
            "tag": "中间状态",
            "tag_fill": GOLD_BG,
            "tag_color": GOLD,
        },
        {
            "name": "路径 C",
            "y": 4.60,
            "local": 5,
            "flight": 1,
            "fiber": 2.15,
            "dist": "2 km",
            "queue_fill": TEAL,
            "path_color": TEAL,
            "tag": "本地更深，但总负载更低",
            "tag_fill": TEAL_BG,
            "tag_color": TEAL,
        },
    ]

    text(s, 2.90, 1.20, 1.70, 0.28, "本地队列", 12, True, MUTED, PP_ALIGN.CENTER)
    text(s, 4.70, 1.20, 5.40, 0.28, "长距路径上的飞行报文", 12, True, MUTED, PP_ALIGN.CENTER)

    for p in paths:
        y = p["y"]
        text(s, 0.52, y + 0.02, 2.05, 0.28, p["name"], 13, True, NAVY, PP_ALIGN.CENTER)
        queue_bar(s, 0.62, y + 0.38, p["local"], 6, p["queue_fill"])
        text(s, 0.52, y + 0.70, 2.05, 0.24, f"深度 {p['local']}", 12, True, INK, PP_ALIGN.CENTER)

        packets_on_path(s, 2.95, y + 0.18, p["fiber"], p["flight"], p["path_color"])
        text(s, 2.95, y + 0.58, max(p["fiber"], 1.80), 0.24, f"{p['dist']}    飞行 {p['flight']}", 12, True, p["path_color"], PP_ALIGN.LEFT)

        total = p["local"] + p["flight"]
        rrect(s, 9.30, y + 0.10, 1.55, 0.70, PANEL, LINE, 0.75)
        text(s, 9.38, y + 0.16, 1.40, 0.28, "总负载", 11, False, MUTED, PP_ALIGN.CENTER)
        text(s, 9.38, y + 0.40, 1.40, 0.32, f"{p['local']} + {p['flight']} = {total}", 13, True, INK, PP_ALIGN.CENTER)

        rrect(s, 10.98, y + 0.10, 1.95, 0.70, p["tag_fill"], p["tag_color"], 1.0)
        text(s, 11.06, y + 0.18, 1.80, 0.54, p["tag"], 11, True, p["tag_color"], PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # Bottom conclusion
    rrect(s, 0.38, 5.95, 4.05, 1.15, RED_BG, RED, 1.0)
    text(s, 0.54, 6.08, 3.75, 0.28, "交换机看见的", 13, True, RED)
    text(s, 0.54, 6.40, 3.75, 0.55, "路径 A 本地队列最浅。\n只看本地，会继续往 A 打。", 13, False, INK)

    rrect(s, 4.62, 5.95, 4.05, 1.15, TEAL_BG, TEAL, 1.0)
    text(s, 4.78, 6.08, 3.75, 0.28, "真正该看的", 13, True, TEAL)
    text(s, 4.78, 6.40, 3.75, 0.55, "总负载 = 本地队列 + 飞行报文。\n路径 C 更深，但总负载最低。", 13, False, INK)

    rrect(s, 8.86, 5.95, 4.07, 1.15, PANEL, LINE, 0.75)
    text(s, 9.02, 6.08, 3.75, 0.28, "为什么会看错", 13, True, NAVY)
    text(s, 9.02, 6.40, 3.75, 0.55, "飞行报文随距离变长。\n本地浅，不等于这条长路空。", 13, False, INK)

    text(s, 0.38, 7.18, 12.5, 0.22, "示意数字，不是实测。用来说明：本地队列浅的长距路径，不一定是最优出口。", 11, False, MUTED)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
