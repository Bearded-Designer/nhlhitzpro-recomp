"""One-time online setup. The studio, pilot and launcher never call an online model."""
import venv,sys,subprocess,os
from voices import ROOT,REPOS,weights,verify

def run(*args):
    subprocess.run(list(map(str,args)),cwd=ROOT,check=True)
def main():
    if '--files' in sys.argv:
        from huggingface_hub import snapshot_download
        for kind in REPOS:
            if '--reference-only' in sys.argv and kind=='voice_design':continue
            try:verify(kind)
            except (ValueError,OSError):
                print('Downloading',REPOS[kind],flush=True)
                snapshot_download(repo_id=REPOS[kind],local_dir=str(weights(kind)),token=False,
                        allow_patterns=['*.json','*.safetensors','*.txt','speech_tokenizer/*.json','speech_tokenizer/*.safetensors','README.md','LICENSE*'],max_workers=3)
                verify(kind)
        return
    if sys.version_info[:2] not in ((3,11),(3,12)) or sys.maxsize<2**32:
        raise SystemExit('Use 64-bit Python 3.12 or 3.11 for Windows.')
    env=ROOT/'.venv'; exe=env/'Scripts'/'python.exe'
    os.environ.update(HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',GRADIO_ANALYTICS_ENABLED='False')
    if not exe.is_file():venv.EnvBuilder(with_pip=True).create(env)
    pip=[exe,'-m','pip','--disable-pip-version-check','install']
    run(*pip,'--upgrade','pip')
    run(*pip,'torch==2.9.1','torchaudio==2.9.1','--index-url','https://download.pytorch.org/whl/cu128')
    run(*pip,'qwen-tts==0.1.1','numpy<2.4','huggingface_hub>=0.34,<1.0','scipy','soundfile')
    run(exe,'-m','pip','check')
    run(exe,'-c','import torch; from qwen_tts import Qwen3TTSModel; assert torch.cuda.is_available(), "CUDA unavailable. Check your NVIDIA driver."; print("GPU:",torch.cuda.get_device_name(0))')
    run(exe,'install_local.py','--files',*sys.argv[1:])
    print('Ready. Run Make_Pilot.cmd or Studio.cmd. You can disconnect now.')
if __name__=='__main__':main()
