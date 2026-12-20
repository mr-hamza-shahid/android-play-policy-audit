"""
artifact.py - read a built .apk or .aab without Android SDK tools.

Gives the scanner the *real* release manifest (with everything libraries merged in),
the native libraries and the DEX size. Standard library only; never runs anything.

  APK: binary XML manifest (AXML) at AndroidManifest.xml, libs at lib/<abi>/*.so
  AAB: protobuf XML manifest at base/manifest/AndroidManifest.xml, libs at <module>/lib/<abi>/*.so
"""

import struct
import xml.etree.ElementTree as ET
import zipfile

ANDROID_URI = "http://schemas.android.com/apk/res/android"

# android:foregroundServiceType flag values (compiled manifests store an int)
FGS_FLAGS = {
    0x1: "dataSync", 0x2: "mediaPlayback", 0x4: "phoneCall", 0x8: "location", 0x10: "connectedDevice",
    0x20: "mediaProjection", 0x40: "camera", 0x80: "microphone", 0x100: "health", 0x200: "remoteMessaging",
    0x400: "systemExempted", 0x800: "shortService", 0x2000: "mediaProcessing", 0x40000000: "specialUse",
}


def _fgs_names(value):
    try:
        n = int(value, 0)
    except (TypeError, ValueError):
        return value
    names = [name for bit, name in sorted(FGS_FLAGS.items()) if n & bit]
    return "|".join(names) or value


# ----------------------------------------------------------------------------- APK (AXML)

def _string_pool(data, pos):
    _, hsize, _, count, _, flags, strings_start, _ = struct.unpack_from("<HHIIIIII", data, pos)
    utf8 = bool(flags & 0x100)
    offsets = struct.unpack_from("<%dI" % count, data, pos + hsize)
    base = pos + strings_start
    out = []
    for off in offsets:
        p = base + off
        if utf8:
            n = data[p]; p += 2 if n & 0x80 else 1           # utf-16 length, skipped
            n = data[p]
            if n & 0x80:
                n = ((n & 0x7F) << 8) | data[p + 1]; p += 2
            else:
                p += 1
            out.append(data[p:p + n].decode("utf-8", "replace"))
        else:
            n = struct.unpack_from("<H", data, p)[0]; p += 2
            if n & 0x8000:
                n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", data, p)[0]; p += 2
            out.append(data[p:p + n * 2].decode("utf-16-le", "replace"))
    return out


def axml_to_element(data):
    """Decode Android binary XML into an ElementTree element (attributes keep their
    {namespace}name keys, like a parsed source manifest)."""
    if len(data) < 8 or struct.unpack_from("<H", data, 0)[0] != 0x0003:
        raise ValueError("not a binary XML file")
    strings, stack, root = [], [], None
    pos = 8
    while pos + 8 <= len(data):
        ctype, hsize, csize = struct.unpack_from("<HHI", data, pos)
        if csize < 8:
            break
        if ctype == 0x0001:
            strings = _string_pool(data, pos)
        elif ctype == 0x0102:
            _ns, name, attr_start, attr_size, attr_count = struct.unpack_from("<iiHHH", data, pos + 16)
            attrs = {}
            apos = pos + 16 + attr_start
            for i in range(attr_count):
                a_ns, a_name, a_raw, _sz, _r, v_type, v_data = struct.unpack_from("<iiiHBBI", data, apos + i * attr_size)
                key = strings[a_name] if 0 <= a_name < len(strings) else ""
                if 0 <= a_ns < len(strings) and strings[a_ns]:
                    key = "{%s}%s" % (strings[a_ns], key)
                if v_type == 0x03 and v_data < len(strings):
                    val = strings[v_data]
                elif 0 <= a_raw < len(strings):
                    val = strings[a_raw]
                elif v_type == 0x12:
                    val = "true" if v_data else "false"
                elif v_type == 0x10:
                    val = str(struct.unpack("<i", struct.pack("<I", v_data))[0])
                elif v_type == 0x11:
                    val = hex(v_data)
                elif v_type == 0x01:
                    val = "@0x%08x" % v_data
                else:
                    val = str(v_data)
                if key.endswith("foregroundServiceType"):
                    val = _fgs_names(val)
                attrs[key] = val
            el = ET.Element(strings[name] if 0 <= name < len(strings) else "?", attrs)
            if stack:
                stack[-1].append(el)
            elif root is None:
                root = el
            stack.append(el)
        elif ctype == 0x0103:
            if stack:
                stack.pop()
        pos += csize
    if root is None:
        raise ValueError("no elements in binary XML")
    return root


# ----------------------------------------------------------------------------- AAB (protobuf XML)

def _varint(buf, pos):
    result = shift = 0
    while True:
        b = buf[pos]; pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7


def _fields(buf):
    """Yield (field_number, wire_type, value) for one protobuf message."""
    pos = 0
    while pos < len(buf):
        key, pos = _varint(buf, pos)
        num, wt = key >> 3, key & 7
        if wt == 0:
            val, pos = _varint(buf, pos)
        elif wt == 2:
            n, pos = _varint(buf, pos)
            val = buf[pos:pos + n]; pos += n
        elif wt == 5:
            val = struct.unpack_from("<I", buf, pos)[0]; pos += 4
        elif wt == 1:
            val = struct.unpack_from("<Q", buf, pos)[0]; pos += 8
        else:
            raise ValueError("unsupported wire type %d" % wt)
        yield num, wt, val


def _prim_value(item):
    # aapt2 Item -> Primitive (field 7)
    for num, wt, val in _fields(item):
        if num == 7 and wt == 2:
            for pn, pwt, pval in _fields(val):
                if pn == 6:   # int_decimal_value (int32)
                    return str(pval - (1 << 64) if pval >= 1 << 63 else pval)
                if pn == 7:   # int_hexadecimal_value
                    return hex(pval)
                if pn == 8:   # boolean_value
                    return "true" if pval else "false"
        if num in (2, 3) and wt == 2:   # String / RawString -> field 1 value
            for sn, swt, sval in _fields(val):
                if sn == 1 and swt == 2:
                    return sval.decode("utf-8", "replace")
        if num == 1 and wt == 2:   # Reference
            for rn, rwt, rval in _fields(val):
                if rn == 3 and rwt == 2:
                    return "@" + rval.decode("utf-8", "replace")
    return ""


def _pb_element(buf):
    name, uri, attrs, children = "", "", {}, []
    for num, wt, val in _fields(buf):
        if num == 2 and wt == 2:
            uri = val.decode("utf-8", "replace")
        elif num == 3 and wt == 2:
            name = val.decode("utf-8", "replace")
        elif num == 4 and wt == 2:
            a_uri = a_name = a_val = ""
            item = None
            for an, awt, aval in _fields(val):
                if an == 1 and awt == 2:
                    a_uri = aval.decode("utf-8", "replace")
                elif an == 2 and awt == 2:
                    a_name = aval.decode("utf-8", "replace")
                elif an == 3 and awt == 2:
                    a_val = aval.decode("utf-8", "replace")
                elif an == 6 and awt == 2:
                    item = aval
            if not a_val and item is not None:
                a_val = _prim_value(item)
            key = "{%s}%s" % (a_uri, a_name) if a_uri else a_name
            if a_name == "foregroundServiceType":
                a_val = _fgs_names(a_val)
            attrs[key] = a_val
        elif num == 5 and wt == 2:
            children.append(val)
    el = ET.Element(name, attrs)
    for child in children:
        for cn, cwt, cval in _fields(child):
            if cn == 1 and cwt == 2:
                el.append(_pb_element(cval))
    return el


def pbxml_to_element(data):
    for num, wt, val in _fields(data):
        if num == 1 and wt == 2:
            return _pb_element(val)
    raise ValueError("no element in protobuf XML")


# ----------------------------------------------------------------------------- whole artifact

def elf_min_load_align_bytes(data):
    """Smallest p_align of PT_LOAD segments in an ELF file, or None."""
    if len(data) < 64 or data[:4] != b"\x7fELF":
        return None
    is64 = data[4] == 2
    end = "<" if data[5] == 1 else ">"
    try:
        if is64:
            phoff = struct.unpack_from(end + "Q", data, 0x20)[0]
            phentsize, phnum = struct.unpack_from(end + "HH", data, 0x36)
        else:
            phoff = struct.unpack_from(end + "I", data, 0x1C)[0]
            phentsize, phnum = struct.unpack_from(end + "HH", data, 0x2A)
        aligns = []
        for i in range(phnum):
            off = phoff + i * phentsize
            if struct.unpack_from(end + "I", data, off)[0] != 1:
                continue
            aligns.append(struct.unpack_from(end + ("Q" if is64 else "I"), data, off + (0x30 if is64 else 0x1C))[0])
        return min(aligns) if aligns else None
    except struct.error:
        return None


def read_artifact(path):
    """Return a dict: kind, manifest (Element or None), manifest_error, libs [(entry, abi, align, size)],
    abis, dex_bytes, size_bytes, versions {library: version} from META-INF/*.version."""
    out = {"path": path, "kind": "aab" if path.lower().endswith(".aab") else "apk", "manifest": None,
           "manifest_error": None, "libs": [], "abis": set(), "dex_bytes": 0, "versions": {}}
    import os
    out["size_bytes"] = os.path.getsize(path)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        try:
            if out["kind"] == "apk":
                out["manifest"] = axml_to_element(z.read("AndroidManifest.xml"))
            else:
                out["manifest"] = pbxml_to_element(z.read("base/manifest/AndroidManifest.xml"))
        except (KeyError, ValueError, IndexError, struct.error) as e:
            out["manifest_error"] = str(e) or e.__class__.__name__
        for info in z.infolist():
            n = info.filename
            parts = n.split("/")
            if n.endswith(".so") and "lib" in parts:
                i = parts.index("lib")
                abi = parts[i + 1] if i + 1 < len(parts) else "?"
                out["abis"].add(abi)
                head = z.read(n)[:65536] if info.file_size else b""
                out["libs"].append((n, abi, elf_min_load_align_bytes(head), info.file_size))
            elif n.endswith(".dex"):
                out["dex_bytes"] += info.file_size
            elif n.startswith(("META-INF/", "base/root/META-INF/")) and n.endswith(".version") and info.file_size < 200:
                lib = n.rsplit("/", 1)[-1][:-8]
                out["versions"][lib] = z.read(n).decode("utf-8", "replace").strip()
    out["abis"] = sorted(out["abis"])
    return out
