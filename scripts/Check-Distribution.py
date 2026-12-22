"""Check repository metadata and a framework-dependent LinkLauncher ZIP."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile


NAME = "fn-design-eng"
EMAIL = "281200012+fn-design-eng@users.noreply.github.com"
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
HOME_PATTERN = re.compile(
    r"(?i)(?:[a-z]:[\\/]+users[\\/]+[^\\/\s]+|/(?:home|Users)/[^/\s]+)"
)
REPOSITORY_URL = re.compile(
    r"(?i)(?:(?<![a-z0-9.-])(?:https?://)?(?:www\.)?github\.com/|(?:ssh://)?git@github\.com[:/])"
    r"([a-z0-9-]+)/LinkLauncher(?:\.git)?(?=[/?#\s\"'<>)]|$)"
)
SECRET_PATTERN = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
    r"|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
    r"|(?:AKIA|ASIA)[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{20,}"
    r"|sk_(?:live|test)_[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{20,}"
    r"|AIza[A-Za-z0-9_-]{35}|ya29\.[A-Za-z0-9_-]{20,})\b"
)
SECRET_ASSIGNMENT = re.compile(
    r"""(?i)\b(?:password|client[_-]?secret|api[_-]?key)\b["']?\s*[:=]\s*(["'])([^"'\r\n]+)\1"""
)
REQUIRED = {
    "LinkLauncher.exe", "LinkLauncher.dll", "LinkLauncher.deps.json",
    "LinkLauncher.runtimeconfig.json", "LinkLauncher.MouseHook.x64.dll",
    "LICENSE", "THIRD_PARTY_NOTICES.md", "README.md", "START_HERE.html",
    "licenses/DOTNET-LICENSE.txt",
}


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args], stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False,
    )
    if result.returncode:
        raise ValueError("Git inspection failed")
    return result.stdout.decode("utf-8", errors="strict")


def check_content(data, issues):
    # Check text and embedded UTF-16 strings, including those in binaries.
    for encoding, offset in (("utf-8", 0), ("utf-16-le", 0), ("utf-16-le", 1),
                             ("utf-16-be", 0), ("utf-16-be", 1)):
        text = data[offset:].decode(encoding, errors="ignore")
        if HOME_PATTERN.search(text):
            issues.add("user home path")
        if any(match.group() != EMAIL for match in EMAIL_PATTERN.finditer(text)):
            issues.add("unexpected email")
        if any(match.group(1) != NAME for match in REPOSITORY_URL.finditer(text)):
            issues.add("unexpected repository owner")
        if SECRET_PATTERN.search(text) or SECRET_ASSIGNMENT.search(text):
            issues.add("possible secret")


def forbidden_name(name):
    parts = name.replace("\\", "/").lower().split("/")
    return any(part == ".env" or part.startswith(".env.") for part in parts) or (
        parts[-1].endswith((".pdb", ".log"))
    )


def check_authors(data, issues, require=False):
    tree = ET.fromstring(data)
    authors = [node.text or "" for node in tree.iter()
               if node.tag.split("}")[-1] == "Authors"]
    if (require and not authors) or any(value.strip() != NAME for value in authors):
        issues.add("project authors")


def check_history(root, issues):
    objects = {}
    for line in git(root, "rev-list", "--objects", "--all").splitlines():
        oid = line.partition(" ")[0]
        objects[oid] = line.partition(" ")[2]
    projects = {}
    changes = git(root, "log", "--all", "--full-history", "-m", "--root", "--format=",
                  "--raw", "--no-abbrev", "--no-renames", "-z", "--",
                  ":(icase,glob)**/*.csproj").split("\0")
    for index in range(0, len(changes) - 1, 2):
        fields = changes[index].strip().split()
        if len(fields) != 5 or not fields[0].startswith(":"):
            raise ValueError("Git inspection failed")
        name = changes[index + 1]
        for oid in fields[2:4]:
            if oid.strip("0"):
                projects[oid] = projects.get(oid, False) or name == "src/LinkLauncher/LinkLauncher.csproj"
    process = subprocess.Popen(
        ["git", "-C", str(root), "cat-file", "--batch"], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    try:
        for oid in objects:
            process.stdin.write(oid.encode("ascii") + b"\n")
            process.stdin.flush()
            header = process.stdout.readline().split()
            if len(header) != 3 or header[0].decode("ascii") != oid:
                raise ValueError("Git inspection failed")
            kind, size = header[1], int(header[2])
            data = process.stdout.read(size)
            if len(data) != size or process.stdout.read(1) != b"\n":
                raise ValueError("Git inspection failed")
            if kind in (b"commit", b"tag", b"blob"):
                check_content(data, issues)
            if kind == b"blob" and objects[oid].lower().endswith(".md"):
                if re.search(rb"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])", data, re.I):
                    issues.add("unexpected source reference")
            if kind == b"blob" and oid in projects:
                check_authors(data, issues, projects[oid])
    finally:
        process.stdin.close()
        process.stdout.close()
        if process.wait() != 0:
            raise ValueError("Git inspection failed")


def check_repository(root, issues):
    if git(root, "rev-parse", "--is-shallow-repository").strip() != "false":
        issues.add("shallow repository")
    records = git(root, "log", "--all", "--format=%an%x00%ae%x00%cn%x00%ce")
    for record in records.splitlines():
        if record.split("\0") != [NAME, EMAIL, NAME, EMAIL]:
            issues.add("commit identity")
    tags = git(root, "for-each-ref", "--format=%(objecttype)%00%(taggername)%00%(taggeremail)", "refs/tags")
    for record in tags.splitlines():
        fields = record.split("\0")
        if fields[0] == "tag" and fields[1:] != [NAME, f"<{EMAIL}>"]:
            issues.add("tag identity")

    check_history(root, issues)
    paths = list(filter(None, git(root, "ls-files", "-z").split("\0")))
    project = "src/LinkLauncher/LinkLauncher.csproj"
    if project not in paths:
        issues.add("missing application project")
    for name in paths:
        path = root / name
        if forbidden_name(name):
            issues.add("forbidden tracked file")
        if not path.is_file():
            issues.add("missing tracked file")
            continue
        check_content(name.encode("utf-8"), issues)
        check_content(path.read_bytes(), issues)
        if name.lower().endswith(".md"):
            if re.search(rb"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])", path.read_bytes(), re.I):
                issues.add("unexpected source reference")
        if name.lower().endswith(".csproj"):
            check_authors(path.read_bytes(), issues, name == project)
            if name == project:
                tree = ET.parse(path)
                values = [node.text or "" for node in tree.iter()
                          if node.tag.split("}")[-1] == "IncludeSourceRevisionInInformationalVersion"]
                if values != ["false"]:
                    issues.add("version configuration")


def check_pe(data, issues, require_x64=False, managed=False):
    try:
        def u16(offset):
            return struct.unpack_from("<H", data, offset)[0]

        def u32(offset):
            return struct.unpack_from("<I", data, offset)[0]

        if len(data) < 64 or data[:2] != b"MZ":
            raise ValueError
        pe = u32(0x3C)
        if pe < 64 or data[pe:pe + 4] != b"PE\0\0":
            raise ValueError
        machine, sections = u16(pe + 4), u16(pe + 6)
        optional_size = u16(pe + 20)
        optional = pe + 24
        magic = u16(optional)
        if (magic not in (0x10B, 0x20B) or not sections
                or optional_size < (112 if magic == 0x20B else 96)):
            raise ValueError
        if require_x64 and (machine != 0x8664 or magic != 0x20B):
            raise ValueError
        section_table = optional + optional_size
        if section_table + sections * 40 > len(data):
            raise ValueError
        if managed:
            directory = optional + (112 if magic == 0x20B else 96)
            if directory + 15 * 8 > section_table or u32(directory - 4) < 15:
                raise ValueError
            cli_rva, cli_size = u32(directory + 14 * 8), u32(directory + 14 * 8 + 4)
            if not cli_rva or cli_size < 72:
                raise ValueError
            cli_offset = None
            for index in range(sections):
                section = section_table + index * 40
                address, raw_size, raw_offset = (u32(section + 12), u32(section + 16),
                                                  u32(section + 20))
                if address <= cli_rva and cli_rva + 72 <= address + raw_size:
                    cli_offset = raw_offset + cli_rva - address
                    break
            if cli_offset is None or cli_offset + 72 > len(data) or u32(cli_offset) < 72:
                raise ValueError
    except (ValueError, struct.error):
        issues.add("PE headers")


def check_runtime(data, issues):
    options = json.loads(data)["runtimeOptions"]
    frameworks = options.get("frameworks", [])
    if "framework" in options:
        frameworks = [*frameworks, options["framework"]]
    names = {item.get("name") for item in frameworks}
    if (options.get("tfm") != "net10.0" or "includedFrameworks" in options
            or not {"Microsoft.NETCore.App", "Microsoft.WindowsDesktop.App"}.issubset(names)
            or not all(re.fullmatch(r"10\.\d+\.\d+(?:[-+].*)?", item.get("version", ""))
                       for item in frameworks)):
        issues.add("runtime configuration")


def check_archive(archive, issues):
    if archive.testzip() is not None:
        issues.add("ZIP CRC")
    seen = set()
    files = set()
    for info in archive.infolist():
        name = info.filename
        parts = name.rstrip("/").split("/")
        if ("\\" in name or not parts or parts[0] != "LinkLauncher"
                or (len(parts) == 1 and not info.is_dir())
                or any(part in ("", ".", "..") or ":" in part for part in parts)):
            issues.add("ZIP root or path")
            continue
        key = name.rstrip("/").casefold()
        if key in seen:
            issues.add("duplicate ZIP entry")
        seen.add(key)
        if info.is_dir():
            continue
        relative = str(PurePosixPath(*parts[1:]))
        files.add(relative)
        if forbidden_name(relative):
            issues.add("forbidden ZIP file")
        check_content(name.encode("utf-8"), issues)
        data = archive.read(info)
        check_content(data, issues)
        if relative in ("LinkLauncher.exe", "LinkLauncher.MouseHook.x64.dll", "LinkLauncher.dll"):
            check_pe(data, issues, require_x64=relative != "LinkLauncher.dll",
                     managed=relative == "LinkLauncher.dll")
        if relative == "LinkLauncher.runtimeconfig.json":
            check_runtime(data, issues)
    if files - REQUIRED:
        issues.add("unexpected ZIP files")
    if not REQUIRED.issubset(files):
        issues.add("missing ZIP files")


def check_package(path, issues):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    sidecar = Path(str(path) + ".sha256").read_text(encoding="ascii").strip()
    match = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?([^\r\n]+)", sidecar)
    if not match or match.group(1).lower() != digest or match.group(2) != path.name:
        issues.add("SHA-256 sidecar")
    with zipfile.ZipFile(path) as archive:
        check_archive(archive, issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="Published ZIP")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    issues = set()
    try:
        check_repository(args.repo, issues)
        check_package(args.zip, issues)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError, zipfile.BadZipFile,
            RuntimeError, UnicodeError):
        issues.add("inspection failed")
    if issues:
        for issue in sorted(issues):
            print(f"FAIL: {issue}", file=sys.stderr)
        return 1
    print("Distribution checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
