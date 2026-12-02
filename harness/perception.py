"""Conservative pixel-only 7K note candidates. Never imports chart or game state."""
import numpy as np

LANES=(437,495,553,640,726,784,842)
KEYS=('s','d','f','space','j','k','l')
RECEPTOR=585


def heads(frame):
    if frame.image.size!=(1280,720):raise ValueError('7K detector requires pinned 1280x720 skin')
    rgb=np.asarray(frame.image.convert('RGB'))
    notes=[]
    for lane,x in enumerate(LANES):
        band=rgb[30:565,x-19:x+20].astype(np.int16)
        # Coloured wide note body, with sufficient brightness; no background OCR.
        color=(band.max(2)-band.min(2)>65)&(band.max(2)>170)
        rows=np.where(color.sum(1)>=27)[0]+30
        groups=[]
        for y in rows:
            # The skin's white chevron can cut a 1–2 pixel gap in one head.
            if not groups or y>groups[-1][-1]+3:groups.append([])
            groups[-1].append(int(y))
        for group in groups:
            if len(group)<2:continue
            # Large connected regions may be long-note bodies, not extra tap heads.
            notes.append({'lane':lane+1,'key':KEYS[lane],'y':group[-1],
                'visible_top_y':group[0], 'kind':'hold_candidate' if len(group)>40 else 'tap_candidate',
                'tail_y':group[0] if len(group)>40 and group[0]>30 else None,
                'tail_clipped':len(group)>40 and group[0]==30,
                'evidence':{'frame_id':frame.id,'region':[x-19,group[0],39,group[-1]-group[0]+1]},
                'confidence':'candidate'})
    return notes


def perceive(frames, *, elapsed_seconds=None):
    latest=frames[-1];notes=heads(latest)
    older=heads(frames[0]) if len(frames)>1 else []
    dt=latest.captured_at-frames[0].captured_at if elapsed_seconds is None else elapsed_seconds
    for note in notes:
        candidates=[(note['y']-old['y'])/dt for old in older
            if old['lane']==note['lane'] and dt>.02 and 0<note['y']-old['y']<dt*2200]
        # Ambiguous matching is explicitly unknown, never an invented chart ETA.
        velocity=candidates[0] if len(candidates)==1 and candidates[0]>30 else None
        note.update(velocity_px_s=velocity,eta_ms=(RECEPTOR-note['y'])/velocity*1000 if velocity else None,
                    eta_uncertainty_ms=max(12,dt*1000/2) if velocity else None,
                    motion_evidence=[f.id for f in frames] if velocity else [])
    return {'schema':'screen-7k-candidates-v1','lanes':list(LANES),'keys':list(KEYS),
            'receptor_y':RECEPTOR,'notes':notes,'future_notes_available':False,
            'limitations':'Pixel candidates can miss or merge notes. Unknown velocity/tail is null; inspect images.'}
