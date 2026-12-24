#!/usr/bin/env python3
"""2K supernode topology: 16 card lanes per plane TOR, L1.5 on switch ports."""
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
p.core_properties.title = "2K 超节点组网图：每卡每平面 16 lane 全部接入 TOR"
p.core_properties.subject = "卡侧不给 L1.5 留端口，L1.5 接到平面 TOR"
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
    [[("每卡每平面 16 lane 全部进 TOR，", BLACK, True), ("L1.5 不占卡侧端口", RED, True)]],
    20, BLACK, True, name="页标题",
)
text(s, 28, 502, 32, 25, "01", 13, RED, True, name="页码", wrap=False)
hline(s, 62, 507, 62, 522, "BCC4CC", 0.8, "页码分隔")
text(
    s, 72, 502, 760, 25,
    "单向 3600 GB/s = 144 lane  |  9 平面 × 16 lane  |  200T 级按 204.8 Tbps = 1024 lane",
    10, MUTE, name="页脚说明", wrap=False,
)

# bandwidth strip
items = [
    (30, 150, NAVY, W, None, "单卡单向\n3600 GB/s\n144 lane"),
    (192, 175, TEAL_BG, TEAL, TEAL, "9 个平面\n每平面 16 lane\n全部接入 TOR"),
    (379, 175, AMBER_BG, AMBER, AMBER, "L1.5 带宽 1/8\n450 GB/s = 18 lane\n不从卡侧出端口"),
    (566, 364, W, NAVY, TEAL, "L1.5 接到平面 TOR 的独立端口\n每平面池侧 2048 × 2 = 4096 lane"),
]
for x, w, fill, fg, stroke, body in items:
    b = block(s, x, 66, w, 56, fill, n=body[:8], stroke=stroke, weight=1.1)
    label(b, body, 12, fg, True)

# one plane
text(s, 30, 132, 620, 16, "一个平面：两层无收敛。卡和 L1.5 都挂在 TOR，再上联同一组 Spine", 11, MUTE, True, name="分区")

spine_xs = [48, 148, 248, 348]
tor_xs = [48, 148, 248, 348]
for tx in tor_xs:
    for sx in spine_xs:
        hline(s, tx + 42, 214, sx + 42, 184, "C5CED6", 0.75, "tor-spine")

for i, x in enumerate(spine_xs):
    name = f"Spine {i+1}" if i < 3 else "Spine 36"
    sp = block(s, x, 150, 84, 34, NAVY, n=name)
    label(sp, name, 11, W, True)
text(s, 440, 150, 36, 34, "…", 16, NAVY, True, "c", name="spine省略")
text(s, 500, 146, 430, 42, "Spine 36 台\n每台 1024 lane，下联本平面全部 TOR", 12, NAVY, True, name="spine说明")

for i, x in enumerate(tor_xs):
    name = f"TOR {i+1}" if i < 3 else "TOR 64"
    tor = block(s, x, 214, 84, 40, W, n=name, stroke=NAVY, weight=1.15)
    label(tor, name + "\n卡侧 TOR", 10, NAVY, True)
text(s, 440, 214, 36, 40, "…", 16, NAVY, True, "c", name="tor省略")

# pool TOR uplinks to the same spine layer
for sx in spine_xs:
    hline(s, 550, 214, sx + 42, 184, "E2C48A", 0.8, "池tor-spine")

# pool TOR
ptor = block(s, 500, 214, 100, 40, AMBER_BG, n="池TOR", stroke=AMBER, weight=1.15)
label(ptor, "池侧 TOR\n× 8", 11, AMBER, True)
text(s, 612, 210, 318, 48, "本平面 TOR 共 72 台\n64 台接卡，8 台接 L1.5", 12, NAVY, True, name="tor说明")

# card attachment
hline(s, 90, 254, 90, 286, TEAL, 1.4, "tor到卡")
cards = block(s, 30, 286, 300, 58, TEAL_BG, n="卡", stroke=TEAL, weight=1.1)
label(cards, "每台卡侧 TOR 下挂 32 张卡\n每卡 16 lane 全部进入这台 TOR", 12, TEAL, True)

# pool attachment
hline(s, 550, 254, 550, 286, AMBER, 1.4, "tor到池")
pool = block(s, 350, 286, 280, 58, AMBER_BG, n="池", stroke=AMBER, weight=1.1)
label(pool, "L1.5 只接池侧 TOR\n每平面 4096 lane，卡上没有 L1.5 端口", 12, AMBER, True)

tot = block(s, 650, 286, 280, 58, "FDF1F1", n="合计", stroke=RED, weight=1.1)
label(tot, "全网 9 × (72 + 36) = 972 台\nTOR 648，Spine 324", 13, RED, True)

# facts
facts = [
    (30, "卡侧接入", "每卡 9 × 16 = 144 lane\n16 lane 全部给平面 TOR"),
    (255, "L1.5 带宽", "每卡 18 lane，合到 9 平面\n每平面折合 2 lane"),
    (490, "无收敛", "TOR 下行 512、上行 512\n池侧端口另计，不挤占卡端口"),
    (715, "平面合计", "下行 32768 + 4096 lane\nTOR 72 台，Spine 36 台"),
]
for x, title, body in facts:
    block(s, x, 358, 215, 62, GREY, n=title, stroke=LINE, weight=0.8)
    text(s, x + 8, 360, 200, 16, title, 11, RED, True, name=title + "题")
    text(s, x + 8, 376, 200, 40, body, 11, INK, False, name=title + "文", anchor="t")

text(
    s, 30, 428, 900, 28,
    "TOR 上行 512 lane 分到 36 台 Spine，每对 14 lane，余下 8 lane 再分给其中 8 对。卡访问 L1.5 时，流量经卡侧 TOR、Spine，再进入池侧 TOR。",
    11, INK, False, name="条带说明",
)
rect(s, 30, 460, 900, 26, "F9EFF0", "结论底")
text(
    s, 38, 460, 884, 26,
    "结论：9 平面，每卡每平面 16 lane 全部接 TOR。L1.5 用交换机端口接入，每平面另加 8 台池侧 TOR。全网 972 台。",
    12, BLACK, True, name="结论",
)

p.save(DECK)
ART.mkdir(parents=True, exist_ok=True)
shutil.copy(DECK, ART / f"{STEM}.pptx")
print(DECK)
