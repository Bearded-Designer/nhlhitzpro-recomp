"""Offline Qwen3-TTS adapters. Only install.py can download dependencies or weights."""
import io
import json
import os
from pathlib import Path
import platform
import re
import secrets
import sys
import time
import wave

BASE = Path(__file__).resolve().parent
IS_MAC = sys.platform == "darwin" and platform.machine() == "arm64"
BACKEND = "mlx" if IS_MAC else "torch"
REPOS = {
    "mlx": "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit",
    "torch": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
}
VOICES = ("Ryan", "Aiden", "Uncle_Fu", "Vivian", "Serena", "Dylan", "Eric", "Ono_Anna", "Sohee")
MODEL = Path(os.environ.get("HITZ_MODEL") or (BASE / "models" / BACKEND)).expanduser().resolve()
OUT = BASE / "Takes"

def offline():
    for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY",
              "DO_NOT_TRACK", "HF_HUB_DISABLE_IMPLICIT_TOKEN"):
        os.environ[k] = "1"
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

def validate_model(folder):
    folder = Path(folder)
    for f in ("config.json", "generation_config.json", "vocab.json", "merges.txt",
              "speech_tokenizer/config.json"):
        if not (folder / f).is_file():
            raise ValueError(f"Missing {f} in {folder}. Run the setup again.")
    cfg = json.loads((folder / "config.json").read_text(encoding="utf8"))
    if cfg.get("tts_model_type") != "custom_voice" or cfg.get("tts_model_size") != "1b7":
        raise ValueError("Use the Qwen3-TTS 1.7B CustomVoice weights for this platform.")
    for d in (folder, folder / "speech_tokenizer"):
        if sum(f.stat().st_size for f in d.glob("*.safetensors")) < 10_000_000:
            raise ValueError(f"Missing local weights in {d}. Run the setup again.")

def parse_request(values):
    if not isinstance(values, dict):
        raise ValueError("Missing request.")
    spec = {}
    for key,limit in (("id",55),("text",400),("direction",1100),("speaker",24),("slot",1)):
        v=values.get(key)
        if not isinstance(v,str) or not (0<len(v.strip())<=limit):
            raise ValueError(f"Check {key}. Use 1 to {limit} characters.")
        spec[key]=" ".join(v.split())
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*",spec["id"]):
        raise ValueError("Unknown line ID.")
    if spec["slot"] not in ("A","B") or spec["speaker"] not in VOICES:
        raise ValueError("Unknown take or speaker.")
    return spec

def pcm_wav(samples, rate):
    import numpy as np
    x=np.asarray(samples,dtype=np.float32).reshape(-1)
    rate=int(rate)
    if not 8000<=rate<=96000 or not rate/20<len(x)<rate*55 or not np.isfinite(x).all():
        raise ValueError("Invalid audio from the local model. Try a shorter line.")
    peak=float(np.max(np.abs(x)))
    if peak<0.0001:
        raise ValueError("Silent take. Try a longer phrase.")
    if peak>0.98:
        x=x*(0.98/peak)
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setnchannels(1)
        w.setframerate(rate)
        w.setsampwidth(2)
        w.writeframes(np.rint(32767*x).astype("<i2").tobytes())
    return buf.getvalue()

class LocalVoice:
    def __init__(self,force_cpu=False):
        offline()
        self.cpu=force_cpu
        self.model=None
        self.device="MLX" if IS_MAC else "PyTorch"

    def load(self):
        if self.model is not None:
            return
        validate_model(MODEL)
        print("Loading the local model. This can take a minute...",flush=True)
        if IS_MAC:
            from mlx_audio.tts.utils import load_model
            self.model=load_model(str(MODEL))
        else:
            import torch
            from qwen_tts import Qwen3TTSModel
            gpu=not self.cpu and torch.cuda.is_available()
            self.device="cuda:0" if gpu else "cpu"
            dtype=(torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16) if gpu else torch.float32
            if not gpu:
                print("Using the CPU. Short calls may take several minutes.",flush=True)
            self.model=Qwen3TTSModel.from_pretrained(str(MODEL),device_map=self.device,
                        dtype=dtype,attn_implementation="sdpa",local_files_only=True)
        print("Ready on",self.device,flush=True)

    def render(self,spec,seed):
        import numpy as np
        self.load()
        # Same speaker and instruction for both takes. The seed varies the delivery.
        tokens=min(410,max(96,35+len(spec["text"].split())*10))
        if IS_MAC:
            import mlx.core as mx
            mx.random.seed(seed)
            chunks=[]
            for part in self.model.generate(text=spec["text"],voice=spec["speaker"],lang_code="english",
                instruct=spec["direction"],max_tokens=tokens,temperature=0.88,verbose=False):
                chunks.append(np.asarray(part.audio,dtype=np.float32).reshape(-1))
                rate=int(getattr(part,"sample_rate",None) or self.model.sample_rate)
            if not chunks:
                raise ValueError("The model returned no audio.")
            return pcm_wav(np.concatenate(chunks),rate)
        import torch
        torch.manual_seed(seed)
        with torch.inference_mode():
            sounds,rate=self.model.generate_custom_voice(text=spec["text"],speaker=spec["speaker"],
                language="English",instruct=spec["direction"],max_new_tokens=tokens,
                do_sample=True,temperature=0.88)
        return pcm_wav(sounds[0],rate)

    def create(self,values,dest=OUT):
        spec=parse_request(values)
        seed=secrets.randbelow(2**31)
        blob=self.render(spec,seed)
        dest.mkdir(parents=True,exist_ok=True)
        prefix="%s_%s_%s_%s_%08x"%(spec["id"],spec["slot"],spec["speaker"],time.strftime("%Y%m%d-%H%M%S"),seed)
        with (dest/(prefix+".wav")).open("xb") as f:
            f.write(blob)
        detail={**spec,"seed":seed,"device":self.device,"model":REPOS[BACKEND]}
        with (dest/(prefix+".json")).open("x",encoding="utf8") as f:
            json.dump(detail,f,indent=2,ensure_ascii=False)
        print("Saved",prefix+".wav",flush=True)
        return blob,prefix
