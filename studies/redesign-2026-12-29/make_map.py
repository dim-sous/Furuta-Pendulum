"""Writes a Draw.io drawing (.drawio.svg) of the pendulum's files and their "uses" arrows, one panel per map.

Usage: python make_map.py panels.json out.drawio.svg
panels.json: a list of {"label": str, "files": [names], "arrows": [[user, used], ...]}.
A file sits one row above the highest file it uses. The arrows into model and into config are written on
their bars in words, never drawn. Colours tell the arrows' sources apart (Okabe and Ito, 2008).
"""
import json
import sys
from xml.sax.saxutils import quoteattr, escape

W, H = 110, 40                                    # a file's box, px
X = dict(tune=55, bench=400, sysid=745, control=80, ocp=240, run=400, estimator=560, viz=720)   # box centres
Y = dict(tune=40, bench=40, sysid=40, control=180, ocp=300, run=300, estimator=300, viz=300)    # box tops
RAIL = dict(tune=(105, -25), bench=(125, 0), sysid=(145, 25))   # a top file's rail: its y, and its slot's x offset
COLOUR = dict(tune="#D55E00", bench="#000000", sysid="#0072B2", control="#009E73")
BAR = dict(model=400, config=480)                 # bar tops
PANEL_W, PANEL_H, GAP, MARGIN = 800, 560, 80, 20


def route(user, used):
    """The corner points of the arrow from file `user` to file `used`, in the panel's coordinates."""
    if user in RAIL:
        y, dx = RAIL[user]
        xs, xt = X[user], X[used] + dx
        points = [(xs, Y[user] + H), (xs, y), (xt, y), (xt, Y[used])]
        return [points[0], points[-1]] if xs == xt else points
    return [(X[user] + 25, Y[user] + H), (X[used] - 27.5, Y[used])]


def bar_text(name, files, arrows):
    users = sorted(a for a, b in arrows if b == name)
    above = [f for f in files if f != name and not (name == "model" and f == "config")]
    missing = sorted(set(above) - set(users))
    if not users:
        return name
    if not missing:
        return f"{name}: used by every file above"
    if len(missing) <= 2:
        return f"{name}: used by every file above except {' and '.join(missing)}"
    return f"{name}: used by {', '.join(users)}"


def panel(k, spec):
    """The Draw.io cells and the SVG elements of panel number k."""
    global X, Y, RAIL, COLOUR, BAR
    X, Y, BAR = spec.get("x", X), spec.get("y", Y), spec.get("bar", BAR)
    RAIL = {name: tuple(rail) for name, rail in spec.get("rail", RAIL).items()}
    COLOUR = spec.get("colour", COLOUR)
    x0, y0 = MARGIN + k * (PANEL_W + GAP), MARGIN
    files, arrows = spec["files"], [tuple(a) for a in spec["arrows"]]
    cells, svg = [], []

    def box(name, x, y, w, text, colour):
        cells.append(f'<mxCell id="p{k}_{name}" value={quoteattr(text)} style="rounded=0;whiteSpace=wrap;html=1;'
                     f'fillColor=#ffffff;strokeColor={colour};fontColor=#000000;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{H}" as="geometry"/></mxCell>')
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{H}" fill="#ffffff" stroke="{colour}"/>'
                   f'<text x="{x + w / 2}" y="{y + H / 2 + 4}" text-anchor="middle">{escape(text)}</text>')

    cells.append(f'<mxCell id="p{k}_label" value={quoteattr(spec["label"])} style="text;html=1;align=left;'
                 f'verticalAlign=middle;strokeColor=none;fillColor=none;fontColor=#000000;" vertex="1" parent="1">'
                 f'<mxGeometry x="{x0}" y="{y0}" width="{PANEL_W}" height="20" as="geometry"/></mxCell>')
    svg.append(f'<text x="{x0}" y="{y0 + 14}">{escape(spec["label"])}</text>')
    for name in files:
        if name in BAR:
            box(name, x0, y0 + BAR[name], PANEL_W, bar_text(name, files, arrows), "#000000")
        else:
            box(name, x0 + X[name] - W / 2, y0 + Y[name], W, name, COLOUR.get(name, "#000000"))
    for user, used in arrows:
        if used in BAR:
            continue
        colour = COLOUR[user]
        points = [(x0 + x, y0 + y) for x, y in route(user, used)]
        (xa, ya), (xb, yb) = points[0], points[-1]
        exit_x = (xa - (x0 + X[user] - W / 2)) / W
        entry_x = (xb - (x0 + X[used] - W / 2)) / W
        way = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in points[1:-1])
        way = f'<Array as="points">{way}</Array>' if way else ""
        cells.append(f'<mxCell id="p{k}_{user}_{used}" style="endArrow=block;endFill=1;html=1;rounded=0;'
                     f'strokeColor={colour};exitX={exit_x:.4f};exitY=1;exitDx=0;exitDy=0;entryX={entry_x:.4f};'
                     f'entryY=0;entryDx=0;entryDy=0;" edge="1" parent="1" source="p{k}_{user}" target="p{k}_{used}">'
                     f'<mxGeometry relative="1" as="geometry">{way}</mxGeometry></mxCell>')
        # the arrowhead is a triangle along the last segment, its tip on the box
        (xp, yp) = points[-2]
        length = ((xb - xp) ** 2 + (yb - yp) ** 2) ** 0.5
        ux, uy = (xb - xp) / length, (yb - yp) / length
        base = (xb - 9 * ux, yb - 9 * uy)
        head = [(xb, yb), (base[0] - 4 * uy, base[1] + 4 * ux), (base[0] + 4 * uy, base[1] - 4 * ux)]
        line = points[:-1] + [base]
        svg.append(f'<polyline fill="none" stroke="{colour}" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in line)}"/>'
                   f'<polygon fill="{colour}" stroke="{colour}" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in head)}"/>')
    return cells, svg


def main(spec_path, out_path):
    specs = json.load(open(spec_path))
    cells, svg = [], []
    for k, spec in enumerate(specs):
        c, s = panel(k, spec)
        cells += c
        svg += s
    width = 2 * MARGIN + len(specs) * PANEL_W + (len(specs) - 1) * GAP
    height = 2 * MARGIN + PANEL_H
    model = ('<mxfile host="make_target.py"><diagram id="map" name="Page-1">'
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
