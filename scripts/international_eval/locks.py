"""Study 3 write-once phase boundaries."""
import csv
from .engine import destination, require, sha, atomic, CACHE


def verify(folder, name):
    manifest = folder / (name+"_manifest.csv")
    require(manifest.exists(), "Missing "+str(manifest))
    pin = CACHE / folder.name / (name+".sha256")
    require(pin.is_file() and pin.read_text()==sha(manifest), "Manifest changed "+name)
    with manifest.open() as stream:
        for row in csv.DictReader(stream):
            require(sha(folder/row["file"])==row["sha256"],"Changed "+row["file"])


def seal(folder,name,files):
    manifest = folder/(name+"_manifest.csv")
    data = "file,sha256\n"+"".join(f"{p},{sha(folder/p)}\n" for p in sorted(files))
    if manifest.exists():
        require(manifest.read_text()==data,"Inconsistent manifest "+name)
    else:
        atomic(manifest,data.encode())
    pin = CACHE / folder.name / (name+".sha256")
    if not pin.exists():
        atomic(pin,sha(manifest).encode())
    verify(folder,name)


def authorize(phase,arg):
    if arg:
        verify(destination(False),"execution")
    if phase=="validation":
        return {}
    folder = destination(arg)
    verify(folder,"validation_selection")
    verify(folder,"pretest_feature")
    with (folder/"selected_decay_parameters.csv").open() as stream:
        return {r["league"]:float(r["decay_xi"]) for r in csv.DictReader(stream)}
