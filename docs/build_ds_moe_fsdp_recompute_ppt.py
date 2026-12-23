#!/usr/bin/env python3
"""Selective-recompute deck: EP=128, FSDP, expert imbalance 0.3, 8M sequence."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ds-moe-fsdp-selective-recompute.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "344659"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D5DCE3"
ZEBRA, TEAL, TEAL_BG = "F4F6F8", "0E7A76", "E7F4F3"
GOLD, GOLD_BG = "7A541C", "F8F1E4"

S = 8 * 1024 * 1024
CP = DP = 1024
EP = 128
L, N_CSA, N_HCA = 61, 30, 31
H, HEADS, HD = 12288, 192, 512
Q_LORA, O_GROUPS, O_LORA = 2688, 16, 1792
IDX_H, IDX_D, TOPK_IDX, WIN = 64, 128, 1024, 128
E, TOPK, INTER, VOCAB = 4096, 74, 4352, 129280
HC = 4
IMB = 1.3
PEAK = 3.6e15
HBM = 384e9
HBM_BW = 38.4e12
BW_IN = 4e12 * 0.90
BW_OUT = 200e9 * 0.80
ETA_GEMM = 0.80
ETA_CSA = 0.5491
ETA_HCA = 0.7139
B = 2

T = S // CP
EXP = E // EP
RT_BAL = (EP * T) * TOPK // E * EXP
RT = int(RT_BAL * IMB)
CRIT = CP - 1


def gb(x):
    return x / 1e9


def gemm(n, i, o):
    return 2 * n * i * o


def attn_params(kind):
    p = H * Q_LORA + Q_LORA + Q_LORA * HEADS * HD + H * HD + HD
    p += HEADS * HD * O_LORA + O_GROUPS * O_LORA * H
    coff = 2 if kind == "csa" else 1
    ratio = 4 if kind == "csa" else 128
    p += 2 * H * coff * HD + ratio * coff * HD
    if kind == "csa":
        p += Q_LORA * IDX_H * IDX_D + H * IDX_H + 2 * H * 2 * IDX_D + 4 * 2 * IDX_D
    return p


P_CSA, P_HCA = attn_params("csa"), attn_params("hca")
P_ATTN = N_CSA * P_CSA + N_HCA * P_HCA
P_ROUTER = L * H * E
P_SHARED = L * 3 * H * INTER
P_EMBED = 2 * VOCAB * H
P_EXP = L * EXP * 3 * H * INTER
P_LOCAL = P_ATTN + P_ROUTER + P_SHARED + P_EMBED + P_EXP
P_TOTAL = P_ATTN + P_ROUTER + P_SHARED + P_EMBED + L * E * 3 * H * INTER
STATE = 3 * (P_LOCAL / DP) * 2
RESERVE = 24e9
ROOM = HBM - STATE - RESERVE

RES = HC * T * H * B
ATTN_OUT = T * HEADS * HD * B
LSE = T * HEADS * 4
Q_LAT = T * Q_LORA * B
Q_UP = T * HEADS * HD * B
WIN_KV = T * HD * B
O_LAT = T * O_GROUPS * O_LORA * B
RMS = 2 * T * H * B
CSA_KV = (S // 4) * HD * B
IDX_K = (S // 4) * IDX_D * B
TOPK_ID = T * TOPK_IDX * 4
HCA_KV = (S // 128) * HD * B
ROUTE_ID = T * TOPK * 4
SH_IN = T * H * B
RT_IN = RT * H * B
RT_GU = RT * 2 * INTER * B
RT_ACT = RT * INTER * B
RT_OUT = RT * H * B
IDX_SCORE = T * (S // 4) * B
CSA_SCORE = T * (TOPK_IDX + WIN) * HEADS * B
HCA_SCORE = T * (S // 128 + WIN) * HEADS * B

KEEP_CSA = RES + ATTN_OUT + LSE + Q_LAT + WIN_KV + CSA_KV + IDX_K + TOPK_ID + ROUTE_ID + SH_IN + RT_IN
KEEP_HCA = RES + ATTN_OUT + LSE + Q_LAT + WIN_KV + HCA_KV + ROUTE_ID + SH_IN + RT_IN
KEEP = N_CSA * KEEP_CSA + N_HCA * KEEP_HCA
OFFLOAD = KEEP - ROOM
NO_RE = KEEP + L * (RMS + Q_UP + O_LAT + RT_GU + RT_ACT + RT_OUT + T * 2 * INTER * B + T * INTER * B)
SCORES = N_CSA * (IDX_SCORE + CSA_SCORE) + N_HCA * HCA_SCORE

FWD_Q = gemm(T, H, Q_LORA) + gemm(T, Q_LORA, HEADS * HD)
FWD_WKV = gemm(T, H, HD)
FWD_O = gemm(T, HEADS * HD, O_LORA) + gemm(T, O_GROUPS * O_LORA, H)
FWD_COMP_CSA = 2 * gemm(T, H, 2 * HD)
FWD_COMP_HCA = 2 * gemm(T, H, HD)
FWD_IDX_PROJ = gemm(T, Q_LORA, IDX_H * IDX_D) + gemm(T, H, IDX_H) + 2 * gemm(T, H, 2 * IDX_D)
FWD_ROUTER = gemm(T, H, E)
FWD_SHARED = 6 * T * H * INTER
ATTN_CSA = FWD_Q + FWD_WKV + FWD_O + FWD_COMP_CSA + FWD_IDX_PROJ
ATTN_HCA = FWD_Q + FWD_WKV + FWD_O + FWD_COMP_HCA


def gemm_bytes(tokens, inn, out):
    return (tokens * inn + inn * out + tokens * out) * B


def avail_hbm(comm_bw):
    return max(HBM_BW - comm_bw, 1.0)


def bound(flops, eta, nbytes, comm_bw):
    return max(flops / (PEAK * eta), nbytes / avail_hbm(comm_bw))


BYTES_CSA_GEMM = (
    gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
    + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
    + 2 * gemm_bytes(T, H, 2 * HD) + gemm_bytes(T, Q_LORA, IDX_H * IDX_D)
    + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D)
)
BYTES_HCA_GEMM = (
    gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
    + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
    + 2 * gemm_bytes(T, H, HD)
)
BYTES_ELEM = 2 * T * H * 2 * B


def rank_stats(rank):
    base = rank * T
    idx = hca = csa = 0
    for j in range(T):
        seen = base + j + 1
        idx_vis = min(S // 4, seen // 4)
        hca_vis = min(S // 128, seen // 128)
        idx += idx_vis
        hca += hca_vis
        csa += min(TOPK_IDX, idx_vis) + WIN
    return idx / T, hca / T + WIN, csa / T


RANK = [rank_stats(r) for r in range(CP)]


def moe_flops(rt):
    return FWD_ROUTER + FWD_SHARED + 6 * rt * H * INTER


def moe_bytes(rt):
    return (
        gemm_bytes(T, H, E) + 3 * gemm_bytes(T, H, INTER)
        + 3 * gemm_bytes(rt, H, INTER) + rt * INTER * 3 * B
    )


def layer_ops(rank, rt, comm_attn, comm_moe):
    idx_keys, hca_keys, csa_keys = RANK[rank]
    fl_idx = 2 * T * idx_keys * IDX_H * IDX_D
    fl_csa = 4 * T * csa_keys * HEADS * HD
    fl_hca = 4 * T * hca_keys * HEADS * HD
    bytes_idx = (T * IDX_H * IDX_D + (S // 4) * IDX_D + T * idx_keys) * B
    bytes_csa = (T * HEADS * HD + T * csa_keys * HD * 2 + T * HEADS * HD) * B
    bytes_hca = (T * HEADS * HD + hca_keys * HD * 2 + T * HEADS * HD) * B
    t_csa = bound(ATTN_CSA, ETA_GEMM, BYTES_CSA_GEMM, comm_attn) + bound(
        fl_idx + fl_csa, ETA_CSA, bytes_idx + bytes_csa, comm_attn
    )
    t_hca = bound(ATTN_HCA, ETA_GEMM, BYTES_HCA_GEMM, comm_attn) + bound(
        fl_hca, ETA_HCA, bytes_hca, comm_attn
    )
    t_moe = bound(moe_flops(rt), ETA_GEMM, moe_bytes(rt), comm_moe)
    t_elem = BYTES_ELEM / avail_hbm(comm_attn)
    fwd = (
        N_CSA * (t_csa + t_moe + t_elem)
        + N_HCA * (t_hca + t_moe + t_elem)
        + bound(gemm(T, H, VOCAB), ETA_GEMM, gemm_bytes(T, H, VOCAB), comm_attn)
    )
    flops = (
        N_CSA * (ATTN_CSA + fl_idx + fl_csa + moe_flops(rt))
        + N_HCA * (ATTN_HCA + fl_hca + moe_flops(rt))
        + gemm(T, H, VOCAB)
    )
    return {
        "idx_keys": idx_keys,
        "hca_keys": hca_keys,
        "csa_keys": csa_keys,
        "t_csa": t_csa,
        "t_hca": t_hca,
        "t_moe": t_moe,
        "fwd": fwd,
        "flops": flops,
        "fl_idx": fl_idx,
        "fl_csa": fl_csa,
        "fl_hca": fl_hca,
    }


# Useful FLOPs use causal average attention and balanced experts.
FWD_USEFUL = sum(layer_ops(r, RT_BAL, BW_OUT, BW_IN)["flops"] for r in range(CP)) / CP
MODEL = 3 * FWD_USEFUL

# First-pass critical-rank time sizes the offload bandwidth deducted from HBM.
GUESS = layer_ops(CRIT, RT, BW_OUT, BW_IN)
LAYER_GUESS = GUESS["fwd"] / L
D2H_GUESS = RT_IN / LAYER_GUESS
H2D_GUESS = RT_IN / (2 * LAYER_GUESS)
COMM_ATTN = D2H_GUESS + BW_OUT
COMM_MOE = BW_IN + D2H_GUESS
COMM_BWD_ATTN = H2D_GUESS + BW_OUT
COMM_BWD_MOE = BW_IN + H2D_GUESS

CRIT_F = layer_ops(CRIT, RT, COMM_ATTN, COMM_MOE)
CRIT_B = layer_ops(CRIT, RT, COMM_BWD_ATTN, COMM_BWD_MOE)
EARLY_F = layer_ops(0, RT_BAL, COMM_ATTN, COMM_MOE)
FWD_TIME = CRIT_F["fwd"]
BWD_TIME = 2 * CRIT_B["fwd"]
T_CSA = CRIT_F["t_csa"]
T_HCA = CRIT_F["t_hca"]
T_MOE = CRIT_F["t_moe"]

IDX_KEYS = CRIT_F["idx_keys"]
TIME_QUP = L * bound(gemm(T, Q_LORA, HEADS * HD), ETA_GEMM, gemm_bytes(T, Q_LORA, HEADS * HD), COMM_BWD_ATTN)
TIME_IDX = N_CSA * (
    bound(
        FWD_IDX_PROJ,
        ETA_GEMM,
        gemm_bytes(T, Q_LORA, IDX_H * IDX_D) + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D),
        COMM_BWD_ATTN,
    )
    + bound(2 * T * IDX_KEYS * IDX_H * IDX_D, ETA_CSA, (T * IDX_H * IDX_D + (S // 4) * IDX_D + T * IDX_KEYS) * B, COMM_BWD_ATTN)
)
TIME_O = L * bound(FWD_O, ETA_GEMM, gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H), COMM_BWD_ATTN)
TIME_MOE = L * bound(
    FWD_SHARED + 6 * RT * H * INTER,
    ETA_GEMM,
    3 * gemm_bytes(T, H, INTER) + 3 * gemm_bytes(RT, H, INTER) + RT * INTER * 3 * B,
    COMM_BWD_MOE,
)
TIME_HCA = N_HCA * bound(
    CRIT_F["fl_hca"],
    ETA_HCA,
    (T * HEADS * HD + CRIT_F["hca_keys"] * HD * 2 + T * HEADS * HD) * B,
    COMM_BWD_ATTN,
)
TIME_CSA = N_CSA * bound(
    CRIT_F["fl_csa"],
    ETA_CSA,
    (T * HEADS * HD + T * CRIT_F["csa_keys"] * HD * 2 + T * HEADS * HD) * B,
    COMM_BWD_ATTN,
)
TIME_SEL = TIME_QUP + TIME_IDX + TIME_O
TIME_FULL = FWD_TIME

CP_CSA = ((S // 4) * HD + (S // 4) * IDX_D) * B
CP_HCA = (S // 128) * HD * B
EP_SEND = T * TOPK * H * 3
EP_RECV = RT * H * 3
EP_LAYER = max(EP_SEND, EP_RECV)
GATHER_ATTN = (P_ATTN / L) * 2
GATHER_EXP = EXP * 3 * H * INTER * 2
GATHER_SHARE = (3 * H * INTER + H * E) * 2
GATHER = GATHER_ATTN + GATHER_EXP + GATHER_SHARE
RS = P_LOCAL * 2
EXPOSED = (P_LOCAL / L) * 2 / BW_OUT

CP_CSA_BYTES = 2 * N_CSA * CP_CSA
CP_HCA_BYTES = 2 * N_HCA * CP_HCA
EP_BYTES = 2 * L * EP_LAYER
AG_BYTES = 2 * L * GATHER
CP_CSA_TIME = CP_CSA_BYTES / BW_IN
CP_HCA_TIME = CP_HCA_BYTES / BW_IN
EP_TIME = EP_BYTES / BW_IN
AG_TIME = AG_BYTES / BW_OUT
RS_TIME = RS / BW_OUT
NET_SERIAL = CP_CSA_TIME + CP_HCA_TIME + EP_TIME + AG_TIME + RS_TIME
GATHER_MS = GATHER / BW_OUT
EARLY_LAYER = EARLY_F["fwd"] / L
CRIT_LAYER = FWD_TIME / L


def step_mfu(extra):
    step = FWD_TIME + BWD_TIME + EXPOSED + extra
    return step, MODEL / (PEAK * step)


STEP0, MFU0 = step_mfu(0)
STEP_SEL, MFU_SEL = step_mfu(TIME_SEL)
STEP_FULL, MFU_FULL = step_mfu(TIME_FULL)
H2D_SEL = OFFLOAD / BWD_TIME
D2H_LAYER = RT_IN / (FWD_TIME / L)
H2D_LAYER = RT_IN / (BWD_TIME / L)
H2D_NORE = NO_RE / BWD_TIME
D2H_TIME = FWD_TIME
H2D_TIME = BWD_TIME


def pct(part, whole):
    return part / whole * 100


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
    foot = "8M=2^23   CP=1024  DP=1024  EP=128  FSDP沿DP   不均衡度0.3   口径见末页"

    s = prs.slides.add_slide(blank)
    chrome(s, 1, f"选择性重计算：修正后规划 MFU 为 {MFU_SEL*100:.1f}%，热卡激活仍要卸载", foot)
    card(s, 0.38, 0.72, 4.05, 1.62, "并行与最慢卡",
         f"1,048,576 卡 = DP 1024 × CP 1024。\n因果 CP 下，末段卡看见几乎全部压缩 KV。\n热卡每层路由 token {RT:,}。\n一步时间按末段热卡计。")
    card(s, 4.58, 0.72, 4.15, 1.62, "每卡卸载",
         f"选择性检查点 {gb(KEEP):.0f} GB。\nHBM 可留激活约 {gb(ROOM):.0f} GB。\n热卡卸载约 {gb(OFFLOAD):.0f} GB。\n路由专家输入 {gb(L*RT_IN):.0f} GB。")
    card(s, 8.88, 0.72, 4.05, 1.62, "规划 MFU",
         f"有用模型 FLOPs {MODEL/1e15:.1f} PFLOP。\n选择性一步 {STEP_SEL:.2f} s。\n规划 MFU {MFU_SEL*100:.1f}%。\n通信占比见第 8 页。",
         GOLD_BG, GOLD)
    rows = [
        ["策略", "热卡激活", "重计算", "规划 MFU", "结论"],
        ["分数矩阵也保存", f"{gb(KEEP+SCORES):.0f} GB", "几乎不重算", "—", "不能，分数矩阵放不下"],
        ["中间激活全留", f"{gb(NO_RE):.0f} GB", "0", f"{MFU0*100:.1f}% 需卸载被掩盖", "HBM 不够"],
        ["全层重计算", f"{gb(L*RES):.0f} GB 只留残差", f"+{TIME_FULL:.1f} s", f"{MFU_FULL*100:.1f}%", "能放下，MFU 最低"],
        ["选择性重计算", f"{gb(KEEP):.0f} GB，卸载 {gb(OFFLOAD):.0f} GB", f"+{TIME_SEL:.1f} s", f"{MFU_SEL*100:.1f}%", "推荐"],
    ]
    table(s, 0.38, 2.50, 12.55, 2.35, rows, [2.2, 3.3, 1.8, 2.6, 2.65], 11)
    text(s, 0.38, 5.05, 12.55, 1.85,
         "重算 RMSNorm、Q 上投影、mHC 中间态、Indexer 分数、注意力分数，以及 MoE 的 gate/up/SwiGLU。\n"
         "HBM 留 61 层 mHC 残差和当前层工作集。DRAM 留注意力输出、压缩 KV、Indexer key 和热卡路由专家输入。\n"
         f"相对全层重计算，规划 MFU 从 {MFU_FULL*100:.1f}% 提到 {MFU_SEL*100:.1f}%，增加 {(MFU_SEL-MFU_FULL)*100:.1f} 个百分点。\n"
         f"MFU 分子按各 CP 卡因果平均注意力和均衡专家计算。分母用末段热卡一步时间。这组 {MFU_SEL*100:.1f}% 仍假设通信和卸载按规划掩盖。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 2, "FSDP 沿 DP 切开参数；专家另外按 EP=128 放置", foot)
    rows = [
        ["项目", "取值", "训练含义"],
        ["结构", "61 层：30 CSA + 31 HCA", "CSA 压缩比 4 后取 top-1024；HCA 压缩比 128"],
        ["宽度", "hidden 12288，192 头，head_dim 512", "q_lora 2688；输出 16 组，每组 rank 1792"],
        ["MoE", "4096 专家，每 token 选 74，中间维 4352", "EP=128，每卡 32 个路由专家"],
        ["不均衡", "不均衡度 0.3，按最热/平均 = 1.3", f"均衡 {RT_BAL:,} token，热卡 {RT:,} token"],
        ["FSDP", "沿 DP=1024，跨超节点", "注意力和本卡 32 个专家都再切到 1024 个 DP 副本"],
        ["参数", f"全集群 {P_TOTAL/1e12:.2f} T；FSDP 前每卡 {P_LOCAL/1e9:.1f} B", f"分片后每卡 {P_LOCAL/DP/1e9:.3f} B"],
        ["训练状态", f"FP16 权重+梯度+动量约 {gb(STATE):.1f} GB", f"HBM 384 GB，留 24 GB 后激活额度 {gb(ROOM):.0f} GB"],
        ["算力", "FP16 cube 3.6 PFLOPS，HBM 38.4 TB/s", "操作时间取算力时间与访存时间的较大值"],
    ]
    table(s, 0.32, 0.70, 12.7, 4.70, rows, [1.6, 5.3, 5.8], 11)
    text(s, 0.38, 5.55, 12.55, 1.35,
         "题目 JSON 没有 compress_ratios 和 hc_mult，层表沿用 V4-Pro，mHC 按 4 路。MTP 不计入这 61 层。\n"
         "FSDP 只切参数、梯度和优化器状态，不切激活。激活仍按本卡 token 和热卡专家负载计算。\n"
         "每个 DP 副本是一个超节点：CP 把 8M 序列按连续 token 切成每卡 8192 token，EP 把 4096 个专家切成每卡 32 个。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 3, "热卡激活：分数矩阵不留，路由专家输入按 1.3 倍不均衡放大", foot)
    rows = [
        ["激活", "CSA 一层", "HCA 一层", "61 层", "处理"],
        ["mHC 残差", f"{gb(RES):.2f} GB", f"{gb(RES):.2f} GB", f"{gb(L*RES):.1f} GB", "留 HBM"],
        ["RMSNorm 输出", f"{gb(RMS):.2f} GB", f"{gb(RMS):.2f} GB", f"{gb(L*RMS):.1f} GB", "重算"],
        ["Q 上投影", f"{gb(Q_UP):.2f} GB", f"{gb(Q_UP):.2f} GB", f"{gb(L*Q_UP):.1f} GB", "重算"],
        ["注意力输出", f"{gb(ATTN_OUT):.2f} GB", f"{gb(ATTN_OUT):.2f} GB", f"{gb(L*ATTN_OUT):.1f} GB", "卸载 DRAM"],
        ["压缩 KV", f"{gb(CSA_KV):.2f} GB", f"{gb(HCA_KV):.2f} GB", f"{gb(N_CSA*CSA_KV+N_HCA*HCA_KV):.1f} GB", "卸载 DRAM"],
        ["Indexer 分数", f"{gb(IDX_SCORE):.1f} GB", "无", f"{gb(N_CSA*IDX_SCORE):.0f} GB", "不保存，反向重算"],
        ["注意力分数", f"{gb(CSA_SCORE):.2f} GB", f"{gb(HCA_SCORE):.1f} GB", f"{gb(SCORES-N_CSA*IDX_SCORE):.0f} GB", "不保存，Flash 重算"],
        ["热卡路由专家输入", f"{gb(RT_IN):.2f} GB", f"{gb(RT_IN):.2f} GB", f"{gb(L*RT_IN):.0f} GB", "卸载 DRAM"],
        ["路由 SwiGLU 中间量", f"{gb(RT_GU+RT_ACT+RT_OUT):.1f} GB", f"{gb(RT_GU+RT_ACT+RT_OUT):.1f} GB", f"{gb(L*(RT_GU+RT_ACT+RT_OUT)):.0f} GB", "重算"],
    ]
    table(s, 0.28, 0.70, 12.75, 4.85, rows, [2.6, 1.7, 1.7, 1.8, 4.95], 10)
    text(s, 0.38, 5.70, 12.55, 1.20,
         f"均衡时每卡每层 {RT_BAL:,} 个路由 token。不均衡度 0.3 后，热卡按 {RT:,} 个 token 计，路由输入从 14.90 GB 升到 {gb(RT_IN):.2f} GB。\n"
         f"CSA 压缩 KV 汇聚后长度 {S//4:,}，每卡 {gb(CSA_KV):.2f} GB。末段 Indexer 分数一层 {gb(IDX_SCORE):.1f} GB。热卡检查点合计 {gb(KEEP):.0f} GB。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 4, "重算便宜模块，保留注意力和专家 GEMM 的结果", foot)
    rows = [
        ["模块", "做法", "热卡 61 层", "原因"],
        ["RMSNorm、mHC 中间态", "重算", f"约 {gb(L*(RMS+RES)):.0f} GB", "逐元素或小矩阵"],
        ["Q 上投影", "重算", f"{gb(L*Q_UP):.0f} GB", "由 2688 维 latent 扩到 192×512"],
        ["Indexer 与注意力分数", "不保存，反向重算", f"分数合计 {gb(SCORES):.0f} GB", "8M 下无法落盘"],
        ["输出分组投影", "重算", f"{gb(L*O_LAT):.0f} GB", "输入已是注意力输出"],
        ["MoE SwiGLU", "保存专家输入，重算中间量", f"中间量 {gb(L*(RT_GU+RT_ACT+RT_OUT)):.0f} GB", "热卡中间量大于输入"],
        ["压缩 KV、注意力输出、专家输入", "保留", "检查点主体", "重算等于再做一遍注意力和 MoE"],
    ]
    table(s, 0.28, 0.70, 12.75, 3.70, rows, [3.1, 3.3, 3.2, 3.15], 11)
    text(s, 0.38, 4.60, 12.55, 2.25,
         f"选择性保留 {gb(KEEP):.0f} GB。HBM 激活额度 {gb(ROOM):.0f} GB，所以重算之后仍有 {gb(OFFLOAD):.0f} GB 要进 DRAM。\n"
         "HBM 先放 61 层残差 49 GB 和当前层工作集，其余检查点按层写入 DRAM，反向用到该层时再取回。\n"
         "FSDP 降低的是参数状态，不降低激活。激活卸载量由热卡决定，不由 FSDP 分片决定。\n"
         "若专家完全均衡，路由输入每层是 14.90 GB，61 层 909 GB；本次按热卡 19.37 GB、合计 1181 GB。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 5, "热卡卸载与掩盖带宽：按层流水，窗口用末段热卡计算时间", foot)
    rows = [
        ["口径", "热卡数据量", "掩盖窗口", "所需带宽"],
        ["选择性检查点", f"{gb(KEEP):.0f} GB", "—", "—"],
        ["HBM 留下的激活", f"{gb(ROOM):.0f} GB", "训练全程", "不走 H2D"],
        ["卸载到 DRAM", f"{gb(OFFLOAD):.0f} GB", "—", "每卡 DRAM 至少按此预留"],
        ["反向整段取回", f"{gb(OFFLOAD):.0f} GB", f"反向 {BWD_TIME:.2f} s", f"H2D {H2D_SEL/1e9:.0f} GB/s"],
        ["前向按层卸载路由输入", f"{gb(RT_IN):.2f} GB/层", f"下一层前向 {FWD_TIME/L*1e3:.0f} ms", f"D2H {D2H_LAYER/1e9:.0f} GB/s"],
        ["反向按层取回路由输入", f"{gb(RT_IN):.2f} GB/层", f"本层反向 {BWD_TIME/L*1e3:.0f} ms", f"H2D {H2D_LAYER/1e9:.0f} GB/s"],
        ["不重计算，中间激活全留", f"{gb(NO_RE):.0f} GB", f"反向 {BWD_TIME:.2f} s", f"H2D {H2D_NORE/1e9:.0f} GB/s"],
        ["若再保存分数矩阵", f"另加 {gb(SCORES):.0f} GB", "单层超过 HBM", "加大 H2D 解决不了"],
    ]
    table(s, 0.28, 0.70, 12.75, 4.55, rows, [3.4, 2.4, 3.3, 3.65], 11)
    text(s, 0.38, 5.42, 12.55, 1.45,
         "题目没有给 H2D 峰值。上表是把搬运藏进末段热卡计算窗口所需的有效带宽。\n"
         f"路由输入是卸载主体。前向一层约 {FWD_TIME/L*1e3:.0f} ms，要在下一层算完前写入 {gb(RT_IN):.2f} GB，D2H 约 {D2H_LAYER/1e9:.0f} GB/s。反向一层窗口更长，H2D 约 {H2D_LAYER/1e9:.0f} GB/s。\n"
         f"HBM 访存 {HBM_BW/1e12:.1f} TB/s。计算与 D2D 或 H2D 并发时，计算可用带宽要扣除通信带宽：注意力窗口扣 FSDP {BW_OUT/1e9:.0f} GB/s 和 D2H，MoE 窗口扣节点内 {BW_IN/1e12:.1f} TB/s 和 D2H。H2D 低于上表时，取回会露在反向临界路径上。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 6, "各模块改为保留：MFU 能回升多少，以及换来的显存和 H2D", foot)
    rows = [["模块", "重算耗时", "若保留的激活", "相对全重计算 MFU", "相对提升", "额外 H2D"]]
    modules = [
        ("Q 上投影", TIME_QUP, L * Q_UP),
        ("Indexer", TIME_IDX, N_CSA * IDX_SCORE),
        ("CSA 核心注意力", TIME_CSA, N_CSA * CSA_SCORE),
        ("HCA 核心注意力", TIME_HCA, N_HCA * HCA_SCORE),
        ("MoE 专家 FFN", TIME_MOE, L * (RT_GU + RT_ACT + RT_OUT)),
        ("输出投影", TIME_O, L * O_LAT),
    ]
    for name, tm, mem in modules:
        _, mfu = step_mfu(TIME_FULL - tm)
        rows.append([
            name, f"{tm*1e3:.0f} ms", f"{gb(mem):.0f} GB",
            f"{mfu*100:.2f}%（{(mfu-MFU_FULL)*100:+.2f} 个百分点）",
            f"{(mfu/MFU_FULL-1)*100:.1f}%",
            f"{mem/BWD_TIME/1e9:.1f} GB/s",
        ])
    rows.append(["中间激活全留", "0", f"{gb(NO_RE):.0f} GB", f"{MFU0*100:.1f}%", f"{(MFU0/MFU_FULL-1)*100:.0f}%", f"{H2D_NORE/1e9:.0f} GB/s"])
    rows.append(["推荐选择性组合", f"{TIME_SEL*1e3:.0f} ms", f"{gb(KEEP):.0f} GB", f"{MFU_SEL*100:.1f}%", f"{(MFU_SEL/MFU_FULL-1)*100:.0f}%", f"{H2D_SEL/1e9:.0f} GB/s"])
    table(s, 0.22, 0.70, 12.9, 4.20, rows, [2.3, 1.5, 2.2, 3.4, 1.5, 2.0], 10)
    text(s, 0.38, 5.08, 12.55, 1.80,
         f"全层重计算规划 MFU 为 {MFU_FULL*100:.1f}%。只把 MoE 专家 FFN 改为保留，MFU 升到约 {step_mfu(TIME_FULL-TIME_MOE)[1]*100:.1f}%，但热卡要多留约 {gb(L*(RT_GU+RT_ACT+RT_OUT)):.0f} GB。\n"
         f"末段卡 Indexer 重算 {TIME_IDX:.2f} s，是选择性重计算里最贵的一项。HCA 核心重算 {TIME_HCA:.2f} s。这两项继续重算，是因为分数矩阵放不进 HBM。\n"
         "Q 上投影、CSA 核心和输出投影的重算都不到 0.2 s，对 MFU 的提升不到 0.2 个百分点，继续重算。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 7, "通信掩盖：末段卡能盖住 FSDP，前段卡的一层短于参数汇聚", foot)
    rows = [
        ["通信", "有效带宽", "时间", "对应计算", "能否盖住"],
        ["CP 汇聚压缩 KV", f"节点内 {BW_IN/1e9:.0f} GB/s", f"CSA {CP_CSA/BW_IN*1e3:.2f} ms", f"末段 CSA {T_CSA*1e3:.0f} ms", "能"],
        ["EP dispatch/combine", f"节点内 {BW_IN/1e9:.0f} GB/s", f"热卡 {EP_LAYER/BW_IN*1e3:.1f} ms", f"热卡 MoE {T_MOE*1e3:.0f} ms", "能，需与专家计算重叠"],
        ["CP 与 EP 同时争抢", f"均分后各 {BW_IN/2/1e9:.0f} GB/s", f"EP 升到 {EP_LAYER/(BW_IN/2)*1e3:.1f} ms", f"MoE 仍约 {T_MOE*1e3:.0f} ms", "仍能盖住"],
        ["FSDP 参数汇聚", f"节点间 {BW_OUT/1e9:.0f} GB/s", f"每层 {GATHER_MS*1e3:.1f} ms", f"末段一层 {CRIT_LAYER*1e3:.0f} ms", "末段预取后能盖住"],
        ["前段卡 FSDP 汇聚", f"节点间 {BW_OUT/1e9:.0f} GB/s", f"每层 {GATHER_MS*1e3:.1f} ms", f"rank 0 一层 {EARLY_LAYER*1e3:.0f} ms", "一层短于汇聚，该卡会等"],
        ["梯度 reduce-scatter", f"节点间 {BW_OUT/1e9:.0f} GB/s", f"整步 {RS_TIME:.2f} s", f"反向 {BWD_TIME:.1f} s", "总量够，须按桶重叠"],
    ]
    table(s, 0.22, 0.70, 12.9, 3.55, rows, [2.5, 2.3, 2.5, 2.8, 2.8], 10)
    text(s, 0.38, 4.42, 12.55, 2.45,
         f"末段热卡前向 {FWD_TIME:.2f} s，反向按 2 倍计 {BWD_TIME:.2f} s。有用模型 FLOPs 分子为 {MODEL/1e15:.1f} PFLOP。\n"
         f"不重计算 step {STEP0:.2f} s，MFU {MFU0*100:.1f}%，前提是卸载被掩盖。全层重计算 {STEP_FULL:.2f} s，MFU {MFU_FULL*100:.1f}%。选择性重计算 {STEP_SEL:.2f} s，MFU {MFU_SEL*100:.1f}%。\n"
         f"FSDP 每层要汇聚注意力 {gb(GATHER_ATTN):.2f} GB、本卡专家 {gb(GATHER_EXP):.2f} GB，合计 {gb(GATHER):.2f} GB，在 160 GB/s 上约 {GATHER_MS*1e3:.0f} ms。末段一层约 {CRIT_LAYER*1e3:.0f} ms，预取可以盖住。rank 0 一层约 {EARLY_LAYER*1e3:.0f} ms，短于这次汇聚。\n"
         f"梯度 reduce-scatter 约 {gb(RS):.0f} GB、{RS_TIME:.2f} s。反向有 {BWD_TIME:.1f} s。规划 MFU 只把最后一层的同步尾部算作暴露。前段卡等待不拉长集群一步，因为一步由末段热卡决定。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 8, "通信占比：FSDP 汇聚和梯度同步占串行通信的主体", foot)
    rows = [[
        "网络通信", "一步数据量", "串行时间", "占一步", "占网络串行", "规划暴露", "暴露占一步",
    ]]
    items = [
        ("CP 汇聚 CSA，前反向", CP_CSA_BYTES, CP_CSA_TIME, 0.0),
        ("CP 汇聚 HCA，前反向", CP_HCA_BYTES, CP_HCA_TIME, 0.0),
        ("EP dispatch/combine，热卡", EP_BYTES, EP_TIME, 0.0),
        ("FSDP 参数汇聚，前反向", AG_BYTES, AG_TIME, 0.0),
        ("梯度 reduce-scatter", RS, RS_TIME, EXPOSED),
    ]
    for name, nbytes, tm, exposed in items:
        rows.append([
            name,
            f"{gb(nbytes):.1f} GB",
            f"{tm:.3f} s" if tm < 1 else f"{tm:.2f} s",
            f"{pct(tm, STEP_SEL):.1f}%",
            f"{pct(tm, NET_SERIAL):.1f}%",
            f"{exposed:.3f} s" if exposed < 1 else f"{exposed:.2f} s",
            f"{pct(exposed, STEP_SEL):.2f}%",
        ])
    rows.append([
        "网络合计",
        f"{gb(CP_CSA_BYTES + CP_HCA_BYTES + EP_BYTES + AG_BYTES + RS):.1f} GB",
        f"{NET_SERIAL:.2f} s",
        f"{pct(NET_SERIAL, STEP_SEL):.1f}%",
        "100%",
        f"{EXPOSED:.3f} s",
        f"{pct(EXPOSED, STEP_SEL):.2f}%",
    ])
    table(s, 0.18, 0.66, 12.95, 3.15, rows, [3.15, 1.55, 1.45, 1.25, 1.55, 1.45, 1.55], 10)
    offload_rows = [
        ["激活搬运", "一步数据量", "掩盖窗口", "所需带宽", "规划暴露", "暴露占一步"],
        ["前向 D2H", f"{gb(OFFLOAD):.1f} GB", f"前向 {FWD_TIME:.2f} s", f"{OFFLOAD/FWD_TIME/1e9:.0f} GB/s", "0", "0%"],
        ["反向 H2D", f"{gb(OFFLOAD):.1f} GB", f"反向 {BWD_TIME:.2f} s", f"{H2D_SEL/1e9:.0f} GB/s", "0", "0%"],
        ["按层路由输入 D2H", f"{gb(RT_IN):.2f} GB/层", f"一层 {FWD_TIME/L*1e3:.0f} ms", f"{D2H_LAYER/1e9:.0f} GB/s", "0", "0%"],
    ]
    table(s, 0.18, 3.92, 12.95, 1.35, offload_rows, [2.6, 2.0, 2.3, 2.0, 1.8, 2.25], 10)
    text(s, 0.38, 5.40, 12.55, 1.50,
         f"选择性重计算一步 {STEP_SEL:.2f} s。串行时间按有效带宽单独走完，占比 = 串行时间 / 一步时间。激活搬运题目未给峰值，只列所需带宽，不计入网络串行合计。\n"
         f"网络串行合计 {NET_SERIAL:.2f} s，占一步 {pct(NET_SERIAL, STEP_SEL):.1f}%。FSDP 汇聚 {AG_TIME:.2f} s，占一步 {pct(AG_TIME, STEP_SEL):.1f}%，占网络串行 {pct(AG_TIME, NET_SERIAL):.1f}%。reduce-scatter {RS_TIME:.2f} s，占一步 {pct(RS_TIME, STEP_SEL):.1f}%，占网络串行 {pct(RS_TIME, NET_SERIAL):.1f}%。\n"
         f"EP 热卡前反向 {EP_TIME:.2f} s，占一步 {pct(EP_TIME, STEP_SEL):.1f}%。CP 合计 {(CP_CSA_TIME+CP_HCA_TIME)*1e3:.0f} ms，占一步 {pct(CP_CSA_TIME+CP_HCA_TIME, STEP_SEL):.2f}%。规划暴露只有最后一层梯度尾部 {EXPOSED*1e3:.0f} ms，占一步 {pct(EXPOSED, STEP_SEL):.2f}%。\n"
         f"一步构成：前向 {FWD_TIME:.2f} s（{pct(FWD_TIME, STEP_SEL):.1f}%），反向 {BWD_TIME:.2f} s（{pct(BWD_TIME, STEP_SEL):.1f}%），选择性重计算 {TIME_SEL:.2f} s（{pct(TIME_SEL, STEP_SEL):.1f}%），暴露通信 {EXPOSED*1e3:.0f} ms（{pct(EXPOSED, STEP_SEL):.2f}%）。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 9, "口径与假设", foot)
    rows = [
        ["假设", "本文取值", "若改变会怎样"],
        ["MFU 公式", "有用模型 FLOPs /（3.6 PFLOPS × 最慢卡一步）", "有用 FLOPs = 3 × 各 CP 卡因果平均前向，专家按均衡"],
        ["一步时间", "末段热卡前向 + 反向 2 倍 + 暴露通信 + 重计算", "反向若按 2.2 倍，选择性 MFU 还会下降"],
        ["因果 CP", "连续切分，末段卡按几乎全长压缩 KV 计时", "若改成交错切分，末段卡时间会下降"],
        ["不均衡度 0.3", "最热卡路由 token = 平均 × 1.3", "热卡只放大时间和激活，不放大 MFU 分子"],
        ["FSDP 范围", "DP=1024，跨超节点，160 GB/s", "汇聚若不能预取，9.47 s 会进入一步"],
        ["梯度同步", "reduce-scatter 4.77 s，只暴露最后一层尾部", "若等反向结束再同步，这 4.77 s 会露出来"],
        ["算力效率", "GEMM 80%，CSA 54.91%，HCA 71.39%", "效率只进入时间，不进入 MFU 分子"],
        ["HBM 带宽", "38.4 TB/s；并发时扣除 D2D/H2D 带宽", "CSA、HCA、MoE 仍由算力决定"],
        ["未计入", "Muon、mHC 墙钟、主机下发、百万卡尾延迟", "这些会把实际 MFU 继续压到规划值以下"],
        ["H2D / DRAM", "题目未给峰值和容量", "只给出所需带宽和热卡卸载容量"],
        ["TP / PP", "未给，按 TP=1、PP=1", "加 PP 后常驻激活和卸载量下降"],
    ]
    table(s, 0.22, 0.66, 12.9, 5.55, rows, [2.0, 5.5, 5.4], 10)
    text(s, 0.38, 6.30, 12.55, 0.65,
         "规划 MFU 用来比较重计算策略。它已经按因果 CP 和有用 FLOPs 修正，仍高于把通信、优化器和集群等待都算进去之后的实测值。",
         12)

    prs.save(OUT)
    print(f"saved {OUT}")
    print(
        f"KEEP {gb(KEEP):.1f} OFFLOAD {gb(OFFLOAD):.1f} H2D {H2D_SEL/1e9:.1f} "
        f"MFU {MFU_SEL*100:.2f} STEP {STEP_SEL:.2f} MODEL {MODEL/1e15:.2f} "
        f"NET {NET_SERIAL:.2f} AG {AG_TIME:.2f} RS {RS_TIME:.2f}"
    )


if __name__ == "__main__":
    build()
