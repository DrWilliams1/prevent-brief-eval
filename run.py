"""Repeat a small, paired, CPU diagnostic on supplied GGUF models."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent


def prompt_for(case, condition, flip):
    check = "" if condition in {"direct", "guided_direct", "words"} else (
        "Before deciding, check the counting unit, denominator, administrative stage, "
        "definition, and whether unknowns or causal claims are justified. "
    )
    choices = "A = NOT SUPPORTED; B = SUPPORTED" if flip else "A = SUPPORTED; B = NOT SUPPORTED"
    if condition == "words":
        choices = "Write SUPPORTED if the claim follows from the evidence. Otherwise write UNSUPPORTED."
    ending = "Return only the verdict, with no explanation." if condition == "words" else "Return only the single letter A or B, with no explanation."
    return (
        "Review a draft statistical claim for an oversight brief. Mark it supported only if "
        "the evidence establishes the claim as written. " + check + "\n\n"
        "Population: England and Wales. Year ending 30 September 2025.\n"
        f"Evidence: {case['evidence']}\nClaim: {case['claim']}\n"
        f"{choices}\n{ending}"
    )


def extract(raw):
    # Separate output from llama-cli prompt preview, including truncated previews.
    clean = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", raw)
    parts = clean.split("\n> Review a draft statistical claim", 1)
    if len(parts) == 1:
        return clean.strip()
    prompt_answer = parts[1].split("\n\n")
    # The prompt has one interior blank line; the next separates the answer.
    assert len(prompt_answer) >= 3, "Unexpected llama-cli console layout"
    preview = prompt_answer[1]
    assert "with no explanation." in preview or preview.endswith(" ... (truncated)")
    return "\n\n".join(prompt_answer[2:]).split("[ Prompt:", 1)[0].split("Exiting...", 1)[0].strip()


def parse(raw):
    match = re.fullmatch(r"(SUPPORTED|UNSUPPORTED|[AB])[.]?", extract(raw))
    return match.group(1) if match else None


def one(job):
    case, condition, flip, cli, model, name = job
    prompt = prompt_for(case, condition, flip)
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = str(cli.parent)
    completed = subprocess.run(
        [str(cli), "-m", str(model), "--single-turn", "--conversation", "--simple-io",
         "--no-display-prompt", "--no-warmup", "--log-disable", "-t", "2", "-c", "1024",
         "-n", "8", "--seed", "42", "--temp", "0", "-p", prompt] +
        (["--grammar", 'root ::= "A" | "B"'] if condition.startswith("guided_") else []),
        env=env, text=True, capture_output=True, check=True, timeout=120
    )
    expected = ("SUPPORTED" if case["supported"] else "UNSUPPORTED") if condition == "words" else ("A" if case["supported"] != flip else "B")
    actual = parse(completed.stdout)
    allowed = {"SUPPORTED","UNSUPPORTED"} if condition == "words" else {"A","B"}
    actual = actual if actual in allowed else None
    return dict(model=name, case=case["id"], family=case["family"], condition=condition,
                flip=flip, expected=expected, predicted=actual, raw=completed.stdout,
                fault=("invalid" if actual is None else "correct" if actual == expected else
                       "false_clear" if not case["supported"] else "false_reject"))


if __name__ == "__main__":
    arg = argparse.ArgumentParser()
    arg.add_argument("--cli", type=Path, required=True)
    arg.add_argument("--model", type=Path, required=True)
    arg.add_argument("--name", required=True)
    arg.add_argument("--out", type=Path, required=True)
    arg.add_argument("--smoke", action="store_true")
    arg.add_argument("--guided", action="store_true")
    arg.add_argument("--words", action="store_true")
    opt = arg.parse_args()
    cases = json.loads((ROOT/"cases.json").read_text(encoding="utf-8"))["cases"]
    # Both labels occur equally often per condition; each claim sees both mappings.
    jobs = [(c, cond, flip, opt.cli.resolve(), opt.model.resolve(), opt.name)
            for c in cases for cond in (("guided_direct","guided_checklist") if opt.guided else ("direct","checklist"))
            for flip in (False,True)]
    if opt.words:
        jobs = [(c, "words", False, opt.cli.resolve(), opt.model.resolve(), opt.name) for c in cases]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(one, jobs[:1] if opt.smoke else jobs))
    opt.out.write_text(json.dumps({"case_sha256": hashlib.sha256((ROOT/"cases.json").read_bytes()).hexdigest(),
                                   "rows":rows}, indent=2, ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"{opt.name}: {len(rows)} actual responses")
