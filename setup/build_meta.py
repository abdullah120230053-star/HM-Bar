from pathlib import Path
import sys


TEMPLATE = """# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(1, 1, 0, 0),
    prodvers=(1, 1, 0, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        u'040904B0',
        [
          StringStruct(u'CompanyName', u'HM-Bar Contributors'),
          StringStruct(u'FileDescription', u'{description}'),
          StringStruct(u'FileVersion', u'1.1.0.0'),
          StringStruct(u'InternalName', u'{internal_name}'),
          StringStruct(u'LegalCopyright', u'Copyright (c) HM-Bar Contributors'),
          StringStruct(u'OriginalFilename', u'{filename}'),
          StringStruct(u'ProductName', u'HM-Bar'),
          StringStruct(u'ProductVersion', u'1.1.0.0'),
        ]
      )
    ]),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""


def write_version_file(out_path: Path, description: str, internal_name: str, filename: str):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    content = TEMPLATE.format(
        description=description,
        internal_name=internal_name,
        filename=filename,
    )
    out_path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    out, desc, name, fname = sys.argv[1:5]
    write_version_file(Path(out), desc, name, fname)
