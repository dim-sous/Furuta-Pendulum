"""Writes a Draw.io drawing (.drawio.svg): one column of parts per design, following one NMPC setting (the
prediction horizon) from where its value is stated to where the OCP uses it.

Usage: python make_designs.py out.drawio.svg
A box is one place that the value passes: its name, what it knows about the setting, and its line of code. An arrow is what a box hands
to the next. The border's colour says whether the box types the setting's name (Okabe and Ito, 2008).
"""
import sys
from xml.sax.saxutils import quoteattr, escape

TYPED, NOT_TYPED = "#D55E00", "#7F7F7F"
BOX_W, BOX_H, STEP, PANEL_W, GAP, MARGIN, TOP = 520, 76, 128, 520, 50, 20, 66

PANELS = [
    ("Today, main at 5aba62f: the setting's name is typed in four places besides its use, in three files", [
        ("config.py", "knows: the value, and why it has it", ["NMPC = dict(..., horizon=0.5, ...)"], True, "each default, read by its key"),
        ("bench.py, the form", "knows: the label, the unit, the bound, when it applies",
         ['nmpc_horizon = _number(c.NMPC["horizon"], "NMPC",', '                       "Prediction horizon", "s", ...)'], True,
         "the form's values, one attribute per field"),
        ("bench.py, the mapping", "knows: which field of the form is which key",
         ["control.nmpc(**c.NMPC | dict(", "    horizon=cfg.nmpc_horizon, ...))"], True, "a dict, one key per setting"),
        ("control.py", "knows: nothing about any one setting",
         ["def nmpc(..., **settings):", "    problem = ocp.problem(**settings)"], False, "the same dict, spread into arguments"),
        ("ocp.py", "knows: how the setting is used",
         ["def problem(*, ..., horizon, ...):", "    n = round(horizon / period)"], True, None),
    ]),
    ("Design A, each block declares its own settings: one place, in the file that uses it; the names on the form change", [
        ("nmpc.py, class Settings", "knows: the value and why, the label, the unit, the bound",
         ['horizon = number(0.5, "Horizon", "Prediction horizon",', '                 "s", ..., above=0)'], True, "the class"),
        ("bench.py, the form", "knows: that the NMPC's settings are one part, and when it applies",
         ['nmpc = part(nmpc.Settings, "NMPC", needs=_NMPC)'], False, "cfg.nmpc, one object"),
        ("bench.py, where the NMPC is built", "knows: nothing about any one setting",
         ["nmpc.controller(cfg.nmpc, dt=c.DT, reference=..., ...)"], False, "the same object"),
        ("nmpc.py, controller", "knows: nothing about this setting",
         ["def controller(s, *, dt, reference, ...):", "    ocp = problem(s, ...)"], False, "the same object"),
        ("nmpc.py, problem", "knows: how the setting is used",
         ["def problem(s, *, ...):", "    n = round(s.horizon / s.period)"], False, None),
    ]),
    ("Design B, the form declares every setting: one place, in bench.py; no name on the form changes", [
        ("bench.py, the form", "knows: the value and why, the label, the unit, the bound, when it applies",
         ['nmpc_horizon = _number(0.5, "NMPC",', '                       "Prediction horizon", "s", ...)'], True,
         "the form's values, one attribute per field"),
        ("bench.py, where the NMPC is built", "knows: which group of the form is the NMPC's",
         ['nmpc.controller(settings(cfg, "NMPC"), dt=c.DT, ...)'], False, "the group's settings, one object"),
        ("nmpc.py, controller", "knows: nothing about this setting",
         ["def controller(s, *, dt, reference, ...):", "    ocp = problem(s, ...)"], False, "the same object"),
        ("nmpc.py, problem", "knows: how the setting is used, under the form's name",
         ["def problem(s, *, ...):", "    n = round(s.nmpc_horizon / s.nmpc_period)"], False, None),
    ]),
]
LEGEND = [(TYPED, "the box types the setting's name, besides the line that uses it"),
          (NOT_TYPED, "the box does not type the setting's name")]


def main(out_path):
    cells, svg = [], []
    text_style = "text;html=1;align=left;verticalAlign=middle;strokeColor=none;fillColor=none;fontColor=#000000;"
    for k, (label, parts) in enumerate(PANELS):
        x0 = MARGIN + k * (PANEL_W + GAP)
        cells.append(f'<mxCell id="p{k}_label" value={quoteattr("<b>" + escape(label.partition(": ")[0]) + "</b><br>" + escape(label.partition(": ")[2]))} style="{text_style}whiteSpace=wrap;" vertex="1" '
                     f'parent="1"><mxGeometry x="{x0}" y="{MARGIN}" width="{PANEL_W}" height="40" as="geometry"/></mxCell>')
        first, _, second = label.partition(": ")
        svg.append(f'<text x="{x0}" y="{MARGIN + 14}" font-weight="bold">{escape(first)}</text>'
                   f'<text x="{x0}" y="{MARGIN + 31}">{escape(second)}</text>')
        for i, (name, knows, code, typed, hands) in enumerate(parts):
            y = TOP + i * STEP
            colour = TYPED if typed else NOT_TYPED
            mono = "<br>".join(escape(line).replace(" ", "&nbsp;") for line in code)
            html = f'<b>{escape(name)}</b><br>{escape(knows)}<br><font face="Courier New">{mono}</font>'
            cells.append(f'<mxCell id="p{k}_b{i}" value={quoteattr(html)} style="rounded=0;whiteSpace=wrap;html=1;'
                         f'align=left;verticalAlign=top;spacingLeft=8;spacingTop=2;fillColor=#ffffff;strokeColor={colour};'
                         f'strokeWidth=2;fontColor=#000000;fontSize=12;" vertex="1" parent="1">'
                         f'<mxGeometry x="{x0}" y="{y}" width="{BOX_W}" height="{BOX_H}" as="geometry"/></mxCell>')
            svg.append(f'<rect x="{x0}" y="{y}" width="{BOX_W}" height="{BOX_H}" fill="#ffffff" stroke="{colour}" '
                       f'stroke-width="2"/>'
                       f'<text x="{x0 + 10}" y="{y + 17}" font-weight="bold">{escape(name)}</text>'
                       f'<text x="{x0 + 10}" y="{y + 33}">{escape(knows)}</text>'
                       + "".join(f'<text x="{x0 + 10}" y="{y + 50 + 15 * j}" font-family="Courier New, monospace" '
                                 f'xml:space="preserve">{escape(line)}</text>' for j, line in enumerate(code)))
            if hands:
                xa, ya, yb = x0 + 40, y + BOX_H, y + STEP
                cells.append(f'<mxCell id="p{k}_a{i}" value={quoteattr(hands)} style="endArrow=block;endFill=1;html=1;'
                             f'rounded=0;strokeColor=#000000;exitX=0.08;exitY=1;exitDx=0;exitDy=0;entryX=0.08;entryY=0;'
                             f'entryDx=0;entryDy=0;align=left;labelBackgroundColor=none;spacingLeft=10;fontColor=#000000;'
                             f'fontSize=12;" edge="1" parent="1" source="p{k}_b{i}" target="p{k}_b{i + 1}">'
                             f'<mxGeometry relative="1" as="geometry"/></mxCell>')
                svg.append(f'<line x1="{xa}" y1="{ya}" x2="{xa}" y2="{yb - 9}" stroke="#000000"/>'
                           f'<polygon points="{xa},{yb} {xa - 4},{yb - 9} {xa + 4},{yb - 9}" fill="#000000"/>'
                           f'<text x="{xa + 12}" y="{(ya + yb) / 2 + 4}">{escape(hands)}</text>')
    y = TOP + 4 * STEP + BOX_H + 30
    for j, (colour, words) in enumerate(LEGEND):
        yy = y + 26 * j
        cells.append(f'<mxCell id="legend_box{j}" value="" style="rounded=0;fillColor=#ffffff;strokeColor={colour};'
                     f'strokeWidth=2;" vertex="1" parent="1"><mxGeometry x="{MARGIN}" y="{yy}" width="28" height="16" '
                     f'as="geometry"/></mxCell>'
                     f'<mxCell id="legend_text{j}" value={quoteattr(words)} style="{text_style}" vertex="1" parent="1">'
                     f'<mxGeometry x="{MARGIN + 38}" y="{yy - 2}" width="600" height="20" as="geometry"/></mxCell>')
        svg.append(f'<rect x="{MARGIN}" y="{yy}" width="28" height="16" fill="#ffffff" stroke="{colour}" stroke-width="2"/>'
                   f'<text x="{MARGIN + 38}" y="{yy + 13}">{escape(words)}</text>')
    yy = y + 26 * len(LEGEND)
    words = "an arrow: what a box hands to the next, written beside it"
    cells.append(f'<mxCell id="legend_arrow" value={quoteattr(words)} style="{text_style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{MARGIN + 38}" y="{yy - 2}" width="600" height="20" as="geometry"/></mxCell>')
    svg.append(f'<line x1="{MARGIN}" y1="{yy + 8}" x2="{MARGIN + 19}" y2="{yy + 8}" stroke="#000000"/>'
               f'<polygon points="{MARGIN + 28},{yy + 8} {MARGIN + 19},{yy + 4} {MARGIN + 19},{yy + 12}" fill="#000000"/>'
               f'<text x="{MARGIN + 38}" y="{yy + 13}">{escape(words)}</text>')
    width = 2 * MARGIN + len(PANELS) * PANEL_W + (len(PANELS) - 1) * GAP
    height = yy + 20 + MARGIN
    model = ('<mxfile host="make_designs.py"><diagram id="designs" name="Page-1">'
             f'<mxGraphModel dx="{width}" dy="{height}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
             f'arrows="1" fold="1" page="0" pageScale="1" pageWidth="{width}" pageHeight="{height}" '
             'background="#ffffff" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
             + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')
    open(out_path, "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}px" height="{height}px" '
        f'viewBox="0 0 {width} {height}" style="background-color: rgb(255, 255, 255);" content={quoteattr(model)}>'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
        '<g font-family="Helvetica, Arial, sans-serif" font-size="12" fill="#000000">' + "".join(svg) + '</g></svg>\n')


if __name__ == "__main__":
    main(*sys.argv[1:])
