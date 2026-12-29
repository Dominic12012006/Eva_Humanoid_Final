#!/usr/bin/env python3
"""EVA HRI evaluation runner. See README.md."""
import argparse, json, os, sys, pathlib
HERE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
if not os.environ.get("ROS_DISTRO"): sys.exit("Run: source /opt/ros/humble/setup.bash")
os.environ["ROS_LOCALHOST_ONLY"]="1"; os.environ["ROS_DOMAIN_ID"]="77"      # never reaches a robot
def main():
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest="c",required=True)
    for n in("check","datasets","scenes","t2","t2b","rag-index","t2-sheets","t2-import","t5","t6-rules","t4-stimuli","t4-corpus","t3-asr-synthetic","report","validate","bundle"): s.add_parser(n)
    for n in("t1-handsfree","t1-touch","t1-ablation","t3","t6"): s.add_parser(n).add_argument("--source",choices=("human","synthetic"),default="human")
    x=s.add_parser("t4"); x.add_argument("--word",required=True,choices=("assistant","eva")); x.add_argument("--source",choices=("human","synthetic"),default="human")
    x=s.add_parser("t4-negative"); x.add_argument("--word",required=True,choices=("assistant","eva")); x.add_argument("--part",type=int,required=True)
    x=s.add_parser("record"); x.add_argument("--speaker",required=True); x.add_argument("--group")
    x=s.add_parser("import-recordings"); x.add_argument("files",nargs="+"); x.add_argument("--speaker"); x.add_argument("--device")
    x=s.add_parser("face-enroll"); x.add_argument("--id",required=True)
    s.add_parser("face-status")
    x=s.add_parser("face-capture"); x.add_argument("--id",required=True); x.add_argument("--not-enrolled",action="store_true")
    a=p.parse_args(); c=a.c
    from evalkit import loader
    if c=="check":
        k=loader.load_env(); print(json.dumps({"keys_present":k},indent=1)); return
    if c=="datasets": import runpy; runpy.run_path(str(HERE/"scripts/build_datasets.py")); return
    if c=="import-recordings":
        from evalkit import recimport; recimport.run(a.files,a.speaker,a.device); return
    if c in("record",): from evalkit import stimuli; stimuli.record(a.speaker,a.group)
    elif c.startswith("face") or c=="t5":
        from evalkit import t5; t5.check() if c=="face-status" else t5.enroll(a.id) if c=="face-enroll" else t5.capture(a.id,not a.not_enrolled) if c=="face-capture" else t5.evaluate()
    elif c=="t3-asr-synthetic": from evalkit import t3synth; t3synth.run()
    elif c.startswith("t4"):
        from evalkit import t4; {"t4":lambda:t4.run(a.word,a.source),"t4-negative":lambda:t4.negative(a.word,a.part),"t4-stimuli":t4.synth_stimuli,"t4-corpus":t4.build_negative}[c]()
    elif c.startswith("t6"): from evalkit import t6; t6.rules_only() if c=="t6-rules" else t6.primary(a.source)
    elif c in("report","validate","bundle"):
        from evalkit import report
        if c=="report":
            from evalkit import writeup; print("\n".join(f"{k:32} {v['status']:22} {v.get('successful','')}/{v.get('expected','')}" for k,v in writeup.write().items()))
        elif c=="validate": print(json.dumps(report.validate(),indent=1))
        else: print(report.bundle())
    else:
        from evalkit import t123 as t; {"t1-handsfree":lambda:t.t1(a.source,"handsfree"),"t1-touch":lambda:t.t1(a.source,"touch"),"t1-ablation":lambda:t.t1b(a.source),"t2":t.t2,"t2b":t.t2b,"rag-index":t.build_index,"t3":lambda:t.t3(a.source),"scenes":t.scenes,"t2-sheets":t.sheets,"t2-import":t.import_scores}[c]()
if __name__=="__main__": main(); sys.stdout.flush(); os._exit(0)     # production daemon threads never end by themselves
