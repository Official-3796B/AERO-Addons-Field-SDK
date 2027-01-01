"""AERO Addons Field SDK. Offline JSON validation, deterministic packing and SVG preview.

Python 3.9+, standard library only. Import as a module or run as a script.
No networking, source execution, archive extraction or external asset loading.
"""
import argparse
import base64
import binascii
import html
import json
import math
from pathlib import Path
import re
import sys
import struct
import zlib
from typing import Any

MAX_BYTES = 2 * 1024 * 1024
MAX_ELEMENTS = 512
MAX_SEGMENTS = 1024
MAX_DYNAMIC = 64
MAX_HITBOXES = 512
MAX_ART_BYTES = 768 * 1024
MAX_ART_DIM = 2048
MAX_ART_ASSETS = 32
MAX_ART_PIXELS = 16_777_216
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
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


def _png(raw, where):
    """Bounded PNG signature, header and chunk validation without raster execution."""
    require(33 <= len(raw) <= MAX_ART_BYTES and raw[:8] == PNG_SIGNATURE,
            where, "expected a PNG of at most 768 KiB")
    require(raw[8:16] == b"\x00\x00\x00\x0dIHDR", where, "missing PNG IHDR")
    w, h, depth, color, compression, filter_m, interlace = struct.unpack(">IIBBBBB", raw[16:29])
    require(1 <= w <= MAX_ART_DIM and 1 <= h <= MAX_ART_DIM,
            where, "PNG dimensions must be 1–2048 pixels on each axis")
    depths = {0: (1,2,4,8,16), 2: (8,16), 3: (1,2,4,8), 4:(8,16), 6:(8,16)}
    require(depth in depths.get(color, ()) and compression == filter_m == 0 and interlace in (0,1),
            where, "invalid PNG header")
    i = 8
    idat = False
    in_idat = finished_idat = False
    while i + 12 <= len(raw):
        n = int.from_bytes(raw[i:i+4], "big")
        end = i + 12 + n
        require(end <= len(raw), where, "truncated PNG chunk")
        kind = raw[i+4:i+8]
        require(all(65 <= x <= 90 or 97 <= x <= 122 for x in kind),
                where, "invalid PNG chunk name")
        require(kind != b"IHDR" or i == 8, where, "duplicate PNG header")
        require(kind in (b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"sRGB", b"gAMA", b"cHRM", b"pHYs"),
                where, "unsupported PNG chunk; export a non-animated, metadata-free PNG")
        chunk_sizes = {b"tRNS": (1,256), b"sRGB": (1,1), b"gAMA": (4,4),
                       b"cHRM": (32,32), b"pHYs": (9,9)}
        if kind in chunk_sizes:
            lo, hi = chunk_sizes[kind]
            require(lo <= n <= hi, where, "invalid PNG ancillary chunk size")
        if kind == b"PLTE":
            require(3 <= n <= 768 and n % 3 == 0, where, "invalid PNG palette size")
        crc = int.from_bytes(raw[end-4:end], "big")
        require(zlib.crc32(raw[i+4:end-4]) == crc, where, "invalid PNG chunk checksum")
        if kind == b"IDAT":
            require(not finished_idat, where, "noncontiguous PNG image data")
            in_idat = True
            idat = idat or bool(n)
        elif in_idat:
            finished_idat = True
        if kind == b"IEND":
            require(n == 0 and end == len(raw) and idat, where, "invalid PNG ending")
            return w, h
        i = end
    require(False, where, "missing PNG ending")


def _artwork(art, where):
    _object(art, {"png_base64"}, {"opacity"}, where)
    data = art["png_base64"]
    require(isinstance(data, str) and 44 <= len(data) <= (MAX_ART_BYTES+2)//3*4,
            where + ".png_base64", "expected canonical PNG base64 within 768 KiB decoded")
    try:
        raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error):
        raise FieldError(where + ".png_base64: invalid base64") from None
    require(base64.b64encode(raw).decode("ascii") == data, where + ".png_base64", "noncanonical base64")
    dims = _png(raw, where + ".png_base64")
    if "opacity" in art:
        _number(art["opacity"], 0, 1, where + ".opacity")
    return dims[0]*dims[1]


def artwork_from_png(path, opacity=None):
    """Create a value suitable for the field or an element, without fetching any asset."""
    p = Path(path)
    require(p.is_file() and not p.is_symlink(), "image", "expected a regular PNG file")
    with p.open("rb") as f:
        raw = f.read(MAX_ART_BYTES+1)
    _png(raw, "image")
    result = {"png_base64": base64.b64encode(raw).decode("ascii")}
    if opacity is not None:
        _number(opacity, 0, 1, "image.opacity")
        result["opacity"] = opacity
    return result


def world_hitbox(parent, child):
    """Convert static hitbox-local center and heading into field coordinates."""
    a = math.radians(parent["rotation"])
    c, s = math.cos(a), math.sin(a)
    x, y = child["x"], child["y"]
    return dict(child, x=parent["x"] + x*c + y*s, y=parent["y"] - x*s + y*c,
                rotation=(parent["rotation"] + child["rotation"]) % 360)


def _hitboxes(parent, where):
    boxes = parent["hitboxes"]
    require(parent["solid"] or parent["sensor_visible"], where, "hitboxes require at least one active simulation flag")
    require(parent.get("physics", {}).get("body") != "dynamic", where,
            "dynamic objects cannot use compound hitboxes")
    require(isinstance(boxes, list) and 1 <= len(boxes) <= 16, where,
            "expected 1–16 local rectangles")
    for i, b in enumerate(boxes):
        at = f"{where}[{i}]"
        _object(b, {"x", "y", "width", "length", "rotation"}, set(), at)
        _number(b["x"], -parent["width"]/2, parent["width"]/2, at+".x")
        _number(b["y"], -parent["length"]/2, parent["length"]/2, at+".y")
        _number(b["width"], 0, 2000, at+".width", strict_lo=True)
        _number(b["length"], 0, 2000, at+".length", strict_lo=True)
        _number(b["rotation"], -360, 360, at+".rotation")
        require(all(abs(x) <= parent["width"]/2 + EPS and abs(y) <= parent["length"]/2 + EPS
                    for x, y in corners(b)), at, "rotated hitbox extends outside the parent envelope")
    return len(boxes)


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
    _object(field, ROOT, {"metadata", "artwork"}, "field")
    art_count = art_pixels = 0
    if "artwork" in field:
        art_count = 1
        art_pixels = _artwork(field["artwork"], "field.artwork")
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
    hitbox_count = 0
    for i, b in enumerate(field["elements"]):
        where = f"field.elements[{i}]"
        _object(b, BOX, {"color", "appearance", "physics", "hitboxes", "artwork"}, where)
        if "artwork" in b:
            art_count += 1
            art_pixels += _artwork(b["artwork"], where+".artwork")
            require(art_count <= MAX_ART_ASSETS and art_pixels <= MAX_ART_PIXELS,
                    where+".artwork", "maximum 32 PNG assets and 16,777,216 aggregate pixels")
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
        if "hitboxes" in b:
            hitbox_count += _hitboxes(b, where+".hitboxes")
        elif b["solid"] or b["sensor_visible"]:
            hitbox_count += 1
        require(hitbox_count <= MAX_HITBOXES, where+".hitboxes", "maximum 512 active rectangles per field")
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
    # Direct calls must enforce the same aggregate size as file input and pack.
    try:
        size = len(json.dumps(field, indent=2, ensure_ascii=False, sort_keys=True,
                              allow_nan=False).encode("utf-8")) + 1
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise FieldError("field: invalid JSON data") from None
    require(size <= MAX_BYTES, "field", "packed JSON exceeds 2 MiB")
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
    if "artwork" in field:
        art = field["artwork"]
        out.append(f'<image href="data:image/png;base64,{art["png_base64"]}" x="{fmt(left)}" y="{fmt(top)}" width="{fmt(w*scale)}" height="{fmt(h*scale)}" preserveAspectRatio="none" opacity="{fmt(art.get("opacity", 1))}"/>')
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
        opacity="0" if "hitboxes" in b else ".72" if b["solid"] else ".20"
        out.append(f'<polygon points="{pts(corners(b))}" fill="{color}" fill-opacity="{opacity}" stroke="{color}" stroke-width="1.2"{dash}><title>{title(b["id"])} ({title(b["kind"])})</title></polygon>')
        # The dashed/solid collision envelope remains visible around the artwork.
        if "artwork" in b:
            art = b["artwork"]
            x, y = xy(b["x"], b["y"])
            ww, hh = b["width"]*scale, b["length"]*scale
            out.append(f'<g transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(b["rotation"])})"><image href="data:image/png;base64,{art["png_base64"]}" x="{fmt(-ww/2)}" y="{fmt(-hh/2)}" width="{fmt(ww)}" height="{fmt(hh)}" preserveAspectRatio="none" opacity="{fmt(art.get("opacity", 1))}"/></g>')
        elif "appearance" in b:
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
            if b["kind"] == "loader-target" and art["shape"] == "cup":
                shapes["cup"] = (f'<ellipse rx=".46" ry=".46"/><ellipse rx=".34" ry=".34" fill="{accent}"/>'
                                 '<ellipse rx=".17" ry=".17" fill="none"/>')
            if b["kind"] == "loader":
                shapes["box"] = '<path d="M-.44 .42V-.42H-.30V.28H.30V-.42H.44V.42Z"/><path d="M-.24 .35H.24" fill="none"/>'
            out.append(shapes[art["shape"]] + "</g>")
        if "artwork" in b or "hitboxes" in b:
            out.append(f'<polygon points="{pts(corners(b))}" fill="none" stroke="{color}" stroke-width="1.2"{dash}/>')
        for child in b.get("hitboxes", []):
            out.append(f'<polygon points="{pts(corners(world_hitbox(b,child)))}" fill="{color}" fill-opacity=".18" stroke="#f7bb69" stroke-width="1.2"{dash}><title>Hitbox: {title(b["id"])}</title></polygon>')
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
    e=sp.add_parser("embed-png",help="embed a local PNG as field or element artwork")
    e.add_argument("source");e.add_argument("image");e.add_argument("output")
    e.add_argument("--element",help="exact element ID; omit for whole-field background")
    e.add_argument("--opacity",type=float,default=None)
    e.add_argument("--force",action="store_true",help="replace an existing regular output file")
    a=p.parse_args(argv)
    try:
        field=load(a.source)
        if a.cmd=="validate":
            print(f"Valid schema 1 field: {len(field['elements'])} elements, {len(field['segments'])} segments.")
        elif a.cmd=="embed-png":
            require(a.output.endswith(".aerofield.json"),"output","filename must end in .aerofield.json")
            target = field
            if a.element is not None:
                target = next((b for b in field["elements"] if b["id"] == a.element), None)
                require(target is not None, "element", "unknown element ID")
            target["artwork"] = artwork_from_png(a.image, a.opacity)
            _write(a.output,pack(field),a.force)
            print("Field package with local PNG written.")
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
