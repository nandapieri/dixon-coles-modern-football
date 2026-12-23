import argparse
from .runner import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("preflight", "validation", "test"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.step == "preflight":
        import json
        from .runner import preflight
        print(json.dumps(preflight(), indent=2))
    else:
        run(args.step, args.workers)
