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


def footer(slide):
    rect(slide, 0.28, 6.48, 12.77, 0.90, WHITE, LINE)
    text(
        slide, 0.42, 6.56, 12.48, 0.74,
        "本卡token = 总token/(CP×TP)；分片token = 总token/CP。总token：一个副本、一个微批的 token 数。TopK=6。隐藏维=7168。\n"
        "字节：一个元素的字节数；权重字节、梯度字节分别用于参数和梯度。窗口：几个 token 压成 1 条 KV。向量宽：一条 KV 的元素数。参数量：本卡要凑齐的参数个数。分片数：FSDP 卡数。微批数：一步中的微批个数。",
        11, MUTED,
    )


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
        "隐藏维 = 7168\n"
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
        "TP × CP × 注意力分片数\n"
        "= EP × 专家分片数\n\n"
        "TP：张量并行卡数\n"
        "CP：上下文并行卡数\n"
        "EP：专家并行卡数\n\n"
        "校验例：8×4×4 = 32×4 = 128 卡",
        GREEN, GREEN_SOFT,
    )
    card(
        slide, 8.94, 1.08, 4.05, 3.55, "三个基础量",
        "总token：副本内一个微批\n"
        "本卡token = 总token/(CP×TP)\n"
        "分片token = 总token/CP\n"
        "TopK：选中的专家数\n"
        "隐藏维：每个 token 的宽度\n"
        "字节：一个元素占几字节\n"
        "其余缩写见本页底部",
        GOLD, GOLD_SOFT,
    )
    rect(slide, 0.32, 4.78, 12.67, 1.58, WHITE, LINE)
    text(slide, 0.52, 4.96, 12.2, 0.28, "统一口径", 15, BLUE, True)
    footer(slide)
    text(
        slide, 0.52, 5.18, 12.2, 1.05,
        "TP 切注意力头，同时用序列并行切 token。CP 组只包含同一个 TP 坐标的卡。\n"
        "路由专家不做 TP。每个 token 只在一张卡上进入 EP，专家权重按专家分片数切开。\n"
        "共享专家走 TP，其参数计入注意力参数，不计入专家参数。\n"
        "发送量按均衡路由和 Ring 比例计算。Router、mHC、Norm 不单列。",
        14,
    )

    slide = new_slide(prs, 2, "EP 传 token，TP 传本分片的激活", "路由专家和共享专家不要重复计。")
    card(
        slide, 0.32, 1.08, 6.30, 5.35, "EP：路由专家的 All-to-All",
        "每层、每卡、前向\n"
        "EP发送 = 2 × 本卡token × TopK × 隐藏维\n"
        "        × 字节 × (EP − 1) / EP\n\n"
        "2 表示 dispatch 和 combine 各一次。\n"
        "(EP − 1) / EP 是发往其他卡的比例。\n\n"
        "反向每个元素的字节数不变时：\n"
        "前后向 = 2 × EP发送，再乘 61 层。\n\n"
        f"校验例一个微批：{gb(counts['ep'])} / 卡",
        RED, RED_SOFT, 16, 15,
    )
    card(
        slide, 6.80, 1.08, 6.20, 5.35, "TP：注意力和共享专家",
        "一次 All-Gather 或 Reduce-Scatter\n"
        "TP发送 = (TP − 1) / TP × 分片token\n"
        "        × 隐藏维 × 字节\n\n"
        "(TP − 1) / TP 是 Ring 需要发出的比例。\n"
        "每层前向 4 次：注意力进、出，共享专家进、出。\n"
        "反向再做 4 次。\n\n"
        "前后向 = 8 × TP发送，再乘 61 层。\n"
        f"校验例一个微批：{gb(counts['tp'])} / 卡",
        BLUE, BLUE_SOFT, 16, 15,
    )
    footer(slide)

    slide = new_slide(prs, 3, "CP：先补边界，再聚合压缩 KV", "同一 CP 组的每张卡只持有本 TP 坐标的 token。")
    rect(slide, 0.32, 1.08, 12.68, 1.82, WHITE, LINE)
    text(slide, 0.52, 1.22, 12.2, 0.28, "两条通用公式", 15, BLUE, True)
    text(
        slide, 0.52, 1.56, 12.2, 1.22,
        "边界发送 = min(窗口, 本卡token) × 向量宽 × 字节\n"
        "聚合发送 = (CP − 1) / CP × (总token / (TP × 窗口)) × 向量宽 × 字节\n"
        "反向每个元素的字节数不变时，前后向 = 2 × (边界发送 + 聚合发送)。",
        15,
    )
    card(
        slide, 0.32, 3.08, 6.30, 2.48, "CSA，30 层",
        "窗口 = 4\n"
        "向量宽 = 2 × 512 + 128 = 1152\n\n"
        "512 的两项是重叠压缩的两路主 KV。\n"
        "128 是 indexer 的压缩 KV。",
        GREEN, GREEN_SOFT, 16, 15,
    )
    card(
        slide, 6.80, 3.08, 6.20, 2.48, "HCA，31 层",
        "窗口 = 128\n"
        "向量宽 = 512\n\n"
        "HCA 没有 indexer。\n"
        "压缩后参与聚合的元素数是 CSA 的 1/32。",
        GOLD, GOLD_SOFT, 16, 15,
    )
    text(
        slide, 0.40, 5.68, 12.5, 0.70,
        f"校验例按 30 层 CSA + 31 层 HCA 加总，一个微批前后向 {gb(counts['cp'])} / 卡。\n"
        "本卡token 小于窗口时，边界只发送本卡实际持有的 token。这里 HCA 两者都是 128，因此整段都要交给下一张 CP 卡。",
        14, MUTED,
    )
    footer(slide)

    slide = new_slide(prs, 4, "FSDP：注意力和专家分别按自己的参数量计算", "分片数 = 1 时没有权重集合通信。专家 FSDP 不按 TopK 缩小。")
    rect(slide, 0.32, 1.08, 12.68, 2.18, WHITE, LINE)
    text(slide, 0.52, 1.22, 12.2, 0.28, "一次集合通信的接收量", 15, BLUE, True)
    text(
        slide, 0.52, 1.62, 12.2, 1.55,
        "接收量 = 参数量 × (1 − 1/分片数) × 字节\n"
        "权重 All-Gather 使用权重字节。每微批都释放时，前向和反向各一次，合计 2 × 接收量。\n"
        "梯度 Reduce-Scatter 使用梯度字节，一个优化器步一次。",
        15,
    )
    card(
        slide, 0.32, 3.42, 6.30, 3.02, "注意力参数",
        "注意力参数 = 30 × 本卡 CSA 参数\n"
        "            + 31 × 本卡 HCA 参数\n"
        "            + 61 × 本卡共享专家参数\n\n"
        f"三项分别是 {counts['csa_params'] / 1e6:.2f}M、"
        f"{counts['hca_params'] / 1e6:.2f}M、"
        f"{counts['shared_params'] / 1e6:.2f}M。\n"
        "TP 分片后的权重才进入这里。",
        BLUE, BLUE_SOFT, 16, 14,
    )
    card(
        slide, 6.80, 3.42, 6.20, 3.02, "专家参数",
        "单层参数量 = (384 / EP) × 3 × 7168 × 3072\n"
        "专家参数 = 61 × 单层参数量\n\n"
        f"EP = 32 时，单层是 {counts['expert_params'] / 1e6:.2f}M 参数。\n"
        "这是本卡负责的全部专家，不是 TopK 命中的专家。",
        RED, RED_SOFT, 16, 14,
    )
    footer(slide)

    slide = new_slide(prs, 5, "校验例：总token = 4096", "TP=8，CP=4，EP=32，注意力分片数=4，专家分片数=4。激活、权重、梯度的字节都是 2。")
    rows = [
        ("EP，61 层前后向", gb(counts["ep"]), "发送"),
        ("TP，61 层前后向", gb(counts["tp"]), "发送"),
        ("CP，61 层前后向", gb(counts["cp"]), "发送"),
        ("注意力参数，前向 + 反向", gb(counts["attn_fb"]), "接收"),
        ("专家参数，前向 + 反向", gb(counts["expert_fb"]), "接收"),
        ("两类梯度 Reduce-Scatter", gb(counts["grad"]), "每步一次"),
    ]
    rect(slide, 0.32, 1.08, 8.15, 4.20, WHITE, LINE)
    text(slide, 0.52, 1.24, 2.8, 0.30, "通信项", 13, MUTED, True)
    text(slide, 4.55, 1.24, 1.8, 0.30, "单卡字节", 13, MUTED, True)
    text(slide, 6.55, 1.24, 1.5, 0.30, "方向", 13, MUTED, True)
    for index, (name, amount, direction) in enumerate(rows):
        y = 1.62 + index * 0.56
        text(slide, 0.52, y, 3.9, 0.40, name, 15, INK, True)
        text(slide, 4.55, y, 1.8, 0.40, amount, 15, BLUE, True)
        text(slide, 6.55, y, 1.5, 0.40, direction, 15)
    card(
        slide, 8.65, 1.08, 4.35, 4.20, "一个微批的上界",
        "激活通信 + 两类参数前后向各拉一次\n\n"
        f"{gb(counts['microbatch'])} / 卡\n\n"
        "再加一个优化器步的梯度通信：\n"
        f"{gb(counts['grad'])} / 卡\n\n"
        "多个微批时，前五项乘微批数。\n"
        "梯度项每个优化器步只算一次。",
        GREEN, GREEN_SOFT, 16, 14,
    )
    text(
        slide, 0.40, 5.42, 12.5, 0.92,
        "专家参数占上界的大部分，因为 384 个专家全部参与分片，而且校验例假设前向后立即释放。\n"
        "前向后保留完整参数时，注意力和专家的反向接收都变为 0，专家项从 "
        f"{gb(counts['expert_fb'])} 降到 {gb(counts['expert_once'])}。",
        14, MUTED,
    )
    footer(slide)

    slide = new_slide(prs, 6, "一层通信的发生顺序", "方框只表示通信。中间的矩阵计算不计入通信量。")
    text(slide, 0.38, 1.05, 3.2, 0.28, "前向", 14, BLUE, True)
    forward = [
        ("1  拉注意力参数", "权重 All-Gather", BLUE_SOFT, BLUE),
        ("2  TP 进入", "集合本 CP 分片\n的隐藏向量", BLUE_SOFT, BLUE),
        ("3  CP", "补边界\n再聚合压缩 KV", GREEN_SOFT, GREEN),
        ("4  TP 退出", "把注意力结果\n归回各卡", BLUE_SOFT, BLUE),
        ("5  共享专家", "再做一次\nTP 进和出", BLUE_SOFT, BLUE),
        ("6  拉专家参数", "权重 All-Gather", RED_SOFT, RED),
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
        ("2  再拉专家参数", "已释放时重新拉取", RED_SOFT, RED),
        ("3  共享专家", "梯度的\nTP 集合通信", BLUE_SOFT, BLUE),
        ("4  CP 梯度", "交还边界\n和压缩 KV 梯度", GREEN_SOFT, GREEN),
        ("5  TP 梯度", "注意力输出梯度\n与输入梯度", BLUE_SOFT, BLUE),
        ("6  再拉注意力参数", "已释放时重新拉取", BLUE_SOFT, BLUE),
    ]
    y = 3.62
    back_w = 1.86
    back_gap = 0.20
    for index, (title, detail, fill, color) in enumerate(backward):
        x = x0 + index * (back_w + back_gap)
        step_box(slide, x, y, back_w, box_h, title, detail, fill, color)
        if index < len(backward) - 1:
            arrow(slide, x + back_w, y + box_h / 2, x + back_w + back_gap)

    rect(slide, 0.38, 5.02, 12.55, 1.32, GOLD_SOFT)
    text(slide, 0.58, 5.16, 12.1, 0.28, "优化器步末尾", 15, GOLD, True)
    text(
        slide, 0.58, 5.50, 12.1, 0.82,
        "全部微批的梯度累积完成后，分别对注意力参数和专家参数做一次 Reduce-Scatter。\n"
        "这一步使用梯度字节，不随微批数增加，也不插在每一层的前向和反向之间。",
        14,
    )
    footer(slide)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
