import argparse
from .engine import execute, preflight

if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["preflight","validation","select","test","report","figures"])
    parser.add_argument("--argentina",action="store_true")
    parser.add_argument("--workers",type=int,default=6)
    args = parser.parse_args()
    print(preflight(),flush=True)
    if args.step in ("validation","test"):
        execute(args.step,args.argentina,args.workers)
    elif args.step in ("select","report"):
        from .analysis import finalize
        finalize(args.step,args.argentina)
    elif args.step=="figures":
        from .figures import draw
        draw()
    if args.step=="report":
        from .metadata import export
        export(args.argentina)
