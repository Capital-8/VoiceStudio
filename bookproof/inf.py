import json, os, re, subprocess, sys, time, traceback
from pathlib import Path
root = Path(os.environ["PROOF_DIR"]); root.mkdir(parents=True, exist_ok=True)
def say(*a): print("PROOF", *[ascii(x)[:500] for x in a], flush=True)
def heard(p, lang):
    from faster_whisper import WhisperModel
    return " ".join(s.text for s in WhisperModel("base", device="cpu", compute_type="int8").transcribe(str(p), language=lang)[0])
def run(label, *a, out=None, n=9):
    t = time.time()
    try:
        r = subprocess.run([str(x) for x in a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500, cwd=root)
        say(label, "exit", r.returncode, f"{time.time()-t:.0f}s")
        for x in [x for x in (r.stdout + r.stderr).splitlines() if x.strip() and "it/s" not in x and "HTTP Request" not in x and "s/it" not in x][-n:]: say("  ", x)
    except Exception as e: say(label, "BROKE", type(e).__name__, str(e)[:300])
    for f in out or []:
        f = Path(f); say(label, f.name, f.stat().st_size if f.exists() else "MISSING", heard(f, "en") if f.exists() else "")
S = Path("backend/assets/samples").resolve(); demo = str(S / "demo_voice.wav")
o = root / "\u7ed3\u679c one.wav"
words = heard(demo, "en").strip()
run("infer no words", "omnivoice-infer", "--text", "Hello.", "--ref_audio", demo, "--output", root / "y.wav", n=2)
run("infer clone", "omnivoice-infer", "--text", "The library opens at nine in the morning.", "--ref_audio", demo, "--ref_text", words, "--num_step", 8, "--output", o, out=[o])
o2 = root / "design.wav"
run("infer design", "omnivoice-infer", "--text", "The library opens at nine in the morning.", "--instruct", "female, british accent", "--num_step", 8, "--output", o2, out=[o2])
run("infer missing ref", "omnivoice-infer", "--text", "Hello.", "--ref_audio", "nope.wav", "--output", root / "x.wav", n=3)
ref = {"ref_audio": demo, "ref_text": heard(demo, "en").strip()}
def batch(label, rows, names):
    j = root / f"{label}.jsonl"; j.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8"); d = root / label
    run(label, "omnivoice-infer-batch", "--test_list", j, "--res_dir", d, "--num_step", 8, out=[d / f"{x}.wav" for x in names], n=14)
batch("clone", [{"id": "a", "text": "The library opens at nine in the morning.", **ref}, {"id": "b", "text": "My brother buys bread and cheese.", **ref}], ["a", "b"])
batch("design", [{"id": "c", "text": "The library opens at nine in the morning.", "instruct": "female, british accent"}], ["c"])
batch("mixed", [{"id": "d", "text": "My brother buys bread and cheese.", **ref}, {"id": "e", "text": "Hello there.", "ref_audio": "nope.wav", "ref_text": "x"}], ["d", "e"])
batch("shared", [{"id": "f", "text": "The library opens at nine in the morning.", **ref}, {"id": "g", "text": "My brother buys bread and cheese.", "instruct": "male"}, {"id": "h", "text": "My sister reads a book.", "speed": 1.2, "language_name": "English", **ref}], ["f", "g", "h"])
