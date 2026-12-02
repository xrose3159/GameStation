import argparse
import json
from .session import OsuSession

p=argparse.ArgumentParser(description='Original osu!mania task-entry check; no model or score evaluation')
p.add_argument('command',choices=['entry-smoke']);p.add_argument('--output',required=True)
a=p.parse_args();session=OsuSession(a.output)
try:
    print(json.dumps(session.start()),flush=True)
finally:session.close()
