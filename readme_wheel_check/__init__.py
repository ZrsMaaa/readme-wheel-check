"""Look up literal README module commands in a wheel's file inventory."""

import re
from zipfile import ZipFile


IDENTIFIER = r"[A-Za-z_][A-Za-z0-9_]*"
COMMAND = re.compile(
    rf"^\s*(?:\$\s+)?(?:python(?:3(?:\.\d+)?)?|py)\s+-m\s+"
    rf"({IDENTIFIER}(?:\.{IDENTIFIER})*)(?=\s|$)"
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
SHELL = {"", "bash", "sh", "shell", "zsh", "console", "powershell", "pwsh",
         "shell-session", "cmd", "bat"}


def documented_modules(markdown, packages):
    # Keep line numbering stable across HTML comments; examples inside them are hidden.
    visible = re.sub(r"<!--.*?(?:-->|\Z)", lambda m: "\n" * m[0].count("\n"), markdown, flags=re.S)
    fence = ""
    shell = False
    for line_number, line in enumerate(visible.splitlines(), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
                continue
            snippets = (line,) if shell else ()
        elif marker:
            fence = marker[1]
            language = marker[2].strip().split(maxsplit=1)
            shell = (language[0].lower() if language else "") in SHELL
            continue
        else:
            snippets = (span[2] for span in INLINE.finditer(line))
        for snippet in snippets:
            match = COMMAND.match(snippet.strip())
            if match and match[1].split(".", 1)[0] in packages:
                yield line_number, match[1]


class WheelFiles:
    """Index importable install locations without unpacking the archive."""

    def __init__(self, wheel):
        if wheel.suffix.lower() != ".whl":
            raise ValueError("expected a .whl file")
        with ZipFile(wheel) as archive:
            members = archive.namelist()
        metadata = [name for name in members if re.fullmatch(r"[^/]+\.dist-info/WHEEL", name)]
        if len(metadata) != 1:
            raise ValueError("expected exactly one top-level .dist-info/WHEEL member")
        data = metadata[0].removesuffix(".dist-info/WHEEL") + ".data"
        self.files = {}
        self.opaque = {}
        self.pth = None
        for name in members:
            if name.endswith("/"):
                continue
            parts = name.split("/")
            if parts[0].endswith(".dist-info"):
                continue
            if parts[0].endswith(".data"):
                if len(parts) < 3 or parts[0] != data or parts[1] not in {"purelib", "platlib"}:
                    continue
                parts = parts[2:]
            path = "/".join(parts)
            if path in self.files:
                raise ValueError(f"duplicate installed path: {path}")
            self.files[path] = name
            if len(parts) == 1 and path.endswith(".pth"):
                self.pth = name
            if path.endswith((".pyd", ".so", ".pyc")):
                stem = parts[-1].split(".", 1)[0]
                self.opaque["/".join([*parts[:-1], stem])] = name

    def locate(self, module):
        parts = module.split(".")
        for end in range(1, len(parts)):
            parent = "/".join(parts[:end])
            opaque_parent = self.opaque.get(parent) or self.opaque.get(parent + "/__init__")
            if opaque_parent:
                return "unknown", opaque_parent
            if parent + ".py" in self.files and parent + "/__init__.py" not in self.files:
                return "unknown", self.files[parent + ".py"]
        path = "/".join(parts)
        opaque = self.opaque.get(path) or self.opaque.get(path + "/__init__")
        if opaque:
            return "unknown", opaque
        if path + "/__init__.py" not in self.files and path + ".py" in self.files:
            return "present", self.files[path + ".py"]
        if path + "/__main__" in self.opaque:
            return "unknown", self.opaque[path + "/__main__"]
        if path + "/__main__.py" in self.files:
            return "present", self.files[path + "/__main__.py"]
        return ("unknown", self.pth) if self.pth else ("missing", None)


def check(readme, wheel, packages):
    roots = sorted(set(packages))
    if not roots or any(not re.fullmatch(IDENTIFIER, root) for root in roots):
        raise ValueError("--package expects a top-level import name such as kb_arena")
    files = WheelFiles(wheel)
    findings = []
    counts = {"present": 0, "missing": 0, "unknown": 0}
    for line, module in documented_modules(readme.read_text(encoding="utf-8-sig"), roots):
        status, path = files.locate(module)
        counts[status] += 1
        findings.append({"line": line, "module": module, "status": status, "path": path})
    return {"readme": readme.name, "wheel": wheel.name, "packages": roots, "findings": findings, "counts": counts}
