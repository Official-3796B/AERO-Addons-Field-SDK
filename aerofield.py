"""AERO Addons Field SDK. Offline JSON validation, deterministic packing and SVG preview.

Python 3.9+, standard library only. Import as a module or run as a script.
No networking, source execution, archive extraction or external asset loading.
"""
import argparse
import html
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

MAX_BYTES = 2 * 1024 * 1024
MAX_ELEMENTS = 512
MAX_SEGMENTS = 1024
MAX_DYNAMIC = 64
EPS = 1e-6
IDENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}\Z")
COLOR = re.compile(r"#[0-9A-Fa-f]{6}\Z")
ROOT = {
    "schema_version", "name", "season", "width", "height",
    "source", "approximation", "elements", "segments",
}
BOX = {
    "id", "kind", "x", "y", "width", "length", "rotation",
    "z_min", "z_max", "solid", "sensor_visible",
}
SEGMENT = {
    "x1", "y1", "x2", "y2", "kind", "solid",
    "sensor_visible", "z_min", "z_max",
}


class FieldError(ValueError):
    """Invalid/malformed field data. Message points to the failing property."""


def require(ok: bool, where: str, message: str) -> None:
    if not ok:
        raise FieldError(f"{where}: {message}")


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "JSON", "duplicate property")
        result[key] = value
    return result


def _reject_constant(_):
    raise FieldError("JSON: NaN and infinity are forbidden")


def decode(data: bytes) -> dict:
    require(isinstance(data, bytes) and 0 < len(data) <= MAX_BYTES,
            "JSON", "expected 1 byte–2 MiB of JSON data")
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_pairs,
                         parse_constant=_reject_constant)
    except FieldError:
        raise
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise FieldError("JSON: invalid UTF-8 or malformed JSON") from None
    return validate(obj)


def load(path) -> dict:
    p = Path(path)
    require(p.is_file() and not p.is_symlink(), "input", "expected a regular file")
    with p.open("rb") as f:
        return decode(f.read(MAX_BYTES + 1))


def _object(value, required, optional, where):
    require(isinstance(value, dict), where, "expected an object")
    missing = required - value.keys()
    unknown = value.keys() - required - optional
    # Don't echo an arbitrary unknown input or control sequence.
    require(not missing, where, f"missing required properties: {', '.join(sorted(missing))}")
    require(not unknown, where, "unexpected property")


def _number(value, lo, hi, where, *, strict_lo=False):
    require(type(value) in (int, float), where, "expected a finite number")
    # Check bounds before float conversion (large Python integers may overflow).
    require((lo < value if strict_lo else lo <= value) and value <= hi,
            where, f"expected {'>' if strict_lo else '>='} {lo} and <= {hi}")
    require(math.isfinite(value), where, "expected a finite number")
    return float(value)


def _text(value, maxlen, where):
    require(isinstance(value, str) and 1 <= len(value) <= maxlen and value == value.strip()
            and value.isprintable(), where,
            f"expected 1–{maxlen} printable characters, no surrounding whitespace")


def _ident(value, where):
    require(isinstance(value, str) and IDENT.fullmatch(value) is not None,
            where, "expected a 1–64 character ASCII identifier [A-Za-z0-9_.-]")


def _boolean(value, where):
    require(type(value) is bool, where, "expected true or false")


def _common(obj, where):
    _ident(obj["kind"], where + ".kind")
    require(obj["kind"].casefold() != "perimeter", where + ".kind", "perimeter is reserved for automatic walls")
    _boolean(obj["solid"], where + ".solid")
    _boolean(obj["sensor_visible"], where + ".sensor_visible")
    z0 = _number(obj["z_min"], 0, 144, where + ".z_min")
    _number(obj["z_max"], z0, 144, where + ".z_max")
    if "color" in obj:
        require(isinstance(obj["color"], str) and COLOR.fullmatch(obj["color"]) is not None,
                where + ".color", "expected #RRGGBB")


def _model(box, where):
    if "physics" in box:
        p = box["physics"]
        prefix = where + ".physics"
        _object(p, {"body", "mass_lb", "friction", "restitution"}, set(), prefix)
        require(p["body"] in ("static", "dynamic"), prefix + ".body", "expected static or dynamic")
        require(p["body"] != "dynamic" or box["solid"], prefix + ".body", "a dynamic element must be solid")
        _number(p["mass_lb"], 0, 10_000, prefix + ".mass_lb", strict_lo=True)
        for key in ("friction", "restitution"):
            _number(p[key], 0, 1, prefix + "." + key)
    if "appearance" in box:
        a = box["appearance"]
        prefix = where + ".appearance"
        _object(a, {"shape"}, {"accent_color"}, prefix)
        require(a["shape"] in ("box", "pin", "cup", "goal", "roller"),
                prefix + ".shape", "expected box, pin, cup, goal or roller")
        if "accent_color" in a:
            c = a["accent_color"]
            require(isinstance(c, str) and COLOR.fullmatch(c) is not None,
                    prefix + ".accent_color", "expected #RRGGBB")


def corners(box):
    """Rectangle corners in clockwise local order; rotation clockwise from +Y.

    At rotation 0, local width runs along field +X, length along +Y.
    """
    a = math.radians(box["rotation"])
    c, s = math.cos(a), math.sin(a)
    w, l = box["width"] / 2, box["length"] / 2
    return [(box["x"] + u*c + v*s, box["y"] - u*s + v*c)
            for u, v in ((-w, -l), (-w, l), (w, l), (w, -l))]


def validate(field: Any) -> dict:
    """Validate and return the input object (never invoke or load its contents)."""
    _object(field, ROOT, {"metadata"}, "field")
    require(type(field["schema_version"]) is int and field["schema_version"] == 1,
            "field.schema_version", "expected 1")
    for key, length in (("name", 128), ("season", 64), ("source", 512)):
        _text(field[key], length, f"field.{key}")
    _boolean(field["approximation"], "field.approximation")
    width = _number(field["width"], 1, 2000, "field.width", strict_lo=True)
    height = _number(field["height"], 1, 2000, "field.height", strict_lo=True)
    if "metadata" in field:
        metadata = field["metadata"]
        require(isinstance(metadata, dict) and len(metadata) <= 32,
                "field.metadata", "expected <=32 descriptive entries")
        for key, v in metadata.items():
            _ident(key, "field.metadata key")
            if isinstance(v, str):
                _text(v, 512, "field.metadata value")
            elif type(v) in (int, float):
                _number(v, -1e9, 1e9, "field.metadata value")
            else:
                require(type(v) is bool, "field.metadata", "values must be descriptive strings, finite numbers or booleans")
    for key, limit in (("elements", MAX_ELEMENTS), ("segments", MAX_SEGMENTS)):
        require(isinstance(field[key], list) and len(field[key]) <= limit,
                "field." + key, f"expected 0–{limit} entries")

    ids = set()
    dynamic_count = 0
    for i, b in enumerate(field["elements"]):
        where = f"field.elements[{i}]"
        _object(b, BOX, {"color", "appearance", "physics"}, where)
        _ident(b["id"], where + ".id")
        require(b["id"].casefold() not in ids, where + ".id", "duplicate ID (case-insensitive)")
        ids.add(b["id"].casefold())
        _common(b, where)
        _model(b, where)
        if b.get("physics", {}).get("body") == "dynamic":
            dynamic_count += 1
            require(dynamic_count <= MAX_DYNAMIC, where + ".physics", "maximum 64 dynamic elements per field")
        _number(b["x"], -width/2, width/2, where + ".x")
        _number(b["y"], -height/2, height/2, where + ".y")
        _number(b["width"], 0, 2000, where + ".width", strict_lo=True)
        _number(b["length"], 0, 2000, where + ".length", strict_lo=True)
        _number(b["rotation"], -360, 360, where + ".rotation")
        require(all(abs(x) <= width/2 + EPS and abs(y) <= height/2 + EPS for x, y in corners(b)),
                where, "rotated footprint extends outside the field")
    seen_segments = set()
    for i, s in enumerate(field["segments"]):
        where = f"field.segments[{i}]"
        _object(s, SEGMENT, {"color"}, where)
        _common(s, where)
        x1 = _number(s["x1"], -width/2, width/2, where + ".x1")
        x2 = _number(s["x2"], -width/2, width/2, where + ".x2")
        y1 = _number(s["y1"], -height/2, height/2, where + ".y1")
        y2 = _number(s["y2"], -height/2, height/2, where + ".y2")
        require(math.hypot(x2-x1, y2-y1) > EPS, where, "zero-length segment")
        require(not (abs(x1-x2) <= EPS and abs(abs(x1)-width/2) <= EPS
                     or abs(y1-y2) <= EPS and abs(abs(y1)-height/2) <= EPS),
                where, "do not duplicate the automatic field perimeter")
        edge = tuple(sorted(((round(x1, 6), round(y1, 6)), (round(x2, 6), round(y2, 6)))))
        # Distinct elevations are allowed for open supports and other stacked geometry.
        key = (edge, s["z_min"], s["z_max"])
        require(key not in seen_segments, where, "duplicate segment/elevation")
        seen_segments.add(key)
    return field


def pack(field: dict) -> bytes:
    """Serialize to deterministic, self-contained UTF-8 JSON with a terminal LF."""
    validate(field)
    try:
        raw = (json.dumps(field, indent=2, ensure_ascii=False, sort_keys=True,
                          allow_nan=False) + "\n").encode("utf-8")
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise FieldError("Field cannot be serialized as valid UTF-8 JSON.") from None
    require(len(raw) <= MAX_BYTES, "output", "packed JSON exceeds 2 MiB")
    return raw


def preview(field: dict) -> str:
    """Static SVG top-view generated from the validated geometry; never executes scripts."""
    validate(field)
    w, h = field["width"], field["height"]
    scale = 640 / max(w, h)
    margin = 52
    sw, sh = w*scale+margin*2, h*scale+margin*2+38
    def fmt(n): return f"{n:.5f}".rstrip("0").rstrip(".") or "0"
    def xy(x, y): return margin+(x+w/2)*scale, margin+24+(h/2-y)*scale
    def pts(points): return " ".join(f"{fmt(x)},{fmt(y)}" for x, y in (xy(a,b) for a,b in points))
    def title(s): return html.escape(s)
    left, top = xy(-w/2,h/2)
    center_x, center_y = xy(0,0)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(sw)}" height="{fmt(sh)}" viewBox="0 0 {fmt(sw)} {fmt(sh)}">',
        '<rect width="100%" height="100%" fill="#10151e"/>',
        f'<text x="{margin}" y="30" fill="#e7f2fc" font-size="18" font-family="sans-serif">{title(field["name"])}</text>',
        f'<rect x="{fmt(left)}" y="{fmt(top)}" width="{fmt(w*scale)}" height="{fmt(h*scale)}" fill="#293240" stroke="#cad4e0" stroke-width="2"/>',
        f'<path d="M{fmt(center_x-8)} {fmt(center_y)}h16m-8-8v16" stroke="#90a4b8" fill="none"/>',
    ]
    # Guide grid: 24 inches when suitable; adaptive spacing limits display clutter.
    pitch = field.get("metadata", {}).get("tile_pitch_in")
    step = pitch if type(pitch) in (int, float) and 0.25 <= pitch <= 2000 else 24
    while max(w, h) / step > 24: step *= 2
    for n in range(math.ceil(-w/2/step), math.floor(w/2/step)+1):
        a,b=xy(n*step,-h/2); c,d=xy(n*step,h/2)
        out.append(f'<path d="M{fmt(a)} {fmt(b)}L{fmt(c)} {fmt(d)}" stroke="#91a1b2" opacity=".16" fill="none"/>')
    for n in range(math.ceil(-h/2/step), math.floor(h/2/step)+1):
        a,b=xy(-w/2,n*step); c,d=xy(w/2,n*step)
        out.append(f'<path d="M{fmt(a)} {fmt(b)}L{fmt(c)} {fmt(d)}" stroke="#91a1b2" opacity=".16" fill="none"/>')
    def paint(g):
        return g.get("color", "#b9d7ed" if g["solid"] else "#739a70")
    for b in field["elements"]:
        color=paint(b)
        dash=' stroke-dasharray="4 3"' if not b["sensor_visible"] else ""
        opacity=".72" if b["solid"] else ".20"
        out.append(f'<polygon points="{pts(corners(b))}" fill="{color}" fill-opacity="{opacity}" stroke="{color}" stroke-width="1.2"{dash}><title>{title(b["id"])} ({title(b["kind"])})</title></polygon>')
        # The dashed/solid collision envelope remains visible around the artwork.
        if "appearance" in b:
            art = b["appearance"]
            accent = art.get("accent_color", "#DCEAF4")
            x, y = xy(b["x"], b["y"])
            ww, hh = b["width"]*scale, b["length"]*scale
            out.append(f'<g transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(b["rotation"])}) scale({fmt(ww)} {fmt(hh)})" fill="{color}" stroke="{accent}" stroke-width=".055">')
            shapes = {
                "box": '<rect x="-.41" y="-.41" width=".82" height=".82" rx=".07"/><path d="M-.32 -.3H.28" fill="none"/>',
                "pin": '<ellipse rx=".44" ry=".46"/><ellipse rx=".22" ry=".24" fill="none"/>',
                "cup": '<ellipse rx=".46" ry=".46"/><ellipse rx=".35" ry=".35" fill="#293240"/><ellipse rx=".18" ry=".18" fill="none"/>',
                "goal": '<path d="M-.43 .42V-.42H.43V.42H.30V-.27H-.30V.42Z"/>',
                "roller": '<rect x="-.42" y="-.34" width=".84" height=".68" rx=".16"/><path d="M-.26 -.23V.23M0 -.23V.23M.26 -.23V.23" fill="none"/>',
            }
            if art["shape"] == "pin" and b["length"] > 1.4 * b["width"]:
                # A lying two-tone piece: +local Y points up in the zero-angle SVG.
                shapes["pin"] = (f'<rect x="-.38" y="-.45" width=".76" height=".9" rx=".18"/>'
                                 f'<path d="M-.38 0V-.27Q-.38 -.45 -.2 -.45H.2Q.38 -.45 .38 -.27V0Z" fill="{accent}"/>')
            out.append(shapes[art["shape"]] + "</g>")
    for s in field["segments"]:
        a,b=xy(s["x1"],s["y1"]); c,d=xy(s["x2"],s["y2"]); color=paint(s)
        dash=' stroke-dasharray="5 4"' if not s["sensor_visible"] else ""
        out.append(f'<path d="M{fmt(a)} {fmt(b)}L{fmt(c)} {fmt(d)}" stroke="{color}" stroke-width="{2.5 if s["solid"] else 1.3}"{dash}><title>{title(s["kind"])}</title></path>')
    out.extend([
        f'<text x="{fmt(margin)}" y="{fmt(sh-35)}" fill="#d7e1ed" font-size="13" font-family="sans-serif">{fmt(w)} × {fmt(h)} in | +X right, +Y up | dashed = sensor-invisible</text>',
        f'<text x="{fmt(margin)}" y="{fmt(sh-15)}" font-size="12" fill="#91a4b6" font-family="sans-serif">{"Approximation; verify measurements before use." if field["approximation"] else "Author-supplied geometry; measured simulation input."}</text>',
        '</svg>',
    ])
    return "\n".join(out)+"\n"


def _write(path, data, force=False):
    p=Path(path)
    # Never overwrite an existing path/symlink by default.
    if not force:
        with p.open("xb") as f:
            f.write(data)
    else:
        require(not p.is_symlink() and (not p.exists() or p.is_file()),
                "output", "will only replace a regular file")
        with p.open("wb") as f:
            f.write(data)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sp=p.add_subparsers(dest="cmd",required=True)
    v=sp.add_parser("validate",help="check one field JSON");v.add_argument("source")
    for cmd,help_text in (("pack","validate and serialize a .aerofield.json package"),
                           ("preview","generate a static SVG top-view")):
        s=sp.add_parser(cmd,help=help_text);s.add_argument("source");s.add_argument("output")
        s.add_argument("--force",action="store_true",help="replace an existing regular output file")
    a=p.parse_args(argv)
    try:
        field=load(a.source)
        if a.cmd=="validate":
            print(f"Valid schema 1 field: {len(field['elements'])} elements, {len(field['segments'])} segments.")
        elif a.cmd=="pack":
            require(a.output.endswith(".aerofield.json"),"output","filename must end in .aerofield.json")
            _write(a.output,pack(field),a.force)
            print("Field package written.")
        else:
            require(a.output.endswith(".svg"),"output","filename must end in .svg")
            _write(a.output,preview(field).encode("utf-8"),a.force)
            print("Field preview written.")
        return 0
    except (FieldError,OSError) as e:
        print("Error:", e, file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
