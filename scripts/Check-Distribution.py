"""Check repository metadata and a framework-dependent LinkLauncher ZIP."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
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
        if name.lower().endswith(".csproj"):
            tree = ET.parse(path)
            authors = [node.text or "" for node in tree.iter()
                       if node.tag.split("}")[-1] == "Authors"]
            if (name == project and not authors) or any(value.strip() != NAME for value in authors):
                issues.add("project authors")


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
