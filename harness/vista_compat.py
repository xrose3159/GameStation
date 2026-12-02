"""Host-side mapping to VISTA's public contracts, without a runtime dependency.

Targets c97c354f0a8948256545a3e8850a1848f8e5b8c1. This is an independent
API adaptation, not an official CLI reproduction. This converter does not copy
VISTA source; the actual vendored core backend lives in vista_backend.py.
Only pass this facade's serialised outputs to an untrusted agent process.
"""
import json
from . import VERSION
from .contracts import encode


class VistaContracts:
    def __init__(self,contracts=None):
        if contracts is None:
            from vista.core import contracts
        self.c=contracts

    def observation(self,observation):
        c=self.c;items=[]
        for index,frame in enumerate(observation.frames):
            kind=c.EvidenceKind.DERIVED if frame.derived_from else (
                c.EvidenceKind.CURRENT if index==len(observation.frames)-1 else c.EvidenceKind.HISTORICAL)
            visual=c.Visual(view='screen',source_id=frame.id,data=encode(frame.image),
                width=frame.image.width,height=frame.image.height,derived_from=frame.derived_from,
                transform={'captured_at':frame.captured_at,'origin':frame.origin,'coordinates':'source_pixels'})
            items.append(c.Observation(moment=frame.id,views=(visual,),kind=kind))
        return c.ObservationBundle(observations=tuple(items))

    def task(self,observation,objective):
        return self.c.PublicTask(task_id=f'gamebench/{observation.game}/{VERSION}',objective=objective,
            context=observation.public(),observation=self.observation(observation))

    def tools(self,definitions,handler):
        c=self.c;bindings=[]
        for definition in definitions:
            f=definition['function'];name=f['name']
            memory=name=='write_note';read=name in ('history','inspect_frame','inspect_object','observe')
            capability=(c.Capability.MEMORY if memory else c.Capability.INSPECTION if read else c.Capability.ACTION)
            effect=c.Effect.MEMORY if memory else c.Effect.NONE if read else c.Effect.ENVIRONMENT
            spec=c.ToolSpec(name=name,description=f['description'],input_schema=f['parameters'],
                capability=capability,effect=effect,max_images=2,costs={'game_decisions':1})
            bindings.append(c.ToolBinding(spec=spec,handler=lambda args,n=name:handler(n,args)))
        return tuple(bindings)

    def reply(self,result,observation,*,success=True,finished=False):
        return self.c.ToolReply(text=json.dumps({'result':result,'observation':observation.public()},ensure_ascii=False),
            success=success,observation=self.observation(observation),finished=finished)
