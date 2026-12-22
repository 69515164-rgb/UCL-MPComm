#!/usr/bin/env python3
"""One-page Huawei-style schematic: credit rule over strict-priority queues."""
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
STEM = "qos-credit-schematic"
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
p.core_properties.title = "访存带宽 8:2：信用高的一方拿高优先级"
p.core_properties.subject = "严格优先级队列上的信用记账示意图"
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
    # tighter corner
    try:
        s.adjustments[0] = 0.08
    except Exception:
        pass
    return s


def rect(parent, x, y, w, h, c, n="色块", stroke=None, weight=0.8):
    return block(parent, x, y, w, h, c, SH.RECTANGLE, n, stroke, weight)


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
    tf.margin_left = tf.margin_right = Pt(4)
    if isinstance(lines, str):
        lines = lines.split("\n")
    for i, l in enumerate(lines):
        para(tf.paragraphs[0] if not i else tf.add_paragraph(), l, sz, c, bold, al, space if i < len(lines) - 1 else 0)


def text(parent, x, y, w, h, s, sz=13, c=INK, b=False, al="l", name=None, space=0, wrap=True, anchor="m"):
    t = parent.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    anc = {"m": MSO_ANCHOR.MIDDLE, "t": MSO_ANCHOR.TOP, "b": MSO_ANCHOR.BOTTOM}[anchor]
    frame(t.text_frame, s, sz, c, b, al, space, wrap, anc)
    t.name = name or "文本"
    return t


def label_shape(shape, lines, sz, c, bold=True, al="c"):
    frame(shape.text_frame, lines, sz, c, bold, al, 1, True)
    shape.text_frame.margin_left = Pt(6)
    shape.text_frame.margin_right = Pt(6)


def hline(parent, x1, y1, x2, y2, c, weight, n="线"):
    s = parent.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2))
    s.name = n
    s.line.color.rgb = color(c)
    s.line.width = Pt(weight)
    return s


def arrow_right(parent, x, y, w, h, c, n="箭头"):
    s = parent.shapes.add_shape(SH.RIGHT_ARROW, Pt(x), Pt(y), Pt(w), Pt(h))
    s.name = n
    return style(s, c)


def arrow_down(parent, x, y, w, h, c, n="下箭头"):
    s = parent.shapes.add_shape(SH.DOWN_ARROW, Pt(x), Pt(y), Pt(w), Pt(h))
    s.name = n
    return style(s, c)


def arrow_left(parent, x, y, w, h, c, n="左箭头"):
    s = parent.shapes.add_shape(SH.LEFT_ARROW, Pt(x), Pt(y), Pt(w), Pt(h))
    s.name = n
    return style(s, c)


s = p.slides.add_slide(layout)

# header / footer
rect(s, 30, 61, 900, 0.75, "D3D9DE", "页眉分隔")
rect(s, 30, 59.8, 65, 2.9, RED, "页眉红")
rect(s, 30, 493, 900, 0.68, "D8DEE3", "页脚分隔")
logo = s.shapes.add_picture(str(LOGO), Pt(848), Pt(507), width=Pt(82))
logo.name = "华为标志"

text(
    s, 29.5, 10, 900, 42,
    [[("访存带宽 8:2：", BLACK, True), ("信用高的一方拿高优先级", RED, True)]],
    20.5, BLACK, True, name="页标题",
)
text(s, 28, 502, 32, 25, "01", 13, RED, True, name="页码", wrap=False)
hline(s, 62, 507, 62, 522, "BCC4CC", 0.8, "页码分隔")
text(
    s, 72, 502, 750, 25,
    "硬件仍是 8 队列严格优先级  |  软件每 2 μs 只改一件事：下一周期谁的 QoS 更高",
    10, MUTE, name="页脚说明", wrap=False,
)

# ----- hardware path -----
text(s, 30, 70, 220, 18, "数据通路", 11, MUTE, True, name="分区·数据通路")

src_c = block(s, 30, 96, 108, 46, TEAL_BG, n="计算访存", stroke=TEAL, weight=1.1)
label_shape(src_c, "计算访存", 13, TEAL, True)
src_m = block(s, 30, 168, 108, 46, AMBER_BG, n="通信访存", stroke=AMBER, weight=1.1)
label_shape(src_m, "通信访存", 13, AMBER, True)

arrow_right(s, 144, 110, 28, 16, TEAL, "计算入队")
arrow_right(s, 144, 182, 28, 16, AMBER, "通信入队")

q_c = block(s, 178, 92, 128, 54, W, n="计算队列", stroke=TEAL, weight=1.25)
label_shape(q_c, "队列 6\n计算", 13, TEAL, True)
q_m = block(s, 178, 164, 128, 54, W, n="通信队列", stroke=AMBER, weight=1.25)
label_shape(q_m, "队列 4\n通信", 13, AMBER, True)

# merge lines into SP
hline(s, 306, 119, 338, 119, TEAL, 1.4, "计算到调度")
hline(s, 338, 119, 338, 155, NAVY, 1.4, "汇合上")
hline(s, 306, 191, 338, 191, AMBER, 1.4, "通信到调度")
hline(s, 338, 191, 338, 155, NAVY, 1.4, "汇合下")
arrow_right(s, 338, 147, 26, 16, NAVY, "进入调度")

sp = block(s, 368, 108, 168, 94, NAVY, n="严格优先级", stroke=NAVY, weight=1.0)
label_shape(sp, "严格优先级\n高的先走\n空了再走另一方", 13, W, True)

arrow_right(s, 542, 147, 28, 16, NAVY, "出队")

mem = block(s, 576, 118, 132, 74, W, n="内存带宽", stroke=NAVY, weight=1.25)
label_shape(mem, "内存带宽\n每 2 μs 采样", 13, NAVY, True)

# side note
note = block(s, 724, 96, 206, 118, GREY, n="配置要点", stroke=LINE, weight=0.8)
text(s, 736, 102, 182, 18, "配置", 12, NAVY, True, name="配置标题")
text(
    s, 736, 122, 182, 84,
    "MAX 设为满带宽\nMIN 设为 0\n停用五档 QoS 加减\n只保留信用比较",
    12, INK, False, "l", name="配置要点文字", space=3, anchor="t",
)

# ----- credit loop -----
# feedback from memory down into the rule
arrow_down(s, 628, 196, 16, 22, RED, "采样回授")
text(s, 648, 198, 70, 18, "采样", 11, RED, True, name="采样标签")

rule = block(s, 30, 254, 678, 148, PALE, n="信用规则", stroke=RED, weight=1.15)
text(s, 44, 260, 420, 22, "每 2 μs：用实际带宽更新信用", 13, RED, True, name="规则标题")

# two formula cards
fc = block(s, 44, 288, 318, 48, W, n="计算信用公式", stroke=TEAL, weight=1.0)
label_shape(fc, "计算信用  +=  0.8 × 总带宽  −  计算带宽", 12, TEAL, True)
fm = block(s, 372, 288, 318, 48, W, n="通信信用公式", stroke=AMBER, weight=1.0)
label_shape(fm, "通信信用  +=  0.2 × 总带宽  −  通信带宽", 12, AMBER, True)

text(
    s, 44, 342, 646, 50,
    "下一周期：信用更高的一方 QoS 更高，信用相等时计算优先。\n高优先级一方测到带宽为 0，判定为空闲，信用清零，另一方独占。",
    12, INK, False, "l", name="规则补充", space=3, anchor="t",
)

# decision chip
dec = block(s, 724, 254, 206, 148, W, n="优先级判定", stroke=RED, weight=1.15)
text(s, 734, 262, 186, 22, "下一周期", 12, RED, True, "c", name="判定标题")
text(
    s, 734, 286, 186, 104,
    "通信信用更高\n→ 通信拿高优先级\n\n否则\n→ 计算拿高优先级",
    13, INK, True, "c", name="判定文字", space=1,
)

# return path stays below the data arrows, then rises into both queues
hline(s, 242, 242, 700, 242, RED, 1.25, "改QoS回线")
up = s.shapes.add_shape(SH.UP_ARROW, Pt(234), Pt(222), Pt(16), Pt(20))
up.name = "改QoS上箭头"
style(up, RED)
text(s, 400, 224, 220, 16, "下一周期改两路 QoS", 11, RED, True, "c", name="改QoS标签")

# ----- example strip -----
text(s, 30, 412, 200, 18, "双方打满时的前两拍", 11, MUTE, True, name="分区·例子")

# step cards
def step(x, title, body, accent):
    card = block(s, x, 432, 292, 52, W, n=title, stroke=accent, weight=1.0)
    text(s, x + 8, 434, 276, 16, title, 11, accent, True, name=title + "标题")
    text(s, x + 8, 450, 276, 30, body, 11, INK, False, name=title + "内容", anchor="t")
    return card

step(30, "第 1 拍  计算优先", "计算 10，通信 0。计算信用 −2，通信信用 +2。", TEAL)
step(334, "第 2 拍  通信优先", "通信信用更高。通信拿到这一拍，信用回到落后。", AMBER)
step(638, "长窗口结果", "信用自己走出约 8 拍计算、2 拍通信，比例 8:2。", RED)

# conclusion bar sits above footer; the example cards already occupy 432-484.
# Footer starts at 493. Cards end at 484. Tight but ok if text fits.

p.save(DECK)
ART.mkdir(parents=True, exist_ok=True)
shutil.copy(DECK, ART / f"{STEM}.pptx")
print(DECK)
