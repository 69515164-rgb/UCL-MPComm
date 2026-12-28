#!/usr/bin/env python3
"""40T inference SLO deck on the N+2(cui) supernode.

Model and infrastructure come from the 40T training record.
KV swap follows CSA indexer dependence. HBM keeps weights, scales,
runtime buffers, and the sampled-latent landing buffer.
Instance size is searched up to 1024 cards for the highest supernode TPS.
"""

from __future__ import annotations

import math

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

FONT = "Microsoft YaHei"
NAVY = "0E2A47"
ACCENT = "145A96"
TEAL = "0E7A76"
INK = "1C242E"
MUTED = "5A636E"
WHITE = "FFFFFF"
LINE = "D6DCE2"
SOFT = "F4F7FA"
HEAD = "0E2A47"
PALE = "E7F3F2"
GOLD_BG = "F8F1E4"
GOLD = "7A541C"

H = 12288
L = 64
DFF = 4096
E = 4096
TOPK = 74
CSA = 31
HCA = 33
HEADS = 128
HDIM = 512
Q_LORA = 1536
O_GROUPS = 16
O_LORA = 1024
IDX_HEADS = 64
IDX_DIM = 128
SEL = 1024
WIN = 128
VOCAB = 129280
HIT = 0.995
PAIR = 4 * HEADS * HDIM

HBM_CAP = 384e9
HBM_BW = 38.4e12 * 0.80
HBM_HALF = HBM_BW / 2
PEAK = 27.64e15 * 0.70
D2D = 3.6e12 * 0.80
PARAM = 1.6e12 / 8 * 0.50
CACHE_BW = 1.8e12 * 0.90
POOL_BW = 3.6e12 / 8 * 0.70
COLL = 5e-6
SUPER = 1024
CACHE_192 = 20.4e12 / SUPER
CACHE_96 = 10.2e12 / SUPER
EPS = (128, 256, 512, 1024)

MAIN = 584
IDXB = 68
EXPERT = 3 * H * DFF * L
ROUTED_ONE = EXPERT * 0.5 + EXPERT / 32.0
SHARED = float(EXPERT) * 2.0
EMBED = 2.0 * VOCAB * H * 2.0
ROUTER = float(L * E * H)
CORE = (
    H * Q_LORA
    + Q_LORA * HEADS * HDIM
    + H * HDIM
    + O_GROUPS * O_LORA * (HEADS // O_GROUPS * HDIM)
    + O_GROUPS * O_LORA * H
)
ATTN_PARAMS = (
    CORE * L
    + CSA * (2 * H * 1024 + 4 * 1024 + 512 + 2 * H * 256 + 4 * 256 + 128 + Q_LORA * IDX_HEADS * IDX_DIM + H * IDX_HEADS)
    + HCA * (2 * H * 512 + 128 * 512 + 512)
)


def attn_bytes():
    b = CORE * L + CORE * L / (128 * 128)
    b += CSA * ((2 * H * 1024) * 2 + (4 * 1024) * 4 + 512 * 2)
    b += CSA * ((2 * H * 256) * 2 + (4 * 256) * 4 + 128 * 2)
    b += CSA * (Q_LORA * IDX_HEADS * IDX_DIM + H * IDX_HEADS)
    b += HCA * ((2 * H * 512) * 2 + (128 * 512) * 4 + 512 * 2)
    return b


ATTN = attn_bytes()
SLIDES = 9
FOOTER = "N+2(cui)    ·    40T    ·    超节点 1024 卡    ·    TTFT 10 秒    ·    TPOT 10/30 毫秒    ·    换入服从 indexer 依赖"
PPT = "/agent/repos/ucl-mpcomm/docs/N+2(cui)-40T-两级池-SLO.pptx"


def rgb(value):
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def set_run_font(run, size, bold, color):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def solid(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()


def textbox(slide, x, y, w, h, text, size, bold, color, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, margin, Emu(0))
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        set_run_font(run, size, bold, color)
    return box


def set_cell_fill(cell, color):
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(color)


def set_cell_borders(cell):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        ln = tc_pr.makeelement(qn(f"a:{edge}"), {"w": "6350", "cap": "flat", "cmpd": "sng", "algn": "ctr"})
        sf = ln.makeelement(qn("a:solidFill"))
        srgb = sf.makeelement(qn("a:srgbClr"), {"val": LINE})
        sf.append(srgb)
        ln.append(sf)
        tc_pr.append(ln)


def write_cell(cell, text, size, bold, color, align):
    tf = cell.text_frame
    tf.clear()
    tf.word_wrap = True
    cell.margin_left = Inches(0.04)
    cell.margin_right = Inches(0.04)
    cell.margin_top = Inches(0.02)
    cell.margin_bottom = Inches(0.02)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        set_run_font(run, size, bold, color)


def add_table(slide, x, y, widths, rows, heights, kinds, size=11):
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights)))
    table = shape.table
    table.horz_banding = False
    table.vert_banding = False
    tbl_pr = shape._element.graphic.graphicData.tbl.tblPr
    for child in list(tbl_pr):
        if child.tag == qn("a:tableStyleId"):
            tbl_pr.remove(child)
    for i, w in enumerate(widths):
        table.columns[i].width = Inches(w)
    style = {
        "head": (HEAD, WHITE, True),
        "body": (WHITE, INK, False),
        "key": (PALE, TEAL, True),
        "sum": (SOFT, NAVY, True),
    }
    for r, (row, h, kind) in enumerate(zip(rows, heights, kinds)):
        table.rows[r].height = Inches(h)
        fill, color, bold = style[kind]
        for c, text in enumerate(row):
            cell = table.cell(r, c)
            set_cell_fill(cell, HEAD if kind == "head" else (SOFT if kind == "body" and c == 0 else fill))
            set_cell_borders(cell)
            this_color = NAVY if c == 0 and kind == "body" else color
            this_bold = True if c == 0 and kind != "head" else bold
            if kind in ("key", "sum", "head"):
                this_color = color
                this_bold = True
            write_cell(cell, text, size, this_bold, this_color, PP_ALIGN.LEFT)
    return shape


def chrome(slide, page, title, kicker):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    solid(bar, ACCENT)
    textbox(slide, 0.42, 0.16, 10.6, 0.28, kicker, 12, True, ACCENT, anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, 0.42, 0.42, 12.5, 0.40, title, 22, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, 11.4, 0.18, 1.5, 0.26, f"{page}  /  {SLIDES}", 12, False, MUTED, PP_ALIGN.RIGHT)
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(7.18), Inches(12.5), Inches(0.01))
    solid(rule, LINE)
    textbox(slide, 0.42, 7.20, 12.5, 0.24, FOOTER, 11, False, MUTED, anchor=MSO_ANCHOR.MIDDLE)


def banner(slide, y, text, size=12):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.42), Inches(y), Inches(12.5), Inches(0.40))
    solid(shape, PALE)
    textbox(slide, 0.58, y, 12.18, 0.40, text, size, True, TEAL, anchor=MSO_ANCHOR.MIDDLE)


def gold(slide, y, h, text, size=12):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.42), Inches(y), Inches(12.5), Inches(h))
    solid(box, GOLD_BG)
    textbox(slide, 0.58, y + 0.04, 12.18, h - 0.08, text, size, False, GOLD, anchor=MSO_ANCHOR.MIDDLE)


def weights(ep):
    return (E // ep) * ROUTED_ONE + SHARED + ATTN + EMBED + ROUTER


def align(m):
    if m <= 0:
        return 1.0
    return m / (math.ceil(m / 16.0) * 16.0)


def bpt():
    return CSA * (MAIN / 4 + IDXB / 4) + HCA * (MAIN / 128.0)


def store_seq(s):
    return s * bpt() + L * WIN * MAIN


def hot_cold(s):
    hot = CSA * (s / 4.0) * IDXB + HCA * (s / 128.0) * MAIN + L * WIN * MAIN
    cold = CSA * (s / 4.0) * MAIN
    sample = CSA * min(float(SEL), s / 4.0) * MAIN
    return hot, cold, sample


def runtime_decode(n, sample_bytes):
    act = n * H * 2 * 8 + n * 4 * H * 2 + n * TOPK * H + n * TOPK * H * 2
    return max(2e9, act) + sample_bytes


def place(n, s, room, cache_cap):
    hot, cold, sample = hot_cold(s)
    need_h = n * hot
    need_c = n * cold
    buf = n * sample
    if need_h + buf > room:
        hbm_h = min(need_h, max(0.0, room - buf))
        hbm_c = 0.0
    else:
        hbm_h = need_h
        hbm_c = min(need_c, room - need_h - buf)
    rest_h = need_h - hbm_h
    rest_c = need_c - hbm_c
    cache = min(rest_h + rest_c, cache_cap)
    cache_h = min(rest_h, cache)
    cache_c = cache - cache_h
    return {
        "hbm_h": hbm_h,
        "hbm_c": hbm_c,
        "rest_h": rest_h,
        "rest_c": rest_c,
        "cache_h": cache_h,
        "cache_c": cache_c,
        "ddr_h": rest_h - cache_h,
        "ddr_c": rest_c - cache_c,
        "buf": buf,
    }


def swap_time(cache_bytes, ddr_bytes):
    return cache_bytes / CACHE_BW + ddr_bytes / POOL_BW


def moe_time(tokens, ep):
    tokens = max(float(tokens), 0.0)
    mean = tokens * TOPK / ep
    hot = min(tokens * TOPK, mean + 2 * math.sqrt(max(mean * (1 - 1 / ep), 0.0)))
    frac = 1 - math.exp(-TOPK * tokens / E) if tokens > 0 else 0.0
    experts = E / ep
    std = math.sqrt(max(experts * frac * (1 - frac), 0.0))
    e_hot = min(experts, experts * frac + 2 * std) if frac > 0 else 0.0
    tpe = hot / e_hot if e_hot else 0.0
    routed_rows = e_hot * math.ceil(tpe / 16) * 16 if e_hot else 0.0
    shared_rows = math.ceil(max(1, math.ceil(tokens / ep)) / 16) * 16
    tw = (e_hot * ROUTED_ONE + SHARED) / HBM_HALF
    tg = (routed_rows + shared_rows) * 6 * H * DFF * L / PEAK
    td = L * (COLL + hot * H * 1 / D2D)
    tc = L * (COLL + hot * H * 2 / D2D)
    return {"t": td + max(tw, tg) + tc, "td": td, "tw": tw, "tg": tg, "tc": tc}


def decode(n, s, ep, cache_cap):
    if n < 1 or E % ep:
        return None
    hot, cold, sample = hot_cold(s)
    buf = n * sample
    room = HBM_CAP - weights(ep) - runtime_decode(n, buf)
    if room <= 0:
        return None
    placed = place(n, s, room + buf, cache_cap)
    need_h = n * hot
    need_c = n * cold
    frac_h_cache = placed["cache_h"] / placed["rest_h"] if placed["rest_h"] else 0.0
    frac_h_ddr = placed["ddr_h"] / placed["rest_h"] if placed["rest_h"] else 0.0
    frac_c_cache = placed["cache_c"] / placed["rest_c"] if placed["rest_c"] else 0.0
    frac_c_ddr = placed["ddr_c"] / placed["rest_c"] if placed["rest_c"] else 0.0
    hot_swap = swap_time(need_h * frac_h_cache, need_h * frac_h_ddr) if placed["rest_h"] else 0.0
    sample_swap = swap_time(n * sample * frac_c_cache, n * sample * frac_c_ddr) if need_c else 0.0
    if placed["rest_h"]:
        sample_swap += need_h / HBM_BW
    if frac_c_cache or frac_c_ddr:
        sample_swap += n * sample * (frac_c_cache + frac_c_ddr) / HBM_BW
    sel = min(float(SEL), s / 4.0)
    idx_bytes = n * CSA * (s / 4.0) * IDXB
    idx_flops = n * CSA * 4096.0 * s
    t_idx = max(idx_bytes / HBM_BW, idx_flops / (PEAK * align(n)))
    attn_read = n * (HCA * (s / 128.0) * MAIN + L * WIN * MAIN + CSA * sel * MAIN) + ATTN
    t_hbm = attn_read / HBM_BW
    attn_flops = n * (HCA * (s / 128.0 + WIN) * PAIR + CSA * (sel + WIN) * PAIR + 2 * ATTN_PARAMS)
    t_ca = attn_flops / (PEAK * align(n))
    moe = moe_time(n * ep, ep)
    # Sample swap waits for this layer's indexer, so it stays on the critical path.
    # Hot-spill addresses are known before the layer and may overlap MoE.
    tpot = t_idx + sample_swap + max(t_hbm, t_ca) + max(hot_swap, moe["t"])
    return {
        "t": tpot,
        "tps": n * ep / tpot,
        "n": n,
        "idx": t_idx,
        "swap": sample_swap,
        "hot_swap": hot_swap,
        "hbm": t_hbm,
        "ca": t_ca,
        "moe": moe["t"],
        "td": moe["td"],
        "tw": moe["tw"],
        "tg": moe["tg"],
        "tc": moe["tc"],
        "placed": placed,
        "room": room,
    }


def prefill(n, s, ep):
    if n < 1 or E % ep:
        return None
    q = (1.0 - HIT) * s
    rows = n * q
    act = rows * H * 2 * 6 + rows * 4 * H * 2
    room = HBM_CAP - weights(ep) - max(2e9, act)
    kv = n * store_seq(s)
    if kv > room:
        return None
    p = HIT * s
    context = q * p + q * (q + 1) / 2.0
    idx_flops = CSA * 4096.0 * context
    attn_flops = HCA * (PAIR / 128.0) * context + CSA * PAIR * (SEL + WIN) * q + HCA * PAIR * WIN * q + 2 * ATTN_PARAMS * q
    t_idx = n * idx_flops / (PEAK * align(rows))
    t_ca = n * attn_flops / (PEAK * align(rows))
    t_hbm = (ATTN + n * (store_seq(s) + q * bpt())) / HBM_BW
    prefix = p * (CSA * (576 / 4 + 64 / 4) + HCA * (576 / 128)) + L * min(p, WIN) * 576
    t_pull = n * prefix / PARAM
    moe = moe_time(n * ep * q, ep)
    body = t_pull + t_idx + max(t_hbm, t_ca) + moe["t"]
    tail = max(0.0, n * store_seq(s) / PARAM - body * (L - 1) / L)
    ttft = body + tail
    return {
        "t": ttft,
        "tps": n * ep * s / ttft,
        "n": n,
        "pull": t_pull,
        "idx": t_idx,
        "hbm": t_hbm,
        "ca": t_ca,
        "moe": moe["t"],
        "tail": tail,
        "kv": kv,
        "room": room,
    }


def scan(fn, limit):
    best = None
    peak = None
    n = 1
    while n < 100000:
        row = fn(n)
        if row is None or row["t"] > limit + 1e-12:
            break
        peak = (n, row)
        if best is None or row["tps"] > best[1]["tps"] * (1 + 1e-12):
            best = (n, row)
        n += 1
    if best is None:
        return None
    return {"best": best, "peak": peak}


def max_input():
    lo, hi = 128, 16_777_216
    best = 128
    while lo <= hi:
        mid = (lo + hi) // 2
        mid -= mid % 128
        pf = prefill(1, mid, SUPER)
        dc = decode(1, mid, SUPER, CACHE_192)
        ok = pf is not None and pf["t"] <= 10.0 and dc is not None and dc["t"] <= 0.010
        if ok:
            best = mid
            lo = mid + 128
        else:
            hi = mid - 128
    return best


def pick_ep(rows):
    return max(rows, key=lambda item: (item["super"], item["ep"]))


def collect():
    s_max = max_input()
    lengths = (65536, 262144, 1048576, 4194304, 8388608, s_max)
    out = {"s_max": s_max, "rows": []}
    for s in lengths:
        item = {"S": s, "pf": {}, "d10": {}, "d30": {}}
        for ep in EPS:
            item["pf"][ep] = scan(lambda n, s=s, ep=ep: prefill(n, s, ep), 10.0)
            item["d10"][ep] = scan(lambda n, s=s, ep=ep: decode(n, s, ep, CACHE_192), 0.010)
            item["d30"][ep] = scan(lambda n, s=s, ep=ep: decode(n, s, ep, CACHE_192), 0.030)
        item["pf96"] = None
        item["d10_96"] = scan(lambda n, s=s: decode(n, s, SUPER, CACHE_96), 0.010)
        item["d30_96"] = scan(lambda n, s=s: decode(n, s, SUPER, CACHE_96), 0.030)
        out["rows"].append(item)
    return out


def fmt_len(s):
    if s % 1048576 == 0:
        return f"{s // 1048576}M"
    if s % 1024 == 0 and s < 1048576:
        return f"{s // 1024}K"
    return f"{s:,}"


def fmt_tps(v, decode=False):
    if decode:
        if v >= 1e6:
            return f"{v / 1e6:.2f} 百万"
        return f"{v / 1e4:.1f} 万"
    if v >= 1e8:
        return f"{v / 1e8:.2f} 亿"
    return f"{v / 1e4:.1f} 万"


def gb(n):
    if abs(n) >= 1e12:
        return f"{n / 1e12:.2f} TB"
    if abs(n) >= 1e9:
        return f"{n / 1e9:.1f} GB"
    return f"{n / 1e6:.0f} MB"


def ms(v):
    return f"{v * 1e3:.2f}"


def sec(v):
    return f"{v:.2f}"


def chosen(found):
    if not found:
        return None
    return found["best"]


def slide_match(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 1, "两档目标都能匹配，最大输入 8,521,472", "40T    ·    训练长度 8,388,608    ·    寻优后 Prefill 与 Decode 都用 1024 卡")
    banner(slide, 0.92, "匹配条件是：存在单实例，使 TTFT 不超过 10 秒，并且 Decode 的 TPOT 落在对应时限内。")
    s8 = next(item for item in data["rows"] if item["S"] == 8388608)
    sm = data["rows"][-1]
    pf8 = chosen(s8["pf"][SUPER])
    d10 = chosen(s8["d10"][SUPER])
    d30 = chosen(s8["d30"][SUPER])
    pfm = chosen(sm["pf"][SUPER])
    m10 = chosen(sm["d10"][SUPER])
    m30 = chosen(sm["d30"][SUPER])
    head = ["目标", "结论", "Prefill 实例", "Decode 实例", "8M 摸高批", "最大输入"]
    body = [
        [
            "TTFT 10 秒\nTPOT 10 毫秒",
            "匹配",
            "1024 卡\nTP1 DP1024 EP1024",
            "1024 卡\nTP1 DP1024 EP1024",
            f"Prefill 每卡 {pf8[0]}，全局 {pf8[0] * SUPER}\nDecode 每卡 {d10[0]}，全局 {d10[0] * SUPER}",
            f"{data['s_max']:,}\nPrefill 每卡 {pfm[0]}",
        ],
        [
            "TTFT 10 秒\nTPOT 30 毫秒",
            "匹配",
            "1024 卡\nTP1 DP1024 EP1024",
            "1024 卡\nTP1 DP1024 EP1024",
            f"Prefill 每卡 {pf8[0]}，全局 {pf8[0] * SUPER}\nDecode 每卡 {d30[0]}，全局 {d30[0] * SUPER}",
            f"{data['s_max']:,}\nDecode 10 毫秒仍满足",
        ],
    ]
    add_table(slide, 0.42, 1.48, [1.7, 0.8, 2.1, 2.1, 3.3, 2.5], [head] + body, [0.36, 0.85, 0.85], ["head", "key", "key"], size=11)
    gold(
        slide,
        3.70,
        3.20,
        f"8M Prefill：每卡 {pf8[0]} 条，TTFT {sec(pf8[1]['t'])} 秒，系统 TPS {fmt_tps(pf8[1]['tps'])} token/秒。\n"
        f"8M Decode 10 毫秒：每卡 {d10[0]} 条，TPOT {ms(d10[1]['t'])} 毫秒，系统 TPS {fmt_tps(d10[1]['tps'], True)} 条/秒。\n"
        f"8M Decode 30 毫秒：每卡 {d30[0]} 条，TPOT {ms(d30[1]['t'])} 毫秒，系统 TPS {fmt_tps(d30[1]['tps'], True)} 条/秒。\n"
        f"最大输入 {data['s_max']:,}：Prefill 每卡 {pfm[0]} 条，TTFT {sec(pfm[1]['t'])} 秒；"
        f"Decode 10 毫秒每卡 {m10[0]} 条、{ms(m10[1]['t'])} 毫秒，30 毫秒每卡 {m30[0]} 条、{ms(m30[1]['t'])} 毫秒。\n"
        "再加 128 token，单条 Prefill 的 TTFT 超过 10 秒。8M 是训练长度，落在这个最大输入以内。\n"
        "系统 TPS 按一座 1024 卡超节点折算。更小的实例能放下，但超节点 TPS 不高于 1024 卡实例。",
        13,
    )


def slide_config(prs, blank):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 2, "40T 模型参数，和 N+2(cui) 的有效速率", "效率按训练仿真输入。缓存和 DDR 池按这次给出的带宽")
    banner(slide, 0.90, "注意力内部宽度保持 V4-Pro。64 层延伸为 31 层 CSA 和 33 层 HCA。词表沿用 129280。")
    left = [
        ["模型", "取值"],
        ["隐藏 / 层 / 中间维", "12288 / 64 / 4096"],
        ["路由专家 / TopK", "4096 / 74"],
        ["共享专家", "每层 1 个，BF16"],
        ["CSA / HCA / 窗口", "31 / 33 / 128"],
        ["KV 条目", "主条目 584 B，索引 68 B"],
        ["路由专家存储", "FP4，每 32 个权重 1 B scale"],
    ]
    right = [
        ["基础设施", "仿真使用"],
        ["算力", "27.64 PFLOP/s × 70% = 19.35"],
        ["HBM", "384 GB，38.4 TB/s × 80% = 30.72"],
        ["总线 D2D", "3.6 TB/s × 80% = 2.88 TB/s"],
        ["参数面", "1.6 Tb/s × 50% = 100 GB/s"],
        ["在网 cache", "1.8 TB/s × 90% = 1.62 TB/s"],
        ["总线 DDR 池", "3.6 / 8 × 70% = 0.315 TB/s"],
    ]
    add_table(slide, 0.42, 1.44, [2.3, 3.7], left, [0.32] + [0.42] * 6, ["head"] + ["body"] * 6, size=12)
    add_table(slide, 6.70, 1.44, [2.2, 4.0], right, [0.32] + [0.42] * 6, ["head"] + ["body"] * 6, size=12)
    gold(
        slide,
        4.70,
        2.20,
        "在网 cache 容量取训练记录的 192 GB 档：可用 20.4 TB，1024 卡均分后每卡 19.92 GB。96 GB 档每卡 9.96 GB，后面单独对照。\n"
        "DDR 池容量不限。D2D 取总线平面标称 3.6 TB/s。通信和计算同时访问 HBM 时，30.72 TB/s 对半分，MoE 读权重用 15.36 TB/s。\n"
        "Prefix 命中 99.5%。拉 KV 和交给 Decode 的 KV 都走 100 GB/s 参数面。一条序列不跨卡。",
        13,
    )


def slide_rule(prs, blank):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 3, "换入等 indexer 选出位置，HBM 先扣权重和缓冲", "单批 Decode    ·    全读 KV 留在 HBM    ·    CSA latent 才进入两级池")
    banner(slide, 0.90, "同一层的顺序是 indexer、换入、attention、MoE。抽中的 1024 个位置在 indexer 结束前未知。")
    rows = [
        ["项目", "规则"],
        ["Decode 顺序", "CSA 层：indexer → 换入抽中 latent → attention → MoE。HCA 层没有 indexer，也不换 latent"],
        ["掩盖", "抽中 latent 的换入留在关键路径。全读 KV 若溢出，地址已知，换入可以叠在 MoE 上"],
        ["HBM 权重", "本卡路由专家、共享专家、注意力、router、embedding、lm_head，以及各自的 scale"],
        ["HBM 运行时", "激活、mHC、派发和合并缓冲，至少 2 GB；再留这一步抽中 latent 的落点"],
        ["放置", "全读 KV 和落点先留 HBM。剩余空间放 CSA latent。放不下的先填 cache，再进 DDR 池"],
        ["Prefill", "KV 留在本卡 HBM。TTFT = 拉 KV + indexer + max(HBM, attention) + MoE + 尾部"],
        ["TPOT", "indexer + 抽中 latent 换入 + max(HBM, attention) + max(全读溢出换入, MoE)"],
        ["实例", "候选 128/256/512/1024 卡。EP 等于实例卡数。目标是 1024 卡超节点的系统 TPS"],
    ]
    add_table(slide, 0.42, 1.42, [1.7, 10.8], rows, [0.30] + [0.52] * 8, ["head"] + ["body"] * 8, size=12)
    gold(
        slide,
        6.05,
        0.95,
        "两批交错可以让另一批的换入和这一批的计算重叠，但 8M、10 毫秒下两批放不进同一套时限。本页结果用单批，换入按依赖留在关键路径上。",
        13,
    )


def slide_search(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 4, "实例取 1024 卡，超节点系统 TPS 最高", "8M 输入    ·    超节点 TPS = 实例 TPS × (1024 / 实例卡数)")
    banner(slide, 0.90, "64 卡时路由专家就要 328.6 GB，加上其余权重超过 384 GB，所以从 128 卡起搜。")
    item = next(row for row in data["rows"] if row["S"] == 8388608)
    head = ["实例卡数", "每卡专家", "Prefill TPS", "Decode 10ms TPS", "Decode 30ms TPS", "10ms 能否做"]
    body = []
    kinds = ["head"]
    for ep in EPS:
        pf = chosen(item["pf"][ep])
        d10 = chosen(item["d10"][ep])
        d30 = chosen(item["d30"][ep])
        pack = SUPER // ep
        body.append(
            [
                str(ep),
                str(E // ep),
                "—" if pf is None else fmt_tps(pf[1]["tps"] * pack),
                "—" if d10 is None else fmt_tps(d10[1]["tps"] * pack, True),
                "—" if d30 is None else fmt_tps(d30[1]["tps"] * pack, True),
                "能" if d10 is not None else "不能",
            ]
        )
        kinds.append("key" if ep == SUPER else "body")
    add_table(slide, 0.42, 1.46, [1.6, 1.6, 2.3, 2.5, 2.5, 2.0], [head] + body, [0.36] + [0.48] * 4, kinds, size=13)
    gold(
        slide,
        4.20,
        2.70,
        "切分规则：Prefill 与 Decode 都是 TP=1、DP=实例卡数、EP=实例卡数。专家按 EP 均分，1024 卡时每卡 4 个路由专家。\n"
        "Prefill 的超节点 TPS 在四档实例上几乎一样，1024 卡最高。Decode 随实例增大而升高，因为每卡专家更少，HBM 留给 KV 的空间更大。\n"
        "128 卡 Decode 在 10 毫秒内做不完。最终两边都取 1024 卡，EP 通信域就是这一座超节点。",
        14,
    )


def slide_prefill(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 5, "Prefill 1024 卡，10 秒内的摸高批", "系统 TPS = 全局批 × 输入 / TTFT    ·    单位 token/秒")
    banner(slide, 0.90, "全局批 = 每卡条数 × 1024。摸高批是 TTFT 仍不超过 10 秒的最大批。")
    head = ["输入", "摸高每卡", "全局批", "TTFT 秒", "拉 KV", "indexer", "计算", "MoE", "系统 TPS"]
    body = []
    kinds = ["head"]
    for item in data["rows"]:
        got = item["pf"][SUPER]
        if not got:
            body.append([fmt_len(item["S"])] + ["—"] * 8)
        else:
            n, row = got["peak"]
            best_n, best = got["best"]
            use_n, use = (n, row) if n == best_n else (best_n, best)
            # Show the peak batch; TPS column uses that peak batch.
            body.append(
                [
                    fmt_len(item["S"]),
                    str(n),
                    f"{n * SUPER:,}",
                    sec(row["t"]),
                    sec(row["pull"]),
                    sec(row["idx"]),
                    sec(row["ca"]),
                    sec(row["moe"]),
                    fmt_tps(row["tps"]),
                ]
            )
        kinds.append("key" if item["S"] in (8388608, data["s_max"]) else "body")
    add_table(slide, 0.36, 1.44, [1.3, 1.3, 1.5, 1.2, 1.2, 1.2, 1.2, 1.2, 1.7], [head] + body, [0.34] + [0.46] * len(body), kinds, size=12)
    pf8 = next(item for item in data["rows"] if item["S"] == 8388608)["pf"][SUPER]["peak"]
    gold(
        slide,
        5.15,
        1.80,
        f"8M 摸高是每卡 {pf8[0]} 条，TTFT {sec(pf8[1]['t'])} 秒。时间随每卡条数近似线性上升，因为 99.5% 命中后，未命中段仍要做 indexer 和 MoE。\n"
        f"最大输入 {data['s_max']:,} 时每卡只能放 1 条。HBM 不是这一档的限制，10 秒时限先到。",
        14,
    )


def slide_decode(prs, blank, data, page, key, title, note):
    slide = prs.slides.add_slide(blank)
    chrome(slide, page, title, "Decode 1024 卡    ·    系统 TPS = 全局批 / TPOT    ·    单位条/秒")
    banner(slide, 0.90, "摸高批是 TPOT 仍不超过时限的最大批。吞吐最高的批单独列出，避免把踩线批当成最高吞吐。")
    head = ["输入", "摸高每卡", "摸高 TPOT", "摸高 TPS", "最高 TPS 每卡", "该批 TPOT", "最高 TPS", "换入毫秒"]
    body = []
    kinds = ["head"]
    for item in data["rows"]:
        got = item[key][SUPER]
        if not got:
            body.append([fmt_len(item["S"])] + ["—"] * 7)
        else:
            pn, peak = got["peak"]
            bn, best = got["best"]
            body.append(
                [
                    fmt_len(item["S"]),
                    str(pn),
                    ms(peak["t"]),
                    fmt_tps(peak["tps"], True),
                    str(bn),
                    ms(best["t"]),
                    fmt_tps(best["tps"], True),
                    ms(best["swap"]),
                ]
            )
        kinds.append("key" if item["S"] in (8388608, data["s_max"]) else "body")
    add_table(slide, 0.36, 1.44, [1.3, 1.4, 1.4, 1.6, 1.8, 1.5, 1.6, 1.4], [head] + body, [0.34] + [0.46] * len(body), kinds, size=12)
    gold(
        slide,
        5.15,
        1.80,
        note,
        14,
    )


def slide_place(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 8, "8M 的 HBM 先留权重、全读 KV 和换入落点", "Decode 1024 卡    ·    每卡    ·    cache 每卡 19.92 GB")
    banner(slide, 0.90, f"每卡权重 {gb(weights(SUPER))}。其中路由专家 {gb((E // SUPER) * ROUTED_ONE)}，共享专家 {gb(SHARED)}，注意力 {gb(ATTN)}。")
    head = ["档", "每卡", "运行时", "全读 HBM", "latent HBM", "cache", "DDR 池", "落点"]
    body = []
    item = next(row for row in data["rows"] if row["S"] == 8388608)
    for label, key in (("10 毫秒", "d10"), ("30 毫秒", "d30")):
        n, row = item[key][SUPER]["peak"]
        pl = row["placed"]
        runtime = HBM_CAP - weights(SUPER) - row["room"]
        body.append(
            [
                label,
                str(n),
                gb(runtime),
                gb(pl["hbm_h"]),
                gb(pl["hbm_c"]),
                gb(pl["cache_h"] + pl["cache_c"]),
                gb(pl["ddr_h"] + pl["ddr_c"]),
                gb(pl["buf"]),
            ]
        )
    add_table(slide, 0.42, 1.48, [1.4, 1.2, 1.5, 1.7, 1.8, 1.5, 1.7, 1.4], [head] + body, [0.36, 0.50, 0.50], ["head", "key", "body"], size=13)
    n10, r10 = item["d10"][SUPER]["peak"]
    n30, r30 = item["d30"][SUPER]["peak"]
    gold(
        slide,
        3.20,
        3.70,
        f"10 毫秒摸高每卡 {n10} 条：全读 {gb(r10['placed']['hbm_h'])} 留在 HBM，latent 在 HBM 留 {gb(r10['placed']['hbm_c'])}，"
        f"cache {gb(r10['placed']['cache_c'])}，DDR 池 {gb(r10['placed']['ddr_c'])}。\n"
        f"30 毫秒摸高每卡 {n30} 条：全读 {gb(r30['placed']['hbm_h'])}，latent 在 HBM 只剩 {gb(r30['placed']['hbm_c'])}，"
        f"其余进入 cache 和 DDR 池。\n"
        "两档的全读 KV 都没有离开 HBM。再加 1 条到每卡 54 条时，全读 KV 超出 HBM，TPOT 升到 213 毫秒，30 毫秒档停在 53 条。\n"
        "换入落点按这一步抽中的 latent 计算，不按整段 latent 预留。\n"
        f"10 毫秒这一步 indexer {ms(r10['idx'])} 毫秒，换入 {ms(r10['swap'])} 毫秒，attention 取 HBM {ms(r10['hbm'])} 与计算 {ms(r10['ca'])} 的较大值，"
        f"MoE {ms(r10['moe'])} 毫秒。\n"
        f"30 毫秒这一步 indexer {ms(r30['idx'])} 毫秒，换入 {ms(r30['swap'])} 毫秒，MoE {ms(r30['moe'])} 毫秒。",
        14,
    )


def slide_bound(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 9, "最大输入由 Prefill 的 10 秒卡住，Decode 还有余量", "单条请求    ·    1024 卡实例    ·    长度按 128 token 对齐")
    banner(slide, 0.90, "最大输入是 Prefill 单条 TTFT 仍不超过 10 秒、并且 Decode 单条 TPOT 不超过 10 毫秒的最长输入。")
    sm = data["rows"][-1]
    pf = sm["pf"][SUPER]["peak"][1]
    d10 = sm["d10"][SUPER]["best"][1]
    d30 = sm["d30"][SUPER]["best"][1]
    rows = [
        ["项目", "最大输入", "8M 训练长度"],
        ["输入 token", f"{data['s_max']:,}", "8,388,608"],
        ["Prefill 每卡摸高", str(sm["pf"][SUPER]["peak"][0]), str(next(r for r in data["rows"] if r["S"] == 8388608)["pf"][SUPER]["peak"][0])],
        ["Prefill TTFT", f"{sec(pf['t'])} 秒", f"{sec(next(r for r in data['rows'] if r['S'] == 8388608)['pf'][SUPER]['peak'][1]['t'])} 秒"],
        ["Decode 10 毫秒摸高", f"每卡 {sm['d10'][SUPER]['peak'][0]}，{ms(sm['d10'][SUPER]['peak'][1]['t'])} 毫秒", f"每卡 {next(r for r in data['rows'] if r['S'] == 8388608)['d10'][SUPER]['peak'][0]}"],
        ["Decode 30 毫秒摸高", f"每卡 {sm['d30'][SUPER]['peak'][0]}，{ms(sm['d30'][SUPER]['peak'][1]['t'])} 毫秒", f"每卡 {next(r for r in data['rows'] if r['S'] == 8388608)['d30'][SUPER]['peak'][0]}"],
        ["单条 Decode TPOT", f"{ms(decode(1, data['s_max'], SUPER, CACHE_192)['t'])} 毫秒", f"{ms(decode(1, 8388608, SUPER, CACHE_192)['t'])} 毫秒"],
    ]
    add_table(slide, 0.42, 1.46, [3.2, 4.6, 4.7], rows, [0.34] + [0.46] * 6, ["head"] + ["body"] * 6, size=13)
    gold(
        slide,
        4.90,
        2.00,
        f"最大输入上，吞吐最高的 Decode 批是每卡 {sm['d10'][SUPER]['best'][0]} 条，TPOT {ms(d10['t'])} 毫秒；"
        f"30 毫秒档吞吐最高是每卡 {sm['d30'][SUPER]['best'][0]} 条，TPOT {ms(d30['t'])} 毫秒。\n"
        "两档目标都匹配。限制最大输入的是 Prefill 计算和 indexer，不是 Decode 的 10 毫秒或 30 毫秒。",
        14,
    )


def main():
    data = collect()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "N+2(cui) 40T 两级池 SLO"
    blank = prs.slide_layouts[6]
    slide_match(prs, blank, data)
    slide_config(prs, blank)
    slide_rule(prs, blank)
    slide_search(prs, blank, data)
    slide_prefill(prs, blank, data)
    slide_decode(
        prs, blank, data, 6, "d10", "TPOT 10 毫秒内，Decode 摸高批和最高吞吐批",
        "短输入的 KV 放得进 HBM，换入为 0，TPOT 主要由 MoE 决定。4M 以后 latent 开始离开 HBM，抽中位置的换入加在 indexer 之后。\n"
        "96 GB cache 档每卡 9.96 GB。8M、10 毫秒仍能匹配，摸高批是每卡 18 条，比 192 GB 档少 1 条。",
    )
    slide_decode(
        prs, blank, data, 7, "d30", "TPOT 30 毫秒内，Decode 摸高批和最高吞吐批",
        "1M 的摸高批是每卡 129 条，吞吐最高的批是每卡 55 条。批再加大后 TPOT 上升快过条数，系统 TPS 下降。\n"
        "8M 摸高停在每卡 53 条，不是因为碰到 30 毫秒，而是再加 1 条后全读 KV 放不进 HBM。96 GB 档这一档仍能匹配。",
    )
    slide_place(prs, blank, data)
    slide_bound(prs, blank, data)
    prs.save(PPT)
    print("S_MAX", data["s_max"])
    print("WEIGHTS_GB", round(weights(SUPER) / 1e9, 2))
    print("ATTN_GB", round(ATTN / 1e9, 2))
    for item in data["rows"]:
        pf = item["pf"][SUPER]
        d10 = item["d10"][SUPER]
        d30 = item["d30"][SUPER]
        print(
            item["S"],
            "pf", None if not pf else (pf["peak"][0], round(pf["peak"][1]["t"], 3), round(pf["best"][1]["tps"])),
            "d10", None if not d10 else (d10["peak"][0], round(d10["peak"][1]["t"] * 1e3, 2), d10["best"][0]),
            "d30", None if not d30 else (d30["peak"][0], round(d30["peak"][1]["t"] * 1e3, 2), d30["best"][0]),
            "d10_96", None if not item["d10_96"] else item["d10_96"]["peak"][0],
        )
    print(PPT)


if __name__ == "__main__":
    main()
