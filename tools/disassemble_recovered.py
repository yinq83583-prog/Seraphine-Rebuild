from __future__ import annotations

import argparse
import base64
import gzip
import json
import marshal
import pathlib
import sys
import types
import dis


def walk(code: types.CodeType, prefix: str = ""):
    for value in code.co_consts:
        if isinstance(value, types.CodeType):
            name = prefix + value.co_name
            yield name, value
            yield from walk(value, name + ".")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="recovery-input/app_lol_analysis.pyc.gz.b64")
    parser.add_argument("--out", default="recovery-output")
    args = parser.parse_args()

    encoded = pathlib.Path(args.input).read_text(encoding="ascii").strip()
    pyc = gzip.decompress(base64.b64decode(encoded, validate=True))
    if len(pyc) < 16 or pyc[:4] != bytes.fromhex("cb0d0d0a"):
        raise SystemExit("Recovered payload is not a Python 3.12 pyc file")

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pyc_path = out / "app_lol_analysis.pyc"
    pyc_path.write_bytes(pyc)

    if sys.version_info[:2] != (3, 12):
        raise SystemExit(f"Python 3.12 required, got {sys.version.split()[0]}")

    root = marshal.loads(pyc[16:])
    with (out / "analysis.dis.txt").open("w", encoding="utf-8") as stream:
        stream.write("# Python 3.12 disassembly of original R17 app.lol.analysis\n\n")
        dis.dis(root, file=stream, show_caches=False)
        for qualname, code in walk(root):
            stream.write("\n" + "=" * 88 + f"\n# {qualname} line={code.co_firstlineno}\n")
            dis.dis(code, file=stream, show_caches=False)

    functions = []
    for qualname, code in walk(root):
        functions.append({
            "name": qualname,
            "first_line": code.co_firstlineno,
            "args": list(code.co_varnames[:code.co_argcount]),
            "names": list(code.co_names),
            "constants": [
                value for value in code.co_consts
                if isinstance(value, (str, int, float, bool)) or value is None
            ],
        })
    (out / "analysis.functions.json").write_text(
        json.dumps(functions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Recovered {len(functions)} nested code objects from {len(pyc)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
