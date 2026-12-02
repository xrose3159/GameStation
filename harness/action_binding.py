"""Bind paused synchronous actions to their captured request observation.

No supplied stale identifier is rewritten. In request mode identifiers are not
model arguments; the owning runner injects its captured observation internally.
"""
from copy import deepcopy


INSTRUCTION = (
    'REQUEST-BOUND ACTIONS: Do not include observation_id in tool arguments. '
    'The harness binds each action to the observation supplied with this request; '
    'simulation remains paused while you '
    'decide. Late or incomplete replies are discarded. Use the CURRENT image '
    'for action coordinates. '
)


def public_tools(definitions):
    result=deepcopy(definitions)
    for item in result:
        schema=item['function']['parameters']
        schema['properties'].pop('observation_id',None)
        schema['required']=[k for k in schema['required'] if k!='observation_id']
    return result


def bind(name,arguments,observation,game_tools):
    if 'observation_id' in arguments:
        raise ValueError('Request-bound tools do not accept observation_id; no supplied identifier was rewritten')
    needs_id=any(t['function']['name']==name and 'observation_id' in t['function']['parameters']['required'] for t in game_tools)
    if not needs_id:return arguments,None
    return {**arguments,'observation_id':observation.id},{'source':'captured_request','observation_id':observation.id}
