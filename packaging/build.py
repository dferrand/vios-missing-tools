#!/usr/bin/env python3
"""Build the usr-only VIOS installp image with Python's standard library."""

import argparse
from pathlib import Path
import re
import struct

PRODUCT = "vios.missing.tools"
FILESET = f"{PRODUCT}.rte"
SOURCE = Path(__file__).resolve().parent.parent
TOOLS = ("lssea", "lsnpiv")
MAN_DIRECTORIES = (
    "/usr/share/man/man1",
    "/usr/ios/man/en_US/man1",
    "/usr/ios/man/EN_US/man1",
)


def align(data, boundary):
    return data + bytes(-len(data) % boundary)


def bff_header(record_type, fields=b"", count=1):
    # The checksum covers the header and pathname, with its own field zeroed.
    record = struct.pack("<BBHHH", 1 + len(fields) // 8, record_type, 0xEA6B, 0, count)
    record += fields
    checksum = sum(byte << (byte & 7) for byte in record) & 0xFFFF
    return record[:4] + struct.pack("<H", checksum) + record[6:]


def bff_file(path, data, permissions):
    mode = 0o100000 | permissions
    size = len(data)
    # Extended by-name record followed by a base AIX ACL. UID/GID 0 is root:system.
    fields = struct.pack("<14I", 0, mode, 0, 0, size, 0, 0, 0, 0, 0, 0, 0, size, 0)
    name = align(path.encode("ascii") + b"\0", 8)
    acl = struct.pack("<4I4H4I", 2, 2, 16, 0, 0, permissions >> 6,
                      (permissions >> 3) & 7, permissions & 7, 16, mode, 0, 0)
    return bff_header(11, fields + name) + acl + align(data, 8)


def bff_archive(entries):
    volume = struct.pack("<3I16s16s16sI", 0, 0, 0x7FFFFFFF,
                         b"by name", b"by name", b"root", 100)
    return align(bff_header(0, volume) + b"".join(entries) + bff_header(7), 1024)


def number(value, width):
    return f"{value:<{width}}".encode("ascii")


def ar_member(name, data, previous, following):
    header = b"".join(number(n, 20) for n in (len(data), following, previous))
    header += b"".join(number(n, 12) for n in (0, 0, 0, 644))
    return header + number(len(name), 4) + align(name, 2) + b"`\n" + align(data, 2)


def big_archive(members):
    # AIX big ar has a doubly linked member list and a separate name index.
    offsets = [128]
    for name, data in members:
        offsets.append(offsets[-1] + len(ar_member(name, data, 0, 0)))
    table_offset = offsets[-1]
    archive = b"<bigaf>\n" + b"".join(
        number(n, 20) for n in (table_offset, 0, 0, offsets[0], offsets[-2], 0)
    )
    for index, (name, data) in enumerate(members):
        previous = offsets[index - 1] if index else 0
        archive += ar_member(name, data, previous, offsets[index + 1])
    table = number(len(members), 20)
    table += b"".join(number(offset, 20) for offset in offsets[:-1])
    table += b"".join(name + b"\0" for name, _ in members)
    return archive + ar_member(b"", table, offsets[-2], 0)


def blocks(data):
    # Reserve whole 4 KiB blocks, reported in installp's 512-byte units.
    return ((len(data) + 4095) // 4096) * 8


def package(version):
    scripts = {tool: (SOURCE / tool).read_bytes() for tool in TOOLS}
    payload = {
        f"/usr/bin/{tool}": (data, 0o755)
        for tool, data in scripts.items()
    }
    for tool in TOOLS:
        page = f"{tool}.1"
        data = (SOURCE / "man" / page).read_bytes()
        for directory in MAN_DIRECTORIES:
            payload[f"{directory}/{page}"] = (data, 0o644)
    # installp uses sysck to create and track these links from the inventory.
    command_links = {f"/usr/bin/{tool}": f"/usr/ios/utils/{tool}" for tool in TOOLS}
    apply_list = "".join(f".{path}\n" for path in payload)
    inventory = "".join(
        f"{path}:\n"
        f"  type = FILE\n"
        f"  class = apply,inventory,{FILESET}\n"
        f"  owner = root\n"
        f"  group = system\n"
        f"  mode = {mode:o}\n"
        f"  size = {len(data)}\n"
        + (f"  symlinks = {command_links[path]}\n" if path in command_links else "")
        + "\n"
        for path, (data, mode) in payload.items()
    )
    space_by_directory = {}
    for path, (data, _) in payload.items():
        directory = path.rsplit("/", 1)[0]
        space_by_directory[directory] = space_by_directory.get(directory, 0) + blocks(data)
    disk_space = "".join(f"{directory} {size}\n"
                         for directory, size in space_by_directory.items())
    controls = {
        "al": apply_list,
        "copyright": "VIOS Missing Tools\n",
        "inventory": inventory,
        "size": disk_space,
    }
    members = [(f"{FILESET}.{suffix}".encode("ascii"), content.encode("ascii"))
               for suffix, content in controls.items()]
    control = big_archive(members)
    workspace = sum(blocks(data) for _, data in members)
    lpp_name = (
        f"4 R I {PRODUCT} {{\n"
        f"{FILESET} {version} 01 N U en_US Additional VIOS adapter reporting tools\n"
        f"[\n%\n{disk_space}INSTWORK {workspace} {blocks(control)}\n%\n%\n%\n%\n]\n}}\n"
    )
    entries = [
        bff_file("./lpp_name", lpp_name.encode("ascii"), 0o644),
        bff_file(f"./usr/lpp/{PRODUCT}/liblpp.a", control, 0o644),
    ]
    entries.extend(bff_file(f".{path}", data, mode)
                   for path, (data, mode) in payload.items())
    return bff_archive(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?", default="0.1.0.0")
    parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    args = parser.parse_args()
    component = r"(?:0|[1-9][0-9]{0,3})"
    if not re.fullmatch(rf"{component}(?:\.{component}){{3}}", args.version):
        parser.error("expected a four-part VRMF version, for example 0.1.0.0")
    image = package(args.version)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / f"{PRODUCT}.{args.version}.bff"
    path.write_bytes(image)
    print(path)


if __name__ == "__main__":
    main()
