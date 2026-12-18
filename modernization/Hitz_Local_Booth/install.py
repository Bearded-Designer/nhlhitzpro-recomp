"""Install into an isolated folder next to this script. Never used by the offline server."""
from pathlib import Path
import argparse
import os
import platform
import shutil
import subprocess
import sys
import venv
from engine import BASE, REPOS, BACKEND, MODEL, validate_model

ENV = BASE/".venv"
PY = ENV/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def run(*args):
    print("+", *args,flush=True)
    subprocess.run([str(i) for i in args],check=True,cwd=BASE)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--cpu",action="store_true",help="Install PyTorch CPU wheels on Windows or Linux")
    parser.add_argument("--nvidia",action="store_true",help="Install CUDA 12.8 PyTorch wheels")
    parser.add_argument("--wheelhouse",type=Path,help="Install without internet from locally supplied wheels and pre-copied weights")
    parser.add_argument("--weights",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.weights:
        from huggingface_hub import snapshot_download
        print("Downloading the model to",MODEL,flush=True)
        snapshot_download(repo_id=REPOS[BACKEND],local_dir=str(MODEL),token=False,
            allow_patterns=["*.safetensors","*.json","*.txt","speech_tokenizer/*.safetensors",
                            "speech_tokenizer/*.json","README.md","LICENSE*"],max_workers=3)
        validate_model(MODEL)
        return
    if sys.version_info[:2] not in ((3,11),(3,12)) or sys.maxsize<2**32:
        sys.exit("Please use 64-bit Python 3.12 or 3.11.")
    if sys.platform=="darwin" and platform.machine()!="arm64":
        sys.exit("Use native arm64 Python on an Apple silicon Mac. For Intel Mac use the manual recording mode.")
    if args.cpu and args.nvidia:sys.exit("Choose one compute option.")
    print("This creates an isolated environment in",ENV,flush=True)
    if args.wheelhouse:
        validate_model(MODEL)
        if not args.wheelhouse.is_dir():sys.exit("Missing local wheel folder.")
        os.environ.update(PIP_NO_INDEX="1",PIP_FIND_LINKS=str(args.wheelhouse.resolve()),PIP_DISABLE_PIP_VERSION_CHECK="1")
    os.environ.update(HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",GRADIO_ANALYTICS_ENABLED="False")
    if not PY.exists():venv.EnvBuilder(with_pip=True).create(ENV)
    pip=[PY,"-m","pip","--disable-pip-version-check","install"]
    if not args.wheelhouse:run(*pip,"--upgrade","pip")
    if BACKEND=="mlx":
        run(*pip,"mlx-audio==0.6.12")
    else:
        gpu=args.nvidia or (not args.cpu and shutil.which("nvidia-smi") is not None)
        variant="cu128" if gpu else "cpu"
        repo=[] if args.wheelhouse else ["--index-url","https://download.pytorch.org/whl/"+variant]
        run(*pip,"torch==2.9.1","torchaudio==2.9.1",*repo)
        run(*pip,"qwen-tts==0.1.1","numpy<2.4","huggingface_hub>=0.34,<1.0")
    run(PY,"-m","pip","check")
    try:validate_model(MODEL)
    except (ValueError,OSError):
        if args.wheelhouse or os.getenv("HITZ_MODEL"):raise
        run(PY,BASE/"install.py","--weights")
    print("Checking local imports...",flush=True)
    imports="from mlx_audio.tts.utils import load_model" if BACKEND=="mlx" else "from qwen_tts import Qwen3TTSModel"
    run(PY,"-c","from engine import offline,validate_model,MODEL; offline(); validate_model(MODEL); "+imports)
    print("Setup finished. Start the booth using the Start launcher. You can now disconnect.",flush=True)

if __name__=="__main__":main()
