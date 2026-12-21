"""Inspect a user-supplied R17 archive without running its executable.

Python 3.12 only. Report is metadata, not recovered code or bundled assets.
"""
import argparse
import collections
import hashlib
import importlib.util
import io
import json
import marshal
import pathlib
import struct
import sys
import types
import zipfile
import zlib
from audit_r17_dependencies import imports_from_code

COOKIE = b"MEI\014\013\012\013\016"
COOKIE_FMT = "!8sIIII64s"
TOC_FMT = "!iIIIBc"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def archive(exe):
    p = exe.rfind(COOKIE)
    size = struct.calcsize(COOKIE_FMT)
    if p < 0 or p+size > len(exe):
        raise ValueError("Invalid CArchive cookie")
    _, length, off, n, pyver, lib = struct.unpack_from(COOKIE_FMT,exe,p)
    start = p+size-length
    if start < 0 or off+n > p-start:
        raise ValueError("Invalid CArchive bounds")
    entries={}
    toc=exe[start+off:start+off+n]
    i=0
    while i<len(toc):
        h=struct.calcsize(TOC_FMT)
        if i+h>len(toc): raise ValueError("Truncated TOC header")
        step,pos,cl,ul,flag,kind=struct.unpack_from(TOC_FMT,toc,i)
        if step<h or i+step>len(toc) or pos+cl>off:
            raise ValueError("Invalid TOC entry bounds")
        name=toc[i+h:i+step].split(b"\0",1)[0].decode()
        if name in entries or flag not in (0,1): raise ValueError("Invalid archive entry")
        payload=exe[start+pos:start+pos+cl]
        payload=zlib.decompress(payload) if flag else payload
        if len(payload)!=ul: raise ValueError("Archive payload size mismatch")
        entries[name]=(kind.decode(),payload)
        i+=step
    return pyver,lib.split(b"\0",1)[0].decode(),entries

def pyz_modules(pyz):
    if len(pyz)<12 or pyz[:4]!=b"PYZ\0" or pyz[4:8]!=importlib.util.MAGIC_NUMBER:
        raise ValueError("PYZ header or Python bytecode version mismatch")
    offset=struct.unpack_from("!I",pyz,8)[0]
    if not 12<=offset<len(pyz): raise ValueError("Invalid PYZ TOC")
    entries=dict(marshal.loads(pyz[offset:]))
    modules={}
    for name,(kind,off,n) in entries.items():
        if not 12<=off<=off+n<=offset: raise ValueError("Invalid PYZ entry bounds")
        raw=zlib.decompress(pyz[off:off+n])
        code=marshal.loads(raw)
        if not isinstance(code,types.CodeType): raise ValueError("Not code: "+name)
        modules[name]=(kind,raw,code)
    return modules

def runtime_modules(z):
    native={}
    for n in z.namelist():
        if n.startswith("Seraphine/") and n.endswith(".pyd"):
            path=n[len("Seraphine/"):]
            parts=path.split("/")
            name=".".join(parts[:-1]+[parts[-1].split(".")[0]])
            native[name]=path
    with zipfile.ZipFile(io.BytesIO(z.read("Seraphine/base_library.zip"))) as base:
        stdlib=set()
        for n in base.namelist():
            if n.endswith(".pyc"):
                name=n[:-4].replace("/",".")
                if name.endswith(".__init__"): name=name[:-9]
                stdlib.add(name)
    return native,stdlib

def imports_report(modules,native,stdlib,entrypoint):
    aliases={name.rsplit(".",1)[-1]: path for name,path in native.items() if name.startswith("win32.")}
    available=set(modules)|set(native)|stdlib|set(aliases)
    builtins=set(sys.builtin_module_names)|{"nt","winreg","msvcrt","_winapi","_overlapped"}
    # Actual archive evidence wins; from-list names are symbols unless another
    # packaged module exists at the fully-qualified name.
    def classify(name):
        if name in modules: return "pyz"
        if name in native: return "native"
        if name in aliases: return "native_path_candidate"
        if name in stdlib: return "base_library"
        if name in builtins: return "builtin_candidate"
        if any(n.startswith(name+".") for n in available): return "package_container"
        return "unresolved_static"
    sources={n:(kind,c) for n,(kind,_,c) in modules.items() if n=="app" or n.startswith("app.")}
    sources["<main>"]=(0,entrypoint)
    edges=[]
    for src,(kind,code) in sorted(sources.items()):
        for imp in imports_from_code(code):
            name=imp["name"]
            if imp["level"]:
                package=src if kind in (1,3) else src.rpartition(".")[0]
                try: name=importlib.util.resolve_name("."*imp["level"]+name,package)
                except ImportError:
                    edges.append({"from":src,"to":name,"resolution":"invalid_relative"});continue
            if name:
                edges.append({"from":src,"to":name,"resolution":classify(name)})
            for child in imp["fromlist"]:
                target=name+"."+child
                if child!="*" and target in available:
                    edges.append({"from":src,"to":target,"resolution":classify(target)})
    return edges

def verify(r17,r40):
    with zipfile.ZipFile(r17) as z,zipfile.ZipFile(r40) as kit:
        for a in (z,kit):
            bad=a.testzip()
            if bad: raise ValueError("CRC failure: "+bad)
        exe=z.read("Seraphine/Seraphine.exe")
        pyver,lib,entries=archive(exe)
        if pyver!=312: raise ValueError("Expected Python 3.12")
        modules=pyz_modules(entries["PYZ-00.pyz"][1])
        main=marshal.loads(entries["main"][1])
        native,stdlib=runtime_modules(z)
        edges=imports_report(modules,native,stdlib,main)
        manifest=json.loads(kit.read("Seraphine_R40/module_manifest.json"))
        verified=[]
        for name,rec in manifest["modules"].items():
            _,raw,_=modules[name]
            pyc=importlib.util.MAGIC_NUMBER+bytes(12)+raw
            fname=rec["file"].rsplit("/",1)[-1]
            path="Seraphine_R40/recovery-input/"+fname
            present=path in kit.namelist()
            verified.append({"name":name,"bytes":len(pyc),"matches_manifest":sha(pyc)==rec["sha256"] and len(pyc)==rec["pyc_bytes"],"kit_present":present,"kit_matches":kit.read(path)==pyc if present else None})
        files=[e for e in z.infolist() if not e.is_dir()]
        report={
           "r17_zip_sha256":hashlib.file_digest(r17.open("rb"),"sha256").hexdigest(),
           "r40_zip_sha256":hashlib.file_digest(r40.open("rb"),"sha256").hexdigest(),
           "exe_sha256":sha(exe),"exe_bytes":len(exe),"python_version":pyver,"python_dll":lib,
           "pyz_modules":len(modules),"app_modules":sum(n=="app" or n.startswith("app.") for n in modules),
           "module_kinds":dict(collections.Counter(k for k,_,_ in modules.values())),
           "carchive_entries":sorted(entries),"file_count":len(files),"resource_files":sum(e.filename.startswith("Seraphine/app/resource/") for e in files),
           "native_extensions":len(native),"base_library_modules":len(stdlib),
           "runtime_packages":{p:sum(n==p or n.startswith(p+".") for n in modules) for p in ("PyQt5","qfluentwidgets","qasync")},
           "platform_plugin_present":"Seraphine/PyQt5/Qt5/plugins/platforms/qwindows.dll" in z.namelist(),
           "manifest_module_checks":verified,"import_resolution":dict(collections.Counter(e["resolution"] for e in edges)),
           "unresolved_static_imports":sorted(set(e["to"] for e in edges if e["resolution"]=="unresolved_static")),
           "static_import_edges":edges,
           "limitations":["No original executable or recovered module was executed.","Static imports do not cover dynamic import, OS DLL loading, network, or runtime availability.","Native path/builtin candidates are not evidence of successful Windows import.","This report is not a rebuilt EXE."]}
        return report
def main():
    p=argparse.ArgumentParser()
    p.add_argument("r17",type=pathlib.Path)
    p.add_argument("r40",type=pathlib.Path)
    p.add_argument("--out",type=pathlib.Path,required=True)
    args=p.parse_args()
    r=verify(args.r17,args.r40)
    args.out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k!="static_import_edges"},ensure_ascii=False,indent=2))
    if any(not x["matches_manifest"] or x["kit_matches"] is False for x in r["manifest_module_checks"]): return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
