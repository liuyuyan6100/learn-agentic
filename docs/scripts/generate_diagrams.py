#!/usr/bin/env python3
"""Generate publication-grade vector SVG engineering diagrams for learn-agentic docs."""

from __future__ import annotations

from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Segoe UI', Roboto, sans-serif"
FONT_MONO = "ui-monospace, 'SF Mono', 'JetBrains Mono', Menlo, Consolas, monospace"

# Semantic engineering palette (high contrast on crisp white canvas)
PALETTE = {
    "slate":   {"fill": "#F8FAFC", "stroke": "#64748B", "accent": "#334155", "title": "#0F172A", "sub": "#475569", "badge_bg": "#E2E8F0", "badge_fg": "#1E293B"},
    "indigo":  {"fill": "#EEF2FF", "stroke": "#4F46E5", "accent": "#4338CA", "title": "#1E1B4B", "sub": "#3730A3", "badge_bg": "#C7D2FE", "badge_fg": "#312E81"},
    "violet":  {"fill": "#F5F3FF", "stroke": "#7C3AED", "accent": "#6D28D9", "title": "#2E1065", "sub": "#5B21B6", "badge_bg": "#DDD6FE", "badge_fg": "#4C1D95"},
    "teal":    {"fill": "#F0FDFA", "stroke": "#0D9488", "accent": "#0F766E", "title": "#134E4A", "sub": "#115E59", "badge_bg": "#CCFBF1", "badge_fg": "#115E59"},
    "blue":    {"fill": "#EFF6FF", "stroke": "#2563EB", "accent": "#1D4ED8", "title": "#1E3A8A", "sub": "#1E40AF", "badge_bg": "#DBEAFE", "badge_fg": "#1E40AF"},
    "amber":   {"fill": "#FFFBEB", "stroke": "#D97706", "accent": "#B45309", "title": "#78350F", "sub": "#92400E", "badge_bg": "#FEF3C7", "badge_fg": "#92400E"},
    "red":     {"fill": "#FEF2F2", "stroke": "#DC2626", "accent": "#B91C1C", "title": "#7F1D1D", "sub": "#991B1B", "badge_bg": "#FEE2E2", "badge_fg": "#991B1B"},
    "emerald": {"fill": "#ECFDF5", "stroke": "#059669", "accent": "#047857", "title": "#064E3B", "sub": "#065F46", "badge_bg": "#D1FAE5", "badge_fg": "#065F46"},
}

ARROW_COLORS = {
    "slate":   "#475569",
    "indigo":  "#4F46E5",
    "violet":  "#7C3AED",
    "teal":    "#0D9488",
    "blue":    "#2563EB",
    "amber":   "#D97706",
    "red":     "#DC2626",
    "emerald": "#059669",
}


class SvgCanvas:
    def __init__(self, width: int, height: int, title: str, subtitle: str, tag: str = "") -> None:
        self.w = width
        self.h = height
        self.title = title
        self.subtitle = subtitle
        self.tag = tag
        self.parts: list[str] = []

    def add(self, snippet: str) -> None:
        self.parts.append(snippet)

    def _defs(self) -> str:
        markers = []
        for name, color in ARROW_COLORS.items():
            markers.append(
                f'    <marker id="arr-{name}" viewBox="0 0 10 10" refX="8.5" refY="5" '
                f'markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse">\n'
                f'      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{color}"/>\n'
                f'    </marker>'
            )
        return (
            "  <defs>\n"
            '    <filter id="card-shadow" x="-4%" y="-6%" width="108%" height="116%">\n'
            '      <feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#0F172A" flood-opacity="0.06"/>\n'
            "    </filter>\n"
            + "\n".join(markers)
            + "\n  </defs>"
        )

    def _header(self) -> str:
        tag_svg = ""
        title_x = 32
        if self.tag:
            tw = max(72, len(self.tag) * 9 + 24)
            tag_svg = (
                f'  <rect x="32" y="20" width="{tw}" height="26" rx="6" fill="#0F172A"/>\n'
                f'  <text x="{32 + tw / 2:.1f}" y="37" text-anchor="middle" font-family="{FONT_MONO}" '
                f'font-size="11.5" font-weight="700" fill="#F8FAFC">{escape(self.tag)}</text>\n'
            )
            title_x = 32 + tw + 14
        return (
            f'  <rect x="0" y="0" width="{self.w}" height="{self.h}" rx="14" fill="#FFFFFF"/>\n'
            f'  <rect x="0.75" y="0.75" width="{self.w - 1.5}" height="{self.h - 1.5}" rx="13.5" fill="none" stroke="#CBD5E1" stroke-width="1.5"/>\n'
            f'  <path d="M 14 1.5 H {self.w - 14} A 12.5 12.5 0 0 1 {self.w - 1.5} 14 V 74 H 1.5 V 14 A 12.5 12.5 0 0 1 14 1.5 Z" fill="#F8FAFC"/>\n'
            f'  <line x1="1.5" y1="74" x2="{self.w - 1.5}" y2="74" stroke="#E2E8F0" stroke-width="1"/>\n'
            + tag_svg
            + f'  <text x="{title_x}" y="38" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="#0F172A">{escape(self.title)}</text>\n'
            + f'  <text x="{title_x}" y="59" font-family="{FONT_SANS}" font-size="12" fill="#475569">{escape(self.subtitle)}</text>'
        )

    def render(self) -> str:
        body = "\n".join(self.parts)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">\n'
            f"{self._defs()}\n"
            f"{self._header()}\n"
            f"{body}\n"
            "</svg>\n"
        )

    # --- Drawing Primitives ---

    def zone(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        label: str,
        sublabel: str = "",
        theme: str = "slate",
        dashed: bool = False,
        bg: str | None = None,
        center_label: bool = False,
    ) -> None:
        p = PALETTE[theme]
        fill = bg or "#F8FAFC"
        dash_attr = ' stroke-dasharray="6 4"' if dashed else ""
        self.add(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
            f'stroke="{p["stroke"]}" stroke-opacity="0.45" stroke-width="1.2"{dash_attr}/>'
        )
        if center_label:
            self.add(
                f'  <text x="{x + w / 2:.1f}" y="{y + 22}" text-anchor="middle" font-family="{FONT_SANS}" font-size="12" '
                f'font-weight="700" fill="{p["title"]}">{escape(label)}</text>'
            )
            if sublabel:
                self.add(
                    f'  <text x="{x + w / 2:.1f}" y="{y + 38}" text-anchor="middle" font-family="{FONT_MONO}" '
                    f'font-size="10" fill="{p["sub"]}">{escape(sublabel)}</text>'
                )
        else:
            self.add(
                f'  <text x="{x + 14}" y="{y + 22}" font-family="{FONT_SANS}" font-size="12.5" '
                f'font-weight="700" fill="{p["title"]}">{escape(label)}</text>'
            )
            if sublabel:
                self.add(
                    f'  <text x="{x + w - 14}" y="{y + 22}" text-anchor="end" font-family="{FONT_SANS}" '
                    f'font-size="11" fill="{p["sub"]}">{escape(sublabel)}</text>'
                )

    def card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: list[str] | None = None,
        theme: str = "slate",
        badge: str = "",
        dashed: bool = False,
        subroutine: bool = False,
        mono_title: bool = False,
        center: bool = False,
        title_size: float = 13.0,
    ) -> None:
        p = PALETTE[theme]
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.add(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{p["fill"]}" '
            f'stroke="{p["stroke"]}" stroke-width="1.5"{dash} filter="url(#card-shadow)"/>'
        )
        if subroutine:
            self.add(
                f'  <line x1="{x + 9}" y1="{y + 1}" x2="{x + 9}" y2="{y + h - 1}" stroke="{p["stroke"]}" stroke-width="1.3"/>\n'
                f'  <line x1="{x + w - 9}" y1="{y + 1}" x2="{x + w - 9}" y2="{y + h - 1}" stroke="{p["stroke"]}" stroke-width="1.3"/>'
            )
        else:
            self.add(
                f'  <path d="M {x + 5} {y + 1} H {x + 6} V {y + h - 1} H {x + 5} A 4 4 0 0 1 {x + 1} {y + h - 5} V {y + 5} A 4 4 0 0 1 {x + 5} {y + 1} Z" fill="{p["accent"]}"/>'
            )

        lines = lines or []
        font_t = FONT_MONO if mono_title else FONT_SANS
        if center:
            cx = x + w / 2 + (0 if subroutine else 2)
            total_lines = 1 + len(lines)
            start_y = y + (h - (total_lines * 18 - 4)) / 2 + 13
            self.add(
                f'  <text x="{cx:.1f}" y="{start_y:.1f}" text-anchor="middle" font-family="{font_t}" '
                f'font-size="{title_size}" font-weight="700" fill="{p["title"]}">{escape(title)}</text>'
            )
            for idx, ln in enumerate(lines):
                self.add(
                    f'  <text x="{cx:.1f}" y="{start_y + 18 * (idx + 1):.1f}" text-anchor="middle" '
                    f'font-family="{FONT_SANS}" font-size="11.2" fill="{p["sub"]}">{escape(ln)}</text>'
                )
        else:
            tx = x + (18 if subroutine else 16)
            ty = y + (22 if lines else h / 2 + 4.5)
            self.add(
                f'  <text x="{tx}" y="{ty:.1f}" font-family="{font_t}" font-size="{title_size}" '
                f'font-weight="700" fill="{p["title"]}">{escape(title)}</text>'
            )
            for idx, ln in enumerate(lines):
                self.add(
                    f'  <text x="{tx}" y="{ty + 17.5 * (idx + 1):.1f}" font-family="{FONT_SANS}" '
                    f'font-size="11.2" fill="{p["sub"]}">{escape(ln)}</text>'
                )

        if badge:
            bw = max(46, _est_width(badge, 10) + 16)
            bx = x + w - bw - (14 if subroutine else 10)
            by = y + 7
            self.add(
                f'  <rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="19" rx="9.5" fill="{p["badge_bg"]}"/>\n'
                f'  <text x="{bx + bw / 2:.1f}" y="{by + 13}" text-anchor="middle" font-family="{FONT_MONO}" '
                f'font-size="10" font-weight="700" fill="{p["badge_fg"]}">{escape(badge)}</text>'
            )

    def terminal(self, cx: float, cy: float, w: float, h: float, text: str, theme: str = "slate") -> None:
        p = PALETTE[theme]
        x, y = cx - w / 2, cy - h / 2
        self.add(
            f'  <rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="{h / 2:.1f}" '
            f'fill="{p["accent"]}" stroke="{p["title"]}" stroke-width="1.2" filter="url(#card-shadow)"/>\n'
            f'  <text x="{cx:.1f}" y="{cy + 4.5:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="12.5" font-weight="700" fill="#FFFFFF">{escape(text)}</text>'
        )

    def diamond(self, cx: float, cy: float, w: float, h: float, lines: list[str], theme: str = "indigo") -> None:
        p = PALETTE[theme]
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        self.add(
            f'  <polygon points="{pts}" fill="{p["fill"]}" stroke="{p["stroke"]}" '
            f'stroke-width="1.6" filter="url(#card-shadow)"/>'
        )
        start_y = cy - (len(lines) - 1) * 8.5 + 4
        for idx, ln in enumerate(lines):
            fw = "700" if idx == 0 else "500"
            fs = "12" if idx == 0 else "11"
            self.add(
                f'  <text x="{cx:.1f}" y="{start_y + idx * 17:.1f}" text-anchor="middle" '
                f'font-family="{FONT_SANS}" font-size="{fs}" font-weight="{fw}" fill="{p["title"]}">{escape(ln)}</text>'
            )

    def cylinder(self, x: float, y: float, w: float, h: float, title: str, lines: list[str], theme: str = "blue") -> None:
        p = PALETTE[theme]
        ry = 9
        cx = x + w / 2
        self.add(
            f'  <path d="M {x} {y + ry} A {w / 2} {ry} 0 0 1 {x + w} {y + ry} '
            f'V {y + h - ry} A {w / 2} {ry} 0 0 1 {x} {y + h - ry} Z" '
            f'fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="1.5" filter="url(#card-shadow)"/>\n'
            f'  <ellipse cx="{cx:.1f}" cy="{y + ry}" rx="{w / 2:.1f}" ry="{ry}" '
            f'fill="{p["badge_bg"]}" stroke="{p["stroke"]}" stroke-width="1.5"/>'
        )
        base_y = y + ry * 2 + 16
        self.add(
            f'  <text x="{cx:.1f}" y="{base_y:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="12.5" font-weight="700" fill="{p["title"]}">{escape(title)}</text>'
        )
        for idx, ln in enumerate(lines):
            self.add(
                f'  <text x="{cx:.1f}" y="{base_y + 16 * (idx + 1):.1f}" text-anchor="middle" '
                f'font-family="{FONT_SANS}" font-size="10.8" fill="{p["sub"]}">{escape(ln)}</text>'
            )

    def path_arrow(
        self,
        points: list[tuple[float, float]],
        theme: str = "slate",
        dashed: bool = False,
        label: str = "",
        label_pos: tuple[float, float] | None = None,
        stroke_width: float = 1.7,
        radius: float = 7.0,
        end_arrow: bool = True,
    ) -> None:
        color = ARROW_COLORS[theme]
        d = _rounded_polyline(points, radius=radius)
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        marker = f' marker-end="url(#arr-{theme})"' if end_arrow else ""
        self.add(
            f'  <path d="{d}" fill="none" stroke="{color}" stroke-width="{stroke_width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{dash}{marker}/>'
        )
        if label:
            lx, ly = label_pos if label_pos else _midpoint(points)
            self.edge_pill(lx, ly, label, theme=theme)

    def edge_pill(self, cx: float, cy: float, text: str, theme: str = "slate") -> None:
        p = PALETTE[theme]
        pw = max(34, _est_width(text, 10.5) + 14)
        ph = 20
        self.add(
            f'  <rect x="{cx - pw / 2:.1f}" y="{cy - ph / 2:.1f}" width="{pw:.1f}" height="{ph}" rx="10" '
            f'fill="#FFFFFF" stroke="{p["stroke"]}" stroke-width="1"/>\n'
            f'  <text x="{cx:.1f}" y="{cy + 3.8:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="10.5" font-weight="600" fill="{p["title"]}">{escape(text)}</text>'
        )

    def legend_bar(self, y: float, items: list[tuple[str, str, str]]) -> None:
        self.add(
            f'  <line x1="24" y1="{y}" x2="{self.w - 24}" y2="{y}" stroke="#E2E8F0" stroke-width="1"/>\n'
            f'  <text x="32" y="{y + 24}" font-family="{FONT_SANS}" font-size="11" font-weight="700" fill="#64748B">图例：</text>'
        )
        cx = 76.0
        cy = y + 20.0
        for kind, theme, label in items:
            p = PALETTE[theme]
            if kind == "box":
                self.add(f'  <rect x="{cx}" y="{cy - 7}" width="18" height="14" rx="3" fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="1.3"/>')
            elif kind == "dash":
                self.add(f'  <rect x="{cx}" y="{cy - 7}" width="18" height="14" rx="3" fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="1.3" stroke-dasharray="3 2"/>')
            elif kind == "diamond":
                pts = f"{cx + 9},{cy - 7} {cx + 18},{cy} {cx + 9},{cy + 7} {cx},{cy}"
                self.add(f'  <polygon points="{pts}" fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="1.3"/>')
            elif kind == "cyl":
                self.add(
                    f'  <rect x="{cx}" y="{cy - 5}" width="18" height="11" rx="2" fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="1.2"/>\n'
                    f'  <ellipse cx="{cx + 9}" cy="{cy - 5}" rx="9" ry="3" fill="{p["badge_bg"]}" stroke="{p["stroke"]}" stroke-width="1.2"/>'
                )
            elif kind == "line":
                self.add(f'  <line x1="{cx}" y1="{cy}" x2="{cx + 20}" y2="{cy}" stroke="{ARROW_COLORS[theme]}" stroke-width="2" marker-end="url(#arr-{theme})"/>')
            elif kind == "dashline":
                self.add(f'  <line x1="{cx}" y1="{cy}" x2="{cx + 20}" y2="{cy}" stroke="{ARROW_COLORS[theme]}" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#arr-{theme})"/>')
            self.add(
                f'  <text x="{cx + 26}" y="{cy + 4}" font-family="{FONT_SANS}" font-size="11" fill="#475569">{escape(label)}</text>'
            )
            cx += 26 + _est_width(label, 11) + 22


def _est_width(text: str, font_size: float) -> float:
    total = 0.0
    for ch in text:
        if ord(ch) > 127:
            total += font_size * 1.02
        elif ch in " ilI1.,:;!|":
            total += font_size * 0.36
        elif ch.isupper():
            total += font_size * 0.68
        else:
            total += font_size * 0.58
    return total


def _rounded_polyline(pts: list[tuple[float, float]], radius: float = 7.0) -> str:
    if len(pts) < 2:
        return ""
    if len(pts) == 2:
        return f"M {pts[0][0]:.1f} {pts[0][1]:.1f} L {pts[1][0]:.1f} {pts[1][1]:.1f}"
    cmds = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        v1x, v1y = p1[0] - p0[0], p1[1] - p0[1]
        v2x, v2y = p2[0] - p1[0], p2[1] - p1[1]
        l1 = (v1x ** 2 + v1y ** 2) ** 0.5
        l2 = (v2x ** 2 + v2y ** 2) ** 0.5
        if l1 == 0 or l2 == 0:
            cmds.append(f"L {p1[0]:.1f} {p1[1]:.1f}")
            continue
        r = min(radius, l1 / 2.2, l2 / 2.2)
        ax, ay = p1[0] - v1x / l1 * r, p1[1] - v1y / l1 * r
        bx, by = p1[0] + v2x / l2 * r, p1[1] + v2y / l2 * r
        cmds.append(f"L {ax:.1f} {ay:.1f} Q {p1[0]:.1f} {p1[1]:.1f} {bx:.1f} {by:.1f}")
    cmds.append(f"L {pts[-1][0]:.1f} {pts[-1][1]:.1f}")
    return " ".join(cmds)


def _midpoint(pts: list[tuple[float, float]]) -> tuple[float, float]:
    best_i = 0
    best_len = -1.0
    for i in range(len(pts) - 1):
        d = ((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5
        if d > best_len:
            best_len = d
            best_i = i
    p0, p1 = pts[best_i], pts[best_i + 1]
    return ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)


# =====================================================================
# Diagram 1: 01-architecture-layers.svg  (ZERO line crossings!)
# =====================================================================
def build_01_architecture_layers() -> str:
    c = SvgCanvas(
        1160, 788,
        title="my-agent 四层内核分层架构全景图",
        subtitle="对照嵌入式分层（BSP / RTOS / HAL / Watchdog）与 DeepSeek Harness（DSH）模块职责",
        tag="FIG 01-1",
    )

    bands = [
        (92,  104, "L1 入口装配层", "嵌入式类比：开机引导 / BSP", "slate",  "#F8FAFC"),
        (216, 128, "L2 核心调度层", "嵌入式类比：RTOS 主任务循环", "indigo", "#F5F7FF"),
        (376, 174, "L3 驱动与执行层", "嵌入式类比：外设 HAL 抽象层", "teal",   "#F2FDFB"),
        (590, 132, "L4 护栏与黑匣子底座", "嵌入式类比：MPU + Watchdog + Crash Dump", "amber", "#FFFDF5"),
    ]
    for y, h, name, sub, theme, bg in bands:
        c.zone(28, y, 1104, h, name, sub, theme=theme, bg=bg)

    # --- L1 ---
    c.card(52, 126, 480, 56, "cli.py · 统一入口", ["唯一命令行调度：--offline-demo / --compare / --task"], theme="slate", badge="ENTRYPOINT")
    c.card(620, 126, 488, 56, "config.py · 零依赖配置加载", ["解析 .env / API Base / BudgetLimits（默认 6 / 8 / 4）"], theme="slate", badge="CONFIG")
    c.path_arrow([(532, 154), (620, 154)], theme="slate", label="读取配置")

    # --- L2 ---
    c.card(52, 252, 370, 76, "loop.py · run_agent_loop()", ["while True 决策循环：思考 → 调工具 → 记账", "try / except / finally 无条件黑匣子落盘"], theme="indigo", badge="CORE LOOP")
    c.card(468, 252, 326, 76, "project_messages(ledger)", ["上下文投影插槽（纯函数，不改原始账本）", "Step 01 透传 → Step 08-10 挂载裁剪与压缩"], theme="violet", badge="SEAM · CQRS", dashed=True)
    c.cylinder(846, 248, 254, 84, "ledger · 不可变原始账本", ["Append-Only: system / user / assistant / tool", "100% 原始留痕，供回放与黑匣子"], theme="blue")

    c.path_arrow([(237, 182), (237, 252)], theme="indigo", label="装配依赖并启动", label_pos=(237, 210))
    c.path_arrow([(422, 290), (468, 290)], theme="violet")
    c.path_arrow([(846, 290), (794, 290)], theme="blue", dashed=True, label="只读")

    # --- L3: tools/ on LEFT (directly under loop.py), llm/ on RIGHT (directly under project_messages!) ---
    c.zone(52, 408, 506, 126, "tools/ · 外设工具执行网关", "DSH: dsh-tools/pipeline.ts", theme="teal", bg="#FFFFFF")
    c.card(68, 442, 162, 78, "base.py", ["ToolExecutor 网关", "唯一受守卫安检口"], theme="teal", subroutine=True, center=True)
    c.card(252, 442, 140, 78, "filesystem.py", ["list / read / write", "工作区路径沙盒"], theme="teal", center=True)
    c.card(404, 442, 140, 78, "web_search.py", ["Tavily 检索", "include_answer=False"], theme="teal", center=True)
    c.path_arrow([(230, 481), (252, 481)], theme="teal")

    c.zone(584, 408, 508, 126, "llm/ · 大模型总线驱动", "DSH: dsh-llm / dsh-llm-deepseek", theme="indigo", bg="#FFFFFF")
    c.card(600, 442, 152, 78, "base.py", ["LLMProvider 协议", "LlmError 稳定码"], theme="violet", dashed=True, center=True)
    c.card(774, 442, 154, 78, "openai_compat.py", ["直连 DeepSeek", "防 302 + 截断校验"], theme="indigo", center=True, title_size=12.2)
    c.card(940, 442, 138, 78, "mock.py", ["ReplayLLMProvider", "免 Key 离线回放"], theme="slate", center=True, title_size=12.5)
    c.path_arrow([(774, 481), (752, 481)], theme="violet", dashed=True)

    # ZERO-CROSSING straight vertical drops from L2 -> L3!
    c.path_arrow([(149, 328), (149, 442)], theme="teal", label="分发 tool_calls（绝不裸调）", label_pos=(149, 360))
    c.path_arrow([(676, 328), (676, 442)], theme="indigo", label="发送投影视图 request_view", label_pos=(676, 360))

    # --- L4: Cross-cutting Bus ---
    c.card(52, 628, 344, 74, "harness/guard.py · 安全护栏与看门狗", ["路径沙盒 · 参数白名单 · 三档预算 · 密钥脱敏", "被 loop.py / ToolExecutor / filesystem 共同调用"], theme="amber", badge="WATCHDOG")
    c.card(416, 628, 334, 74, "harness/trace.py · 黑匣子记录仪", ["finally 无条件落盘 runs/<timestamp>/", "messages.json · trace_meta.json · answer.md"], theme="blue", badge="CRASH DUMP")
    c.card(770, 628, 338, 74, "types.py · 全层统一内部帧协议", ["Message · ToolCall · ModelReply · ToolSpec", "横切支撑 L1–L4，彻底隔离各家厂商 JSON 差异"], theme="slate", badge="IPC FRAME")

    # Clean gutter arrows in y=550..590 (NEVER touching any header text!)
    c.path_arrow([(149, 520), (149, 628)], theme="amber", label="守卫校验 & 扣减预算", label_pos=(149, 570))
    # Right channel (x=1112) from ledger down to gutter y=570 -> straight into trace.py top!
    c.path_arrow([(1100, 290), (1116, 290), (1116, 570), (583, 570), (583, 628)], theme="blue", dashed=True, label="finally 全量账本直写黑匣子", label_pos=(848, 570))

    c.legend_bar(736, [
        ("box", "indigo", "核心调度"),
        ("dash", "violet", "协议接口 / 扩展接缝"),
        ("box", "teal", "受守卫网关与工具"),
        ("cyl", "blue", "持久化 / 账本数据"),
        ("box", "amber", "安全护栏 / 看门狗"),
        ("dashline", "blue", "只读投影 / 黑匣子直写"),
    ])
    return c.render()


# =====================================================================
# Diagram 2: 01-layer-boundaries.svg
# =====================================================================
def build_01_layer_boundaries() -> str:
    c = SvgCanvas(
        1160, 326,
        title="为什么要严格分层？三条不可逾越的架构红线",
        subtitle="把变化隔离在边界之外，确保换模型、加护栏、做上下文压缩都不必重写核心循环",
        tag="FIG 01-2",
    )

    # Panel 1
    c.zone(28, 94, 354, 176, "红线 1 · 协议隔离", "换模型不改 loop.py", theme="indigo", bg="#F8FAFC")
    c.card(42, 134, 86, 56, "loop.py", ["只认内部帧"], theme="indigo", center=True, title_size=12.5)
    c.card(148, 134, 112, 56, "LLMProvider", ["统一协议口"], theme="violet", dashed=True, center=True, title_size=12.2)
    c.card(282, 128, 86, 30, "DeepSeek", [], theme="teal", center=True, title_size=12.2)
    c.card(282, 166, 86, 30, "Mock 桩", [], theme="slate", center=True, title_size=12.2)
    c.path_arrow([(128, 162), (148, 162)], theme="indigo")
    c.path_arrow([(260, 152), (282, 143)], theme="violet", dashed=True)
    c.path_arrow([(260, 172), (282, 181)], theme="violet", dashed=True)
    c.add(f'  <text x="42" y="230" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">• 循环内零 HTTP / JSON 报文拼装代码</text>')
    c.add(f'  <text x="42" y="250" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">• 真机运行与离线测试无缝热切换</text>')

    # Panel 2
    c.zone(403, 94, 354, 176, "红线 2 · 单一安检口", "100% 工具必过护栏", theme="teal", bg="#F8FAFC")
    c.card(417, 134, 86, 56, "loop.py", ["发出调用"], theme="indigo", center=True, title_size=12.5)
    c.card(524, 134, 120, 56, "ToolExecutor", ["白名单/预算/脱敏"], theme="teal", subroutine=True, center=True, title_size=12.2)
    c.card(666, 134, 78, 56, "Handlers", ["文件/搜索"], theme="slate", center=True, title_size=12.2)
    c.path_arrow([(503, 162), (524, 162)], theme="teal")
    c.path_arrow([(644, 162), (666, 162)], theme="teal")
    c.add(f'  <text x="417" y="230" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">• 禁止循环直接调用文件读写或网络函数</text>')
    c.add(f'  <text x="417" y="250" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">• 单点故障在此隔离，绝不炸毁主循环</text>')

    # Panel 3
    c.zone(778, 94, 354, 176, "红线 3 · 账本与视图解耦", "为上下文压缩留缝", theme="violet", bg="#F8FAFC")
    c.cylinder(792, 130, 78, 62, "ledger", ["全量只追加"], theme="blue")
    c.card(890, 134, 132, 56, "project_messages", ["纯函数投影"], theme="violet", dashed=True, center=True, title_size=11.5)
    c.card(1042, 134, 76, 56, "只读视图", ["发给模型"], theme="indigo", center=True, title_size=12.2)
    c.path_arrow([(870, 162), (890, 162)], theme="blue")
    c.path_arrow([(1022, 162), (1042, 162)], theme="violet")
    c.add(f'  <text x="792" y="230" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">• Step 01 只写 1 行透传，不过度设计</text>')
    c.add(f'  <text x="792" y="250" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">• 后续做大输出落盘与压缩，零重构成本</text>')

    c.legend_bar(284, [
        ("box", "indigo", "核心调度"),
        ("dash", "violet", "解耦边界 / 接缝"),
        ("box", "teal", "受守卫网关"),
        ("cyl", "blue", "不可变原始账本"),
    ])
    return c.render()


# =====================================================================
# Diagram 3: 02-agent-loop-flowchart.svg (Clean 3-Swimlane Flowchart)
# =====================================================================
def build_02_agent_loop_flowchart() -> str:
    c = SvgCanvas(
        1160, 924,
        title="run_agent_loop() 主循环三泳道工程流程图",
        subtitle="严格分离「左：正常推理主干」「中：工具安检与软回传闭环」「右：硬熔断停机总线」与「底：finally 无条件落盘」",
        tag="FIG 02-1",
    )

    c.zone(28,  92, 442, 628, "泳道 1 · 正常决策主循环（Happy Path）", "src/my_agent/loop.py", theme="indigo", bg="#FAFBFF")
    c.zone(486, 92, 344, 628, "泳道 2 · 工具安检与软回传环", "循环继续 · 模型自愈", theme="teal", bg="#F4FCFB")
    c.zone(846, 92, 286, 628, "泳道 3 · 硬熔断停机总线", "立即中止 · 防止失控", theme="red", bg="#FFF8F8")

    # Generous 42px routing corridor between y=720 and y=762!
    c.zone(28, 762, 1104, 108, "finally 兜底区", "src/my_agent/harness/trace.py · completed / failed 均 100% 落盘", theme="blue", bg="#F5F9FF")

    # --- Lane 1 ---
    cx1 = 249.0
    c.terminal(cx1, 146, 224, 34, "开始：run_agent_loop(task)", theme="indigo")
    c.card(109, 184, 280, 50, "初始化账本与看门狗", ["ledger = [system, user] · BudgetGuard(limits)"], theme="slate", center=True)
    c.diamond(cx1, 294, 250, 68, ["consume_model_call()", "模型轮数未达硬上限？"], theme="indigo")
    c.card(109, 360, 280, 48, "project_messages(ledger)", ["从账本派生只读请求视图 request_view"], theme="violet", dashed=True, center=True)
    c.card(109, 434, 280, 54, "provider.complete(view, specs)", ["直连模型 · 防 302 重定向 · 校验 finish_reason"], theme="teal", subroutine=True, center=True)
    c.card(109, 514, 280, 44, "ledger.append(assistant)", ["把模型回复与 tool_calls 记入原始账本"], theme="blue", center=True)
    c.diamond(cx1, 616, 232, 66, ["reply.tool_calls", "是否为空？（决定收尾）"], theme="indigo")
    c.card(72, 672, 168, 38, "校验正文非空", ["status = 'completed'"], theme="emerald", center=True)
    c.card(262, 672, 188, 38, "空正文异常", ["raise RuntimeError"], theme="red", center=True)

    c.path_arrow([(cx1, 163), (cx1, 184)], theme="indigo")
    c.path_arrow([(cx1, 234), (cx1, 260)], theme="indigo")
    c.path_arrow([(cx1, 328), (cx1, 360)], theme="emerald", label="通过 (+1)", label_pos=(cx1, 344))
    c.path_arrow([(cx1, 408), (cx1, 434)], theme="indigo")
    c.path_arrow([(cx1, 488), (cx1, 514)], theme="emerald", label="正常 ModelReply", label_pos=(cx1, 501))
    c.path_arrow([(cx1, 558), (cx1, 583)], theme="indigo")
    c.path_arrow([(196, 636), (156, 636), (156, 672)], theme="emerald", label="是（收尾）", label_pos=(126, 650))
    c.path_arrow([(240, 691), (262, 691)], theme="red")

    # --- Lane 2 ---
    cx2 = 658.0
    c.card(518, 578, 280, 62, "for call in reply.tool_calls", ["逐个交由 ToolExecutor.execute(call, budget)", "白名单校验 · 路径沙盒 · 预算计量 · 异常脱敏"], theme="teal", subroutine=True, center=True)
    c.diamond(cx2, 468, 236, 66, ["工具执行是否触发", "总次数硬上限？"], theme="amber")
    c.card(518, 344, 280, 58, "ledger.append(tool)", ["正常结果 {ok: true, data: ...}", "或软错误 {ok: false, error: ...}（循环继续）"], theme="amber", center=True)

    c.path_arrow([(365, 616), (518, 616)], theme="teal", label="否（调工具）", label_pos=(442, 616))
    c.path_arrow([(cx2, 578), (cx2, 501)], theme="teal")
    c.path_arrow([(cx2, 435), (cx2, 402)], theme="amber", label="否 / 软回传", label_pos=(cx2, 418))
    c.path_arrow([(cx2, 344), (cx2, 294), (374, 294)], theme="indigo", label="进入下一轮思考", label_pos=(520, 294))

    # --- Lane 3: Hard-Trip Bus ---
    bus_x = 890.0
    c.add(f'  <line x1="{bus_x}" y1="248" x2="{bus_x}" y2="691" stroke="#DC2626" stroke-width="2.4" stroke-dasharray="6 3"/>')
    c.edge_pill(bus_x, 238, "硬熔断总线", theme="red")

    c.path_arrow([(340, 278), (340, 252), (bus_x, 252)], theme="red", label="超 max_model_calls", label_pos=(605, 252))
    c.path_arrow([(389, 461), (452, 461), (452, 536), (bus_x, 536)], theme="red", label="LlmError（302 / 超时 / 截断）", label_pos=(665, 536))
    c.path_arrow([(776, 468), (bus_x, 468)], theme="red", label="超总上限", label_pos=(833, 468))
    c.path_arrow([(450, 691), (bus_x, 691)], theme="red", label="空正文硬错", label_pos=(665, 691))

    c.card(924, 560, 188, 92, "except Exception", ["status = 'failed'", "记录 error_text", "向上继续 raise"], theme="red", center=True)
    c.path_arrow([(bus_x, 606), (924, 606)], theme="red")

    # --- Bottom finally strip (ZERO header overlap!) ---
    c.card(260, 796, 366, 58, "save_run_trace(runs_dir, ledger, budget, status)", ["无论正常结束还是硬熔断，100% 落盘完整现场"], theme="blue", center=True)
    c.cylinder(694, 788, 258, 72, "runs/<timestamp>/", ["messages.json · trace_meta.json", "answer.md（完整交付正文）"], theme="blue")
    c.terminal(1056, 825, 114, 36, "结束返回", theme="slate")

    # Both arrows travel cleanly inside the y=740 corridor ABOVE the finally zone header!
    c.path_arrow([(156, 710), (156, 825), (260, 825)], theme="emerald", label="正常收尾", label_pos=(156, 740))
    c.path_arrow([(1018, 652), (1018, 740), (546, 740), (546, 796)], theme="red", label="异常穿透前先落盘", label_pos=(795, 740))
    c.path_arrow([(626, 825), (694, 825)], theme="blue")
    c.path_arrow([(952, 825), (999, 825)], theme="slate")

    c.legend_bar(880, [
        ("box", "indigo", "主循环步骤"),
        ("diamond", "indigo", "条件分支判断"),
        ("box", "teal", "受守卫子过程"),
        ("line", "amber", "软回传（继续循环）"),
        ("line", "red", "硬熔断（立即停机）"),
        ("cyl", "blue", "黑匣子持久化"),
    ])
    return c.render()


# =====================================================================
# Diagram 4: 02-error-routing-tree.svg
# =====================================================================
def build_02_error_routing_tree() -> str:
    c = SvgCanvas(
        1160, 620,
        title="异常分流决策树：软回传自愈 vs 硬熔断停机",
        subtitle="判断铁律：局部可控、模型换个参数能救回来的走通道 A；全局失控、烧钱或通道不可信的走通道 B",
        tag="FIG 02-2",
    )

    c.terminal(580, 112, 210, 32, "执行期捕获异常 / 违规", theme="slate")
    c.diamond(580, 194, 340, 72, ["模型换参数或少查一次，", "还能安全地自己救回来吗？"], theme="indigo")
    c.path_arrow([(580, 128), (580, 158)], theme="slate")

    c.zone(28, 254, 534, 304, "通道 A · 软拦截 / 软降级（循环继续）", "类比：外设返回 EPERM / EAGAIN，主控降级不复位", theme="amber", bg="#FFFDF7")
    soft_items = [
        ("1. 未知工具名", "模型幻觉调用未注册工具"),
        ("2. 搜索次数用尽", "达到 max_search_calls (4)"),
        ("3. 护栏违规 GuardrailError", "非法 JSON / 多余参数 / 路径越界 / 禁覆写"),
        ("4. 单工具运行报错", "经 sanitize_error() 擦除 sk-/Bearer 密钥"),
    ]
    for idx, (t, s) in enumerate(soft_items):
        col = idx % 2
        row = idx // 2
        c.card(46 + col * 256, 290 + row * 68, 242, 56, t, [s], theme="amber")

    c.card(46, 434, 498, 46, "ToolExecutor 捕获并封装 JSON：{\"ok\": false, \"error\": \"...\"}", [], theme="amber", center=True)
    c.card(46, 496, 498, 46, "写入 ledger (role='tool') → 下一轮交给模型纠错或基于已有证据收尾", [], theme="emerald", center=True)
    c.path_arrow([(295, 414), (295, 434)], theme="amber")
    c.path_arrow([(295, 480), (295, 496)], theme="emerald")

    c.zone(598, 254, 534, 304, "通道 B · 硬熔断 / 硬停机（循环终止）", "类比：Watchdog 溢出 / HardFault，写 Dump 立即停机", theme="red", bg="#FFF8F8")
    hard_items = [
        ("1. 模型轮数超限", "达到 max_model_calls (6) 防死循环"),
        ("2. 工具总次数超限", "达到 max_tool_calls (8) 防失控"),
        ("3. 协议与通道异常 LlmError", "302 重定向泄密 / 401 / 超时 / length 截断"),
        ("4. 空正文异常 RuntimeError", "停止调工具但返回空内容，结果不可交付"),
    ]
    for idx, (t, s) in enumerate(hard_items):
        col = idx % 2
        row = idx // 2
        c.card(616 + col * 256, 290 + row * 68, 242, 56, t, [s], theme="red")

    c.card(616, 434, 498, 46, "直接 raise 穿透 while True → except 标记 status = 'failed'", [], theme="red", center=True)
    c.card(616, 496, 498, 46, "finally 无条件落盘黑匣子 (runs/<ts>/) → 终止运行，人工介入排查", [], theme="blue", center=True)
    c.path_arrow([(865, 414), (865, 434)], theme="red")
    c.path_arrow([(865, 480), (865, 496)], theme="blue")

    c.path_arrow([(410, 194), (295, 194), (295, 254)], theme="amber", label="是 · 局部可控", label_pos=(330, 194))
    c.path_arrow([(750, 194), (865, 194), (865, 254)], theme="red", label="否 · 全局失控 / 不可信", label_pos=(830, 194))

    c.legend_bar(572, [
        ("diamond", "indigo", "分流判据"),
        ("box", "amber", "可自愈故障（软回传）"),
        ("box", "emerald", "继续循环"),
        ("box", "red", "不可自愈故障（硬熔断）"),
        ("box", "blue", "黑匣子兜底落盘"),
    ])
    return c.render()


# =====================================================================
# Diagram 5: 02-offline-demo-sequence.svg (Razor-sharp UML Sequence)
# =====================================================================
def build_02_offline_demo_sequence() -> str:
    c = SvgCanvas(
        1160, 774,
        title="--offline-demo 三轮完整闭环 UML 时序图",
        subtitle="配合 VS Code 按 F5 单步调试，直观跟踪 ledger 长度（2 → 8）与三档 budget（model / tool / search）逐轮变化",
        tag="FIG 02-3",
    )

    # Wider spacing between loop.py (276) and ReplayLLMProvider (542) -> 266px clean span!
    xs = [98, 276, 542, 764, 938]
    headers = [
        ("cli.py", "入口脚本", "slate"),
        ("loop.py", "主循环 + ledger", "indigo"),
        ("ReplayLLMProvider", "离线回放模型", "violet"),
        ("ToolExecutor", "安检网关 + 工具", "teal"),
        ("trace.py", "黑匣子落盘", "blue"),
    ]
    top_y = 94
    bot_y = 706

    bands = [
        (194, 180, "Turn 1 · 探索本地工作区", "#F0F6FF", "#3B82F6"),
        (386, 146, "Turn 2 · 发起外部检索",   "#F0FDF6", "#10B981"),
        (544, 148, "Turn 3 · 汇总收尾与落盘", "#FFFBF0", "#F59E0B"),
    ]
    for by, bh, btitle, bfill, bstroke in bands:
        c.add(
            f'  <rect x="28" y="{by}" width="976" height="{bh}" rx="8" fill="{bfill}" '
            f'stroke="{bstroke}" stroke-opacity="0.35" stroke-width="1.2"/>\n'
            f'  <rect x="28" y="{by}" width="176" height="22" rx="6" fill="{bstroke}"/>\n'
            f'  <text x="116" y="{by + 15}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="11" font-weight="700" fill="#FFFFFF">{escape(btitle)}</text>'
        )

    # Right state column with clean centered two-line header (zero overlap!)
    c.zone(1016, 94, 120, 612, "实时状态监视", "ledger / budget", theme="slate", bg="#F8FAFC", center_label=True)

    for x, (t, s, theme) in zip(xs, headers):
        c.add(f'  <line x1="{x}" y1="{top_y + 46}" x2="{x}" y2="{bot_y}" stroke="#94A3B8" stroke-width="1.3" stroke-dasharray="5 4"/>')
        bw = 148 if t == "ReplayLLMProvider" else 132
        c.card(x - bw / 2, top_y, bw, 46, t, [s], theme=theme, center=True, title_size=12.4)

    # Activation bar on loop.py
    c.add('  <rect x="270" y="160" width="12" height="520" rx="3" fill="#C7D2FE" stroke="#4F46E5" stroke-width="1.2"/>')

    def seq_msg(y: float, x1: float, x2: float, text: str, theme: str = "indigo", dashed: bool = False, step_num: str = "") -> None:
        c.path_arrow([(x1, y), (x2, y)], theme=theme, dashed=dashed, stroke_width=1.6)
        mx = (x1 + x2) / 2
        label = f"{step_num} {text}" if step_num else text
        c.add(
            f'  <text x="{mx:.1f}" y="{y - 6:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="10.8" font-weight="600" fill="{PALETTE[theme]["title"]}">{escape(label)}</text>'
        )

    def state_badge(y: float, ledger_n: str, budget_str: str, theme: str = "slate") -> None:
        p = PALETTE[theme]
        c.add(
            f'  <rect x="1026" y="{y - 16:.1f}" width="100" height="34" rx="6" fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="1.1"/>\n'
            f'  <text x="1076" y="{y - 2:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{p["title"]}">{escape(ledger_n)}</text>\n'
            f'  <text x="1076" y="{y + 12:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" fill="{p["sub"]}">{escape(budget_str)}</text>'
        )

    # Boot
    seq_msg(168, 98, 270, "run_agent_loop(task)", theme="slate", step_num="①")
    state_badge(168, "ledger = 2", "b: 0 / 0 / 0", "slate")

    # Turn 1
    seq_msg(234, 282, 542, "complete(project(ledger))", theme="indigo", step_num="②")
    seq_msg(264, 542, 282, "tool_calls: [list_files, read_file]", theme="violet", dashed=True, step_num="③")
    state_badge(250, "ledger = 3", "b: 1 / 0 / 0", "indigo")

    seq_msg(300, 282, 764, "execute(list_files) → 校验 & 扣预算", theme="teal", step_num="④")
    seq_msg(324, 764, 282, '{ok: true, data: ["sample_note.md"]}', theme="teal", dashed=True)
    seq_msg(350, 282, 764, 'execute(read_file("sample_note.md"))', theme="teal", step_num="⑤")
    seq_msg(368, 764, 282, '{ok: true, data: "文件内容..."}', theme="teal", dashed=True)
    state_badge(336, "ledger = 5", "b: 1 / 2 / 0", "teal")

    # Turn 2
    seq_msg(426, 282, 542, "complete(project(ledger))", theme="indigo", step_num="⑥")
    seq_msg(454, 542, 282, 'tool_calls: [web_search("DeepSeek...")]', theme="violet", dashed=True, step_num="⑦")
    state_badge(440, "ledger = 6", "b: 2 / 2 / 0", "indigo")

    seq_msg(488, 282, 764, "execute(web_search) → 计入 search 软预算", theme="teal", step_num="⑧")
    seq_msg(514, 764, 282, "{ok: true, data: [{title, url, snippet}]}", theme="teal", dashed=True)
    state_badge(500, "ledger = 7", "b: 2 / 3 / 1", "teal")

    # Turn 3
    seq_msg(584, 282, 542, "complete(project(ledger))", theme="indigo", step_num="⑨")
    seq_msg(612, 542, 282, 'finish_reason="stop", 返回最终正文', theme="emerald", dashed=True, step_num="⑩")
    state_badge(598, "ledger = 8", "b: 3 / 3 / 1", "emerald")

    seq_msg(646, 282, 938, "finally: save_run_trace() → runs/<ts>/", theme="blue", step_num="⑪")
    seq_msg(676, 270, 98, "返回 RunResult", theme="emerald", dashed=True, step_num="⑫")
    state_badge(660, "status: OK", "黑匣子已落盘", "blue")

    c.legend_bar(726, [
        ("line", "indigo", "同步请求调用"),
        ("dashline", "violet", "返回结果 / 数据回写"),
        ("box", "slate", "b = (model / tool / search)"),
        ("box", "blue", "finally 必写黑匣子"),
    ])
    return c.render()


# =====================================================================
# Diagram 6: 03-ledger-vs-projection.svg (ZERO overlap!)
# =====================================================================
def build_03_ledger_vs_projection() -> str:
    c = SvgCanvas(
        1160, 578,
        title="模式一：原始账本与投影视图分离（Event Sourcing + CQRS）",
        subtitle="解耦「100% 原始留痕审计」与「上下文窗口省 Token 裁剪」的天生矛盾，对标 DSH dsh-session-projection",
        tag="FIG 03-1",
    )

    # Col 1: Write side
    c.zone(28, 94, 310, 386, "写侧 · 不可变原始账本", "Append-Only · 永不删改", theme="blue", bg="#F5F9FF")
    rows = [
        ("[0] system", "系统提示词与安全红线", "slate"),
        ("[1] user", "用户原始任务指令", "indigo"),
        ("[2] assistant", "推理与 tool_calls 列表", "indigo"),
        ("[3] tool (50KB)", "完整大输出原样落账（不丢细节）", "amber"),
        ("[4] ... 第 N 轮", "持续只追加，支持事后审计与回放", "blue"),
    ]
    for idx, (t, s, th) in enumerate(rows):
        y = 132 + idx * 66
        c.card(46, y, 274, 52, t, [s], theme=th, mono_title=True)
        if idx < len(rows) - 1:
            c.path_arrow([(183, y + 52), (183, y + 66)], theme="blue", stroke_width=1.4)

    # Col 2: Projection Seam
    c.zone(396, 94, 368, 386, "投影接缝 · project_messages()", "纯函数 · loop.py 零改", theme="violet", dashed=True, bg="#FAF8FF")
    c.card(416, 134, 328, 86, "阶段 1 · Step 01（当前）", ["passthrough_projection(ledger)", "仅返回只读 tuple(ledger) 副本", "先把账本与视图的架构边界切干净"], theme="slate", badge="NOW")
    c.card(416, 246, 328, 86, "阶段 2 · Step 08–10（演进）", ["超长 tool 输出落盘，只留路径摘要", "旧轮次 6 段结构化防孤儿压缩", "主循环 loop.py 一行代码不用改"], theme="violet", badge="NEXT")
    c.card(416, 358, 328, 98, "阶段 3 · DSH 工业完整版", ["dsh-session-projection 纯折叠状态机", "init() + apply(state, event) + deriveMessages()", "发给模型前 deepFreeze() 深度冻结防篡改"], theme="indigo", badge="DSH")
    c.path_arrow([(580, 220), (580, 246)], theme="violet", dashed=True)
    c.path_arrow([(580, 332), (580, 358)], theme="indigo", dashed=True)

    # Col 3: Read side (View 1 top, View 3 middle, View 2 Black-box at BOTTOM so bypass line hits cleanly!)
    c.zone(822, 94, 310, 386, "读侧 · 多个独立消费视图", "各取所需 · 互不污染", theme="teal", bg="#F2FDFB")
    c.card(840, 134, 274, 86, "视图 1 · LLM 请求上下文", ["精简、可控 Token、冻结只读", "送入 provider.complete() 推理"], theme="indigo", badge="MODEL INPUT")
    c.card(840, 246, 274, 86, "视图 2 · UI / 状态面板", ["DSH ProjectionSnapshot", "前端实时展示进度与 Token 用量"], theme="teal", badge="DSH UI")
    c.cylinder(840, 358, 274, 98, "视图 3 · 黑匣子落盘文件", ["runs/<ts>/messages.json", "直连原始账本 · 100% 完整留痕"], theme="blue")

    # Clean non-crossing connectors!
    c.path_arrow([(338, 226), (396, 226)], theme="blue", label="只读输入", label_pos=(367, 204))
    c.path_arrow([(764, 177), (840, 177)], theme="indigo", label="派生视图", label_pos=(802, 158))
    c.path_arrow([(764, 396), (792, 396), (792, 289), (840, 289)], theme="teal", dashed=True)
    # Direct bypass along bottom corridor y=506 straight UP into bottom of View 3 Black-box cylinder!
    c.path_arrow([(183, 480), (183, 508), (977, 508), (977, 456)], theme="blue", dashed=True, label="不经裁剪 · 原样直写黑匣子", label_pos=(580, 508))

    c.legend_bar(534, [
        ("box", "blue", "不可变写侧账本"),
        ("dash", "violet", "纯函数投影演进接缝"),
        ("box", "indigo", "发给模型的精简视图"),
        ("dashline", "blue", "黑匣子全量直写通道"),
    ])
    return c.render()


# =====================================================================
# Diagram 7: 03-guarded-tool-pipeline.svg
# =====================================================================
def build_03_guarded_tool_pipeline() -> str:
    c = SvgCanvas(
        1160, 590,
        title="模式二：受守卫工具管道（Step 01 骨架 vs DSH 工业管线对齐）",
        subtitle="模型生成的工具调用属于不可信外部输入；后续加审批、裁剪与 Hook 只需向管道插关卡，主循环零改动",
        tag="FIG 03-2",
    )

    c.zone(28, 92, 1104, 214, "my-agent Step 01 · 白盒最小守卫管道（src/my_agent/tools/base.py）", "4 道核心关卡 + 双通道故障隔离", theme="teal", bg="#F4FCFB")
    s1_boxes = [
        (48,  132, 186, 72, "1. 注册表查找", ["_tools.get(call.name)", "防模型幻觉工具名"], "slate"),
        (274, 132, 204, 72, "2. 预算看门狗", ["budget.check_tool_call()", "总上限硬熔断 / 搜索软上限"], "amber"),
        (518, 132, 204, 72, "3. 参数白名单帧校验", ["validate_arguments()", "严禁非法 JSON 与多余字段"], "indigo"),
        (762, 132, 212, 72, "4. 沙盒执行 + 脱敏", ["resolve_safe_path + handler", "sanitize_error 擦除密钥"], "teal"),
        (1008, 132, 108, 72, "正常回写", ["{ok: true,", " data: ...}"], "emerald"),
    ]
    for x, y, w, h, t, lns, th in s1_boxes:
        c.card(x, y, w, h, t, lns, theme=th, center=True)
    for i in range(len(s1_boxes) - 1):
        b1, b2 = s1_boxes[i], s1_boxes[i + 1]
        c.path_arrow([(b1[0] + b1[2], 168), (b2[0], 168)], theme="teal")

    c.card(48, 240, 290, 48, "硬熔断出口：raise BudgetExceededError", ["仅超工具总上限触发 → 穿透终止循环"], theme="red", center=True)
    c.card(380, 240, 594, 48, "软回传出口：返回 {\"ok\": false, \"error\": \"...\"} 写回 ledger", ["未注册工具 / 搜索耗尽 / 参数越界违规 / 脱敏异常 → 模型下一轮自愈"], theme="amber", center=True)

    c.path_arrow([(141, 204), (141, 224), (402, 224), (402, 240)], theme="amber")
    c.path_arrow([(340, 204), (340, 216), (193, 216), (193, 240)], theme="red", label="总上限", label_pos=(252, 216))
    c.path_arrow([(426, 204), (426, 240)], theme="amber")
    c.path_arrow([(620, 204), (620, 240)], theme="amber")
    c.path_arrow([(868, 204), (868, 240)], theme="amber")

    # Generous 68px evolution alignment corridor (y=306 -> 374)
    aligns = [
        (141, 123, "对应"),
        (445, 473, "Step 03 插入审批"),
        (620, 651, "对应"),
        (868, 829, "对应"),
        (1062, 1020, "Step 09/11 插入"),
    ]
    for x1, x2, lbl in aligns:
        c.path_arrow([(x1, 306), (x2, 374)], theme="violet", dashed=True, label=lbl, label_pos=((x1 + x2) / 2, 340))

    c.zone(28, 374, 1104, 152, "DeepSeek Harness（DSH）工业完整管道（@deepseek-ai/dsh-tools/src/pipeline.ts）", "6 级可插拔中间件管线", theme="violet", bg="#FAF8FF")
    dsh_boxes = [
        (48,  416, 150, 82, "1. source.get", ["查工具定义", "与前置拒绝"], "slate"),
        (220, 416, 154, 82, "2. pre-execute", ["Cordis 插件 Hook", "全局前置拦截"], "violet"),
        (396, 416, 154, 82, "3. User Approval", ["高危操作", "4 级人工审批"], "amber"),
        (572, 416, 158, 82, "4. Schema + 调度", ["参数 Schema 校验", "并发 / 独占屏障"], "indigo"),
        (752, 416, 154, 82, "5. tools/execute", ["沙盒容器执行", "支持 AbortSignal"], "teal"),
        (928, 416, 184, 82, "6. post-execute", ["大输出落盘裁剪", "结算回写 Session"], "emerald"),
    ]
    for x, y, w, h, t, lns, th in dsh_boxes:
        c.card(x, y, w, h, t, lns, theme=th, center=True)
    for i in range(len(dsh_boxes) - 1):
        b1, b2 = dsh_boxes[i], dsh_boxes[i + 1]
        c.path_arrow([(b1[0] + b1[2], 457), (b2[0], 457)], theme="violet")

    c.legend_bar(544, [
        ("box", "teal", "Step 01 现有主干关卡"),
        ("box", "amber", "软拦截 / 人工审批"),
        ("box", "red", "硬熔断停机出口"),
        ("dashline", "violet", "Step 03–11 向 DSH 工业管线演进对齐"),
    ])
    return c.render()


# =====================================================================
# Diagram 8: 03-adapter-and-watchdog.svg
# =====================================================================
def build_03_adapter_and_watchdog() -> str:
    c = SvgCanvas(
        1160, 464,
        title="模式三 & 模式四：协议适配器（Adapter）+ 看门狗与无条件黑匣子",
        subtitle="左图：用统一内部协议隔绝大模型厂商差异 ｜ 右图：三档分层止损 + 故障现场 100% 可复盘",
        tag="FIG 03-3",
    )

    # Left Panel: Protocol Adapter (widened right cards to 184px for breathing room!)
    c.zone(28, 92, 540, 314, "模式三 · 协议适配器（Adapter Pattern）", "DSH: dsh-llm + dsh-llm-deepseek", theme="indigo", bg="#FAFBFF")
    c.card(44, 200, 120, 88, "loop.py", ["只讲内部普通话", "Message", "ModelReply"], theme="indigo", center=True, title_size=12.5)
    c.card(196, 200, 122, 88, "LLMProvider", ["Protocol 协议", "complete()", "LlmError 码"], theme="violet", dashed=True, center=True, title_size=12.5)

    c.card(364, 130, 186, 72, "OpenAICompatProvider", ["直连 DeepSeek / OpenAI", "防 302 + 截断校验"], theme="teal", center=True, title_size=12.2)
    c.card(364, 216, 186, 72, "ReplayLLMProvider", ["离线确定性回放桩", "免 Key 单测与演示"], theme="slate", center=True, title_size=12.2)
    c.card(364, 302, 186, 72, "未来扩展适配器", ["Responses / Ollama", "主循环一行不改"], theme="violet", dashed=True, center=True, title_size=12.5)

    c.path_arrow([(164, 244), (196, 244)], theme="indigo")
    c.path_arrow([(318, 224), (340, 224), (340, 166), (364, 166)], theme="teal")
    c.path_arrow([(318, 244), (364, 244)], theme="slate")
    c.path_arrow([(318, 264), (340, 264), (340, 338), (364, 338)], theme="violet", dashed=True)

    # Right Panel: Watchdog + Flight Recorder (well-spaced arrows into cylinder!)
    c.zone(592, 92, 540, 314, "模式四 · 看门狗 + 无条件黑匣子（Watchdog & Recorder）", "防烧钱失控 · 死后必留现场", theme="amber", bg="#FFFDF7")

    c.card(612, 132, 228, 66, "max_model_calls = 6", ["防推理死循环 → 硬熔断停机"], theme="red", badge="HARD")
    c.card(612, 214, 228, 66, "max_tool_calls = 8", ["防外部动作失控 → 硬熔断停机"], theme="red", badge="HARD")
    c.card(612, 296, 228, 66, "max_search_calls = 4", ["防检索过度 → 软降级提示收尾"], theme="amber", badge="SOFT")

    c.cylinder(902, 146, 210, 214, "finally 无条件黑匣子", [
        "runs/<timestamp>/",
        "──────────────",
        "messages.json（全量账本）",
        "trace_meta.json（预算/错误）",
        "answer.md（最终交付正文）",
        "──────────────",
        "成功 / 熔断 100% 必写",
    ], theme="blue")

    c.path_arrow([(840, 165), (870, 165), (870, 206), (902, 206)], theme="red")
    c.path_arrow([(840, 247), (902, 247)], theme="red")
    c.path_arrow([(840, 329), (870, 329), (870, 288), (902, 288)], theme="amber")

    c.legend_bar(420, [
        ("dash", "violet", "协议接口 / 可扩展点"),
        ("box", "red", "硬熔断看门狗"),
        ("box", "amber", "软降级看门狗"),
        ("cyl", "blue", "finally 无条件持久化"),
    ])
    return c.render()


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    diagrams = {
        "01-architecture-layers.svg": build_01_architecture_layers,
        "01-layer-boundaries.svg": build_01_layer_boundaries,
        "02-agent-loop-flowchart.svg": build_02_agent_loop_flowchart,
        "02-error-routing-tree.svg": build_02_error_routing_tree,
        "02-offline-demo-sequence.svg": build_02_offline_demo_sequence,
        "03-ledger-vs-projection.svg": build_03_ledger_vs_projection,
        "03-guarded-tool-pipeline.svg": build_03_guarded_tool_pipeline,
        "03-adapter-and-watchdog.svg": build_03_adapter_and_watchdog,
    }
    for filename, builder in diagrams.items():
        svg_text = builder()
        ET.fromstring(svg_text)  # Guarantee strict XML validity
        out = ASSETS_DIR / filename
        out.write_text(svg_text, encoding="utf-8")
        print(f"Generated {out.relative_to(ASSETS_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
