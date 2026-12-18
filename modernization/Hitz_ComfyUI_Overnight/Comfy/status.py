"""Local status viewer and cooperative stop for the batch in the selected voice kit."""
import json,os,sys,webbrowser
from pathlib import Path
here=Path(__file__).resolve().parent
settings=here/'linked-kit.json'
kit=Path(json.loads(settings.read_bytes())['kit']) if settings.is_file() else here.parent
d=kit/'Overnight'
if not (d/'Status.html').is_file():raise SystemExit('Run workflow 06 or 07 in ComfyUI first. Voice folder: '+str(kit))
if '--pause' in sys.argv:
    import re
    active=(d/'current.txt').read_text('utf8').strip()
    if not re.fullmatch(r'\d{8}-\d{6}_[a-f0-9]{8}',active):raise SystemExit('No matching current job.')
    job=d/'Jobs'/active
    if (job/'Summary.txt').exists() or (job/'error.txt').exists():raise SystemExit('This job has already stopped.')
    (job/'STOP').touch()
    print('Stop requested. Rerun the same workflow later to continue.')
else:
    print('Status file:',d/'Status.html')
    if os.name=='nt':os.startfile(d/'Status.html')
    else:webbrowser.open((d/'Status.html').as_uri())
