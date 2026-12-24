#!/usr/bin/env python3
"""One-page Huawei-style plan: 2K supernode, 9 planes, L1.5 pool."""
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
GREY, PALE = "F3F5F7", "FDF1F1"
TEAL, TEAL_BG = "007D82", "E5F4F4"
AMBER, AMBER_BG = "8A5A00", "FBF3E4"
LINE = "C5CED6"
FONT = "Microsoft YaHei"

p = Presentation()
p.slide_width = Pt(960)
p.slide_height = Pt(540)
p.core_properties.title = "2K 超节点：9 平面两层无收敛组网"
p.core_properties.subject = "2048 卡、3600 GB/s 扇出、L1.5 内存池 1/8 带宽"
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
        s.adjustments[0] = 0.08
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
    tf.margin_bottom = tf.margin_top = Pt(1)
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
    shape.text_frame.margin_left = Pt(4)
    shape.text_frame.margin_right = Pt(4)


def hline(parent, x1, y1, x2, y2, c, weight, n="线"):
    s = parent.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2))
    s.name = n
    s.line.color.rgb = color(c)
    s.line.width = Pt(weight)
    return s


s = p.slides.add_slide(layout)

rect(s, 30, 58, 900, 0.75, "D3D9DE", "页眉分隔")
rect(s, 30, 56.8, 65, 2.9, RED, "页眉红")
rect(s, 30, 493, 900, 0.68, "D8DEE3", "页脚分隔")
logo = s.shapes.add_picture(str(LOGO), Pt(848), Pt(507), width=Pt(82))
logo.name = "华为标志"

text(
    s, 29.5, 8, 910, 42,
    [[("2K 超节点用 9 个平面，", BLACK, True), ("每平面 32 台 Leaf + 16 台 Spine", RED, True)]],
    20, BLACK, True, name="页标题",
)
text(s, 28, 502, 32, 25, "01", 13, RED, True, name="页码", wrap=False)
hline(s, 62, 507, 62, 522, "BCC4CC", 0.8, "页码分隔")
text(
    s, 72, 502, 760, 25,
    "200T 级按 204.8 Tbps 计：1024 × 200G lane  |  3600 GB/s 按双向扇出  |  224G SerDes 有效 200 Gbps/lane",
    10, MUTE, name="页脚说明", wrap=False,
)

# ----- bandwidth split -----
text(s, 30, 66, 300, 16, "单卡扇出怎么切", 11, MUTE, True, name="分区·扇出")

card = block(s, 30, 86, 168, 78, NAVY, n="单卡", stroke=NAVY)
label(card, "单卡\n3600 GB/s 双向\n= 72 × 200G lane", 12, W, True)

gpu = block(s, 214, 86, 200, 36, TEAL_BG, n="卡间带宽", stroke=TEAL, weight=1.1)
label(gpu, "卡间 7/8    3150 GB/s    63 lane", 11, TEAL, True)
mem = block(s, 214, 128, 200, 36, AMBER_BG, n="内存带宽", stroke=AMBER, weight=1.1)
label(mem, "L1.5  1/8    450 GB/s    9 lane", 11, AMBER, True)

# 9 plane chips
text(s, 430, 66, 500, 16, "9 个独立平面，平面之间不交叉", 11, MUTE, True, name="分区·平面")
for i in range(9):
    x = 430 + i * 55
    chip = block(s, x, 88, 50, 72, W, n=f"平面{i+1}", stroke=TEAL if i < 8 else AMBER, weight=1.0)
    label(chip, f"P{i+1}\n8 lane\n7+1", 10, NAVY, True)

text(
    s, 430, 162, 500, 18,
    "每平面每卡 8 lane：7 lane 走卡间，1 lane 走 L1.5",
    11, INK, False, name="平面说明",
)

# ----- one plane -----
text(s, 30, 188, 420, 16, "一个平面内部：两层、上下行 1:1", 11, MUTE, True, name="分区·平面内部")

# endpoints: cards and L1.5 both attach to Leaf; Spine only joins Leafs
ep = block(s, 30, 206, 156, 44, TEAL_BG, n="本平面接入", stroke=TEAL, weight=1.1)
label(ep, "2048 卡\n每卡每平面 8 lane", 12, TEAL, True)

pool = block(s, 30, 254, 156, 32, AMBER_BG, n="L1.5池", stroke=AMBER, weight=1.1)
label(pool, "L1.5 每平面 2048 lane", 11, AMBER, True)

leaf = block(s, 250, 214, 196, 64, W, n="Leaf", stroke=NAVY, weight=1.2)
label(leaf, "Leaf × 32\n64 卡 + 64 条池侧 lane\n下行 512 / 上行 512", 12, NAVY, True)

spine = block(s, 516, 214, 180, 64, NAVY, n="Spine", stroke=NAVY)
label(spine, "Spine × 16\n每台 1024 lane\n全部朝向 Leaf", 12, W, True)

note = block(s, 716, 214, 214, 64, GREY, n="无收敛说明", stroke=LINE, weight=0.8)
text(
    s, 724, 218, 198, 56,
    "无收敛：Leaf 下行 = 上行\n池侧带宽 = 卡侧 1/8\n全集群池侧 3686 Tbps 单向",
    11, INK, False, "l", name="无收敛文字", space=1, anchor="t",
)

hline(s, 186, 228, 250, 228, TEAL, 1.5, "卡到Leaf")
hline(s, 186, 270, 222, 270, AMBER, 1.5, "池到Leaf横")
hline(s, 222, 270, 222, 258, AMBER, 1.5, "池到Leaf竖")
hline(s, 222, 258, 250, 258, AMBER, 1.5, "池进Leaf")
hline(s, 446, 246, 516, 246, NAVY, 1.5, "Leaf到Spine")

text(s, 188, 212, 58, 14, "8 lane", 9, TEAL, True, "c", name="卡侧lane")
text(s, 450, 230, 62, 14, "32 lane", 9, NAVY, True, "c", name="上联lane")

# ----- count table as cards -----
text(s, 30, 294, 400, 16, "交换机和平面数量", 11, MUTE, True, name="分区·数量")

headers = [
    (30, "项目"),
    (250, "每平面"),
    (430, "9 平面合计"),
    (640, "算法"),
]
for x, htxt in headers:
    text(s, x, 310, 180, 16, htxt, 11, MUTE, True, name="表头" + htxt)

rows = [
    ("平面数", "—", "9", "72 lane / 每平面 8 lane"),
    ("Leaf", "32", "288", "2048 / 64 卡"),
    ("Spine", "16", "144", "上行 16384 lane / 1024"),
    ("交换机", "48", "432", "Leaf + Spine，平面独立"),
    ("Leaf–Spine 链路", "每对 32 lane", "满网格", "32 × 32 = 1024，Spine 用满"),
]
for i, (a, b, c, d) in enumerate(rows):
    y = 328 + i * 27
    bg = GREY if i % 2 == 0 else W
    rect(s, 30, y, 900, 27, bg, f"行{i}")
    text(s, 36, y, 200, 27, a, 12, NAVY, True, name=f"行{i}a")
    text(s, 250, y, 160, 27, b, 12, INK, True, name=f"行{i}b")
    text(s, 430, y, 180, 27, c, 12, RED, True, name=f"行{i}c")
    text(s, 640, y, 280, 27, d, 11, INK, False, name=f"行{i}d")

# conclusion
rect(s, 30, 466, 900, 22, "F9EFF0", "结论底")
text(
    s, 36, 466, 888, 22,
    "结论：卡间与 L1.5 共用 9 平面；全网 432 台 200T 级交换机。L1.5 占每卡扇出的 1/8，池侧按同样带宽无收敛接入。",
    11, BLACK, True, name="结论",
)

p.save(DECK)
ART.mkdir(parents=True, exist_ok=True)
shutil.copy(DECK, ART / f"{STEM}.pptx")
print(DECK)
