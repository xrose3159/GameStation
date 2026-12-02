import argparse
import json
import os
from pathlib import Path
import time
from .adapters import create
from .runner import Runner, DEFAULT_TOKENS, VARIANTS


class SmokeProvider:
    """Explicit fixed test inputs; no perception/strategy, network or credentials."""
    metadata={'model':'offline-fixed-actions','transport':'offline','sdk_retries':0}
    def __init__(self,game):self.game=game;self.index=0;self.stage=0
    def complete(self,messages,tools,timeout):
        time.sleep(min(.15,timeout))
        obs=json.loads(messages[-1]['content'][0]['text'])['observation']
        self.index+=1;args={'observation_id':obs['observation_id']}
        if self.game=='osu':
            name='timed_keys';args.update(events=[{'at_ms':0,'keys':['s','d','space']},{'at_ms':100,'keys':['space']},{'at_ms':200,'keys':[]}])
            if self.index%8!=1:name='observe';args={}
        else:
            name='observe';args={};state=obs['state'];choices=state.get('choices',[])
            if any(c['id']=='dialog:0' and 'Talk' in c.get('text','') for c in choices):
                name='choose_option';args={'observation_id':obs['observation_id'],'option_id':'dialog:0'}
            elif any(c['id']=='dialog:1' and '100' in c.get('text','') for c in choices):
                name='choose_option';args={'observation_id':obs['observation_id'],'option_id':'dialog:1'}
            elif any(c['id']=='dialog:0' and 'Leave' in c.get('text','') for c in choices):
                name='choose_option';args={'observation_id':obs['observation_id'],'option_id':'dialog:0'}
            elif any(c['id']=='map:0:0' for c in choices):
                name='choose_option';args={'observation_id':obs['observation_id'],'option_id':'map:0:0'}
            elif state.get('end_turn_enabled') and state.get('screen')=='NONE':
                card=next((c for c in state.get('hand',[]) if c['card_id']=='Strike_R'),None)
                if card and state.get('energy',0)>0 and state.get('enemies'):
                    name='play_card';args={'observation_id':obs['observation_id'],'card_id':card['id'],'target_id':state['enemies'][0]['id']}
                else:name='end_turn';args={'observation_id':obs['observation_id']}
        # Explicit observation cadence is part of this offline test policy too.
        if name=='observe' and self.index%2==0:
            args={'observe_after_ms':200}
        else:
            args['observe_after_ms']=(150 if name=='observe' else 1500 if name=='end_turn' else
                                      400)
        return {'choices':[{'message':{'tool_calls':[{'id':str(self.index),'type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}}]}
    def close(self):pass


def doctor(game):
    import importlib.util
    from integrations.assets import asset_path
    checks={name:importlib.util.find_spec(name) is not None for name in ['PIL','numpy','Xlib','websocket']}
    paths={'spire':'slay-the-spire-linux/game/Slay the Spire/desktop-1.0.jar',
           'osu':'osu-lazer/app/usr/bin/osu.Game.dll'}
    installed={'spire':Path(os.environ.get('SPIRE_GAME_DIR',''))/'desktop-1.0.jar',
               'osu':Path(os.environ.get('OSU_GAME_ROOT',''))/'app/usr/bin/osu.Game.dll'}
    checks['original_assets']=installed[game].is_file() or asset_path(paths[game]).exists()
    if game=='osu':checks['mono_build_tools']=Path(os.environ.get('GAMEBENCH_MONO_ROOT','/root/.cache/gamebench-harness/mono/root'),'usr/bin/mono').exists()
    return {'game':game,'ready':all(checks.values()),'checks':checks,'model_calls':0,
            'note':'Dependency check only; smoke verifies actual original-game GPU and input.'}


def main():
    parser=argparse.ArgumentParser(description='Real-time original-game harness; smoke is offline')
    parser.add_argument('command',choices=['doctor','smoke','run'])
    parser.add_argument('--game',choices=['spire','osu'],required=True)
    parser.add_argument('--clock-mode',choices=['decision_pause','realtime'],default=None,
                        help='Native games use decision_pause')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--profile',type=Path,help='Explicit JSON model profile; only run sends model requests')
    parser.add_argument('--wall-seconds',type=float,default=None)
    parser.add_argument('--max-calls',type=int,default=None)
    parser.add_argument('--timeout',type=float,default=30)
    parser.add_argument('--max-output-tokens',type=int)
    parser.add_argument('--variant',choices=list(VARIANTS),default='full')
    parser.add_argument('--tool-mode',choices=['gui','hybrid'],default=None)
    parser.add_argument('--eval-scheme',choices=['pure_gui','gui_harness','legacy'],default='gui_harness',help='GUI only, GUI plus game-specific tools/history/notes, or legacy experiments; new schemes disable crops and automatic plans')
    parser.add_argument('--backend',choices=['native','vista'],default='native',
                        help='native local harness or the actual upstream VISTA core with API transport')
    parser.add_argument('--latency-ms',type=float,default=0)
    parser.add_argument('--seed',default='20261013')
    args=parser.parse_args()
    from harness.eval_schemes import resolve_tool_mode
    try:args.tool_mode=resolve_tool_mode(args.eval_scheme,args.tool_mode)
    except ValueError as exc:parser.error(str(exc))
    if args.command=='doctor':
        result=doctor(args.game)
        if args.backend=='vista':
            from .vista_backend import doctor as vista_doctor
            try:result['vista']=vista_doctor()
            except Exception as exc:result['vista']={'ready':False,'error':str(exc)}
            result['ready']=result['ready'] and result['vista']['ready']
        print(json.dumps(result,indent=2));return 0 if result['ready'] else 1
    if args.output is None:parser.error('--output is required')
    wall=args.wall_seconds if args.wall_seconds is not None else ({'spire':12,'osu':15}[args.game] if args.command=='smoke' else {'spire':7200,'osu':240}[args.game])
    calls=args.max_calls if args.max_calls is not None else (100 if args.command=='smoke' else 500)
    import math
    if not all(math.isfinite(v) and v>0 for v in (wall,calls,args.timeout)):parser.error('Budgets must be finite and positive')
    if not math.isfinite(args.latency_ms) or args.latency_ms<0:parser.error('Invalid latency')
    if args.max_output_tokens is not None and args.max_output_tokens<1:parser.error('Output tokens must be positive')
    if args.command=='smoke':
        if args.tool_mode=='gui':
            from integrations.suite import OfflineProvider
            provider=OfflineProvider(args.game,'gui')
        else:provider=SmokeProvider(args.game)
    else:
        if not args.profile:parser.error('run requires an explicit --profile JSON file')
        from integrations.native_spire.runner import Gateway
        profile=json.loads(args.profile.read_text())
        key='max_output_tokens' if profile.get('transport')=='responses' else 'max_tokens'
        options=profile.setdefault('request_options',{})
        options[key]=args.max_output_tokens or options.get(key,DEFAULT_TOKENS[args.game])
        provider=Gateway(profile,args.timeout)
    runner_class=Runner
    if args.backend=='vista':
        from .vista_backend import VistaRunner, VistaSmokeProvider
        runner_class=VistaRunner
        if args.command=='smoke':provider=VistaSmokeProvider(provider)
    clock_mode=args.clock_mode or 'decision_pause'
    if clock_mode!='decision_pause':parser.error('Native games require decision_pause')
    if clock_mode=='decision_pause':
        from .decision_pause import PausedSmokeProvider
        from .task_clock import TaskRunner,TaskVistaRunner
        runner_class=TaskVistaRunner if args.backend=='vista' else TaskRunner
        if args.command=='smoke':provider=PausedSmokeProvider(provider)
    if clock_mode=='decision_pause':
        from .automatic_recovery import recovery_class
        class RecoveringRunner(recovery_class(),runner_class):pass
        runner_class=RecoveringRunner
    result=runner_class(create(args.game,tool_mode=args.tool_mode),provider,args.output,wall_seconds=wall,max_calls=calls,
        timeout=args.timeout,variant=args.variant,latency_ms=args.latency_ms,eval_scheme=args.eval_scheme).run(seed=args.seed)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 1 if result['status']=='error' else 0

if __name__=='__main__':raise SystemExit(main())
