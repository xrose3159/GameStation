"""Passive receipts: preserve all original entities, outputs and geometry lumps."""
import hashlib,re,struct

def instrument(source,destination,config):
    original=source.read_bytes()
    if hashlib.sha256(original).hexdigest()!=config['source_bsp_sha256']:raise ValueError('Changed original Portal BSP')
    data=bytearray(original);offset,length=struct.unpack_from('<ii',data,8)
    entities=data[offset:offset+length].rstrip(b'\0').decode('ascii');seen={};observers=[]
    definitions=config['milestones']+[config['exit']]
    def marker(ident,value=True):return 'GAMEBENCH_SIGNAL_'+ident+'_'+str(int(value))+'_END'
    def echo(event,message):return f'"{event}" "gamebench_exit_observer,Command,echo {message},0,-1"\n'
    def patch(match):
        block=match[0];pairs=re.findall(r'"([^"\n]+)" "([^"\n]*)"',block);v=dict(pairs)
        for item in definitions:
            if v.get('hammerid')!=item['hammerid']:continue
            ident=item['id'];event=item['event']
            if ident in seen or any(v.get(k)!=x for k,x in item['contract'].items()):raise ValueError('Original Portal contract changed: '+ident)
            if item.get('observer')=='passive_brush':
                # Only our own trigger receives these outputs. Its collision is
                # trigger-only; no original enablement/filter/gameplay is changed.
                fields={'classname':'trigger_multiple','targetname':'gamebench_region_'+ident,'model':v['model'],
                        'origin':item['origin'],'spawnflags':'8' if item.get('object_filter') else '1','StartDisabled':'0','wait':'0.01'}
                if item.get('object_filter'):fields['filtername']=item['object_filter']
                output='\n{\n'+''.join(f'"{k}" "{x}"\n' for k,x in fields.items())
                output+=echo('OnStartTouch',marker(ident))
                if not item['latch']:output+=echo('OnEndTouchAll',marker(ident,False))
                observers.append(output+'}\n')
            else:
                guard=item.get('guard_output')
                if guard is None:
                    if not item.get('supported_pickup') or v['classname']!='prop_physics' or event!='OnPlayerPickup':raise ValueError('Unsupported added event')
                elif (event,guard) not in pairs:raise ValueError('Changed native output guard: '+ident)
                message='GAMEBENCH_PORTAL_NATIVE_EXIT' if ident=='native_exit' else marker(item.get('signal',ident),item['value'])
                block=block[:-1]+echo(event,message)+'}'
            seen[ident]={'hammerid':item['hammerid'],'event':event,'contract':item['contract'],'observer':item.get('observer','original_output')}
        return block
    patched=re.sub(r'\{[^{}]*\}',patch,entities)
    if len(seen)!=len(definitions):raise ValueError('Missing original Portal entity')
    rows=[dict(re.findall(r'"([^"\n]+)" "([^"\n]*)"',b)) for b in re.findall(r'\{[^{}]*\}',entities)]
    for name,expected in config['original_filters'].items():
        if [r for r in rows if r.get('targetname')==name]!=[expected]:raise ValueError('Changed original activator filter')
    patched+=''.join(observers)+'\n{\n"classname" "point_servercommand"\n"targetname" "gamebench_exit_observer"\n"origin" "0 0 0"\n}\n'
    raw=patched.encode('ascii')+b'\0';pos=len(data);data.extend(raw);struct.pack_into('<ii',data,8,pos,len(raw))
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
    return {'source_bsp_sha256':hashlib.sha256(original).hexdigest(),'instrumented_bsp_sha256':hashlib.sha256(data).hexdigest(),
            'map':config['map'],'version':config['collector'],'native_trigger_contracts':seen}
