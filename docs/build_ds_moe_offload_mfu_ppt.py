#!/usr/bin/env python3
"""Huawei-style deck: activation offload, MFU, and FSDP for CP=4096 DP=256 EP=1024."""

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
CP, DP, EP = 4096, 256, 1024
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
STATE = 3 * (P_LOCAL / DP) * 2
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

GATHER_ATTN = (P_ATTN / L) * 2
GATHER_EXP = EXP * 3 * H * INTER * 2
GATHER_SHARE = (3 * H * INTER + H * E) * 2
GATHER = GATHER_ATTN + GATHER_EXP + GATHER_SHARE
RS = P_LOCAL * 2
EXPOSED = (P_LOCAL / L) * 2 / BW_OUT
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
    return shape


def box(slide, x, y, w, h, value, fill, color=INK, size=10, bold=True):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(NAVY)
    shape.line.width = Pt(0.75)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(40000))
    p = frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = value
    set_font(run, size, bold, color)
    return shape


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
    cell.margin_top = Emu(5000)
    cell.margin_bottom = Emu(5000)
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


def pie(slide, x, y, w, h, labels, values):
    data = CategoryChartData()
    data.categories = labels
    data.add_series("占比", values)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.PIE, Inches(x), Inches(y), Inches(w), Inches(h), data
    ).chart
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(9)
    chart.legend.font.name = FONT
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.show_percentage = True
    plot.data_labels.show_value = False
    plot.data_labels.show_category_name = False
    plot.data_labels.font.size = Pt(9)
    plot.data_labels.font.name = FONT
    return chart


def card(slide, x, y, w, h, title, body, fill=TEAL_BG, title_color=TEAL):
    rect(slide, x, y, w, h, fill)
    text(slide, x + 0.12, y + 0.08, w - 0.22, 0.26, title, 12, True, title_color)
    text(slide, x + 0.12, y + 0.36, w - 0.22, h - 0.44, body, 11, False, INK)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    foot = "8M   CP=4096  DP=256  EP=1024  FSDP   不均衡度0.3   口径见末页"

    s = prs.slides.add_slide(blank)
    chrome(s, 1, f"HBM 约束下 MFU 最优：全部保留，卸载 {gb(OFF_ALL):.0f} GB，MFU {MFU_ALL*100:.1f}%", foot)
    card(s, 0.38, 0.72, 4.05, 1.55, "HBM",
         f"激活额度 {gb(ROOM):.1f} GB。\n取回双缓冲 {gb(RELOAD_BUF):.1f} GB。\n驻留上限 {gb(RESIDENT):.1f} GB。\n单卡卸载 {gb(OFF_ALL):.0f} GB。")
    card(s, 4.58, 0.72, 4.15, 1.55, "H2D",
         f"峰值 {PEAK_HCA/1e9:.0f} GB/s。\n整段平均 {AVG_ALL/1e9:.0f} GB/s。\n峰值来自末段卡 HCA 分数。\n低于节点内 D2D 3600 GB/s。",
         GOLD_BG, GOLD)
    card(s, 8.88, 0.72, 4.05, 1.55, "MFU",
         f"全保留不重算 {MFU_ALL*100:.1f}%。\n选择性重计算 {MFU_SEL*100:.1f}%。\n全层重计算 {MFU_FULL*100:.1f}%。\n有用模型 FLOPs {MODEL/1e15:.2f} PFLOP。")
    rows = [
        ["策略", "单卡保留", "单卡卸载", "峰值 H2D", "平均 H2D", "规划 MFU"],
        ["全保留，不重算", f"{gb(TOTAL_ACT):.0f} GB", f"{gb(OFF_ALL):.0f} GB", f"{PEAK_HCA/1e9:.0f} GB/s", f"{AVG_ALL/1e9:.0f} GB/s", f"{MFU_ALL*100:.1f}%"],
        ["选择性重计算", f"{gb(KEEP_SEL):.0f} GB", f"{gb(OFF_SEL):.0f} GB", f"{PEAK_ROUTE/1e9:.0f} GB/s", f"{AVG_SEL/1e9:.0f} GB/s", f"{MFU_SEL*100:.1f}%"],
        ["全层重计算", "约 12 GB 残差", "0", "0", "0", f"{MFU_FULL*100:.1f}%"],
    ]
    table(s, 0.38, 2.48, 12.55, 1.85, rows, [2.3, 1.8, 1.8, 2.0, 2.0, 2.65], 11)
    text(s, 0.38, 4.55, 12.55, 2.25,
         "卸载原则：前向把激活写入 DRAM；反向 H2D 取回时，数据要先落入 HBM。激活额度里要留出取回缓冲，驻留激活不能占满。\n"
         "MFU 摸高时，凡是取回峰值不超过节点内 D2D 3600 GB/s 的激活都保留。本配置最高峰值是末段卡 HCA 分数 1186 GB/s，因此不重算。\n"
         f"MFU = 有用模型 FLOPs /（3.6 PFLOPS × 末段热卡一步时间）。有用 FLOPs 按各 CP 卡因果平均、专家均衡计算，为 {MODEL/1e15:.2f} PFLOP。\n"
         "全保留一步更短，所以 MFU 高于选择性重计算和全层重计算。选择性重计算仍重算 Indexer、HCA 分数和 MoE 中间量。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 2, "模型信息：40.15T DeepSeek-MoE，61 层 CSA/HCA，4096 路由专家", foot)
    rows = [
        ["项目", "取值", "项目", "取值"],
        ["hidden_size", "12288", "num_hidden_layers", "61：30 CSA + 31 HCA"],
        ["num_attention_heads", "192", "head_dim", "512"],
        ["qk_rope_head_dim", "64", "sliding_window", "128"],
        ["q_lora_rank", "2688", "o_lora_rank / o_groups", "1792 / 16"],
        ["index_n_heads", "64", "index_head_dim / index_topk", "128 / 1024"],
        ["CSA 压缩比", "4", "HCA 压缩比", "128"],
        ["n_routed_experts", "4096", "n_shared_experts", "1"],
        ["num_experts_per_tok", "74", "moe_intermediate_size", "4352"],
        ["vocab_size", "129280", "mHC 路数", "4"],
        ["总参数", f"{P_TOTAL/1e12:.2f} T", "CSA / HCA 单层参数", f"{P_CSA/1e6:.1f} M / {P_HCA/1e6:.1f} M"],
        ["注意力参数", f"{P_ATTN/1e9:.2f} B", "路由专家参数", f"{L*E*3*H*INTER/1e12:.2f} T"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.55, rows, [2.5, 3.7, 3.1, 3.45], 10)
    text(s, 0.38, 6.35, 12.55, 0.55,
         "题目 JSON 未给 compress_ratios 和 hc_mult。层表按 30 层 CSA、31 层 HCA，压缩比 4 和 128，mHC 按 4 路。MTP 不计入这 61 层。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 3, "并行信息：CP=4096，DP=256，EP=1024，FSDP 沿 DP 切开", foot)
    rows = [
        ["项目", "取值", "含义"],
        ["总卡数", "1,048,576 = 4096 × 256", "一个 DP 副本做一条 8M 序列的 CP"],
        ["CP", "4096", f"每卡 {T} token；因果可见范围随 CP rank 变化"],
        ["DP", "256", "FSDP 分片组；跨超节点"],
        ["EP", "1024", f"每卡 {EXP} 个路由专家；一组正好 1 个超节点"],
        ["TP / PP", "1 / 1", "题目未给，按不切张量、不切流水"],
        ["FSDP", "开启，沿 DP=256", "注意力、路由、共享专家和本卡 4 个专家都再分片"],
        ["microbatch", "每个 DP 副本 1 条 8M 序列", "每卡 2048 token"],
        ["专家不均衡", "0.3，热卡/平均 = 1.3", f"均衡 {RT_BAL:,} token，热卡 {RT:,} token"],
        ["超节点映射", "超节点 1024 卡", "CP 组跨 4 个超节点；EP 组留在超节点内"],
        ["序列", "8M = 8,388,608", "CP 按连续 token 切分"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.35, rows, [2.2, 4.3, 6.25], 11)
    text(s, 0.38, 6.18, 12.55, 0.70,
         "一步时间由序列末段且专家负载最热的卡决定。前端 CP 卡因果窗口短，先算完后等待。MFU 分子用各卡平均有用 FLOPs。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 4, "集群配置：3.6 PFLOPS，384 GB HBM，超节点 1024 卡", foot)
    rows = [
        ["项目", "取值", "本次有效值"],
        ["集群规模", "1,048,576 卡", "1024 个超节点"],
        ["超节点", "1024 卡", "EP=1024 与超节点重合"],
        ["FP16 cube", "3.6 PFLOPS", "MFU 分母用这个峰值"],
        ["vector", "180 TFLOPS", "RMSNorm、SwiGLU 等向量算子"],
        ["HBM 容量", "384 GB", f"训练状态 {gb(STATE):.2f} GB，预留 24 GB，激活额度 {gb(ROOM):.1f} GB"],
        ["HBM 访存", "38.4 TB/s", "计算与通信并发时，计算可用带宽扣除通信带宽"],
        ["节点内带宽", "4 TB/s，效率 90%", f"有效 {BW_IN/1e9:.0f} GB/s；争抢时均分"],
        ["节点间带宽", "200 GB/s，效率 80%", f"有效 {BW_OUT/1e9:.0f} GB/s"],
        ["算力效率", "GEMM 80%，CSA 54.91%，HCA 71.39%", "效率只进入时间，不进入 MFU 分子"],
        ["H2D 上限", "本次按可摸高到节点内 D2D", f"有效上限 {BW_IN/1e9:.0f} GB/s"],
        ["序列 / 精度", "8M，激活按 FP16 2 字节", "参数、梯度、动量按 FP16 估算训练状态"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.55, rows, [2.3, 5.0, 5.45], 10)
    text(s, 0.38, 6.35, 12.55, 0.55,
         "节点内带宽用于超节点内 EP。CP=4096 跨超节点，压缩 KV 汇聚走节点间 160 GB/s。FSDP 汇聚和梯度同步也走节点间带宽。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 5, "前向流程：金色标记是可卸载到 DRAM 的激活", foot)
    fwd = [
        (0.28, "输入残差\nmHC 4 路"),
        (2.42, "RMSNorm"),
        (4.56, "Q/KV 投影\n压缩 KV"),
        (6.70, "Indexer\n选 top-1024"),
        (8.84, "CSA / HCA\n核心注意力"),
        (10.98, "输出投影"),
    ]
    for x, label in fwd:
        box(s, x, 1.05, 1.78, 0.78, label, TEAL_BG, NAVY, 10)
    for x in (2.06, 4.20, 6.34, 8.48, 10.62):
        text(s, x, 1.25, 0.36, 0.30, "→", 14, True, RED, PP_ALIGN.CENTER)
    text(s, 0.30, 1.90, 12.4, 0.28, "可卸载：压缩 KV、Indexer key、Indexer 分数、注意力分数、Q 上投影、注意力输出、输出 latent", 11, True, GOLD)
    fwd2 = [
        (0.28, "残差相加"),
        (2.42, "RMSNorm"),
        (4.56, "路由\n每 token 选 74"),
        (6.70, "Dispatch\nEP=1024"),
        (8.84, "共享专家 +\n路由专家 FFN"),
        (10.98, "Combine\n输出残差"),
    ]
    for x, label in fwd2:
        box(s, x, 2.40, 1.78, 0.78, label, BLUE_BG, NAVY, 10)
    for x in (2.06, 4.20, 6.34, 8.48, 10.62):
        text(s, x, 2.60, 0.36, 0.30, "→", 14, True, RED, PP_ALIGN.CENTER)
    text(s, 0.30, 3.25, 12.4, 0.28, "可卸载：共享专家输入、路由专家输入、gate/up/SwiGLU 中间量、专家输出", 11, True, GOLD)
    rows = [
        ["前向位置", "产生的激活", "全保留时", "选择性重计算时"],
        ["压缩与 Indexer", "压缩 KV、Indexer key、Indexer 分数", "DRAM 或 HBM", "KV 和 key 保留，分数重算"],
        ["核心注意力", "注意力分数、注意力输出", "DRAM 或 HBM", "输出保留，分数重算"],
        ["投影", "Q 上投影、输出 latent", "DRAM 或 HBM", "重算"],
        ["MoE", "专家输入、SwiGLU 中间量", "DRAM 或 HBM", "输入保留，中间量重算"],
        ["层间", "mHC 残差", "优先留 HBM", "留 HBM"],
    ]
    table(s, 0.28, 3.65, 12.75, 2.55, rows, [2.2, 4.3, 2.6, 3.65], 10)
    text(s, 0.38, 6.35, 12.55, 0.55,
         "D2H 发生在该激活生成之后、本层计算结束前。HBM 放得下就留下，放不下的写入 DRAM。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 6, "反向取回与计算掩盖：H2D 在消费前完成，带宽由窗口决定", foot)
    text(s, 0.38, 0.68, 12.5, 0.55,
         "前向用 D2H 把激活写入 DRAM，反向用 H2D 取回。取回必须在消费算子开始前结束，并与前一段计算重叠。重叠窗口内搬完，搬运就不进入临界路径。",
         12)
    text(s, 0.38, 1.28, 1.5, 0.28, "计算", 11, True, NAVY)
    rect(s, 1.90, 1.30, 4.30, 0.32, TEAL)
    text(s, 1.95, 1.32, 4.20, 0.28, "上一层反向计算", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 6.30, 1.30, 3.40, 0.32, TEAL)
    text(s, 6.35, 1.32, 3.30, 0.28, "本层反向消费", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 0.38, 1.72, 1.5, 0.28, "H2D 取回", 11, True, GOLD)
    rect(s, 1.90, 1.74, 4.30, 0.32, GOLD)
    text(s, 1.95, 1.76, 4.20, 0.28, "预取本层激活", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 6.30, 1.74, 3.40, 0.32, "C9A15B")
    text(s, 6.35, 1.76, 3.30, 0.28, "消费已取回数据", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 9.85, 1.28, 3.05, 0.78, "取回时间 ≤ 重叠窗口\n则计算不等待 H2D", 11, False, INK)
    text(s, 0.38, 2.20, 12.5, 0.85,
         "带宽公式：所需带宽 = 搬运字节 / 可重叠窗口。峰值带宽 = 单层取回字节 / 该算子反向时间。平均带宽 = 单卡卸载总量 / 反向计算时间。\n"
         f"本配置峰值：末段卡 HCA 分数 51.63 GB / 43.55 ms = {PEAK_HCA/1e9:.0f} GB/s。平均：卸载 {gb(OFF_ALL):.0f} GB / 反向 {BWD_TIME:.2f} s = {AVG_ALL/1e9:.0f} GB/s。",
         12)
    rows = [
        ["反向消费点", "需要的激活", "已卸载则", "未保留则"],
        ["专家 FFN 反向", "路由专家输入、SwiGLU 中间量", "上一层计算期间 H2D 取回", "由专家输入重算中间量"],
        ["CSA / HCA 反向", "压缩 KV、注意力分数", "上一层计算期间 H2D 取回", "重算分数"],
        ["Indexer / Q 投影", "Indexer key 与分数、Q 上投影", "消费前 H2D 取回", "由保留输入重算"],
        ["层间残差", "mHC 残差", "留在 HBM，不走 H2D", "—"],
    ]
    table(s, 0.28, 3.20, 12.75, 2.35, rows, [2.4, 3.9, 3.5, 2.95], 10)
    text(s, 0.38, 5.70, 12.55, 1.15,
         "前向 D2H 同理：激活生成后写入 DRAM，窗口是后续计算时间。所需 D2H 带宽 = 单层卸载字节 / 后续计算时间。\n"
         f"压缩 KV 优先留在 HBM。若前端卡卸载这 2.68 GB，窗口只有 2.84 ms，峰值会到 {PEAK_KV/1e9:.0f} GB/s。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 7, f"HBM 约束下的卸载清单：驻留 {gb(RESIDENT):.0f} GB，卸载 {gb(OFF_ALL):.0f} GB", foot)
    rows = [["激活", "单卡 61 层", "放置", "取回峰值 H2D", "不重算"]]
    placement = [
        ("HCA 分数", ACT["HCA 分数"], "DRAM", f"{PEAK_HCA/1e9:.0f} GB/s"),
        ("MoE 中间量", ACT["MoE 中间量"], "DRAM", "224 GB/s"),
        ("路由专家输入", ACT["路由专家输入"], f"HBM {gb(RESIDENT - (ACT['mHC 残差'] + ACT['CSA 压缩 KV'] + ACT['Indexer key'] + ACT['HCA 压缩 KV'] + ACT['注意力输出'] + ACT['Q latent'] + ACT['共享专家输入'])):.0f} GB，其余 DRAM", "109 GB/s"),
        ("Indexer 分数", ACT["Indexer 分数"], "DRAM", "115 GB/s"),
        ("CSA 压缩 KV", ACT["CSA 压缩 KV"], "HBM", "0，不卸载"),
        ("Indexer key", ACT["Indexer key"], "HBM", "0，不卸载"),
        ("CSA 分数", ACT["CSA 分数"], "DRAM", "12 GB/s"),
        ("Q 上投影", ACT["Q 上投影"], "DRAM", "低"),
        ("注意力输出", ACT["注意力输出"], "HBM", "0，不卸载"),
        ("mHC 残差", ACT["mHC 残差"], "HBM", "0，不卸载"),
        ("HCA KV / Q latent / 共享输入", ACT["HCA 压缩 KV"] + ACT["Q latent"] + ACT["共享专家输入"], "HBM", "0，不卸载"),
        ("输出 latent、RMSNorm", ACT["输出 latent"] + ACT["RMSNorm 输出"], "DRAM", "低"),
    ]
    for name, size, place, peak in placement:
        rows.append([name, f"{gb(size):.1f} GB", place, peak, "是"])
    table(s, 0.22, 0.66, 12.9, 4.35, rows, [3.3, 1.8, 3.3, 2.3, 2.2], 10)
    text(s, 0.38, 5.12, 12.55, 1.75,
         f"HBM 384 GB = 训练状态 {gb(STATE):.2f} + 预留工作区 24 + 激活额度 {gb(ROOM):.1f} GB。H2D 取回要先落入 HBM，激活额度不能全部给驻留激活。\n"
         f"取回缓冲按双缓冲计：当前层消费一份，同时预取下一层。末段卡单层 HCA 分数 {gb(HCA_SCORE_LAYER):.2f} GB，双缓冲 {gb(RELOAD_BUF):.1f} GB。24 GB 预留接不住这一层。\n"
         f"驻留上限 = {gb(ROOM):.1f} − {gb(RELOAD_BUF):.1f} = {gb(RESIDENT):.1f} GB。卸载 = {gb(TOTAL_ACT):.1f} − {gb(RESIDENT):.1f} = {gb(OFF_ALL):.1f} GB。\n"
         f"驻留区保留残差、压缩 KV、Indexer key、注意力输出，以及部分路由专家输入。峰值 H2D {PEAK_HCA/1e9:.0f} GB/s，平均 {AVG_ALL/1e9:.0f} GB/s，MFU {MFU_ALL*100:.1f}%。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 8, "三种策略的空间、H2D 和 MFU", foot)
    rows = [
        ["项目", "全保留不重算", "选择性重计算", "全层重计算"],
        ["重算内容", "无", "分数、投影、MoE 中间量", "除残差外全部重算"],
        ["单卡激活", f"{gb(TOTAL_ACT):.0f} GB", f"{gb(KEEP_SEL):.0f} GB", "约 12 GB"],
        ["HBM 驻留上限", f"{gb(RESIDENT):.1f} GB", f"{gb(ROOM):.1f} GB", f"{gb(ROOM):.1f} GB"],
        ["H2D 取回缓冲", f"{gb(RELOAD_BUF):.1f} GB 双缓冲", "4.8 GB，24 GB 预留可覆盖", "0"],
        ["单卡卸载", f"{gb(OFF_ALL):.0f} GB", f"{gb(OFF_SEL):.0f} GB", "0"],
        ["峰值 H2D", f"{PEAK_HCA/1e9:.0f} GB/s", f"{PEAK_ROUTE/1e9:.0f} GB/s", "0"],
        ["平均 H2D", f"{AVG_ALL/1e9:.0f} GB/s", f"{AVG_SEL/1e9:.0f} GB/s", "0"],
        ["重计算时间", "0", f"{TIME_SEL:.2f} s", f"{TIME_FULL:.2f} s"],
        ["一步时间", f"{STEP_ALL:.2f} s", f"{STEP_SEL:.2f} s", f"{STEP_FULL:.2f} s"],
        ["规划 MFU", f"{MFU_ALL*100:.1f}%", f"{MFU_SEL*100:.1f}%", f"{MFU_FULL*100:.1f}%"],
        ["相对全重计算", f"+{(MFU_ALL-MFU_FULL)*100:.1f} 个百分点", f"+{(MFU_SEL-MFU_FULL)*100:.1f} 个百分点", "基线"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.15, rows, [2.3, 3.4, 3.6, 3.45], 11)
    text(s, 0.38, 6.00, 12.55, 0.85,
         f"全保留相对全层重计算，MFU 从 {MFU_FULL*100:.1f}% 提到 {MFU_ALL*100:.1f}%，相对提升 {(MFU_ALL/MFU_FULL-1)*100:.0f}%。前提是 H2D 峰值能到 {PEAK_HCA/1e9:.0f} GB/s，且 DRAM 能放下单卡 {gb(OFF_ALL):.0f} GB。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 9, "FSDP 时序：末段卡能掩盖汇聚，前端卡和跨超节点 CP 不能", foot)
    rows = [
        ["项目", "取值", "能否掩盖"],
        ["每层 all-gather", f"{gb(GATHER):.2f} GB，{GATHER/BW_OUT*1e3:.1f} ms", "对比一层计算时间"],
        ["末段一层计算", f"{FWD_TIME/L*1e3:.1f} ms", "能，预取下一层参数"],
        ["前端一层计算", f"{EARLY['fwd']/L*1e3:.1f} ms", "不能，短于 21.5 ms"],
        ["reduce-scatter", f"{gb(RS):.0f} GB，{RS/BW_OUT:.2f} s", f"反向 {BWD_TIME:.2f} s，按桶重叠"],
        ["前反向汇聚合计", f"{2*L*GATHER/BW_OUT:.2f} s", "末段卡上与计算重叠"],
    ]
    table(s, 0.28, 0.66, 12.75, 2.15, rows, [2.6, 4.3, 5.85], 10)
    text(s, 0.38, 2.92, 2.2, 0.26, "末段卡", 11, True, NAVY)
    rect(s, 2.50, 2.94, 6.40, 0.30, TEAL)
    text(s, 2.55, 2.96, 6.30, 0.26, f"一层计算 {FWD_TIME/L*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 2.50, 3.30, 2.70, 0.30, GOLD)
    text(s, 2.55, 3.32, 2.60, 0.26, f"预取汇聚 {GATHER/BW_OUT*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 9.10, 2.94, 3.70, 0.66, "汇聚短于计算\n末段卡可以掩盖", 11, False, INK)
    text(s, 0.38, 3.72, 2.2, 0.26, "前端卡", 11, True, NAVY)
    rect(s, 2.50, 3.74, 2.30, 0.30, TEAL)
    text(s, 2.55, 3.76, 2.20, 0.26, f"一层 {EARLY['fwd']/L*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 2.50, 4.10, 2.70, 0.30, GOLD)
    text(s, 2.55, 4.12, 2.60, 0.26, f"汇聚 {GATHER/BW_OUT*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 5.30, 4.10, 0.70, 0.30, RED)
    text(s, 5.32, 4.12, 0.66, 0.26, "等待", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 9.10, 3.74, 3.70, 0.66, "汇聚长于计算\n前端卡掩盖不住", 11, False, INK)
    text(s, 0.38, 4.58, 12.55, 2.25,
         "掩盖条件：通信时间 ≤ 可重叠的计算时间。FSDP 在本层计算期间预取下一层参数。\n"
         f"无法掩盖的通信有两处。第一，前端卡 FSDP 汇聚：一层只有 {EARLY['fwd']/L*1e3:.1f} ms，汇聚要 {GATHER/BW_OUT*1e3:.1f} ms，因为 CP=4096 后每卡只有 {T} token，前端层计算变短。\n"
         f"第二，前端卡 CP 压缩 KV 汇聚：{gb(CP_BYTES):.2f} GB 跨超节点约 {CP_BYTES/BW_OUT*1e3:.1f} ms，前端 CSA 前向只有 {EARLY['t_csa']*1e3:.1f} ms。原因是 CP=4096 超出 1024 卡超节点，汇聚改走 160 GB/s。\n"
         f"末段卡可以掩盖这两项：一层 {FWD_TIME/L*1e3:.1f} ms，CSA 前向 {LAST['t_csa']*1e3:.1f} ms。EP 在节点内约 {EP_BYTES/BW_IN*1e3:.1f} ms，可被 MoE 盖住。集群一步仍由末段热卡决定。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 10, "口径与假设", foot)
    rows = [
        ["假设", "本次取值", "若改变会怎样"],
        ["MFU", "有用 FLOPs /（3.6 PFLOPS × 末段热卡一步）", "有用 FLOPs 为因果平均、专家均衡"],
        ["HBM 额度", f"{gb(ROOM):.1f} GB = 384 − 状态 {gb(STATE):.2f} − 预留 24", "DP 变小则状态变大，卸载增加"],
        ["H2D 落点", f"双缓冲 {gb(RELOAD_BUF):.1f} GB，驻留上限 {gb(RESIDENT):.1f} GB", "不留缓冲则取回数据没有 HBM 落点"],
        ["全保留", "分数、中间量、投影都保留", f"卸载 {gb(OFF_ALL):.0f} GB，MFU {MFU_ALL*100:.1f}%"],
        ["H2D 上限", "可摸高到节点内 D2D 3600 GB/s", "若只能到 160 GB/s，HCA 分数仍需重算"],
        ["峰值窗口", "单层字节 / 该算子反向时间", "反向按前向 2 倍"],
        ["FSDP 掩盖", "用一层计算时间对比 21.5 ms 汇聚", "前端卡一层 18.6 ms，掩盖不住"],
        ["未计入", "Muon、mHC 墙钟、主机下发、尾延迟", "实际 MFU 会低于规划值"],
        ["DRAM 容量", "题目未给上限", f"全保留要求单卡 DRAM 至少 {gb(OFF_ALL):.0f} GB"],
    ]
    table(s, 0.22, 0.68, 12.9, 5.15, rows, [2.2, 5.5, 5.2], 11)
    text(s, 0.38, 6.00, 12.55, 0.85,
         "本材料按 CP=4096、DP=256、EP=1024、FSDP、8M 序列计算。模型、并行和集群字段见第 2 至第 4 页。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 11, "一步时间和 HBM 空间的构成", foot)
    text(s, 0.45, 0.68, 6.0, 0.30, f"一步时间 {STEP_ALL:.2f} s", 14, True, NAVY)
    text(s, 6.90, 0.68, 6.0, 0.30, "单卡 HBM 384 GB", 14, True, NAVY)
    pie(
        s, 0.25, 1.00, 6.20, 4.55,
        [
            f"前向 {FWD_TIME:.2f} s",
            f"反向 {BWD_TIME:.2f} s",
            f"暴露通信 {EXPOSED*1e3:.0f} ms",
        ],
        [FWD_TIME, BWD_TIME, EXPOSED],
    )
    hbm_route = RESIDENT - (
        ACT["mHC 残差"] + ACT["CSA 压缩 KV"] + ACT["Indexer key"] + ACT["HCA 压缩 KV"]
        + ACT["注意力输出"] + ACT["Q latent"] + ACT["共享专家输入"]
    )
    pie(
        s, 6.70, 1.00, 6.20, 4.55,
        [
            f"训练状态 {gb(STATE):.2f} GB",
            f"预留工作区 24 GB",
            f"H2D 取回缓冲 {gb(RELOAD_BUF):.1f} GB",
            f"残差 {gb(ACT['mHC 残差']):.1f} GB",
            f"压缩 KV 与 key {gb(ACT['CSA 压缩 KV'] + ACT['Indexer key'] + ACT['HCA 压缩 KV']):.1f} GB",
            f"注意力输出等 {gb(ACT['注意力输出'] + ACT['Q latent'] + ACT['共享专家输入']):.1f} GB",
            f"路由专家输入 {gb(hbm_route):.1f} GB",
        ],
        [
            STATE, RESERVE, RELOAD_BUF, ACT["mHC 残差"],
            ACT["CSA 压缩 KV"] + ACT["Indexer key"] + ACT["HCA 压缩 KV"],
            ACT["注意力输出"] + ACT["Q latent"] + ACT["共享专家输入"],
            hbm_route,
        ],
    )
    text(s, 0.38, 5.70, 12.55, 1.15,
         f"一步时间按全保留、不重计算统计：前向 {FWD_TIME/STEP_ALL*100:.1f}%，反向 {BWD_TIME/STEP_ALL*100:.1f}%，暴露的梯度同步尾部 {EXPOSED/STEP_ALL*100:.1f}%。\n"
         f"HBM 激活额度 {gb(ROOM):.1f} GB 中，{gb(RELOAD_BUF):.1f} GB 留给 H2D 双缓冲，驻留激活上限 {gb(RESIDENT):.1f} GB。留在卡上的路由专家输入约 {gb(hbm_route):.1f} GB，压缩 KV 与 Indexer key 留在 HBM。",
         12)

    prs.save(OUT)
    print(f"saved {OUT}")
    print(f"ROOM {gb(ROOM):.1f} RESIDENT {gb(RESIDENT):.1f} BUF {gb(RELOAD_BUF):.1f} TOTAL {gb(TOTAL_ACT):.1f} OFF {gb(OFF_ALL):.1f} AVG {AVG_ALL/1e9:.1f} MFU {MFU_ALL*100:.2f}")


if __name__ == "__main__":
    build()
