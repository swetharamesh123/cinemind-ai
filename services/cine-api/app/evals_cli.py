import argparse,json,sys
from .evals import run_evals
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--min-pass-rate",type=float,default=0.85)
    args=ap.parse_args(); summary=run_evals()
    print(json.dumps({k:v for k,v in summary.items() if k!="results"},indent=2))
    for r in summary["results"]:
        if not r["passed"]: print("FAIL",r["category"],r["name"],r["error"])
    print(f"{summary['passed']}/{summary['total']} passed ({summary['pass_rate']:.0%})")
    sys.exit(0 if summary["pass_rate"]>=args.min_pass_rate else 1)
if __name__=="__main__": main()
