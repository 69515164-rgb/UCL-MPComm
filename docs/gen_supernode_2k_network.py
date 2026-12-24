#!/usr/bin/env python3
"""Clear one-page topology: 2K supernode, unidirectional 3600 GB/s fanout."""
import shutil
from pathlib import Path

from lxml import etree as ET
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE as SH
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt

ROOT = Path("/agent/repos/ucl-mpcomm")
ART = Path("/opt/cursor/artifacts")
LOGO = Path("/tmp/ott_huawei.png")
STEM = "supernode-2k-network"
DECK = ROOT / "docs" / f"{STEM}.pptx"

RED, W, BLACK = "C7000B", "FFFFFF", "181C23"
NAVY, INK, MUTE = "303F51", "303744", "586574"
GREY = "F3F5F7"
TEAL, TEAL_BG = "007D82", "E5F4F4"
AMBER, AMBER_BG = "8A5A00", "FBF3E4"
LINE = "C5CED6"
FONT = "Microsoft YaHei"

p = Presentation()
p.slide_width = Pt(960)
p.slide_height = Pt(540)
p.core_properties.title = "2K 超节点组网图：9 平面，每平面 64 Leaf + 32 Spine"
p.core_properties.subject = "单卡单向扇出 3600 GB/s，L1.5 占 1/8"
p.core_properties.author = "产业研究"
layout = p.slide_layouts[6]


def color(c):
    return RGBColor.from_string(c)


def xml(tag, **props):
    return ET.Element(qn(tag), {k: str(v) for k, v in props.items()})


def style(s, fill=None, stroke=None, weight=0.8):
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = color(fill)
    if not stroke:
        s.line.fill.background()
    else:
        s.line.color.rgb = color(stroke)
        s.line.width = Pt(weight)
    for node in s._element.xpath("./p:style"):
        node.getparent().remove(node)
    return s


def block(parent, x, y, w, h, c, kind=SH.ROUNDED_RECTANGLE, n="色块", stroke=None, weight=1.0):
    s = parent.shapes.add_shape(kind, Pt(x), Pt(y), Pt(w), Pt(h))
    s.name = n
    style(s, c, stroke, weight)
    try:
        s.adjustments[0] = 0.1
    except Exception:
        pass
    return s


def rect(parent, x, y, w, h, c, n="色块"):
    return block(parent, x, y, w, h, c, SH.RECTANGLE, n)


def run(q, t, sz, c=INK, bold=False, latin="Arial", ea=FONT):
    r = q.add_run()
    r.text = t
    r.font.name = latin
    r.font.size = Pt(sz)
    r.font.bold = bold
    r.font.color.rgb = color(c)
    pr = r._r.get_or_add_rPr()
    pr.set("lang", "zh-CN")
    pr.set("altLang", "en-US")
    pr.append(xml("a:ea", typeface=ea))
    pr.append(xml("a:cs", typeface=latin))
    return r


def para(q, parts, size, fc, bold, al, after=0):
    q.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[al]
    q.space_before = Pt(0)
    q.space_after = Pt(after)
    q.line_spacing = 1.0
    pp = q._p.get_or_add_pPr()
    pp.append(xml("a:buNone"))
    if isinstance(parts, str):
        parts = [parts]
    for el in parts:
        if isinstance(el, str):
            run(q, el, size, fc, bold)
        else:
            t, c, *rest = el
            run(q, t, rest[1] if len(rest) > 1 else size, c, rest[0] if rest else bold)


def frame(tf, lines, sz, c, bold, al, space=0, wrap=True, anchor=MSO_ANCHOR.MIDDLE):
    tf.clear()
    tf.word_wrap = wrap
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_bottom = tf.margin_top = Pt(0)
    tf.margin_left = tf.margin_right = Pt(3)
    if isinstance(lines, str):
        lines = lines.split("\n")
    for i, l in enumerate(lines):
        para(tf.paragraphs[0] if not i else tf.add_paragraph(), l, sz, c, bold, al, space if i < len(lines) - 1 else 0)


def text(parent, x, y, w, h, s, sz=12, c=INK, b=False, al="l", name=None, space=0, wrap=True, anchor="m"):
    t = parent.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    anc = {"m": MSO_ANCHOR.MIDDLE, "t": MSO_ANCHOR.TOP, "b": MSO_ANCHOR.BOTTOM}[anchor]
    frame(t.text_frame, s, sz, c, b, al, space, wrap, anc)
    t.name = name or "文本"
    return t


def label(shape, lines, sz, c, bold=True):
    frame(shape.text_frame, lines, sz, c, bold, "c", 0, True)
    shape.text_frame.margin_left = Pt(3)
    shape.text_frame.margin_right = Pt(3)


def hline(parent, x1, y1, x2, y2, c, weight, n="线"):
    s = parent.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2))
    s.name = n
    s.line.color.rgb = color(c)
    s.line.width = Pt(weight)
    return s


s = p.slides.add_slide(layout)

rect(s, 30, 56, 900, 0.75, "D3D9DE", "页眉分隔")
rect(s, 30, 54.8, 65, 2.9, RED, "页眉红")
rect(s, 30, 493, 900, 0.68, "D8DEE3", "页脚分隔")
logo = s.shapes.add_picture(str(LOGO), Pt(848), Pt(507), width=Pt(82))
logo.name = "华为标志"

text(
    s, 29.5, 8, 910, 40,
    [[("2K 超节点组网：", BLACK, True), ("9 平面，每平面 64 Leaf + 32 Spine", RED, True)]],
    20, BLACK, True, name="页标题",
)
text(s, 28, 502, 32, 25, "01", 13, RED, True, name="页码", wrap=False)
hline(s, 62, 507, 62, 522, "BCC4CC", 0.8, "页码分隔")
text(
    s, 72, 502, 760, 25,
    "3600 GB/s 为单向扇出  |  224G SerDes 有效 200 Gbps/lane  |  200T 级按 204.8 Tbps = 1024 lane",
    10, MUTE, name="页脚说明", wrap=False,
)

# bandwidth strip
card = block(s, 30, 66, 150, 52, NAVY, n="单卡")
label(card, "单卡单向\n3600 GB/s\n144 lane", 12, W, True)

gpu = block(s, 192, 66, 168, 52, TEAL_BG, n="卡间", stroke=TEAL, weight=1.1)
label(gpu, "卡间 7/8\n3150 GB/s\n126 lane", 12, TEAL, True)

mem = block(s, 372, 66, 168, 52, AMBER_BG, n="内存", stroke=AMBER, weight=1.1)
label(mem, "L1.5  1/8\n450 GB/s\n18 lane", 12, AMBER, True)

plane = block(s, 552, 66, 378, 52, W, n="平面切分", stroke=TEAL, weight=1.1)
label(plane, "9 个独立平面，平面之间不交叉\n每平面每卡 16 lane = 卡间 14 + L1.5  2", 12, NAVY, True)

# ----- one plane fat tree -----
text(s, 30, 126, 520, 16, "一个平面的两层无收敛组网（其余 8 个平面相同）", 11, MUTE, True, name="分区·组网")

# mesh lines first, so switch boxes cover the line ends
spine_xs = [70, 175, 280, 385]
leaf_xs = [70, 175, 280, 385]
for lx in leaf_xs:
    for sx in spine_xs:
        hline(s, lx + 44, 250, sx + 44, 184, "C5CED6", 0.8, "leaf-spine")

# spines
for i, x in enumerate(spine_xs):
    name = f"Spine {i+1}" if i < 3 else "Spine 32"
    sp = block(s, x, 148, 88, 36, NAVY, n=name)
    label(sp, name, 11, W, True)
text(s, 478, 148, 70, 36, "……", 16, NAVY, True, "c", name="spine省略")
text(s, 560, 146, 370, 40, "Spine 层：32 台\n每台 1024 lane，全部下联 Leaf", 12, NAVY, True, name="spine说明")

# leaves
for i, x in enumerate(leaf_xs):
    name = f"Leaf {i+1}" if i < 3 else "Leaf 64"
    lf = block(s, x, 250, 88, 40, W, n=name, stroke=NAVY, weight=1.15)
    label(lf, name + "\n512 / 512", 10, NAVY, True)
text(s, 478, 250, 70, 40, "……", 16, NAVY, True, "c", name="leaf省略")
text(s, 560, 248, 370, 44, "Leaf 层：64 台\n每台下挂 32 卡，下行 512、上行 512", 12, NAVY, True, name="leaf说明")
text(s, 560, 292, 370, 16, "Leaf 与 Spine 全连接，每对 16 lane", 11, MUTE, False, name="全连接说明")

# Leaf 1 shows its 32 cards. Every leaf also drops 2 lanes per card into L1.5.
hline(s, 114, 290, 114, 336, TEAL, 1.4, "leaf到卡")
cards = block(s, 40, 336, 270, 52, TEAL_BG, n="卡组", stroke=TEAL, weight=1.1)
label(cards, "每台 Leaf 下挂 32 张卡\n每卡本平面 14 lane 卡间 + 2 lane 到 L1.5", 11, TEAL, True)

for x in (130, 235, 340, 445):
    hline(s, x, 290, x, 312, AMBER, 1.2, "leaf到池总线")
hline(s, 130, 312, 465, 312, AMBER, 1.3, "L1.5总线")
hline(s, 465, 312, 465, 336, AMBER, 1.3, "总线到池")
pool = block(s, 330, 336, 260, 52, AMBER_BG, n="L1.5", stroke=AMBER, weight=1.1)
label(pool, "L1.5 内存池挂在每台 Leaf\n每平面 4096 lane，与卡侧 1:1", 12, AMBER, True)

# side totals
tot = block(s, 610, 336, 320, 52, "FDF1F1", n="合计", stroke=RED, weight=1.1)
label(tot, "全网 9 × (64 + 32) = 864 台\nLeaf 576 台，Spine 288 台", 13, RED, True)

# bottom facts
facts = [
    (30, "单卡接入", "每平面 16 lane\n9 平面共 144 lane"),
    (255, "Leaf 下行构成", "32 卡 × 14 lane 卡间\n+ 32 × 2 lane 给 L1.5"),
    (490, "无收敛", "Leaf 上行 lane 数\n等于下行 lane 数"),
    (715, "L1.5 总带宽", "2048 × 450 GB/s\n= 7373 Tbps 单向"),
]
for x, title, body in facts:
    box = block(s, x, 400, 215, 58, GREY, n=title, stroke=LINE, weight=0.8)
    text(s, x + 8, 402, 200, 16, title, 11, RED, True, name=title + "题")
    text(s, x + 8, 418, 200, 36, body, 11, INK, False, name=title + "文", anchor="t")

p.save(DECK)
ART.mkdir(parents=True, exist_ok=True)
shutil.copy(DECK, ART / f"{STEM}.pptx")
print(DECK)
