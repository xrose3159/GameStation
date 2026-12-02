"""Keep the original BSP lumps; append only an observer to its native exit trigger."""
import hashlib
import json
from pathlib import Path
import re
import struct

MAP='testchmb_a_14_advanced'

def instrument_map(source,destination):
    data=bytearray(source.read_bytes())
    if data[:4]!=b'VBSP':raise ValueError('Invalid original Portal BSP')
    start,length=struct.unpack_from('<ii',data,8)
    entities=bytes(data[start:start+length]).rstrip(b'\0').decode('ascii')
    matched=[]
    def observer(match):
        block=match[0]
        if '"targetname" "a14_a15_trigger_elevator_close"' not in block:return block
        if '"OnTrigger" "bonus,Complete,,2,-1"' not in block:raise ValueError('Original advanced chamber completion output changed')
        matched.append(block)
        return block[:-1]+'"OnTrigger" "gamebench_exit_observer,Command,echo GAMEBENCH_PORTAL_NATIVE_EXIT,2,-1"\n}'
    patched=re.sub(r'\{[^{}]*\}',observer,entities)
    if len(matched)!=1:raise ValueError('Expected one native advanced chamber exit')
    patched+='\n{\n"classname" "point_servercommand"\n"targetname" "gamebench_exit_observer"\n"origin" "0 0 0"\n}\n'
    raw=patched.encode('ascii')+b'\0';offset=len(data);data.extend(raw);struct.pack_into('<ii',data,8,offset,len(raw))
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
    return {'source_bsp_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'instrumented_bsp_sha256':hashlib.sha256(data).hexdigest(),'observer':'original a14_a15_trigger_elevator_close OnTrigger at 2 seconds, same delay as bonus Complete','map':MAP}


def instrument_progress(path):
    """Append read-only outputs to original filtered triggers, preserving game outputs.

    Player triggers are natively restricted to clients (spawnflags=1). The two
    object triggers retain the original energy-ball and weighted-cube filters.
    """
    spec=json.loads((Path(__file__).resolve().parents[2]/'tasks/scoring/fine-v3.json').read_text())['games']['portal']['milestones']
    data=bytearray(path.read_bytes());start,length=struct.unpack_from('<ii',data,8)
    entities=bytes(data[start:start+length]).rstrip(b'\0').decode('ascii');seen={}
    def extend(match):
        block=match[0];values=dict(re.findall(r'"([^"\n]+)" "([^"\n]*)"',block))
        for milestone in spec:
            target,event=milestone['native_event'].split(':')
            if '@' in target:
                cls,position=target.split('@');matches=values.get('classname')==cls and values.get('origin')==position.replace(',',' ')
            else:matches=values.get('targetname')==target
            if not matches:continue
            key=milestone['id']
            if key in seen:raise ValueError('Ambiguous native Portal milestone '+key)
            if key=='energy_catcher':
                if values.get('filtername')!='filter_combine_ballpermit_alt' or values.get('spawnflags')!='8':raise ValueError('Changed native ball filter')
            elif key=='cube_switch':
                if values.get('filtername')!='filter_boxes' or values.get('spawnflags')!='76':raise ValueError('Changed native cube filter')
            elif values.get('spawnflags')!='1':raise ValueError('Milestone is not a native player-only trigger: '+key)
            if event not in values:raise ValueError('Missing original trigger output '+key)
            seen[key]={'event':milestone['native_event'],'hammerid':values.get('hammerid'),'filtername':values.get('filtername'),'spawnflags':values['spawnflags']}
            block=block[:-1]+f'"{event}" "gamebench_exit_observer,Command,echo GAMEBENCH_PROGRESS_{key},0,-1"\n}}'
        return block
    patched=re.sub(r'\{[^{}]*\}',extend,entities)
    if set(seen)!={m['id'] for m in spec}:raise ValueError('Missing native Portal milestones')
    for target,field,expected in [('filter_boxes','filtername','box'),('filter_combine_ballpermit_alt','balltype','3')]:
        blocks=[dict(re.findall(r'"([^"\n]+)" "([^"\n]*)"',b)) for b in re.findall(r'\{[^{}]*\}',entities)]
        filters=[b for b in blocks if b.get('targetname')==target]
        if len(filters)!=1 or filters[0].get(field)!=expected:raise ValueError('Original milestone activator filter changed')
    raw=patched.encode('ascii')+b'\0';offset=len(data);data.extend(raw);struct.pack_into('<ii',data,8,offset,len(raw));path.write_bytes(data)
    return {'version':'portal-native-milestones-v1','instrumented_bsp_sha256':hashlib.sha256(data).hexdigest(),'native_trigger_contracts':seen}
