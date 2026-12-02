"""Append observers only; all original physics, entities and outputs are preserved."""
import hashlib
import re
import struct


def instrument(source, destination, config):
    original = source.read_bytes()
    data = bytearray(original)
    if data[:4] != b'VBSP':
        raise ValueError('Invalid original Portal BSP')
    start, length = struct.unpack_from('<ii', data, 8)
    entities = bytes(data[start:start+length]).rstrip(b'\0').decode('ascii')
    definitions = config['milestones'] + [dict(config['exit'], id='native_exit')]
    seen = {}

    def observer(match):
        block = match[0]
        pairs = re.findall(r'"([^"\n]+)" "([^"\n]*)"', block)
        values = dict(pairs)
        for item in definitions:
            if values.get('hammerid') != item['hammerid']:
                continue
            key = item['id']
            if key in seen or any(values.get(k) != v for k, v in item['contract'].items()):
                raise ValueError('Changed or ambiguous native contract: ' + key)
            # Pickup is an existing prop_physics output even when no map wiring uses it.
            if item['event'] != 'OnPlayerPickup' and item['event'] not in values:
                raise ValueError('Missing native event: ' + key)
            if item.get('guard_output') and (item['event'], item['guard_output']) not in pairs:
                raise ValueError('Native completion wiring changed')
            marker = 'GAMEBENCH_PORTAL_NATIVE_EXIT' if key == 'native_exit' else 'GAMEBENCH_PROGRESS_' + key
            block = block[:-1] + f'"{item["event"]}" "gamebench_exit_observer,Command,echo {marker},0,-1"\n}}'
            seen[key] = dict(hammerid=item['hammerid'], event=item['event'], contract=item['contract'])
        return block

    patched = re.sub(r'\{[^{}]*\}', observer, entities)
    if set(seen) != {d['id'] for d in definitions}:
        raise ValueError('Missing Portal task entities')
    for name, field, expected in [('filter_weight_box', 'filtername', 'box'),
                                  ('filter_combine_ballpermit_alt', 'balltype', '3')]:
        filters = [dict(re.findall(r'"([^"\n]+)" "([^"\n]*)"', b))
                   for b in re.findall(r'\{[^{}]*\}', entities)]
        matches = [f for f in filters if f.get('targetname') == name]
        if len(matches) != 1 or matches[0].get(field) != expected:
            raise ValueError('Original activator filter changed: ' + name)
    patched += '\n{\n"classname" "point_servercommand"\n"targetname" "gamebench_exit_observer"\n"origin" "0 0 0"\n}\n'
    raw = patched.encode('ascii') + b'\0'
    offset = len(data)
    data.extend(raw)
    struct.pack_into('<ii', data, 8, offset, len(raw))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return dict(source_bsp_sha256=hashlib.sha256(original).hexdigest(),
                instrumented_bsp_sha256=hashlib.sha256(data).hexdigest(),
                map=config['map'], version=config['collector'], native_trigger_contracts=seen)
