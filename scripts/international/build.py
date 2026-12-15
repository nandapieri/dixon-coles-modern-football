"""Generate all Task 14B artefacts from local snapshots."""
import pandas as pd
from .sources import TABLE, STAGING, ROOT, config, load
from .normalize import staging


def build():
    cfg = config()
    raw, manifest, errors = load(cfg)
    TABLE.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(errors, columns=["source","path","error"]).to_csv(TABLE / "source_errors.csv", index=False)
    if errors:
        print("Source errors. Preserving prior outputs, writing partial diagnostic counts.")
        if len(raw):
            raw.groupby(["source","code"]).size().to_csv(TABLE / "partial_input_counts.csv")
        return False
    print("Normalizing", len(raw), flush=True)
    d = staging(raw, cfg)
    STAGING.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(STAGING,index=False)
    manifest.to_csv(TABLE / "download_manifest.csv",index=False)
    print("Staged", len(d), flush=True)
    from .report import report
    report(d,cfg,manifest)
    return True


if __name__ == "__main__":
    raise SystemExit(0 if build() else 1)
