#!/usr/bin/env python3
"""H2D demand deck: raise peak activation reload bandwidth above 800 GB/s."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ds-moe-h2d-800.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "344659"
WHITE, MUTED = "FFFFFF", "5C6570"
ZEBRA, TEAL, TEAL_BG = "F4F6F8", "0E7A76", "E7F4F3"
GOLD, GOLD_BG = "7A541C", "F8F1E4"

S = 8 * 1024 * 1024
CARDS = 1048576
EP = 128
L, N_CSA, N_HCA = 61, 30, 31
H, HEADS, HD = 12288, 192, 512
Q_LORA, O_GROUPS, O_LORA = 2688, 16, 1792
IDX_H, IDX_D, TOPK_IDX, WIN = 64, 128, 1024, 128
E, TOPK, INTER = 4096, 74, 4352
HC = 4
IMB = 1.3
PEAK = 3.6e15
HBM = 384e9
BW_IN = 4e12 * 0.90
BW_OUT = 200e9 * 0.80
ETA_GEMM, ETA_CSA, ETA_HCA = 0.80, 0.5491, 0.7139
B = 2
EXP = E // EP
P_LOCAL = 381.972402816e9
GATHER = 12.419515329049181e9

# Chosen point: same model, same 8M, same card count and hardware.
CP = 4096
DP = CARDS // CP
T = S // CP
RT_BAL = (EP * T) * TOPK // E * EXP
RT = int(RT_BAL * IMB)


def gb(x):
    return x / 1e9


def gemm(n, i, o):
    return 2 * n * i * o


def bound(flops, eta):
    return flops / (PEAK * eta)


def attn_flops(tokens):
    fwd_q = gemm(tokens, H, Q_LORA) + gemm(tokens, Q_LORA, HEADS * HD)
    fwd_wkv = gemm(tokens, H, HD)
    fwd_o = gemm(tokens, HEADS * HD, O_LORA) + gemm(tokens, O_GROUPS * O_LORA, H)
    csa = fwd_q + fwd_wkv + fwd_o + 2 * gemm(tokens, H, 2 * HD)
    csa += gemm(tokens, Q_LORA, IDX_H * IDX_D) + gemm(tokens, H, IDX_H) + 2 * gemm(tokens, H, 2 * IDX_D)
    hca = fwd_q + fwd_wkv + fwd_o + 2 * gemm(tokens, H, HD)
    return csa, hca


def visible(cp, rank):
    tokens = S // cp
    base = rank * tokens
    idx = hca = csa = 0
    for j in range(tokens):
        seen = base + j + 1
        idx_vis = min(S // 4, seen // 4)
        hca_vis = min(S // 128, seen // 128)
        idx += idx_vis
        hca += hca_vis
        csa += min(TOPK_IDX, idx_vis) + WIN
    return idx / tokens, hca / tokens + WIN, csa / tokens


def times(cp, rank, rt):
    tokens = S // cp
    idx, hca, csa = visible(cp, rank)
    attn_csa, attn_hca = attn_flops(tokens)
    t_csa = bound(attn_csa, ETA_GEMM) + bound(2 * tokens * idx * IDX_H * IDX_D + 4 * tokens * csa * HEADS * HD, ETA_CSA)
    t_hca = bound(attn_hca, ETA_GEMM) + bound(4 * tokens * hca * HEADS * HD, ETA_HCA)
    moe = gemm(tokens, H, E) + 6 * tokens * H * INTER + 6 * rt * H * INTER
    t_moe = bound(moe, ETA_GEMM)
    fwd = N_CSA * (t_csa + t_moe) + N_HCA * (t_hca + t_moe)
    return {"t_csa": t_csa, "t_hca": t_hca, "t_moe": t_moe, "fwd": fwd}


def footprint(cp, dp, rt):
    tokens = S // cp
    res = HC * tokens * H * B
    attn_out = tokens * HEADS * HD * B
    lse = tokens * HEADS * 4
    q_lat = tokens * Q_LORA * B
    win_kv = tokens * HD * B
    route_id = tokens * TOPK * 4
    sh_in = tokens * H * B
    rt_in = rt * H * B
    csa_kv = (S // 4) * HD * B
    idx_k = (S // 4) * IDX_D * B
    topk_id = tokens * TOPK_IDX * 4
    hca_kv = (S // 128) * HD * B
    keep_csa = res + attn_out + lse + q_lat + win_kv + csa_kv + idx_k + topk_id + route_id + sh_in + rt_in
    keep_hca = res + attn_out + lse + q_lat + win_kv + hca_kv + route_id + sh_in + rt_in
    keep = N_CSA * keep_csa + N_HCA * keep_hca
    state = 3 * (P_LOCAL / dp) * 2
    room = HBM - state - 24e9
    return {
        "keep": keep,
        "off": max(0.0, keep - room),
        "room": room,
        "state": state,
        "csa_kv": csa_kv,
        "idx_k": idx_k,
        "rt_in": rt_in,
    }


BASE_CP, BASE_DP = 1024, 1024
BASE_T = S // BASE_CP
BASE_RT_BAL = (EP * BASE_T) * TOPK // E * EXP
BASE_RT = int(BASE_RT_BAL * IMB)
BASE_MEM = footprint(BASE_CP, BASE_DP, BASE_RT)
BASE_EARLY = times(BASE_CP, 0, BASE_RT_BAL)
BASE_LAST = times(BASE_CP, BASE_CP - 1, BASE_RT)
BASE_KV = BASE_MEM["csa_kv"] + BASE_MEM["idx_k"]
BASE_H2D_STEP = BASE_MEM["off"] / (2 * BASE_LAST["fwd"])
BASE_H2D_EARLY = BASE_KV / (2 * BASE_EARLY["t_csa"])

MEM = footprint(CP, DP, RT)
EARLY = times(CP, 0, RT_BAL)
MID = times(CP, CP // 2, RT_BAL)
LAST = times(CP, CP - 1, RT)
KV = MEM["csa_kv"] + MEM["idx_k"]
H2D_EARLY = KV / (2 * EARLY["t_csa"])
D2H_EARLY = KV / EARLY["t_csa"]
H2D_LAST = KV / (2 * LAST["t_csa"])
H2D_STEP = MEM["off"] / (2 * LAST["fwd"])
H2D_ROUTE = MEM["rt_in"] / (2 * LAST["t_moe"])
CP_INTRA = KV / BW_IN
CP_INTER = KV / BW_OUT
GATHER_T = GATHER / BW_OUT


def mb_rows():
    rows = []
    for mb in (1, 2, 4, 8, 16, 32):
        keep = BASE_MEM["keep"] * mb
        off = max(0.0, keep - BASE_MEM["room"])
        bwd = 2 * BASE_LAST["fwd"] * mb
        rows.append((mb, keep, off, bwd, off / bwd))
    return rows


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


def text(slide, x, y, w, h, value, size=13, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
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


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()


def chrome(slide, page, title, foot):
    text(slide, 0.38, 0.12, 12.5, 0.40, title, 20, True, NAVY)
    rect(slide, 0.38, 0.54, 1.15, 0.035, RED)
    text(slide, 0.38, 7.08, 0.40, 0.26, f"{page:02d}", 12, True, RED)
    text(slide, 0.82, 7.08, 10.6, 0.26, foot, 10, False, MUTED)
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(7.05), Inches(1.05), Inches(0.24))


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(36000)
    cell.margin_right = Emu(28000)
    cell.margin_top = Emu(6000)
    cell.margin_bottom = Emu(6000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def table(slide, x, y, w, h, rows, widths, size=10):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(widths):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            fill = NAVY if r == 0 else (ZEBRA if r % 2 == 0 else WHITE)
            set_cell(tbl.cell(r, c), value, size, r == 0 or c == 0, WHITE if r == 0 else INK, fill)


def card(slide, x, y, w, h, title, body, fill=TEAL_BG, title_color=TEAL):
    rect(slide, x, y, w, h, fill)
    text(slide, x + 0.12, y + 0.08, w - 0.22, 0.26, title, 12, True, title_color)
    text(slide, x + 0.12, y + 0.36, w - 0.22, h - 0.44, body, 11, False, INK)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    foot = "8M 序列   1,048,576 卡   峰值 H2D = 取回字节 / 消费窗口   口径见末页"

    s = prs.slides.add_slide(blank)
    chrome(s, 1, f"峰值 H2D 需求 {H2D_EARLY/1e9:.0f} GB/s：压缩 KV 要在序列前端卡的短窗口里取回", foot)
    card(s, 0.38, 0.72, 4.05, 1.70, "改动",
         f"CP 从 1024 调到 {CP}。\nDP 从 1024 调到 {DP}。\n卡数、8M 序列和硬件不变。\n每卡 token 从 8192 降到 {T}。")
    card(s, 4.58, 0.72, 4.15, 1.70, "峰值窗口",
         f"序列前端卡 CSA 反向 {2*EARLY['t_csa']*1e3:.2f} ms。\n取回压缩 KV 和 Indexer key {gb(KV):.2f} GB。\n峰值 H2D {H2D_EARLY/1e9:.0f} GB/s。\n高于 800 GB/s。",
         GOLD_BG, GOLD)
    card(s, 8.88, 0.72, 4.05, 1.70, "对照",
         f"原配置整段反向 H2D {BASE_H2D_STEP/1e9:.0f} GB/s。\n原配置前端卡峰值 {BASE_H2D_EARLY/1e9:.0f} GB/s。\n只加 microbatch，整段口径停在 56 GB/s。\n本次热卡卸载 {gb(MEM['off']):.0f} GB。")
    rows = [
        ["口径", "原配置", "本次配置", "结果"],
        ["整段反向平均 H2D", f"{BASE_H2D_STEP/1e9:.0f} GB/s", f"{H2D_STEP/1e9:.0f} GB/s", "平均带宽下降"],
        ["前端卡压缩 KV 峰值 H2D", f"{BASE_H2D_EARLY/1e9:.0f} GB/s", f"{H2D_EARLY/1e9:.0f} GB/s", "超过 800 GB/s"],
        ["末段卡压缩 KV 峰值 H2D", f"{BASE_KV/(2*BASE_LAST['t_csa'])/1e9:.0f} GB/s", f"{H2D_LAST/1e9:.0f} GB/s", "窗口更长，峰值更低"],
        ["热卡路由输入峰值 H2D", "109 GB/s", f"{H2D_ROUTE/1e9:.0f} GB/s", "仍约 109 GB/s"],
    ]
    table(s, 0.38, 2.62, 12.55, 2.35, rows, [3.3, 2.5, 2.7, 4.05], 11)
    text(s, 0.38, 5.15, 12.55, 1.70,
         "H2D 峰值按消费窗口计算：压缩 KV 和 Indexer key 必须在该卡 CSA 反向开始前取回，窗口取这段反向注意力时间。\n"
         "序列前端卡只看见很短的因果前缀，注意力时间短；激活账仍按 CP 汇聚后的全局压缩 KV 计，所以每卡都要取回同一份 2.68 GB。\n"
         f"整段反向把卸载摊到末段热卡的 {2*LAST['fwd']:.2f} s 上，平均只有 {H2D_STEP/1e9:.0f} GB/s。链路规格要按前端卡峰值 {H2D_EARLY/1e9:.0f} GB/s 留。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 2, "只加大 microbatch：卸载量和反向时间一起涨，H2D 停在 56 GB/s 附近", foot)
    rows = [["microbatch", "热卡检查点", "卸载量", "末段反向", "整段 H2D"]]
    for mb, keep, off, bwd, h2d in mb_rows():
        rows.append([str(mb), f"{gb(keep):.0f} GB", f"{gb(off):.0f} GB", f"{bwd:.1f} s", f"{h2d/1e9:.1f} GB/s"])
    table(s, 0.38, 0.72, 12.55, 3.55, rows, [2.2, 2.6, 2.6, 2.5, 2.65], 12)
    text(s, 0.38, 4.50, 12.55, 2.30,
         "这组扫描保持原来的 CP=1024、DP=1024、每序列 8192 token，只把每个 DP 副本的序列条数从 1 加到 32。\n"
         "检查点和反向时间都近似随 microbatch 线性增加。HBM 留下的 358 GB 不随 microbatch 增加，所以卸载占比上升，H2D 从 42 GB/s 升到 56 GB/s 后不再明显增加。\n"
         "路由输入和专家计算也同步放大，按专家反向窗口计算的峰值仍约 109 GB/s。\n"
         "因此，在原来的并行切分下，加大 microbatch 给不出 800 GB/s 以上的 H2D 需求。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 3, "扫描 CP：前端卡窗口随每卡 token 缩短，全局压缩 KV 的字节数不变", foot)
    rows = [["CP", "DP", "每卡 token", "前端 CSA 反向", "取回字节", "前端峰值 H2D", "热卡卸载"]]
    for cp in (1024, 2048, 4096, 8192):
        dp = CARDS // cp
        tokens = S // cp
        rt_bal = (EP * tokens) * TOPK // E * EXP
        rt = int(rt_bal * IMB)
        mem = footprint(cp, dp, rt)
        early = times(cp, 0, rt_bal)
        kv = mem["csa_kv"] + mem["idx_k"]
        h2d = kv / (2 * early["t_csa"])
        rows.append([
            str(cp), str(dp), str(tokens), f"{2*early['t_csa']*1e3:.2f} ms",
            f"{gb(kv):.2f} GB", f"{h2d/1e9:.0f} GB/s", f"{gb(mem['off']):.0f} GB",
        ])
    table(s, 0.28, 0.72, 12.75, 2.70, rows, [1.3, 1.3, 1.8, 2.2, 1.8, 2.3, 2.05], 11)
    text(s, 0.38, 3.65, 12.55, 3.15,
         "压缩 KV 长度由 8M 序列决定，CP 汇聚后每卡都持有全局长度。CP 加大时，这份 2.68 GB 不随每卡 token 减少。\n"
         "前端卡的因果可见范围只覆盖序列开头，CSA 反向时间近似随每卡 token 下降。字节不变、窗口变短，峰值 H2D 上升。\n"
         f"CP=2048 时前端峰值 {BASE_KV/(2*times(2048,0,(EP*(S//2048)*TOPK//E*EXP))['t_csa'])/1e9:.0f} GB/s，还不到 800。CP=4096 时到 {H2D_EARLY/1e9:.0f} GB/s，并且热卡仍有 {gb(MEM['off']):.0f} GB 卸载。\n"
         "CP=8192 时峰值更高，但每卡 token 降到 1024，选择性检查点可以放进 HBM，卸载量变成 0。没有卸载，就没有这次要的 H2D 需求。所以取 CP=4096。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 4, "本次配置：8M、4096 路 CP、256 路 DP，前端卡决定 H2D 峰值", foot)
    rows = [
        ["项目", "原配置", "本次配置"],
        ["序列 / 卡数", "8M / 1,048,576", "不变"],
        ["CP / DP", "1024 / 1024", f"{CP} / {DP}"],
        ["每卡 token", "8192", str(T)],
        ["EP / 不均衡", "128 / 0.3", "不变"],
        ["硬件", "3.6 PFLOPS，384 GB，节点内外带宽不变", "不变"],
        ["热卡路由 token", f"{BASE_RT:,}", f"{RT:,}"],
        ["FSDP 后训练状态", f"{gb(BASE_MEM['state']):.1f} GB", f"{gb(MEM['state']):.1f} GB"],
        ["激活额度", f"{gb(BASE_MEM['room']):.0f} GB", f"{gb(MEM['room']):.0f} GB"],
        ["热卡检查点 / 卸载", f"{gb(BASE_MEM['keep']):.0f} / {gb(BASE_MEM['off']):.0f} GB", f"{gb(MEM['keep']):.0f} / {gb(MEM['off']):.0f} GB"],
        ["末段热卡前向", f"{BASE_LAST['fwd']:.2f} s", f"{LAST['fwd']:.2f} s"],
    ]
    table(s, 0.38, 0.70, 12.55, 4.85, rows, [3.1, 4.7, 4.75], 11)
    text(s, 0.38, 5.70, 12.55, 1.15,
         "模型和硬件没有改。改的是并行切分：CP 加大、DP 减小，乘积仍是 1,048,576 卡。\n"
         "DP 从 1024 降到 256 后，每卡训练状态从 2.2 GB 升到 9.0 GB，激活额度仍有约 351 GB。热卡检查点降到 419 GB，卸载降到 68 GB。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 5, "峰值出现在序列前端：同一份 2.68 GB，窗口只有 2.84 ms", foot)
    rows = [
        ["卡", "CSA 反向窗口", "取回字节", "峰值 H2D", "原因"],
        ["CP rank 0", f"{2*EARLY['t_csa']*1e3:.2f} ms", f"{gb(KV):.2f} GB", f"{H2D_EARLY/1e9:.0f} GB/s", "因果前缀短，窗口最短"],
        ["CP rank 2048", f"{2*MID['t_csa']*1e3:.2f} ms", f"{gb(KV):.2f} GB", f"{KV/(2*MID['t_csa'])/1e9:.0f} GB/s", "可见范围居中"],
        ["CP rank 4095，热卡", f"{2*LAST['t_csa']*1e3:.2f} ms", f"{gb(KV):.2f} GB", f"{H2D_LAST/1e9:.0f} GB/s", "可见范围最长"],
        ["热卡路由输入", f"{2*LAST['t_moe']*1e3:.1f} ms", f"{gb(MEM['rt_in']):.2f} GB", f"{H2D_ROUTE/1e9:.0f} GB/s", "窗口是专家反向"],
    ]
    table(s, 0.28, 0.72, 12.75, 2.55, rows, [2.5, 2.2, 1.8, 2.0, 4.25], 11)
    text(s, 0.38, 3.50, 12.55, 3.30,
         f"一层 CSA 要取回压缩 KV {gb(MEM['csa_kv']):.2f} GB 和 Indexer key {gb(MEM['idx_k']):.2f} GB，合计 {gb(KV):.2f} GB。\n"
         f"rank 0 的 CSA 前向 {EARLY['t_csa']*1e3:.2f} ms，反向按 2 倍计 {2*EARLY['t_csa']*1e3:.2f} ms。{gb(KV):.2f} GB / {2*EARLY['t_csa']*1e3:.2f} ms = {H2D_EARLY/1e9:.0f} GB/s。\n"
         f"若前向写回也必须在产生它的注意力窗口内完成，D2H 峰值是 {D2H_EARLY/1e9:.0f} GB/s。若写回可以放到随后的专家计算里，rank 0 专家前向 {EARLY['t_moe']*1e3:.1f} ms，D2H 约 {KV/EARLY['t_moe']/1e9:.0f} GB/s。\n"
         f"末段热卡 CSA 反向 {2*LAST['t_csa']*1e3:.1f} ms，同一份 KV 的峰值只有 {H2D_LAST/1e9:.0f} GB/s。集群 H2D 规格由前端卡决定，不由最慢计算卡决定。\n"
         f"30 层 CSA 都要做这次取回。峰值按单层窗口计，不按 61 层平均。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 6, "连带影响：CP=4096 超出 1024 卡超节点，参数汇聚也盖不住变短的一层", foot)
    rows = [
        ["项目", "本次取值", "含义"],
        ["超节点", "仍按 1024 卡", f"一个 CP 组 {CP} 卡，跨 4 个超节点"],
        ["CP 汇聚 2.68 GB", f"节点内 {CP_INTRA*1e3:.2f} ms；跨节点 {CP_INTER*1e3:.1f} ms", f"前端 CSA 前向只有 {EARLY['t_csa']*1e3:.2f} ms"],
        ["FSDP 每层汇聚", f"{gb(GATHER):.2f} GB，{GATHER_T*1e3:.1f} ms", f"前端一层 { (EARLY['t_csa']+EARLY['t_moe'])*1e3:.1f} ms，末段一层 {(LAST['t_csa']+LAST['t_moe'])*1e3:.1f} ms"],
        ["末段热卡前向", f"{LAST['fwd']:.2f} s", "计算步长比原配置的 12.62 s 短"],
        ["前端卡前向", f"{EARLY['fwd']:.2f} s", "前端卡先算完，再等末段卡"],
        ["整段平均 H2D", f"{H2D_STEP/1e9:.0f} GB/s", "卸载 68 GB 摊到末段反向 6.30 s"],
    ]
    table(s, 0.28, 0.72, 12.75, 3.35, rows, [2.6, 5.3, 4.85], 11)
    text(s, 0.38, 4.28, 12.55, 2.50,
         "原配置里 CP=1024，压缩 KV 汇聚走节点内 3600 GB/s，约 0.75 ms，可以藏进前端卡注意力。\n"
         f"CP 改到 4096 后，若汇聚改走节点间 160 GB/s，2.68 GB 要约 {CP_INTER*1e3:.1f} ms，长过前端卡 {EARLY['t_csa']*1e3:.2f} ms 的 CSA 前向。前端卡会先等 CP 汇聚。\n"
         f"每卡计算变短后，FSDP 每层 {GATHER_T*1e3:.0f} ms 也长过前端一层和末段一层。这次为了抬高 H2D 峰值，通信掩盖比原配置更紧。\n"
         "若坚持 CP 不出 1024 卡超节点，前端卡峰值停在约 204 GB/s，到不了 800 GB/s。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 7, "口径与假设", foot)
    rows = [
        ["假设", "本次取值", "若改变会怎样"],
        ["峰值 H2D", "单层取回字节 / 该卡该层反向消费窗口", "窗口改成整段反向后，平均带宽只有十几 GB/s"],
        ["压缩 KV 驻留", "CP 汇聚后每卡保留全局 2.68 GB", "若只取回因果可见前缀，前端卡 H2D 会大幅下降"],
        ["反向时间", "注意力反向按前向 2 倍", "反向窗口更短时，峰值继续上升"],
        ["CP / DP", "4096 / 256，卡数仍为 1,048,576", "CP=2048 时前端峰值约 439 GB/s"],
        ["microbatch", "1 条 8M 序列", "加大后字节和窗口一起涨，峰值几乎不变"],
        ["卸载前提", "选择性重计算，热卡卸载 68 GB", "CP=8192 时检查点可留在 HBM，不再产生这次 H2D"],
        ["硬件", "沿用 3.6 PFLOPS、384 GB、原带宽", "算力升高会缩短窗口，峰值还会上升"],
        ["未改输入", "模型结构、8M、EP=128、不均衡 0.3、效率", "这些保持原题，便于和上一版对照"],
    ]
    table(s, 0.22, 0.70, 12.9, 5.15, rows, [2.2, 5.3, 5.4], 11)
    text(s, 0.38, 6.05, 12.55, 0.80,
         "800 GB/s 以上的结果来自并行切分和消费窗口，不来自加大 microbatch。前端卡按全局压缩 KV 取回时，峰值 H2D 为 944 GB/s。",
         12)

    prs.save(OUT)
    print(f"saved {OUT}")
    print(f"H2D_EARLY {H2D_EARLY/1e9:.1f} OFF {gb(MEM['off']):.1f} KEEP {gb(MEM['keep']):.1f} CP_INTER_MS {CP_INTER*1e3:.2f}")


if __name__ == "__main__":
    build()
