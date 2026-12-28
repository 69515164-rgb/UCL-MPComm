#!/usr/bin/env python3
"""40T inference SLO deck on the N+2(cui) supernode.

Model and infrastructure come from the 40T training record.
KV swap follows CSA indexer dependence. HBM keeps weights, scales,
runtime buffers, and the sampled-latent landing buffer.
Instance size is searched up to 512 cards for the highest supernode TPS.
Parameter plane is 1.6 Tb/s. Default efficiency is 80%.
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
PARAM_PEAK = 1.6e12 / 8
PARAM_DEFAULT = PARAM_PEAK * 0.80
CACHE_BW = 1.8e12 * 0.90
POOL_BW = 3.6e12 / 8 * 0.70
H2D_BW = 1.6e12 / 8
HOST_BW = min(H2D_BW, 2e12 / 4)
HOST_CAP = 2e12 / 4
COLL = 5e-6
SUPER = 1024
INST_MAX = 512
CACHE_192 = 20.4e12 / SUPER
EPS = (128, 256, 512)
LENGTHS = (131072, 262144, 524288, 1048576, 2097152, 4194304, 8388608)
CONFIGS = (
    {"id": "c1", "name": "不卸载", "pf": PARAM_PEAK * 0.25, "mode": "none"},
    {"id": "c2", "name": "H2D", "pf": PARAM_DEFAULT, "mode": "h2d"},
    {"id": "c3", "name": "总线池", "pf": PARAM_DEFAULT, "mode": "pool"},
    {"id": "c4", "name": "cache+池", "pf": PARAM_PEAK * 0.95, "mode": "tier"},
)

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
FOOTER = "N+2(cui)    ·    40T    ·    实例不超过 512 卡    ·    参数面 1.6 Tb/s    ·    TTFT 10 秒    ·    TPOT 10/30 毫秒"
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


def decode(n, s, ep, mode):
    if n < 1 or E % ep:
        return None
    hot, cold, sample = hot_cold(s)
    buf = n * sample
    room = HBM_CAP - weights(ep) - runtime_decode(n, buf)
    if room <= 0:
        return None
    cache_cap = CACHE_192 if mode == "tier" else 0.0
    placed = place(n, s, room + buf, cache_cap)
    rest = placed["rest_h"] + placed["rest_c"]
    if mode == "none" and rest > 1.0:
        return None
    if mode == "h2d" and rest > HOST_CAP + 1.0:
        return None
    need_h = n * hot
    need_c = n * cold
    if mode == "tier":
        # Swap only the spilled fraction. Hot is fully read; CSA latent is sampled.
        hot_swap = swap_time(placed["cache_h"], placed["ddr_h"]) if placed["rest_h"] else 0.0
        scale = (n * sample / need_c) if need_c else 0.0
        sample_swap = swap_time(placed["cache_c"] * scale, placed["ddr_c"] * scale) if placed["rest_c"] else 0.0
        moved = placed["rest_h"] + placed["rest_c"] * scale
    else:
        bw = HOST_BW if mode == "h2d" else POOL_BW
        frac_h = 1.0 if placed["rest_h"] else 0.0
        frac_c = placed["rest_c"] / need_c if need_c and placed["rest_c"] else 0.0
        hot_swap = (need_h * frac_h) / bw if mode != "none" else 0.0
        sample_swap = (n * sample * frac_c) / bw if mode != "none" else 0.0
        moved = need_h * frac_h + n * sample * frac_c
    if moved:
        sample_swap += moved / HBM_BW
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


def prefill(n, s, ep, param):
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
    t_pull = n * prefix / param
    moe = moe_time(n * ep * q, ep)
    body = t_pull + t_idx + max(t_hbm, t_ca) + moe["t"]
    tail = max(0.0, n * store_seq(s) / param - body * (L - 1) / L)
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




def fmt_len(s):
    if s % 1048576 == 0:
        return f"{s // 1048576}M"
    if s % 1024 == 0 and s < 1048576:
        return f"{s // 1024}K"
    return f"{s:,}"


def fmt_tps(v, decode=False):
    if v is None:
        return "—"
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


def best_instance(scan_of, decode=False):
    picked = None
    for ep in EPS:
        found = scan_of(ep)
        if not found:
            continue
        n, row = found["best"]
        super_tps = row["tps"] * (SUPER // ep)
        item = {"ep": ep, "n": n, "row": row, "super": super_tps, "peak": found["peak"]}
        close = picked is not None and abs(super_tps - picked["super"]) <= picked["super"] * 0.002
        if picked is None or super_tps > picked["super"] * 1.002 or (close and ep > picked["ep"]):
            picked = item
    return picked


def collect():
    rows = []
    for s in LENGTHS:
        item = {"S": s, "cfg": {}}
        for cfg in CONFIGS:
            pf = best_instance(lambda ep, s=s, cfg=cfg: scan(lambda n, s=s, ep=ep, cfg=cfg: prefill(n, s, ep, cfg["pf"]), 10.0))
            d10 = best_instance(lambda ep, s=s, cfg=cfg: scan(lambda n, s=s, ep=ep, cfg=cfg: decode(n, s, ep, cfg["mode"]), 0.010), True)
            d30 = best_instance(lambda ep, s=s, cfg=cfg: scan(lambda n, s=s, ep=ep, cfg=cfg: decode(n, s, ep, cfg["mode"]), 0.030), True)
            item["cfg"][cfg["id"]] = {"pf": pf, "d10": d10, "d30": d30}
        rows.append(item)
    return {"rows": rows}


def slide_match(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 1, "四种配置的系统 TPS，实例都不超过 512 卡", "输入从 128K 翻倍到 8M    ·    系统 TPS 按 1024 卡超节点折算")
    banner(slide, 0.90, "Prefill 看 10 秒内的最高系统 TPS。Decode 分别看 10 毫秒和 30 毫秒。配置 2 和配置 3 的 Prefill 都用默认 80%。")
    head = ["配置", "Prefill", "Decode", "8M Prefill TPS", "8M Decode 10ms", "8M Decode 30ms"]
    body = []
    s8 = next(item for item in data["rows"] if item["S"] == 8388608)
    labels = {
        "c1": "1 不卸载，拉 KV 25%",
        "c2": "2 卸载到 H2D，拉 KV 80%",
        "c3": "3 卸载到总线池，拉 KV 80%",
        "c4": "4 cache+池，拉 KV 95%",
    }
    for cfg in CONFIGS:
        got = s8["cfg"][cfg["id"]]
        pf, d10, d30 = got["pf"], got["d10"], got["d30"]
        body.append([
            labels[cfg["id"]],
            "—" if pf is None else f"{pf['ep']} 卡",
            "—" if d10 is None else f"{d10['ep']} 卡",
            "—" if pf is None else fmt_tps(pf["super"]),
            "—" if d10 is None else fmt_tps(d10["super"], True),
            "—" if d30 is None else fmt_tps(d30["super"], True),
        ])
    add_table(slide, 0.36, 1.44, [3.3, 1.5, 1.5, 2.1, 2.1, 2.1], [head] + body, [0.34] + [0.52] * 4, ["head"] + ["key" if i == 3 else "body" for i in range(4)], size=12)
    c1, c4 = s8["cfg"]["c1"], s8["cfg"]["c4"]
    gold(
        slide,
        4.30,
        2.60,
        "参数面按确认后的 1.6 Tb/s 计。默认效率 80%，即 160 GB/s。配置 1 的 25% 是 50 GB/s，配置 4 的 95% 是 190 GB/s。\n"
        f"8M 时，配置 1 的 Prefill 系统 TPS 是 {fmt_tps(None if c1['pf'] is None else c1['pf']['super'])}，"
        f"配置 4 是 {fmt_tps(None if c4['pf'] is None else c4['pf']['super'])}。\n"
        "Decode 不卸载时，KV 必须整段落在 HBM。H2D 每卡 200 GB/s、500 GB。总线池 0.315 TB/s，容量不限。\n"
        "cache+池先用每卡 19.92 GB、1.62 TB/s 的在网 cache，超出部分进总线池。",
        13,
    )


def slide_config(prs, blank):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 2, "补充后的参数面、实例上限和四条 Decode 路径", "40T 模型不变    ·    Prefill 与 Decode 实例都不超过 512 卡")
    banner(slide, 0.90, "拉 KV 和 P 到 D 的 KV 都走参数面。Prefix 命中 99.5%。寻优目标是超节点系统 TPS 最高。")
    rows = [
        ["项目", "取值"],
        ["参数面标称", "1.6 Tb/s，合 200 GB/s"],
        ["默认效率", "80%，160 GB/s。配置 2 和配置 3 用这一档"],
        ["配置 1 / 配置 4", "拉 KV 效率 25% / 95%，即 50 GB/s / 190 GB/s"],
        ["实例上限", "Prefill、Decode 都不超过 512 卡。候选 128、256、512"],
        ["系统 TPS", "实例 TPS × (1024 / 实例卡数)。Prefill 与 Decode 分开寻优"],
        ["H2D", "每卡 200 GB/s，主机 DDR 每卡 500 GB，路径取 200 GB/s"],
        ["总线池 / cache", "池 3.6/8×70% = 0.315 TB/s。cache 1.8 TB/s×90% = 1.62 TB/s，每卡 19.92 GB"],
    ]
    add_table(slide, 0.42, 1.42, [2.4, 10.1], rows, [0.32] + [0.48] * 7, ["head"] + ["body"] * 7, size=13)
    gold(
        slide,
        5.55,
        1.40,
        "模型仍是隐藏维 12288、64 层、4096 个路由专家、TopK 74、31 层 CSA 加 33 层 HCA。\n"
        "HBM 继续计入权重、scale、运行时缓冲和抽中 latent 的落点。CSA 换入等 indexer 选出位置后再做。",
        13,
    )


def slide_rule(prs, blank):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 3, "四种配置只改 Prefill 带宽和 Decode 的 KV 落点", "TTFT 仍不超过 10 秒    ·    TPOT 分别不超过 10 毫秒和 30 毫秒")
    banner(slide, 0.90, "同一层仍是 indexer、换入、attention、MoE。抽中位置在 indexer 结束前未知。")
    rows = [
        ["配置", "Prefill", "Decode 放置", "换入带宽"],
        ["1", "拉 KV 50 GB/s", "KV 全部留在 HBM，放不下就停", "0"],
        ["2", "拉 KV 160 GB/s", "HBM 放不下的进本卡 H2D，最多 500 GB", "200 GB/s"],
        ["3", "拉 KV 160 GB/s", "HBM 放不下的进总线内存池，容量不限", "0.315 TB/s"],
        ["4", "拉 KV 190 GB/s", "先填每卡 19.92 GB cache，再进总线池", "cache 1.62 TB/s，池 0.315 TB/s"],
    ]
    add_table(slide, 0.42, 1.44, [1.1, 2.3, 6.3, 2.8], rows, [0.36] + [0.58] * 4, ["head"] + ["body"] * 4, size=12)
    gold(
        slide,
        4.50,
        2.40,
        "Prefill：TTFT = 拉 KV + indexer + max(HBM, attention) + MoE + 尾部。尾部是 P 到 D 没被前 63 层盖住的那段。\n"
        "Decode：TPOT = indexer + 抽中 latent 换入 + max(HBM, attention) + max(全读溢出换入, MoE)。\n"
        "全读 KV 是 CSA index、HCA 和滑窗，优先留在 HBM。HBM 空位再放 CSA latent。\n"
        "系统 TPS：Prefill 是超节点 token/秒，Decode 是超节点条/秒。表里的批是该时限内吞吐最高的批。",
        13,
    )


def slide_search(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 4, "8M 上，四种配置选出的实例卡数", "候选只有 128、256、512    ·    取超节点系统 TPS 最高的一档")
    banner(slide, 0.90, "Prefill 与 Decode 分开选。Decode 的 10 毫秒和 30 毫秒也分开选。")
    head = ["配置", "Prefill 卡", "Decode 10ms 卡", "Decode 30ms 卡", "Prefill 每卡批", "Decode 10ms 每卡批", "Decode 30ms 每卡批"]
    body = []
    s8 = next(item for item in data["rows"] if item["S"] == 8388608)
    for cfg in CONFIGS:
        got = s8["cfg"][cfg["id"]]
        body.append([
            cfg["name"],
            "—" if got["pf"] is None else str(got["pf"]["ep"]),
            "—" if got["d10"] is None else str(got["d10"]["ep"]),
            "—" if got["d30"] is None else str(got["d30"]["ep"]),
            "—" if got["pf"] is None else str(got["pf"]["n"]),
            "—" if got["d10"] is None else str(got["d10"]["n"]),
            "—" if got["d30"] is None else str(got["d30"]["n"]),
        ])
    add_table(slide, 0.28, 1.44, [1.5, 1.5, 1.9, 1.9, 1.8, 2.2, 2.2], [head] + body, [0.40] + [0.50] * 4, ["head"] + ["body"] * 4, size=11)
    gold(
        slide,
        4.20,
        2.70,
        "切分规则：TP=1，DP 等于实例卡数，EP 等于实例卡数。512 卡时每卡 8 个路由专家，256 卡时每卡 16 个，128 卡时每卡 32 个。\n"
        "专家越少，每卡留给 KV 的 HBM 越多。实例上限从 1024 降到 512 之后，单实例不再占满整座超节点，一座超节点可以放两个 512 卡实例。\n"
        "表中的每卡批是 8M、对应时限内系统 TPS 最高的批。",
        14,
    )


def slide_prefill(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 5, "Prefill 系统 TPS：128K 到 8M", "单位 token/秒    ·    配置 2 与配置 3 的 Prefill 带宽相同")
    banner(slide, 0.90, "每个格子是该配置在 10 秒内、实例不超过 512 卡时的最高超节点 TPS。")
    head = ["输入", "配置 1，25%", "配置 2，80%", "配置 3，80%", "配置 4，95%", "配置 4 相对配置 1"]
    body = []
    kinds = ["head"]
    for item in data["rows"]:
        vals = []
        for cfg in CONFIGS:
            got = item["cfg"][cfg["id"]]["pf"]
            vals.append(None if got is None else got["super"])
        rel = "—"
        if vals[0] and vals[3]:
            rel = f"{(vals[3] / vals[0] - 1) * 100:+.1f}%"
        body.append([fmt_len(item["S"])] + [fmt_tps(v) for v in vals] + [rel])
        kinds.append("key" if item["S"] == 8388608 else "body")
    add_table(slide, 0.36, 1.44, [1.3, 2.1, 2.1, 2.1, 2.1, 2.5], [head] + body, [0.34] + [0.48] * len(body), kinds, size=12)
    gold(
        slide,
        5.55,
        1.40,
        "命中 99.5% 之后，拉 KV 的字节仍接近整段 prefix。带宽从 50 GB/s 提到 190 GB/s，缩短的是 TTFT 里的拉 KV 和 P 到 D 尾部。\n"
        "配置 2 和配置 3 的 Prefill 相同，差别只在 Decode 卸载路径。",
        13,
    )


def slide_decode(prs, blank, data, page, key, title):
    slide = prs.slides.add_slide(blank)
    chrome(slide, page, title, "单位条/秒    ·    超节点系统 TPS    ·    实例不超过 512 卡")
    banner(slide, 0.90, "不卸载时，HBM 放不下的批直接停止。其余三档把放不下的 KV 换出，换入仍等 indexer。")
    head = ["输入", "不卸载", "H2D", "总线池", "cache+池", "cache+池相对不卸载"]
    body = []
    kinds = ["head"]
    for item in data["rows"]:
        vals = []
        for cfg in CONFIGS:
            got = item["cfg"][cfg["id"]][key]
            vals.append(None if got is None else got["super"])
        rel = "—"
        if vals[0] and vals[3]:
            rel = f"{(vals[3] / vals[0] - 1) * 100:+.1f}%"
        elif vals[3] and not vals[0]:
            rel = "不卸载做不到"
        body.append([fmt_len(item["S"])] + [fmt_tps(v, True) for v in vals] + [rel])
        kinds.append("key" if item["S"] == 8388608 else "body")
    add_table(slide, 0.36, 1.44, [1.3, 1.8, 1.8, 1.8, 2.0, 3.3], [head] + body, [0.34] + [0.48] * len(body), kinds, size=12)
    gold(
        slide,
        5.55,
        1.40,
        "H2D 只有 200 GB/s，而且每卡最多 500 GB。总线池带宽 0.315 TB/s。cache 带宽 1.62 TB/s，但每卡只有 19.92 GB，装满后仍走池。\n"
        "短输入若 KV 已经放进 HBM，四档 Decode 的差别会缩小，因为这时没有换入。",
        13,
    )


def slide_detail(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 8, "8M 上，四种配置的批、时延和瓶颈", "Prefill 用 10 秒内最高 TPS 的批    ·    Decode 用对应时限内最高 TPS 的批")
    banner(slide, 0.90, "实例卡数已经按超节点 TPS 选过。TTFT 和 TPOT 是这一批自己的时延。")
    head = ["配置", "Prefill TTFT", "拉 KV", "Decode 10ms TPOT", "换入", "Decode 30ms TPOT", "换入"]
    body = []
    s8 = next(item for item in data["rows"] if item["S"] == 8388608)
    for cfg in CONFIGS:
        got = s8["cfg"][cfg["id"]]
        pf, d10, d30 = got["pf"], got["d10"], got["d30"]
        body.append([
            cfg["name"],
            "—" if pf is None else sec(pf["row"]["t"]) + " 秒",
            "—" if pf is None else sec(pf["row"]["pull"]) + " 秒",
            "—" if d10 is None else ms(d10["row"]["t"]),
            "—" if d10 is None else ms(d10["row"]["swap"]),
            "—" if d30 is None else ms(d30["row"]["t"]),
            "—" if d30 is None else ms(d30["row"]["swap"]),
        ])
    add_table(slide, 0.36, 1.44, [1.6, 1.8, 1.5, 2.2, 1.5, 2.2, 1.5], [head] + body, [0.36] + [0.50] * 4, ["head"] + ["body"] * 4, size=12)
    gold(
        slide,
        4.20,
        2.70,
        "拉 KV 一列是 Prefill 最优批上的 prefix 读取时间。配置 1 带宽最低，这一列最长。\n"
        "换入一列是 Decode 最优批上、indexer 之后才开始的抽中 latent 换入。不卸载时这一列是 0。\n"
        "8M 的 Prefill 若在 10 秒内做不完，对应格子记为不能匹配。Decode 同理。",
        14,
    )


def slide_close(prs, blank, data):
    slide = prs.slides.add_slide(blank)
    chrome(slide, 9, "从 128K 到 8M，配置 4 的 Prefill 带宽最高", "Decode 是否卸载，决定长输入还能不能加大批")
    banner(slide, 0.90, "下面按 8M 的系统 TPS 排序。完整的七档数字在前面三页。")
    s8 = next(item for item in data["rows"] if item["S"] == 8388608)
    lines = []
    for key, label, decode in (("pf", "Prefill", False), ("d10", "Decode 10 毫秒", True), ("d30", "Decode 30 毫秒", True)):
        ranked = []
        for cfg in CONFIGS:
            got = s8["cfg"][cfg["id"]][key]
            if got:
                ranked.append((got["super"], cfg["name"]))
        ranked.sort(reverse=True)
        if not ranked:
            lines.append(f"{label}：四档都不能在时限内完成。")
        else:
            text = "，".join(f"{name} {fmt_tps(tps, decode)}" for tps, name in ranked)
            lines.append(f"{label}：{text}。")
    gold(slide, 1.50, 2.40, "\n".join(lines), 15)
    gold(
        slide,
        4.15,
        2.75,
        "实例上限 512 卡之后，Prefill 和 Decode 都在 128、256、512 里重选，不再使用 1024 卡实例。\n"
        "配置 2 和配置 3 的 Prefill 使用同一条 160 GB/s 参数面，Prefill TPS 应相同；Decode 因 H2D 与总线池的带宽、容量不同而分开。\n"
        "配置 4 同时提高了拉 KV 带宽，并让 Decode 先走更快的在网 cache。",
        14,
    )


def main():
    data = collect()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "N+2(cui) 40T 四种配置 SLO"
    blank = prs.slide_layouts[6]
    slide_match(prs, blank, data)
    slide_config(prs, blank)
    slide_rule(prs, blank)
    slide_search(prs, blank, data)
    slide_prefill(prs, blank, data)
    slide_decode(prs, blank, data, 6, "d10", "Decode 10 毫秒内的系统 TPS")
    slide_decode(prs, blank, data, 7, "d30", "Decode 30 毫秒内的系统 TPS")
    slide_detail(prs, blank, data)
    slide_close(prs, blank, data)
    prs.save(PPT)
    for item in data["rows"]:
        bits = [str(item["S"])]
        for cfg in CONFIGS:
            got = item["cfg"][cfg["id"]]
            def brief(x, dec=False):
                if x is None:
                    return "none"
                return f"ep{x['ep']} n{x['n']} {x['super']:.3e}"
            bits.append(cfg["id"] + " pf " + brief(got["pf"]) + " d10 " + brief(got["d10"], True) + " d30 " + brief(got["d30"], True))
        print(" | ".join(bits))
    print(PPT)


if __name__ == "__main__":
    main()
