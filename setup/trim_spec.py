from pathlib import Path
import sys


STRIP_SUBSTRINGS = (
    "opengl32sw.dll",
    "qt6pdf",
    "qpdf.dll",
    "qt6opengl",
    "qtopengl",
    "d3dcompiler_47.dll",
    "pyqt6\\qt6\\translations",
    "pyqt6/qt6/translations",
    "pil\\_avif",
    "pil/_avif",
    "pil\\_webp",
    "pil/_webp",
    "qwebp.dll",
    "qtiff.dll",
    "qwbmp.dll",
    "qmng.dll",
    "qtga.dll",
)

SETUP_EXTRA_STRIPS = (
    "qt6network",
    "qtnetwork",
    "libcrypto",
    "libssl",
    "qt6svg",
    "qsvg.dll",
    "plugins\\tls",
    "plugins/tls",
)


def filter_toc(items, drop_substrings):
    kept = []
    for entry in items:
        dest = str(entry[0]).lower()
        if any(tok in dest for tok in drop_substrings):
            continue
        kept.append(entry)
    return kept


def patch_spec(spec_path: Path, is_setup: bool = False):
    text = spec_path.read_text(encoding="utf-8")
    tokens = STRIP_SUBSTRINGS + (SETUP_EXTRA_STRIPS if is_setup else ())
    marker = "pyz = PYZ(a.pure)"
    if "filter_toc" not in text and marker in text:
        snippet = (
            f"_DROP = {tokens!r}\n"
            "a.binaries = [x for x in a.binaries if not any(t in str(x[0]).lower() for t in _DROP)]\n"
            "a.datas = [x for x in a.datas if not any(t in str(x[0]).lower() for t in _DROP)]\n"
            + marker
        )
        spec_path.write_text(text.replace(marker, snippet, 1), encoding="utf-8")


if __name__ == "__main__":
    spec = Path(sys.argv[1])
    patch_spec(spec, is_setup=("--setup" in sys.argv[2:]))
