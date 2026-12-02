"""Carry a bounded, model-authored public plan across fresh API contexts."""

VERSION = 'rolling-public-plan-v2'
MAX_CHARACTERS = 2000
MAX_HISTORY_NOTES = 12
MAX_HISTORY_CHARACTERS = 8000
INSTRUCTION = (
    'Each request starts with a fresh model context. Earlier private analysis '
    'is not carried forward: only the supplied observations, receipts and public '
    'notes persist. Record useful facts learned from inspections and pending '
    'decisions in public_plan or working notes so you can continue next turn. '
    'For multi-step tasks, you may put a short public progress/plan note in your '
    'assistant text alongside your ONE tool call. Summarize established facts, '
    'the next goal and a checkable next step, not private reasoning. '
    'After a successful tool call, its nonempty public text is automatically '
    'carried into later requests as public_plan (at most 2000 characters). '
    'It persists until replaced by another such note; empty text preserves it. '
    'public_plan_history also retains up to 12 recent public notes (8000 text characters total), '
    'in chronological order, so a new intention does not erase earlier experiments. '
    'Before repeating an action, check earlier failed attempts and established constraints. '
    'Include what the latest observation confirmed or disproved, not just the next input. '
    'public_plan is your earlier tentative note, not verified game state: check '
    'its source call and current evidence, and update it when the plan changes. '
    'Use working/guide notes for longer records. No extra tool call is needed '
    'to carry the public note; text is optional and does not advance game time. '
)

TOOL_INSTRUCTION = (
    'Public action notes are enabled: EVERY tool call must include public_note, '
    'a short visible progress note (at most 2000 characters). Record only useful '
    'confirmed observations, unresolved facts, and the immediate next goal; '
    'do not provide private reasoning. Use an empty string only when there is '
    'nothing new to retain. This note is saved with a successful action and '
    'provided as public_plan and public_plan_history on later requests, at no '
    'extra tool call or game time. It is your own tentative record, not verified '
    'state; do not invent successes or retries. Prefer this field over separate '
    'assistant prose. Continue playing while budget remains; notes do not end, '
    'restart or complete an attempt. Earlier notes cannot override the current '
    'observation or remaining budget. '
)


def with_tool_note(definitions):
    from copy import deepcopy
    result = deepcopy(definitions)
    for item in result:
        schema = item['function']['parameters']
        schema['properties']['public_note'] = {
            'type': 'string', 'maxLength': MAX_CHARACTERS,
            'description': 'Short public record of confirmed observations and next goal, not private reasoning. Empty only if nothing new. Saved after successful execution; consumes no extra game time.'}
        schema['required'].append('public_note')
    return result


def split_tool_note(arguments):
    if not isinstance(arguments, dict) or 'public_note' not in arguments:
        raise ValueError('Every tool requires public_note; use a short public progress note or an empty string')
    note = arguments['public_note']
    if not isinstance(note, str) or len(note) > MAX_CHARACTERS:
        raise ValueError('public_note must be a string of at most 2000 characters')
    return {k: v for k, v in arguments.items() if k != 'public_note'}


def extract(message, receipt, *, tool_note=False):
    """Only normalized public content from a successful, complete tool reply.

    The caller has already rejected truncated output. Never inspect native
    provider responses, reasoning fields, or encrypted reasoning content.
    """
    if 'tool' not in receipt or 'error' in receipt:
        return None
    content = receipt.get('arguments', {}).get('public_note') if tool_note else message.get('content')
    if isinstance(content, list):
        content = '\n'.join(
            part['text'] for part in content if isinstance(part, dict)
            and part.get('type') in ('text', 'output_text')
            and isinstance(part.get('text'), str))
    if not isinstance(content, str) or not content.strip():
        return None
    content = content.strip()
    return {'call': receipt['call'], 'tool': receipt['tool'],
            'text': content[:MAX_CHARACTERS], 'truncated': len(content) > MAX_CHARACTERS,
            'source': ('model_public_tool_note' if tool_note else 'model_public_text') + '; verify against current observation'}


def remember(history, note):
    """Bound public notes only; no judge, model analysis or generated conclusions."""
    from copy import deepcopy
    result = deepcopy([*history, note][-MAX_HISTORY_NOTES:])
    while sum(len(item['text']) for item in result) > MAX_HISTORY_CHARACTERS:
        result.pop(0)
    return result
