#!/usr/bin/env python3
"""Editable deck: DeepSeek-V4-Pro communication volume with CP, TP, FSDP, and EP."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "ds16t-parallel-comm.pptx"
W, H_SLIDE = 13.333, 7.5
FONT = "Microsoft YaHei"

BG = "F6F4EF"
INK = "1C2430"
MUTED = "5E6872"
WHITE = "FFFFFF"
BLACK = "142033"
RED = "A33B32"
RED_SOFT = "F8E8E4"
GREEN = "1F7A4D"
GREEN_SOFT = "E5F4EC"
BLUE = "1F4E79"
GOLD = "8A6A12"
GOLD_SOFT = "FBF3D8"
LINE = "DDD6CC"
BLUE_SOFT = "E8F0F8"


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16))


def style_run(run, size: float, color: str, bold: bool = False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def text(slide, x, y, w, h, value, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, margin, Emu(0))
    for i, line_value in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        run = p.add_run()
        run.text = line_value
        style_run(run, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1.0)
    else:
        shape.line.fill.background()
    return shape


def plain(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def segment(slide, x1, y1, x2, y2):
    connector = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    connector.line.color.rgb = rgb(MUTED)
    connector.line.width = Pt(1.25)


def arrow(slide, x1, y, x2):
    segment(slide, x1, y, x2, y)
    segment(slide, x2 - 0.07, y - 0.05, x2, y)
    segment(slide, x2 - 0.07, y + 0.05, x2, y)


def step_box(slide, x, y, w, h, title, detail, fill, color):
    rect(slide, x, y, w, h, fill)
    text(slide, x + 0.06, y + 0.08, w - 0.12, 0.42, title, 12, color, True, PP_ALIGN.CENTER)
    text(slide, x + 0.06, y + 0.50, w - 0.12, h - 0.58, detail, 10, color, align=PP_ALIGN.CENTER)


def card(slide, x, y, w, h, title, body, accent, fill, title_size=15, body_size=13):
    rect(slide, x, y, w, h, fill)
    text(slide, x + 0.18, y + 0.12, w - 0.36, 0.30, title, title_size, accent, True)
    text(slide, x + 0.18, y + 0.46, w - 0.36, h - 0.58, body, body_size)


def new_slide(prs, page, title, subtitle):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    plain(slide, 0, 0, W, 0.08, GREEN)
    text(slide, 0.38, 0.20, 10.6, 0.40, title, 24, BLACK, True)
    text(slide, 0.40, 0.62, 10.8, 0.28, subtitle, 13, MUTED)
    text(slide, 12.15, 0.24, 0.82, 0.28, f"{page}/6", 12, MUTED, align=PP_ALIGN.RIGHT)
    return slide


def model_counts():
    """Parameter counts per TP rank, from the published V4-Pro module shapes."""
    hidden, intermediate = 7168, 3072
    q_rank, heads, head_dim = 1536, 128, 512
    groups, out_rank = 16, 1024
    index_heads, index_dim = 64, 128
    tp = 8

    def column(in_features, out_features):
        return in_features * out_features / tp

    def replicated(in_features, out_features):
        return in_features * out_features

    attention_tp = (
        column(q_rank, heads * head_dim)
        + column(heads * head_dim // groups, groups * out_rank)
        + column(groups * out_rank, hidden)
    )
    index_tp = column(q_rank, index_heads * index_dim) + column(hidden, index_heads)
    csa = (
        attention_tp
        + index_tp
        + replicated(hidden, q_rank)
        + replicated(hidden, head_dim)
        + 2 * replicated(hidden, 2 * head_dim)
        + 2 * replicated(hidden, 2 * index_dim)
    )
    hca = (
        attention_tp
        + replicated(hidden, q_rank)
        + replicated(hidden, head_dim)
        + 2 * replicated(hidden, head_dim)
    )
    shared = 3 * hidden * intermediate / tp
    return {
        "csa": csa,
        "hca": hca,
        "shared": shared,
        "expert_matrix": 3 * hidden * intermediate,
    }


def example():
    counts = model_counts()
    hidden, experts, topk = 7168, 384, 6
    layers, csa_layers, hca_layers = 61, 30, 31
    tp, cp, ep, f_attn, f_expert = 8, 4, 32, 4, 4
    tokens, byte = 4096, 2
    local_tokens = tokens / (cp * tp)
    cp_chunk = tokens / cp

    expert_params = layers * (experts / ep) * counts["expert_matrix"]
    attn_params = (
        csa_layers * counts["csa"]
        + hca_layers * counts["hca"]
        + layers * counts["shared"]
    )

    def remote_fraction(group):
        return (group - 1) / group

    ep_forward = 2 * local_tokens * topk * hidden * byte * remote_fraction(ep)
    ep_total = layers * 2 * ep_forward
    tp_once = remote_fraction(tp) * cp_chunk * hidden * byte
    tp_total = layers * 8 * tp_once

    def cp_forward(compression, width):
        point = min(compression, local_tokens) * width * byte
        gathered = tokens / (tp * compression)
        gather = remote_fraction(cp) * gathered * width * byte
        return point + gather

    csa_width = 2 * 512 + 128
    cp_total = 2 * (csa_layers * cp_forward(4, csa_width) + hca_layers * cp_forward(128, 512))
    attn_ag = attn_params * remote_fraction(f_attn) * byte
    expert_ag = expert_params * remote_fraction(f_expert) * byte
    values = {
        "ep": ep_total,
        "tp": tp_total,
        "cp": cp_total,
        "attn_once": attn_ag,
        "attn_fb": 2 * attn_ag,
        "expert_once": expert_ag,
        "expert_fb": 2 * expert_ag,
        "grad": attn_ag + expert_ag,
        "microbatch": ep_total + tp_total + cp_total + 2 * (attn_ag + expert_ag),
        "csa_params": counts["csa"],
        "hca_params": counts["hca"],
        "shared_params": counts["shared"],
        "expert_params": expert_params / layers,
    }
    expected = {
        "ep": 2.602500096e9,
        "tp": 6.268387328e9,
        "cp": 0.022140928e9,
        "expert_fb": 145.068392448e9,
    }
    for key, target in expected.items():
        if abs(values[key] - target) > 1:
            raise RuntimeError(f"{key} changed: {values[key]} != {target}")
    return values


def gb(value):
    return f"{value / 1e9:.2f} GB"


def build():
    counts = example()
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H_SLIDE)
    prs.core_properties.title = "DeepSeek 1.6T 并行通信量公式"
    prs.core_properties.author = "Cursor"

    slide = new_slide(prs, 1, "DeepSeek 1.6T：五种并行同时存在时怎么计通信", "模型是公开的 DeepSeek-V4-Pro。公式计一个数据副本、一个流水线阶段。")
    card(
        slide, 0.32, 1.08, 4.10, 3.55, "模型常量",
        "61 层：30 层 CSA，31 层 HCA\n"
        "隐藏维 H = 7168\n"
        "专家中间维 = 3072\n"
        "384 个路由专家，TopK = 6\n"
        "每层另有 1 个共享专家\n"
        "主 KV 宽 512，indexer 宽 128\n"
        "CSA 每 4 token 压 1 个\n"
        "HCA 每 128 token 压 1 个",
        BLUE, WHITE,
    )
    card(
        slide, 4.58, 1.08, 4.20, 3.55, "组大小必须对齐",
        "tp × cp × f_a = ep × f_e\n\n"
        "tp：张量并行卡数\n"
        "cp：上下文并行卡数\n"
        "ep：专家并行卡数\n"
        "f_a：Attention 分片卡数\n"
        "f_e：专家权重分片卡数\n\n"
        "校验例：8×4×4 = 32×4 = 128 卡",
        GREEN, GREEN_SOFT,
    )
    card(
        slide, 8.94, 1.08, 4.05, 3.55, "三个基础量",
        "S：副本内一个微批的 token 数\n"
        "T：本卡进入 MoE 的 token 数\n"
        "S_cp：一个 CP 分片的 token 数\n"
        "K：每个 token 选中的专家数\n"
        "H：隐藏维，等于 7168\n"
        "b：激活字节；BF16 为 2\n"
        "b_w：权重字节；b_g：梯度字节\n"
        "M：一个优化器步里的微批数",
        GOLD, GOLD_SOFT,
    )
    rect(slide, 0.32, 4.82, 12.67, 2.28, WHITE, LINE)
    text(slide, 0.52, 4.96, 12.2, 0.28, "统一口径", 15, BLUE, True)
    text(
        slide, 0.52, 5.36, 12.2, 1.52,
        "TP 切注意力头，同时用序列并行切 token。CP 组只包含同一个 TP 坐标的卡。\n"
        "路由专家不做 TP。每个 token 只在一张卡上进入 EP，专家权重在 f_e 组内分片。\n"
        "共享专家走 TP，其权重计入 Attention FSDP，不计入专家 FSDP。\n"
        "发送量按均衡路由和 Ring 的 (组大小 − 1) / 组大小 计算。Router、mHC、Norm 不单列。",
        14,
    )

    slide = new_slide(prs, 2, "EP 传 token，TP 传本分片的激活", "路由专家和共享专家不要重复计。")
    card(
        slide, 0.32, 1.08, 6.30, 5.95, "EP：路由专家的 All-to-All",
        "每层、每卡、前向发送\n"
        "V_ep = 2 × T × K × H × b × (ep − 1) / ep\n"
        "V_ep：本层前向发送字节\n"
        "2：dispatch 与 combine 各一次\n"
        "(ep−1)/ep：发往其他卡的比例\n\n"
        "反向梯度形状相同、字节仍为 b：\n"
        "前后向 = 2 × V_ep，再乘 61 层。\n\n"
        "校验例一个微批：\n"
        f"{gb(counts['ep'])} / 卡",
        RED, RED_SOFT, 16, 14,
    )
    card(
        slide, 6.80, 1.08, 6.20, 5.95, "TP：Attention 和共享专家",
        "一次 All-Gather 或 Reduce-Scatter\n"
        "V_tp = (tp − 1) / tp × S_cp × H × b\n"
        "V_tp：这一次集合通信的发送字节\n"
        "(tp−1)/tp：Ring 需要发出的比例\n"
        "S_cp = S / cp\n\n"
        "每层前向 4 次，反向再 4 次。\n"
        "前后向 = 8 × V_tp，再乘 61 层。\n\n"
        "校验例一个微批：\n"
        f"{gb(counts['tp'])} / 卡",
        BLUE, BLUE_SOFT, 16, 14,
    )

    slide = new_slide(prs, 3, "CP：先补边界，再聚合压缩 KV", "同一 CP 组的每张卡只持有本 TP 坐标的 token。")
    rect(slide, 0.32, 1.08, 12.68, 1.55, WHITE, LINE)
    text(slide, 0.52, 1.22, 12.2, 0.28, "两条通用公式", 15, BLUE, True)
    text(
        slide, 0.52, 1.60, 12.2, 0.82,
        "边界点对点：V_p2p = min(m, T) × d × b\n"
        "压缩 KV All-Gather：V_cp = (cp − 1) / cp × (S / (tp × m)) × d × b\n"
        "V_p2p、V_cp：本层相应通信的发送字节。m：多少个 token 压成 1 个。d：每个 KV 向量的元素数。",
        15,
    )
    card(
        slide, 0.32, 2.82, 6.30, 2.95, "CSA，30 层",
        "m = 4\n"
        "d = 2 × 512 + 128 = 1152\n\n"
        "512 的两项是重叠压缩的两路主 KV。\n"
        "128 是 indexer 的压缩 KV。",
        GREEN, GREEN_SOFT, 16, 15,
    )
    card(
        slide, 6.80, 2.82, 6.20, 2.95, "HCA，31 层",
        "m = 128\n"
        "d = 512\n\n"
        "HCA 没有 indexer。\n"
        "压缩后 All-Gather 的元素数是 CSA 的 1/32。",
        GOLD, GOLD_SOFT, 16, 15,
    )
    text(
        slide, 0.40, 5.98, 12.5, 1.05,
        f"校验例按 30 层 CSA + 31 层 HCA 加总，一个微批前后向 {gb(counts['cp'])} / 卡。\n"
        "T 小于 m 时，点对点只发送本卡实际持有的 token。这里 HCA 的 T = 128，m = 128，因此整段都要交给下一 CP 卡。",
        14, MUTED,
    )

    slide = new_slide(prs, 4, "FSDP：Attention 和专家分别按自己的参数量计算", "f = 1 时没有权重集合通信。专家 FSDP 不按 TopK 缩小。")
    rect(slide, 0.32, 1.08, 12.68, 2.35, WHITE, LINE)
    text(slide, 0.52, 1.22, 12.2, 0.28, "一次集合通信的接收量", 15, BLUE, True)
    text(
        slide, 0.52, 1.62, 12.2, 1.55,
        "V = W × (1 − 1/f) × 字节\n"
        "V：一次集合通信的接收字节。W：本卡要凑齐的参数个数。f：f_a 或 f_e。\n"
        "权重 All-Gather 乘 b_w。每微批都释放时，前向和反向各一次，合计 2V。\n"
        "梯度 Reduce-Scatter 乘 b_g，一个优化器步一次。",
        15,
    )
    card(
        slide, 0.32, 3.62, 6.30, 3.15, "Attention 的 W_a",
        "W_a = 30 × 本卡 CSA 参数\n"
        "      + 31 × 本卡 HCA 参数\n"
        "      + 61 × 本卡共享专家参数\n\n"
        f"三项分别是 {counts['csa_params'] / 1e6:.2f}M、"
        f"{counts['hca_params'] / 1e6:.2f}M、"
        f"{counts['shared_params'] / 1e6:.2f}M。\n"
        "TP 分片后的权重才进入这里。",
        BLUE, BLUE_SOFT, 16, 14,
    )
    card(
        slide, 6.80, 3.62, 6.20, 3.15, "专家的 W_e",
        "单层 W = (384 / ep) × 3 × 7168 × 3072\n"
        "W_e = 61 × 单层 W\n\n"
        f"ep = 32 时，单层是 {counts['expert_params'] / 1e6:.2f}M 参数。\n"
        "这是本卡负责的全部专家，不是 TopK 命中的专家。",
        RED, RED_SOFT, 16, 14,
    )

    slide = new_slide(prs, 5, "校验例：一个 4096 token 微批", "tp=8，cp=4，ep=32，f_a=4，f_e=4。激活、权重、梯度都按 2 字节。")
    rows = [
        ("EP，61 层前后向", gb(counts["ep"]), "发送"),
        ("TP，61 层前后向", gb(counts["tp"]), "发送"),
        ("CP，61 层前后向", gb(counts["cp"]), "发送"),
        ("Attention 权重，前向 + 反向", gb(counts["attn_fb"]), "接收"),
        ("专家权重，前向 + 反向", gb(counts["expert_fb"]), "接收"),
        ("两类梯度 Reduce-Scatter", gb(counts["grad"]), "每步一次"),
    ]
    rect(slide, 0.32, 1.08, 8.15, 4.55, WHITE, LINE)
    text(slide, 0.52, 1.24, 2.8, 0.30, "通信项", 13, MUTED, True)
    text(slide, 4.55, 1.24, 1.8, 0.30, "单卡字节", 13, MUTED, True)
    text(slide, 6.55, 1.24, 1.5, 0.30, "方向", 13, MUTED, True)
    for index, (name, amount, direction) in enumerate(rows):
        y = 1.68 + index * 0.62
        text(slide, 0.52, y, 3.9, 0.40, name, 15, INK, True)
        text(slide, 4.55, y, 1.8, 0.40, amount, 15, BLUE, True)
        text(slide, 6.55, y, 1.5, 0.40, direction, 15)
    card(
        slide, 8.65, 1.08, 4.35, 4.55, "一个微批的上界",
        "激活通信 + 两类权重前后向各拉一次\n\n"
        f"{gb(counts['microbatch'])} / 卡\n\n"
        "其中一个优化器步再加一次梯度通信：\n"
        f"{gb(counts['grad'])} / 卡\n\n"
        "M 个微批时，前五项乘 M。\n"
        "M：一个优化器步里的微批数。\n"
        "梯度项每个优化器步只算一次。",
        GREEN, GREEN_SOFT, 16, 14,
    )
    text(
        slide, 0.40, 5.85, 12.5, 1.20,
        "专家权重占上界的大部分，因为 384 个专家全部参与分片，而且校验例假设前向后立即释放。\n"
        "前向后保留完整权重时，Attention 和专家的反向接收分别变为 0，专家项从 "
        f"{gb(counts['expert_fb'])} 降到 {gb(counts['expert_once'])}。这是公式结果，不是推荐切分。",
        14, MUTED,
    )

    slide = new_slide(prs, 6, "一层通信的发生顺序", "方框只表示通信。中间的矩阵计算不计入通信量。")
    text(slide, 0.38, 1.05, 3.2, 0.28, "前向", 14, BLUE, True)
    forward = [
        ("1  拉 W_a", "Attention 权重\nAll-Gather", BLUE_SOFT, BLUE),
        ("2  TP 进入", "集合本 CP 分片\n的隐藏向量", BLUE_SOFT, BLUE),
        ("3  CP", "补边界\n再聚合压缩 KV", GREEN_SOFT, GREEN),
        ("4  TP 退出", "把注意力结果\n归回各卡", BLUE_SOFT, BLUE),
        ("5  共享专家", "再做一次\nTP 进和出", BLUE_SOFT, BLUE),
        ("6  拉 W_e", "专家权重\nAll-Gather", RED_SOFT, RED),
        ("7  EP", "dispatch\n计算后 combine", RED_SOFT, RED),
    ]
    y = 1.42
    box_w, box_h, gap = 1.58, 1.18, 0.18
    x0 = 0.38
    for index, (title, detail, fill, color) in enumerate(forward):
        x = x0 + index * (box_w + gap)
        step_box(slide, x, y, box_w, box_h, title, detail, fill, color)
        if index < len(forward) - 1:
            arrow(slide, x + box_w, y + box_h / 2, x + box_w + gap)
    text(slide, 0.38, 2.82, 12.4, 0.28, "反向沿同一条依赖往回走。前向后仍保留完整权重时，标成“再拉”的两步不发生。", 13, MUTED)

    text(slide, 0.38, 3.25, 3.2, 0.28, "反向", 14, RED, True)
    backward = [
        ("1  EP 梯度", "combine 与\ndispatch 的梯度", RED_SOFT, RED),
        ("2  再拉 W_e", "已释放时\n重新 All-Gather", RED_SOFT, RED),
        ("3  共享专家", "梯度的\nTP 集合通信", BLUE_SOFT, BLUE),
        ("4  CP 梯度", "交还边界\n和压缩 KV 梯度", GREEN_SOFT, GREEN),
        ("5  TP 梯度", "注意力输出梯度\n与输入梯度", BLUE_SOFT, BLUE),
        ("6  再拉 W_a", "已释放时\n重新 All-Gather", BLUE_SOFT, BLUE),
    ]
    y = 3.62
    back_w = 1.86
    back_gap = 0.20
    for index, (title, detail, fill, color) in enumerate(backward):
        x = x0 + index * (back_w + back_gap)
        step_box(slide, x, y, back_w, box_h, title, detail, fill, color)
        if index < len(backward) - 1:
            arrow(slide, x + back_w, y + box_h / 2, x + back_w + back_gap)

    rect(slide, 0.38, 5.15, 12.55, 1.85, GOLD_SOFT)
    text(slide, 0.58, 5.32, 12.1, 0.30, "优化器步末尾", 15, GOLD, True)
    text(
        slide, 0.58, 5.72, 12.1, 1.05,
        "全部微批的梯度累积完成后，分别对 W_a 和 W_e 做一次 Reduce-Scatter。\n"
        "这一步使用 b_g，不随微批数 M 增加。它不插在每一层的前向和反向之间。",
        15,
    )

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
