#!/usr/bin/env python3
"""Huawei-style deck: step-time formulas and MFU 27.6% / 45.3% breakdown pies."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ds-moe-offload-mfu.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "344659"
WHITE, MUTED = "FFFFFF", "5C6570"
ZEBRA, TEAL, TEAL_BG = "F4F6F8", "0E7A76", "E7F4F3"
GOLD, GOLD_BG = "7A541C", "F8F1E4"
BLUE_BG = "E8EEF5"

S = 8 * 1024 * 1024
CP, DP, EP = 4096, 256, 512
CARDS = CP * DP
L, N_CSA, N_HCA = 61, 30, 31
H, HEADS, HD = 12288, 192, 512
Q_LORA, O_GROUPS, O_LORA = 2688, 16, 1792
IDX_H, IDX_D, TOPK_IDX, WIN = 64, 128, 1024, 128
E, TOPK, INTER, VOCAB = 4096, 74, 4352, 129280
HC = 4
IMB = 1.3
PEAK = 3.6e15
VEC = 180e12
HBM = 384e9
HBM_BW = 38.4e12
BW_IN = 4e12 * 0.90
BW_OUT = 200e9 * 0.80
ETA_GEMM, ETA_CSA, ETA_HCA = 0.80, 0.5491, 0.7139
B = 2
T = S // CP
EXP = E // EP
RT_BAL = T * TOPK
RT = int(RT_BAL * IMB)


def gb(x):
    return x / 1e9


def gemm(n, i, o):
    return 2 * n * i * o


def gemm_bytes(tokens, inn, out):
    return (tokens * inn + inn * out + tokens * out) * B


def avail(comm):
    return max(HBM_BW - comm, 1.0)


def bound(flops, eta, nbytes, comm=0.0):
    return max(flops / (PEAK * eta), nbytes / avail(comm))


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
P_EMB = VOCAB * H
P_DENSE = P_ATTN + P_ROUTER + P_SHARED + P_EMBED
# Mixed-precision Adam shard: FP16 weight, FP32 grad, FP32 master, FP32 momentum, FP32 variance.
STATE_BYTES = 18
STATE = (P_LOCAL / DP) * STATE_BYTES
RESERVE = 24e9
ROOM = HBM - STATE - RESERVE

FWD_Q = gemm(T, H, Q_LORA) + gemm(T, Q_LORA, HEADS * HD)
FWD_WKV = gemm(T, H, HD)
FWD_O = gemm(T, HEADS * HD, O_LORA) + gemm(T, O_GROUPS * O_LORA, H)
FWD_IDX_PROJ = gemm(T, Q_LORA, IDX_H * IDX_D) + gemm(T, H, IDX_H) + 2 * gemm(T, H, 2 * IDX_D)
ATTN_CSA = FWD_Q + FWD_WKV + FWD_O + 2 * gemm(T, H, 2 * HD) + FWD_IDX_PROJ
ATTN_HCA = FWD_Q + FWD_WKV + FWD_O + 2 * gemm(T, H, HD)


def visible(rank):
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


def rank_ops(rank, rt):
    idx, hca, csa = visible(rank)
    fl_idx = 2 * T * idx * IDX_H * IDX_D
    fl_csa = 4 * T * csa * HEADS * HD
    fl_hca = 4 * T * hca * HEADS * HD
    bytes_csa_gemm = (
        gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
        + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
        + 2 * gemm_bytes(T, H, 2 * HD) + gemm_bytes(T, Q_LORA, IDX_H * IDX_D)
        + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D)
    )
    bytes_hca_gemm = (
        gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
        + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
        + 2 * gemm_bytes(T, H, HD)
    )
    bytes_idx = (T * IDX_H * IDX_D + (S // 4) * IDX_D + T * idx) * B
    bytes_csa = (T * HEADS * HD + T * csa * HD * 2 + T * HEADS * HD) * B
    bytes_hca = (T * HEADS * HD + hca * HD * 2 + T * HEADS * HD) * B
    moe = gemm(T, H, E) + 6 * T * H * INTER + 6 * rt * H * INTER
    bytes_moe = gemm_bytes(T, H, E) + 3 * gemm_bytes(T, H, INTER) + 3 * gemm_bytes(rt, H, INTER) + rt * INTER * 3 * B
    t_csa = bound(ATTN_CSA, ETA_GEMM, bytes_csa_gemm, BW_OUT) + bound(fl_idx + fl_csa, ETA_CSA, bytes_idx + bytes_csa, BW_OUT)
    t_hca = bound(ATTN_HCA, ETA_GEMM, bytes_hca_gemm, BW_OUT) + bound(fl_hca, ETA_HCA, bytes_hca, BW_OUT)
    t_moe = bound(moe, ETA_GEMM, bytes_moe, BW_IN)
    t_elem = (2 * T * H * 2 * B) / avail(BW_OUT)
    fwd = (
        N_CSA * (t_csa + t_moe + t_elem)
        + N_HCA * (t_hca + t_moe + t_elem)
        + bound(gemm(T, H, VOCAB), ETA_GEMM, gemm_bytes(T, H, VOCAB), BW_OUT)
    )
    flops = N_CSA * (ATTN_CSA + fl_idx + fl_csa + moe) + N_HCA * (ATTN_HCA + fl_hca + moe) + gemm(T, H, VOCAB)
    return {
        "t_csa": t_csa, "t_hca": t_hca, "t_moe": t_moe, "fwd": fwd, "flops": flops,
        "fl_idx": fl_idx, "fl_csa": fl_csa, "fl_hca": fl_hca, "idx": idx, "hca": hca, "csa": csa,
    }


FWD_USEFUL = sum(rank_ops(r, RT_BAL)["flops"] for r in range(CP)) / CP
MODEL = 3 * FWD_USEFUL
EARLY = rank_ops(0, RT_BAL)
LAST = rank_ops(CP - 1, RT)
FWD_TIME = LAST["fwd"]
BWD_TIME = 2 * FWD_TIME

T_QUP = L * bound(gemm(T, Q_LORA, HEADS * HD), ETA_GEMM, gemm_bytes(T, Q_LORA, HEADS * HD), BW_OUT)
T_IDX = N_CSA * (
    bound(FWD_IDX_PROJ, ETA_GEMM, gemm_bytes(T, Q_LORA, IDX_H * IDX_D) + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D), BW_OUT)
    + bound(LAST["fl_idx"], ETA_CSA, (T * IDX_H * IDX_D + (S // 4) * IDX_D + T * LAST["idx"]) * B, BW_OUT)
)
T_O = L * bound(FWD_O, ETA_GEMM, gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H), BW_OUT)
T_MOE = L * bound(6 * T * H * INTER + 6 * RT * H * INTER, ETA_GEMM, 3 * gemm_bytes(T, H, INTER) + 3 * gemm_bytes(RT, H, INTER) + RT * INTER * 3 * B, BW_IN)
T_HCA = N_HCA * bound(LAST["fl_hca"], ETA_HCA, (T * HEADS * HD + LAST["hca"] * HD * 2 + T * HEADS * HD) * B, BW_OUT)
T_CSA = N_CSA * bound(LAST["fl_csa"], ETA_CSA, (T * HEADS * HD + T * LAST["csa"] * HD * 2 + T * HEADS * HD) * B, BW_OUT)
T_RMS = L * ((2 * T * H * B) / avail(BW_OUT))
TIME_SEL = T_RMS + T_QUP + T_IDX + T_O + T_MOE
TIME_FULL = FWD_TIME

AG_BYTES = 2
RS_BYTES = 4
GATHER_ATTN = (P_ATTN / L) * AG_BYTES
GATHER_EXP = EXP * 3 * H * INTER * AG_BYTES
GATHER_SHARE = (3 * H * INTER + H * E) * AG_BYTES
GATHER = GATHER_ATTN + GATHER_EXP + GATHER_SHARE
GATHER_CSA = (P_CSA + EXP * 3 * H * INTER + 3 * H * INTER + H * E) * AG_BYTES
GATHER_HCA = (P_HCA + EXP * 3 * H * INTER + 3 * H * INTER + H * E) * AG_BYTES
AG_EMB = P_EMB * AG_BYTES
RS_LAYER = GATHER / AG_BYTES * RS_BYTES
RS_EMB = P_EMB * RS_BYTES
RS = P_LOCAL * RS_BYTES
AG_FWD = AG_EMB + L * GATHER + AG_EMB
AG_BWD = AG_EMB + L * GATHER + AG_EMB
T_EMBED_FWD = bound(gemm(T, H, VOCAB), ETA_GEMM, gemm_bytes(T, H, VOCAB), BW_OUT)
T_EMBED_BWD = 2 * T_EMBED_FWD
T_ELEM = (2 * T * H * 2 * B) / avail(BW_OUT)
# Two FSDP units per layer: attention weights, then MoE weights
# (router, shared expert, and the local 4 routed experts).
AG_ATTN_CSA = P_CSA * AG_BYTES
AG_ATTN_HCA = P_HCA * AG_BYTES
AG_MOE = GATHER_EXP + GATHER_SHARE
RS_ATTN_CSA = P_CSA * RS_BYTES
RS_ATTN_HCA = P_HCA * RS_BYTES
RS_MOE = (EXP * 3 * H * INTER + 3 * H * INTER + H * E) * RS_BYTES
LAST_ATTN_CSA = LAST["t_csa"] + T_ELEM
LAST_ATTN_HCA = LAST["t_hca"] + T_ELEM
LAST_MOE = LAST["t_moe"]
EARLY_ATTN_CSA = EARLY["t_csa"] + T_ELEM
EARLY_ATTN_HCA = EARLY["t_hca"] + T_ELEM
EARLY_MOE = EARLY["t_moe"]
EXP_REP = CP // EP
EXP_PER_SN = 1024 // EP
EXP_GRAD = EXP * 3 * H * INTER * RS_BYTES
if EXP_PER_SN == 1:
    EXP_AR_LAYER = 2 * (EXP_REP - 1) / EXP_REP * EXP_GRAD / BW_OUT
else:
    EXP_AR_LAYER = (
        2 * (EXP_PER_SN - 1) / EXP_PER_SN * EXP_GRAD / BW_IN
        + 2 * (3 / 4) * EXP_GRAD / BW_OUT
    )
MOE_SYNC = RS_MOE / BW_OUT + EXP_AR_LAYER
# Backward attention window must finish this layer's MoE sync and prefetch
# the previous layer's MoE weights. HCA attention backward is the tight window.
HCA_BWD_NEED = MOE_SYNC + AG_MOE / BW_OUT
CSA_BWD_NEED = MOE_SYNC + AG_MOE / BW_OUT
HCA_BWD_EXPOSE = max(0.0, HCA_BWD_NEED - 2 * LAST_ATTN_HCA)
CSA_BWD_EXPOSE = max(0.0, CSA_BWD_NEED - 2 * LAST_ATTN_CSA)
MOE_BWD_NEED_CSA = RS_ATTN_CSA / BW_OUT + AG_ATTN_CSA / BW_OUT
MOE_BWD_NEED_HCA = RS_ATTN_HCA / BW_OUT + AG_ATTN_HCA / BW_OUT
MOE_BWD_EXPOSE = max(0.0, max(MOE_BWD_NEED_CSA, MOE_BWD_NEED_HCA) - 2 * LAST_MOE)
# Layer 1 is taken as CSA, so every HCA attention-backward window also prefetches
# the preceding layer's MoE weights.
EXPOSE_HCA = N_HCA * HCA_BWD_EXPOSE
EXPOSE_CSA = N_CSA * CSA_BWD_EXPOSE
EXPOSE_MOE_BWD = L * MOE_BWD_EXPOSE
# Step start: embedding AG, then layer-1 attention AG that embedding forward cannot cover.
EXPOSE_START = AG_EMB / BW_OUT + max(0.0, AG_ATTN_CSA / BW_OUT - T_EMBED_FWD)
# Step end: layer-1 attention RS left after embedding backward, then embedding RS.
EXPOSE_END = max(0.0, RS_ATTN_CSA / BW_OUT - T_EMBED_BWD) + RS_EMB / BW_OUT
EXPOSED = EXPOSE_START + EXPOSE_END + EXPOSE_HCA + EXPOSE_CSA + EXPOSE_MOE_BWD
DENSE_LAYER_GRAD = (P_ATTN + P_ROUTER + P_SHARED) / L * RS_BYTES
CP_INTRA = DENSE_LAYER_GRAD / BW_IN
CP_INTER = 2 * (3 / 4) * (DENSE_LAYER_GRAD / 1024) / BW_OUT
CP_AR_LAYER = 2 * CP_INTRA + CP_INTER
CP_BYTES = ((S // 4) * HD + (S // 4) * IDX_D) * B
EP_BYTES = max(T * TOPK, RT) * H * 3


def vis_idx(rank):
    base = rank * T
    total = 0
    for j in range(T):
        total += min(S // 4, (base + j + 1) // 4)
    return total / T


def vis_hca(rank):
    base = rank * T
    total = 0
    for j in range(T):
        total += min(S // 128, (base + j + 1) // 128)
    return total / T + WIN


ACT = {
    "mHC 残差": L * HC * T * H * B,
    "RMSNorm 输出": L * 2 * T * H * B,
    "Q latent": L * T * Q_LORA * B,
    "Q 上投影": L * T * HEADS * HD * B,
    "注意力输出": L * T * HEADS * HD * B,
    "输出 latent": L * T * O_GROUPS * O_LORA * B,
    "CSA 压缩 KV": N_CSA * (S // 4) * HD * B,
    "Indexer key": N_CSA * (S // 4) * IDX_D * B,
    "HCA 压缩 KV": N_HCA * (S // 128) * HD * B,
    "路由专家输入": L * RT * H * B,
    "共享专家输入": L * T * H * B,
    "MoE 中间量": L * (RT * 2 * INTER * B + RT * INTER * B + RT * H * B + T * 2 * INTER * B + T * INTER * B),
    "Indexer 分数": N_CSA * T * vis_idx(CP - 1) * B,
    "CSA 分数": N_CSA * T * (TOPK_IDX + WIN) * HEADS * B,
    "HCA 分数": N_HCA * T * vis_hca(CP - 1) * HEADS * B,
}
TOTAL_ACT = sum(ACT.values())
HCA_SCORE_LAYER = T * vis_hca(CP - 1) * HEADS * B
RELOAD_BUFS = 2
RELOAD_BUF = RELOAD_BUFS * HCA_SCORE_LAYER
RESIDENT = ROOM - RELOAD_BUF
OFF_ALL = TOTAL_ACT - RESIDENT
KEEP_SEL = (
    ACT["mHC 残差"] + ACT["Q latent"] + ACT["注意力输出"] + ACT["CSA 压缩 KV"]
    + ACT["Indexer key"] + ACT["HCA 压缩 KV"] + ACT["路由专家输入"] + ACT["共享专家输入"]
    + L * T * HEADS * 4 + L * T * HD * B + N_CSA * T * TOPK_IDX * 4 + L * T * TOPK * 4
)
OFF_SEL = max(0.0, KEEP_SEL - ROOM)
PEAK_HCA = (T * vis_hca(CP - 1) * HEADS * B) / (2 * LAST["t_hca"])
PEAK_KV = CP_BYTES / (2 * EARLY["t_csa"])
PEAK_ROUTE = (RT * H * B) / (2 * LAST["t_moe"])
AVG_ALL = OFF_ALL / BWD_TIME
AVG_SEL = OFF_SEL / BWD_TIME


def step_mfu(extra):
    step = FWD_TIME + BWD_TIME + EXPOSED + extra
    return step, MODEL / (PEAK * step)


STEP_ALL, MFU_ALL = step_mfu(0)
STEP_SEL, MFU_SEL = step_mfu(TIME_SEL)
STEP_FULL, MFU_FULL = step_mfu(TIME_FULL)

BW_H2D = 200e9 * 0.80
BW_D2D80 = 4e12 * 0.80
PEAK_IDX = (T * vis_idx(CP - 1) * B) / (2 * LAST["t_csa"])
PEAK_CSA_SCORE = (T * (TOPK_IDX + WIN) * HEADS * B) / (2 * LAST["t_csa"])
MOE_MID_LAYER = RT * 2 * INTER * B + RT * INTER * B + RT * H * B + T * 2 * INTER * B + T * INTER * B
PEAK_MOE_MID = MOE_MID_LAYER / (2 * LAST["t_moe"])
TIME_H2D = T_HCA + T_MOE
KEEP_H2D = TOTAL_ACT - ACT["HCA 分数"] - ACT["MoE 中间量"]


def fsdp_exposed(bw_ag):
    need = MOE_SYNC + AG_MOE / bw_ag
    hca_ex = max(0.0, need - 2 * LAST_ATTN_HCA)
    csa_ex = max(0.0, need - 2 * LAST_ATTN_CSA)
    moe_need = max(RS_ATTN_CSA, RS_ATTN_HCA) / BW_OUT + max(AG_ATTN_CSA, AG_ATTN_HCA) / bw_ag
    moe_ex = max(0.0, moe_need - 2 * LAST_MOE)
    fwd_ex = (
        N_CSA * max(0.0, AG_MOE / bw_ag - LAST_ATTN_CSA)
        + N_HCA * max(0.0, AG_MOE / bw_ag - LAST_ATTN_HCA)
        + L * max(0.0, max(AG_ATTN_CSA, AG_ATTN_HCA) / bw_ag - LAST_MOE)
    )
    start = AG_EMB / bw_ag + max(0.0, AG_ATTN_CSA / bw_ag - T_EMBED_FWD)
    end = max(0.0, RS_ATTN_CSA / BW_OUT - T_EMBED_BWD) + RS_EMB / BW_OUT
    return start + end + N_HCA * hca_ex + N_CSA * csa_ex + L * moe_ex + fwd_ex


def mfu_with(exposed, extra):
    step = FWD_TIME + BWD_TIME + exposed + extra
    return step, MODEL / (PEAK * step)


EXPOSED_PARAM = fsdp_exposed(BW_OUT)
EXPOSED_BUS = fsdp_exposed(BW_D2D80)
STEP_BASE, MFU_BASE = mfu_with(EXPOSED_PARAM, TIME_FULL)
STEP_OPT1, MFU_OPT1 = mfu_with(EXPOSED_PARAM, TIME_H2D)
STEP_OPT2, MFU_OPT2 = mfu_with(EXPOSED_PARAM, 0.0)
STEP_OPT3, MFU_OPT3 = mfu_with(EXPOSED_BUS, 0.0)
STEP_BUS_SEL, MFU_BUS_SEL = mfu_with(EXPOSED_BUS, TIME_SEL)
STEP_BUS_FULL, MFU_BUS_FULL = mfu_with(EXPOSED_BUS, TIME_FULL)
BW_CM = 200e9 * 0.95


def grad_sync_time(bw_param):
    ar = (
        2 * (EXP_PER_SN - 1) / EXP_PER_SN * EXP_GRAD / BW_IN
        + 2 * (3 / 4) * EXP_GRAD / bw_param
    )
    moe = L * (RS_MOE / bw_param + ar)
    attn = N_CSA * RS_ATTN_CSA / bw_param + N_HCA * RS_ATTN_HCA / bw_param
    emb = 2 * RS_EMB / bw_param
    return moe + attn + emb, ar


def pipe_step(bw_param):
    sync, ar = grad_sync_time(bw_param)
    start = AG_EMB / BW_D2D80 + max(0.0, AG_ATTN_CSA / BW_D2D80 - T_EMBED_FWD)
    bwd_wall = max(BWD_TIME, sync)
    step = FWD_TIME + bwd_wall + start
    return step, MODEL / (PEAK * step), sync, ar, max(0.0, sync - BWD_TIME)


SYNC_160, AR_160 = grad_sync_time(BW_OUT)
SYNC_190, AR_190 = grad_sync_time(BW_CM)
STEP_OPT4, MFU_OPT4, _, _, TAIL_OPT4 = pipe_step(BW_OUT)
STEP_OPT5, MFU_OPT5, _, _, TAIL_OPT5 = pipe_step(BW_CM)



from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "step-time-mfu-breakdown.pptx"
TEMPLATE = Path("/tmp/ott-template.pptx")
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, GOLD_BG, BLUE_BG, RED_BG = "E7F4F3", "F8F1E4", "E8EEF5", "FDECEC"
PANEL, SOFT = "F7F8FA", "EEF2F6"
PIE_COLORS = ["1F4E79", "0E7A76", "C7000B", "C4A35A", "5C6570", "7A541C"]

START_BUS = AG_EMB / BW_D2D80 + max(0.0, AG_ATTN_CSA / BW_D2D80 - T_EMBED_FWD)
FOOT = "8M   CP=4096  DP=256  EP=512  FSDP   不均衡度 0.3   末段热卡一步"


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
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)
    return box


def rich(slide, x, y, w, h, parts, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    p = frame.paragraphs[0]
    p.alignment = align
    for value, size, bold, color in parts:
        run = p.add_run()
        run.text = value
        set_font(run, size, bold, color)
    return box


def rect(slide, x, y, w, h, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(0.75)
    return shape


def clear_slides(prs):
    sld_id_lst = prs.slides._sldIdLst
    for sld_id in list(sld_id_lst):
        r_id = sld_id.get(qn("r:id"))
        prs.part.drop_rel(r_id)
        sld_id_lst.remove(sld_id)


def hide_placeholders(slide):
    for shape in slide.placeholders:
        if shape.has_text_frame:
            shape.text_frame.clear()


def chrome(slide, page, title_left, title_red):
    hide_placeholders(slide)
    rich(
        slide, 0.38, 0.16, 12.5, 0.42,
        [(title_left, 22, True, INK), (title_red, 22, True, RED)],
        anchor=MSO_ANCHOR.MIDDLE,
    )
    rect(slide, 0.38, 0.62, 0.86, 0.045, RED)
    rect(slide, 0.38, 6.92, 12.55, 0.012, LINE)
    text(slide, 0.38, 7.02, 0.42, 0.28, f"{page:02d}", 12, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.84, 7.02, 9.6, 0.28, FOOT, 11, False, MUTED, anchor=MSO_ANCHOR.MIDDLE)


def section(slide, x, y, w, title):
    rect(slide, x, y + 0.04, 0.06, 0.20, RED)
    text(slide, x + 0.14, y, w, 0.28, title, 13, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(36000)
    cell.margin_right = Emu(28000)
    cell.margin_top = Emu(4000)
    cell.margin_bottom = Emu(4000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def table(slide, x, y, w, h, rows, widths, size=11):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(widths):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            fill = NAVY if r == 0 else (ZEBRA if r % 2 == 0 else WHITE)
            set_cell(tbl.cell(r, c), value, size, r == 0 or c == 0, WHITE if r == 0 else INK, fill)
    return shape


def color_pie(chart, colors):
    series = chart.series[0]
    for i, color in enumerate(colors):
        pt = series.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = rgb(color)
        pt.format.line.color.rgb = rgb(WHITE)


def pie(slide, x, y, w, h, labels, values, colors=None):
    data = CategoryChartData()
    data.categories = labels
    data.add_series("一步时间", values)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.PIE, Inches(x), Inches(y), Inches(w), Inches(h), data
    ).chart
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(10)
    chart.legend.font.name = FONT
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.show_percentage = True
    plot.data_labels.show_value = False
    plot.data_labels.show_category_name = False
    plot.data_labels.font.size = Pt(10)
    plot.data_labels.font.name = FONT
    plot.data_labels.font.bold = True
    color_pie(chart, colors or PIE_COLORS[: len(values)])
    return chart


def judge(slide, value):
    rect(slide, 0.38, 6.38, 0.08, 0.46, RED)
    rect(slide, 0.46, 6.38, 12.47, 0.46, "F8F1F1")
    text(slide, 0.62, 6.38, 12.2, 0.46, value, 13, True, INK, anchor=MSO_ANCHOR.MIDDLE)


def slide_formula(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(s, 1, "一步时间构成：", "逻辑公式与两档代入")
    section(s, 0.38, 0.76, 6.2, "一步时间怎么加出来")
    rect(s, 0.38, 1.10, 6.30, 3.55, PANEL)
    text(
        s, 0.54, 1.22, 6.00, 3.30,
        "一步由序列末段、专家负载最热的卡决定。\n"
        "T_step = T_fwd + T_bwd_wall + T_recompute + T_exposed\n\n"
        "T_bwd = 2 × T_fwd\n"
        "T_bwd_wall = max(T_bwd, T_grad_sync)\n"
        "T_exposed = 计算窗口盖不住的通信\n\n"
        "基线全部重计算：T_recompute = T_fwd\n"
        "优化 5 激活卸载后：T_recompute = 0",
        14, False, INK,
    )
    section(s, 6.90, 0.76, 6.0, "MFU 怎么从一步时间得到")
    rect(s, 6.90, 1.10, 6.05, 3.55, PANEL)
    text(
        s, 7.06, 1.22, 5.75, 3.30,
        "MFU = FLOPs_useful / (3.6 PFLOPS × T_step)\n\n"
        f"有用 FLOPs = {MODEL/1e15:.3f} PFLOP\n"
        "按各 CP 卡因果平均、专家均衡统计。\n"
        "分母用末段热卡一步时间。\n\n"
        f"理想一步 = {MODEL/PEAK:.3f} s，对应 MFU 100%。\n"
        "实际一步越长，MFU 越低。",
        14, False, INK,
    )
    rows = [
        ["档位", "一步公式", "代入结果", "MFU"],
        [
            "基线 27.6%",
            "4 × T_fwd + T_exposed",
            f"4 × {FWD_TIME:.3f} + {EXPOSED_PARAM:.3f} = {STEP_BASE:.2f} s",
            f"{MFU_BASE*100:.1f}%",
        ],
        [
            "优化 5  45.3%",
            "T_fwd + T_bwd + T_start",
            f"{FWD_TIME:.3f} + {BWD_TIME:.3f} + {START_BUS*1e3:.0f} ms = {STEP_OPT5:.2f} s",
            f"{MFU_OPT5*100:.1f}%",
        ],
    ]
    table(s, 0.38, 4.80, 12.57, 1.42, rows, [2.3, 3.5, 5.17, 1.6], 12)
    judge(s, "基线一步是 4 倍前向加露出通信。优化叠加后，重计算和梯度同步都离开关键路径，一步回到前向加反向。")


def slide_base(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(s, 2, "基线 MFU 27.6%：", f"一步 {STEP_BASE:.2f} s 打开")
    labels = [
        f"前向计算 {FWD_TIME:.2f} s",
        f"反向计算 {BWD_TIME:.2f} s",
        f"全部重计算 {TIME_FULL:.2f} s",
        f"露出通信 {EXPOSED_PARAM:.2f} s",
    ]
    values = [FWD_TIME, BWD_TIME, TIME_FULL, EXPOSED_PARAM]
    pie(s, 0.10, 0.74, 6.20, 4.35, labels, values, ["1F4E79", "0E7A76", "C7000B", "C4A35A"])
    rows = [
        ["构成", "绝对值", "占一步"],
        ["前向计算", f"{FWD_TIME:.3f} s", f"{FWD_TIME/STEP_BASE*100:.1f}%"],
        ["反向计算", f"{BWD_TIME:.3f} s", f"{BWD_TIME/STEP_BASE*100:.1f}%"],
        ["全部重计算", f"{TIME_FULL:.3f} s", f"{TIME_FULL/STEP_BASE*100:.1f}%"],
        ["露出通信", f"{EXPOSED_PARAM:.3f} s", f"{EXPOSED_PARAM/STEP_BASE*100:.1f}%"],
        ["一步合计", f"{STEP_BASE:.3f} s", "100%"],
    ]
    table(s, 6.45, 0.78, 6.50, 2.28, rows, [2.35, 2.15, 2.00], 11)
    parts = [
        ["露出通信再拆开", "绝对值", "占露出通信"],
        ["HCA 反向窗口", f"{EXPOSE_HCA*1e3:.0f} ms", f"{EXPOSE_HCA/EXPOSED_PARAM*100:.1f}%"],
        ["CSA 反向窗口", f"{EXPOSE_CSA*1e3:.0f} ms", f"{EXPOSE_CSA/EXPOSED_PARAM*100:.1f}%"],
        ["步尾同步", f"{EXPOSE_END*1e3:.0f} ms", f"{EXPOSE_END/EXPOSED_PARAM*100:.1f}%"],
        ["步首汇聚", f"{EXPOSE_START*1e3:.0f} ms", f"{EXPOSE_START/EXPOSED_PARAM*100:.1f}%"],
    ]
    table(s, 6.45, 3.16, 6.50, 1.95, parts, [2.35, 2.15, 2.00], 11)
    text(
        s, 0.38, 5.22, 12.55, 1.05,
        f"有用计算只有前向加反向 {FWD_TIME+BWD_TIME:.2f} s，占一步 {(FWD_TIME+BWD_TIME)/STEP_BASE*100:.1f}%。"
        f"另外 {TIME_FULL+EXPOSED_PARAM:.2f} s 是重计算和露出通信。\n"
        f"HCA 反向窗口只有 {2*LAST_ATTN_HCA*1e3:.1f} ms，盖不住 MoE 梯度同步 {MOE_SYNC*1e3:.1f} ms 加参数预取 {AG_MOE/BW_OUT*1e3:.1f} ms。"
        f"31 层 HCA 合计露出 {EXPOSE_HCA:.2f} s，是通信里最大的一块。\n"
        "所以 27.6% 的瓶颈是全部重计算，以及参数面 160 GB/s 下反向窗口盖不住的同步与预取。",
        13, False, INK,
    )
    judge(s, "基线瓶颈：重计算多做一遍前向；HCA、CSA 反向窗口盖不住参数面同步与预取。")


def slide_opt5(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(s, 3, "优化叠加后 MFU 45.3%：", f"一步 {STEP_OPT5:.2f} s 打开")
    labels = [
        f"前向计算 {FWD_TIME:.2f} s",
        f"反向计算 {BWD_TIME:.2f} s",
        f"步首汇聚 {START_BUS*1e3:.0f} ms",
    ]
    values = [FWD_TIME, BWD_TIME, START_BUS]
    pie(s, 0.10, 0.74, 6.20, 4.35, labels, values, ["1F4E79", "0E7A76", "C4A35A"])
    rows = [
        ["构成", "绝对值", "占一步"],
        ["前向计算", f"{FWD_TIME:.3f} s", f"{FWD_TIME/STEP_OPT5*100:.1f}%"],
        ["反向计算", f"{BWD_TIME:.3f} s", f"{BWD_TIME/STEP_OPT5*100:.1f}%"],
        ["全部重计算", "0", "0%"],
        ["梯度同步尾部", "0", "0%"],
        ["步首汇聚", f"{START_BUS*1e3:.1f} ms", f"{START_BUS/STEP_OPT5*100:.2f}%"],
        ["一步合计", f"{STEP_OPT5:.3f} s", "100%"],
    ]
    table(s, 6.45, 0.78, 6.50, 2.40, rows, [2.35, 2.15, 2.00], 11)
    rows2 = [
        ["相对基线", "基线", "优化 5"],
        ["一步时间", f"{STEP_BASE:.2f} s", f"{STEP_OPT5:.2f} s"],
        ["重计算", f"{TIME_FULL:.2f} s", "0"],
        ["露出通信", f"{EXPOSED_PARAM:.2f} s", f"{START_BUS*1e3:.1f} ms"],
        ["梯度同步", f"{SYNC_160:.2f} s，未盖住", f"{SYNC_190:.2f} s，已盖住"],
        ["MFU", f"{MFU_BASE*100:.1f}%", f"{MFU_OPT5*100:.1f}%"],
    ]
    table(s, 6.45, 3.28, 6.50, 1.85, rows2, [1.70, 2.40, 2.40], 11)
    text(
        s, 0.38, 5.22, 12.55, 1.05,
        f"梯度同步 {SYNC_190:.2f} s，短于反向计算 {BWD_TIME:.2f} s，全部叠进反向墙钟。\n"
        f"饼图里步首汇聚只有 {START_BUS*1e3:.0f} ms，占比 {START_BUS/STEP_OPT5*100:.2f}%，切片几乎看不见。\n"
        f"一步从 {STEP_BASE:.2f} s 降到 {STEP_OPT5:.2f} s，MFU 从 {MFU_BASE*100:.1f}% 升到 {MFU_OPT5*100:.1f}%。",
        13, False, INK,
    )
    judge(s, "优化叠加后，一步回到末段卡的前向加反向。剩下的 MFU 空间主要在计算本身。")


def build():
    if not TEMPLATE.exists():
        raise SystemExit(f"missing Huawei template: {TEMPLATE}")
    prs = Presentation(str(TEMPLATE))
    clear_slides(prs)
    slide_formula(prs)
    slide_base(prs)
    slide_opt5(prs)
    prs.save(OUT)
    print(f"saved {OUT}")
    print(f"BASE {STEP_BASE:.3f} MFU {MFU_BASE*100:.2f}")
    print(f"OPT5 {STEP_OPT5:.3f} MFU {MFU_OPT5*100:.2f} START {START_BUS*1e3:.2f} ms")


if __name__ == "__main__":
    build()
