"""Active original-game suite: one task selection, preparation, agent and scoring entry."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import time
from harness.storage import write_json_atomic

ROOT=Path(__file__).resolve().parents[1]
CATALOG=ROOT/'tasks/active-suite.json'
ALIASES={'overcooked2':'overcooked2','分手厨房2':'overcooked2','kingdom':'kingdom_rush_frontiers','王国保卫战':'kingdom_rush_frontiers','tower-defense':'tower_defense','保卫萝卜':'tower_defense','kitchen':'overcooked2','baba':'baba_is_you','rally':'art_of_rally','杀戮尖塔':'spire','slay_the_spire':'spire','泰拉瑞亚':'terraria','Portal':'portal'}
ALIASES.update(itb='into_the_breach',breach='into_the_breach',陷阵之志='into_the_breach')


def catalog():
    data=json.loads(CATALOG.read_text())
    games=[t['game'] for t in data['tasks']]
    from .task_bank import GAMES
    expected=GAMES
    if len(games)!=len(expected) or set(games)!=expected or any(t.get('origin')!='external' for t in data['tasks']):
        raise ValueError('Active suite requires the registered original external games')
    return data


def task_for(game):
    game=ALIASES.get(game,game)
    for task in catalog()['tasks']:
        if task['game']==game or task['id']==game:return task
    raise ValueError('Unknown active game/task; PolyTrack and old web replacements are archived')


def legacy_task_for(value):
    value=ALIASES.get(value,value)
    from .scoring_cache import read_text
    data=json.loads(read_text(ROOT/'tasks/legacy-active-suite-v2.json'))
    for task in data['tasks']:
        if value in (task['game'],task['id']):return task
    raise ValueError('Unknown archived implementation family')


def fixture_check(task):
    fixture=task.get('fixture') or {}
    if 'manifest' not in fixture:return {'ready':True,'type':fixture.get('type','fresh')}
    path=ROOT/fixture['manifest']
    if not path.is_file():return {'ready':False,'reason':'missing starting fixture','path':str(path)}
    manifest=json.loads(path.read_text())
    if manifest.get('task_id')!=task['id']:raise ValueError('Save manifest task mismatch')
    entries=manifest.get('files')
    if not isinstance(entries,dict) or not entries:raise ValueError('Save manifest has no files')
    if not set(fixture.get('required',[]))<=set(entries):raise ValueError('Missing required save components')
    for name,digest in entries.items():
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe save path')
        file=(path.parent/rel).resolve()
        if not file.is_relative_to(path.parent.resolve()) or not file.is_file():raise ValueError('Missing or escaping save file')
        if hashlib.sha256(file.read_bytes()).hexdigest()!=digest:raise ValueError('Save checksum mismatch: '+name)
    return {'ready':True,'manifest':str(path),'note':'Asset integrity only; runtime entry verification is still required'}


def doctor(task):
    game=task['game'];checks={};details={}
    try:
        if game=='into_the_breach':
            from .native_itb.session import game_path, EXE_SHA
            from .native_itb.tasks import verify_task, verify_resources, verify_fixture
            verify_task(task);source=game_path();details['assets']=str(source)
            checks['assets']=hashlib.sha256((source/'Breach').read_bytes()).hexdigest()==EXE_SHA
            verify_resources(source);verify_fixture(task)
            checks['original_rules']=checks['frozen_deployment']=True
            checks['native_adapter']=True
        elif game=='overcooked2':
            from .native_overcooked2.session import game_path
            from .native_overcooked2.tasks import verify_task
            verify_task(task)
            source=game_path();details['assets']=str(source)
            checks['assets']=hashlib.sha256((source/'Overcooked2_Data/Managed/Assembly-CSharp.dll').read_bytes()).hexdigest()==task['original_assembly_sha256']
            checks['native_adapter']=True
        elif game=='kingdom_rush_frontiers':
            from .native_kingdom.session import DEFAULT_GAME, verify_bundled_libraries, sha256
            import os
            assets=Path(os.environ.get('KINGDOM_FRONTIERS_GAME_DIR',DEFAULT_GAME))
            manifest=json.loads((ROOT/'integrations/native_kingdom/manifest.json').read_text())
            verify_bundled_libraries(assets,manifest)
            checks['assets']=sha256(assets/'Kingdom Rush Frontiers')==manifest['executable']['sha256']
            checks['native_adapter']=True
        elif game=='baba_is_you':
            from .native_baba.session import game_path
            details['assets']=str(game_path());checks['assets']=True
        elif game=='art_of_rally':
            from .native_rally.session import game_path
            details['assets']=str(game_path());checks['assets']=True
        elif game=='portal':
            from .native_portal.session import game_path
            from .native_portal.runtime import runtime_path
            details['assets']=str(game_path());details['runtime']=str(runtime_path());checks['assets']=True;checks['native_adapter']=True
        elif game=='terraria':
            from .native_terraria.session import game_path
            details['assets']=str(game_path());checks['assets']=True;checks['native_adapter']=True
        elif game in ('spire','osu'):
            from harness.__main__ import doctor as native_doctor
            result=native_doctor(game);checks.update(result['checks'])
            if game=='osu':
                from .native_osu.session import DOWNLOADS
                charts=json.loads((ROOT/'integrations/native_osu/charts.json').read_text())['charts']
                beatmap=task.get('entry',{}).get('beatmap_id')
                match=[c for c in charts if c.get('beatmap_id')==beatmap]
                checks['chart_archive']=bool(match) and (DOWNLOADS/match[0]['archive_file']).is_file()
                if not match:details['chart_error']='task beatmap is not in charts.json'
        else:
            import os
            root=os.getenv('TERRARIA_GAME_DIR' if game=='terraria' else 'PORTAL_GAME_DIR')
            checks['assets']=bool(root and Path(root).is_dir())
            checks['native_adapter']=False
            details['reason']='Original native game adapter and verified entry fixture still required; old authored Portal is not a substitute'
    except (FileNotFoundError,ImportError,ValueError) as exc:checks['assets']=False;details['reason']=str(exc)
    try:details['fixture']=fixture_check(task);checks['fixture_integrity']=details['fixture']['ready']
    except (ValueError,OSError) as exc:checks['fixture_integrity']=False;details['fixture_error']=str(exc)
    return {'task_id':task['id'],'game':game,'ready_for_smoke':all(checks.values()),'checks':checks,**details,
            'note':'Preflight only. A fresh prepare/smoke must verify the actual native entry; difficulty is not empirically calibrated.'}


class OfflineProvider:
    metadata={'model':'offline-fixed-actions','transport':'offline','sdk_retries':0}
    def __init__(self,game,tool_mode='hybrid'):self.game=game;self.stage=0;self.tool_mode=tool_mode
    def complete(self,messages,tools,timeout):
        obs=json.loads(messages[-1]['content'][0]['text'])['observation']
        game=self.game;name='observe';args={}
        surface={t['function']['name'] for t in tools}
        if 'release_all' in surface:
            # Current-protocol smoke uses the actual public action schema, including implicit binding.
            if 'hold_keys' in surface:
                name='hold_keys';args={'keys':[{'art_of_rally':'up','into_the_breach':'tab'}.get(game,'d' if game!='portal' else 'w')],'duration_ms':250}
            elif 'key_sequence' in surface:
                name='key_sequence';args={'segments':[{'keys':['s','d'],'duration_ms':50},{'keys':[],'duration_ms':200}]}
            elif game=='baba_is_you':name='press_key';args={'key':'right','repeat':1}
            elif 'hover' in surface:name='hover';args={'x':640,'y':360}
            return {'choices':[{'message':{'tool_calls':[{'type':'function','id':'fixed','function':{'name':name,'arguments':json.dumps(args)}}]}}]}
        if self.tool_mode=='gui' or game in ('kingdom_rush_frontiers','overcooked2','into_the_breach'):
            keys={'overcooked2':['d'],'overcooked':['d'],'baba_is_you':['Right'],'art_of_rally':['Up'],'osu':['s','d'],'terraria':['d'],'portal':['w']}.get(game,[])
            args={'observation_id':obs['observation_id'],'advance_ms':500,'events':[{'at_ms':0,'keys':keys,'buttons':[]},{'at_ms':250,'keys':[],'buttons':[]}]}
            if game in ('tower_defense','spire'):args['events'][0].update(buttons=[1],x=640,y=360)
            if game=='into_the_breach':args['events'][0].update(buttons=[1],x=640,y=160)
            return {'choices':[{'message':{'tool_calls':[{'type':'function','id':'fixed','function':{'name':'gui_input','arguments':json.dumps(args)}}]}}]}
        if game=='baba_is_you':name='move';args={'observation_id':obs['observation_id'],'direction':'right'}
        elif game=='art_of_rally':name='drive';args={'observation_id':obs['observation_id'],'throttle':1,'brake':0,'steering':0,'handbrake':0}
        elif game=='portal':name='control';args={'observation_id':obs['observation_id'],'forward':1 if self.stage%3==0 else 0,'strafe':0,'jump':False,'crouch':False,'use':False,'fire':self.stage%3,'yaw':0,'pitch':0};self.stage+=1
        elif game=='terraria':name='control';args={'observation_id':obs['observation_id'],'move':1,'jump':False,'down':False,'use':False,'heal':False,'slot':1,'aim_x':900,'aim_y':300}
        elif game=='tower_defense':name='mouse_click';args={'observation_id':obs['observation_id'],'x':640,'y':360}
        elif game=='overcooked':name='move';args={'observation_id':obs['observation_id'],'direction':'right'}
        args['advance_ms']=2000 if game=='art_of_rally' else 500 if game!='baba_is_you' else 100
        return {'choices':[{'message':{'tool_calls':[{'type':'function','id':'fixed','function':{'name':name,'arguments':json.dumps(args)}}]}}]}
    def close(self):pass


def prepare_task(task,output,tool_mode=None,eval_scheme='legacy'):
    from harness.eval_schemes import resolve_tool_mode,metadata
    tool_mode=resolve_tool_mode(eval_scheme,tool_mode)
    from harness.adapters import create
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    adapter=create(task['game'],tool_mode=tool_mode)
    try:
        adapter.start(output/'game',**task_start_options(task))
        obs=adapter.observation();obs.frames[-1].image.save(output/'first-observation.png')
        evidence={'task':task,'metadata':adapter.metadata,'evaluation_scheme':metadata(eval_scheme),'public_observation':obs.public(),'status':'ready','model_calls':0}
        if getattr(adapter,'native_decision_clock',False):
            before=adapter.judge();before_clock=adapter.session.clock.state() if hasattr(adapter.session,'clock') and adapter.session.clock else None
            time.sleep(1);after=adapter.judge()
            if before_clock is not None and before_clock!=adapter.session.clock.state():raise RuntimeError('Native clock advanced during paused handoff')
            keys=('native_time_ms','game_advance_ms','x','y','z') if task['game']=='art_of_rally' else ('ticks_elapsed','x','y','hp','world_time','bosses','projectile_states') if task['game']=='terraria' else ('ticks_elapsed','native_tick','x','y','z','hp') if task['game']=='portal' else ('level','won','moves','undos','restarts','revision') if task['game']=='baba_is_you' else ('floor','hp','observed_at_ms') if task['game']=='spire' else ('judgement_events','score','earned_base_score') if task['game']=='osu' else ('ticks_elapsed',)
            if task['game']=='kingdom_rush_frontiers' and before!=after:raise RuntimeError('Native Kingdom Rush changed during paused handoff')
            if task['game']=='overcooked2' and before!=after:raise RuntimeError('Native Overcooked changed during paused handoff')
            if task['game']=='into_the_breach' and before!=after:raise RuntimeError('Native Into the Breach changed during paused handoff')
            if any(before.get(k)!=after.get(k) for k in keys):raise RuntimeError('Game advanced during paused handoff')
            evidence['pause_check']={'seconds':1,'unchanged_fields':keys}
        (output/'prepare.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
        return evidence
    finally:adapter.close()


def task_start_options(task):
    options={'seed':task['entry'].get('seed','20261013')}
    if task['game']=='spire' and task.get('scoring_protocol')=='spire-gradient-four-act-v2':options['spire_task_id']=task['id']
    if task['game']=='overcooked2':options['overcooked_task_id']=task['id']
    if task['game']=='into_the_breach':options['itb_task_id']=task['id']
    if task['game']=='baba_is_you':
        if task.get('scoring_protocol')=='baba-gradient-native-causal-v1':options['baba_task_id']=task['id']
        from integrations.native_baba.session import LEVELS
        matches=[key for key,(level,title) in LEVELS.items() if level==task['entry'].get('level')]
        if len(matches)!=1:raise ValueError('Unknown original Baba task level')
        options['baba_level']=matches[0]
    if task['game']=='kingdom_rush_frontiers':
        options['kingdom_level']=task['entry']['level']
        if task.get('scoring_protocol')=='kingdom-gradient-wave-lineage-v1':options['kingdom_task_id']=task['id']
    if task['game']=='overcooked':options['kitchen_scenario']=task['entry']['map']
    if task['game']=='tower_defense':options['defense_scenario']=task['entry']['map']
    if task['game']=='osu' and task.get('scoring_protocol')=='osu-gradient-native-judgement-v1':
        from .native_osu.gradient import select as osu_select
        options.update(osu_chart_id=osu_select(task['id'])['chart_id'],osu_gradient=True)
    if task['game']=='terraria':
        if task.get('scoring_protocol') in ('terraria-gradient-native-lineages-v1','terraria-diverse-native-v1'):
            options['terraria_scenario']=task['id']
        else:
            from .terraria_scenarios import select as terraria_select
            options['terraria_scenario']=terraria_select(task['id'])['scenario']
    if task['game']=='portal':options['portal_task_id']=task['id']
    if task['game']=='art_of_rally':options['rally_profile']=task['entry'].get('profile','benchmark')
    return options


def private_progress_contract():
    from harness.private_progress import VERSION
    return {'schema':VERSION,'path':'private/progress.jsonl',
            'visible_to_model':False,'purpose':'rescorable call-budget curves; not live model feedback'}


def run_task(task,args,*,task_catalog=None):
    from harness.adapters import create
    from harness.task_clock import TaskRunner,TaskVistaRunner
    from harness.automatic_recovery import recovery_class
    from .suite_scoring import score,ScoreError
    from .scoring_dispatch import LEGACY,FINE,V4,fingerprint,evaluate
    from harness.eval_schemes import resolve_tool_mode
    scheme=getattr(args,'eval_scheme','legacy')
    mode=resolve_tool_mode(scheme,getattr(args,'tool_mode',None))
    context=None
    if task_catalog is not None:
        from .task_set_execution import TaskSetExecution
        context=TaskSetExecution(task_catalog,task)
    provider=OfflineProvider(task['game'],mode)
    if scheme=='legacy' and mode!='gui' and task['game'] in ('spire','osu'):
        from harness.__main__ import SmokeProvider
        provider=SmokeProvider(task['game'])
    if args.command=='run':
        if not args.profile:raise ValueError('run requires --profile with an explicit model profile JSON')
        from bench.environment import load_environment
        from harness.provider_gateway import Gateway
        load_environment();provider=Gateway(json.loads(args.profile.read_text()),args.timeout)
    runner_class=TaskVistaRunner if args.backend=='vista' else TaskRunner
    if args.backend=='vista-codex':
        from harness.task_clock import TaskVistaCodexRunner
        runner_class=type('TaskVistaCodexRunner',(TaskVistaCodexRunner,),{'task_id':task['id']})
    if args.backend=='vista' and args.command=='smoke':
        from harness.vista_backend import VistaSmokeProvider
        provider=VistaSmokeProvider(provider)
    if args.command=='smoke':
        delegate=provider
        class ClockSmoke:
            metadata=delegate.metadata
            def complete(self,*values):
                result=delegate.complete(*values)
                for call in result['choices'][0]['message']['tool_calls']:
                    fn=call['function'];arguments=json.loads(fn['arguments'])
                    if 'observe_after_ms' in arguments:
                        delay=arguments.pop('observe_after_ms')
                        # vista_gui tools take no timing argument; physical tools carry their own durations.
                        if scheme!='vista_gui':arguments['advance_ms']=delay
                    if getattr(args,'public_note_channel','assistant_text')=='tool_argument':
                        arguments['public_note']='Offline scripted wiring check; not model progress.'
                    if getattr(args,'observation_binding','explicit')=='request':arguments.pop('observation_id',None)
                    fn['arguments']=json.dumps(arguments)
                return result
            def close(self):delegate.close()
        provider=ClockSmoke()
    wall=args.wall_seconds or (15 if args.command=='smoke' else task['wall_seconds'])
    calls=args.max_calls or (8 if args.command=='smoke' else task['max_calls'])
    from harness.coordinate_space import apply as apply_coordinate_space
    runner_class=apply_coordinate_space(runner_class,args.profile if args.command=='run' else None,scheme)
    adapter=create(task['game'],tool_mode=mode)
    snapshot=copy.deepcopy(task);stamp=hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    protocol=catalog().get('scoring_protocol',LEGACY);rules_hash=fingerprint(protocol)
    stamp_key='active_suite'
    task_stamp={'catalog_sha256':stamp,'task':snapshot,'tool_mode':mode,'scoring':protocol,'scoring_fingerprint':rules_hash}
    score_current=lambda raw:evaluate(protocol,snapshot,raw,rules_hash)
    if context is not None:
        protocol=context.stamp(mode)['scoring'];rules_hash=context.fingerprint
        stamp_key='active_task_set';task_stamp=context.stamp(mode);score_current=context.score
    class SuiteRunner(recovery_class(),runner_class):
        def backend_metadata(self):
            return {**super().backend_metadata(),'tool_mode':mode,
                    'private_progress':private_progress_contract(),stamp_key:task_stamp}
        def record_progress(self,evidence,phase,**extra):
            started=time.monotonic()
            self.private_progress.record(evidence,call=self.calls,completed_calls=self.completed_calls,
                prompt_tokens=self.input_tokens,completion_tokens=self.output_tokens,phase=phase,
                game_clock=getattr(self.adapter,'last_game_clock',None),**extra)
            # Private scoring evidence is written while the game is paused, so like
            # checkpoints it does not consume the model's active wall budget.
            if phase!='final' and getattr(self,'deadline',None) is not None:
                spent=time.monotonic()-started
                self.excluded_recording_seconds=getattr(self,'excluded_recording_seconds',0)+spent;self.deadline+=spent
        def after_episode_start(self):
            # Native start() selects the scenario and can replace its objective.
            # Bind the registered public contract only after that selection,
            # before either backend freezes the first model instructions.
            self.adapter.objective+='\nPublic task objective: '+task['objective']+'\nPublic scoring: '+task['score']
            super().after_episode_start()
            if context is not None:context.validate_native(self.adapter.judge())
            from harness.private_progress import PrivateProgress
            self.private_progress=PrivateProgress(self.output,lambda raw:score_current(raw)[0])
            if self.resume_from is not None:
                self.private_progress.continue_from(self.resume_from)
                self.record_progress(self.adapter.judge(),'resumed')
            else:self.record_progress(self.adapter.judge(),'initial')
        def validate_resume(self,previous_manifest):
            super().validate_resume(previous_manifest)
            if previous_manifest.get(stamp_key)!=json.loads(json.dumps(task_stamp)):
                from harness.episode_checkpoint import ResumeError
                raise ResumeError('Resume task, catalog or scoring stamp differs from the previous episode')
        def after_tool_receipt(self,receipt):
            super().after_tool_receipt(receipt)
            self.record_progress(self.adapter.judge(),'rejected' if 'error' in receipt else 'action')
        def before_episode_close(self,judge,status,error):
            if hasattr(self,'private_progress'):
                self.record_progress(judge,'final',status=status,error=error)
            super().before_episode_close(judge,status,error)
    try:
        result=SuiteRunner(adapter,provider,args.output,wall_seconds=wall,max_calls=calls,timeout=args.timeout,
                           minimum_request_interval=getattr(args,'request_interval',0),
                           provider_wait_budget=getattr(args,'provider_wait_budget',None),
                           public_note_channel=getattr(args,'public_note_channel','assistant_text'),
                           output_limit_policy=getattr(args,'output_limit_policy',None),
                           observation_binding=getattr(args,'observation_binding','explicit'),eval_scheme=scheme,
                           inference_budget=getattr(args,'inference_budget','included'),
                           timing_config=getattr(args,'timing_config',None),
                           resume_from=getattr(args,'resume',None)).run(**task_start_options(task))
    except Exception:
        raise
    final=json.loads((args.output/'private/outcome.json').read_text())
    scored=None;reason=None
    if result['status'] in ('game_terminal','wall_budget','call_budget') and not result['error']:
        try:
            scored,normalized=context.score(final,fresh=True) if context is not None else score_current(final)
            if normalized is not None:
                write_json_atomic(args.output/'private/scoring-evidence.json', normalized)
        except (ScoreError,ValueError,KeyError,TypeError) as exc:reason=str(exc)
    else:reason=result.get('error') or result['status']
    report={'protocol':protocol,'scoring_fingerprint':rules_hash,'protocol_status':'development; difficulty calibration pending','task_id':task['id'],'game':task['game'],'tool_mode':mode,'purpose':'offline-wiring-smoke' if args.command=='smoke' else 'agent-evaluation',
            'formal_score':scored if args.command=='run' else None,'diagnostic_score':scored if args.command=='smoke' else None,
            'score_unavailable_reason':reason,'summary':result}
    report['evaluation_scheme']=json.loads((args.output/'manifest.json').read_text())['evaluation_scheme']
    if args.command=='smoke':
        receipts=[json.loads(line) for line in (args.output/'tools.jsonl').read_text().splitlines()] if (args.output/'tools.jsonl').exists() else []
        game_tools={item['function']['name'] for item in adapter.tools()}
        report['smoke_passed']=bool(receipts) and not any('error' in r for r in receipts) and any(r.get('tool') in game_tools for r in receipts) and result['status'] in ('game_terminal','wall_budget','call_budget') and not reason
    inference=getattr(args,'inference_budget','included')
    report['standard_budget']=wall==task['wall_seconds'] and calls==task['max_calls'] and inference=='included'
    report['evaluation_budget']={'wall_seconds':wall,'max_calls':calls}
    if inference!='included':report['evaluation_budget']['inference_budget']=inference
    if context is not None:
        report['task_set']=task_stamp
        report['scoring_version_note']='Explicit registered task variant; complete task-set qualification and model calibration pending'
    elif not reason and protocol==FINE:
        report['candidate_v3']={'status':'active development scoring','score':scored}
        report['legacy_v2_score']=score(task['game'],final,task_id=task['id'])
    elif not reason and protocol==V4:
        report['scoring_version_note']='v4 Portal chamber 13; other games retain v3 arithmetic'
    elif not reason:
        from .collector_scoring import candidate
        from .fine_scoring import EvidenceError
        try:
            evidence,candidate_result=candidate(task['game'],final)
            write_json_atomic(args.output/'private/candidate-v3-evidence.json', evidence)
            report['candidate_v3']={'status':'collector validation only; not active suite scoring','score':candidate_result}
        except (EvidenceError,ScoreError) as exc:report['candidate_v3']={'status':'unavailable','reason':str(exc)}
    write_json_atomic(args.output/'task-result.json', report)
    return report


def rescore(output):
    from .suite_scoring import score,ScoreError
    from .scoring_dispatch import LEGACY,evaluate
    output=Path(output)
    manifest=json.loads((output/'manifest.json').read_text())
    summary=json.loads((output/'summary.json').read_text())
    if 'active_task_set' in manifest:
        from .task_set_execution import rescore as task_set_rescore
        return task_set_rescore(output)
    stamped=manifest.get('active_suite',{}).get('task')
    # Historical runs retain their actual task and protocol, never get relabeled.
    known=[catalog()]
    known.extend(json.loads(p.read_text()) for p in (ROOT/'tasks/archive').glob('active-suite-*.json'))
    if not stamped or not any(stamped==t for c in known for t in c.get('tasks',[])):
        raise ScoreError('Missing or changed task snapshot')
    protocol=manifest.get('active_suite',{}).get('scoring',LEGACY)
    rules_hash=manifest.get('active_suite',{}).get('scoring_fingerprint')
    if summary.get('error') or summary['status'] not in ('game_terminal','wall_budget','call_budget'):
        raise ScoreError('Infrastructure-aborted or incomplete evaluation')
    evidence=json.loads((output/'private/outcome.json').read_text())
    scored,_=evaluate(protocol,stamped,evidence,rules_hash)
    return {'task_id':stamped['id'],'game':stamped['game'],'tool_mode':manifest.get('tool_mode','legacy'),'offline':manifest['provider'].get('transport')=='offline','protocol':protocol,'scoring_fingerprint':rules_hash,
            'evaluation_scheme':manifest.get('evaluation_scheme',{'name':'legacy-unlabelled'}),
            'evaluation_budget':{k:manifest['budgets'][k] for k in ('wall_seconds','max_calls')}
                | ({'inference_budget':manifest['inference_budget']['policy']} if 'inference_budget' in manifest else {}),
            'protocol_status':'development; difficulty calibration pending',**scored}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['list','doctor','prepare','smoke','run','score'])
    parser.add_argument('--game');parser.add_argument('--output',type=Path);parser.add_argument('--profile',type=Path)
    parser.add_argument('--task-catalog',type=Path,help='Explicit registered tasks/sets catalog; selects a task variant without changing the legacy suite')
    parser.add_argument('--backend',choices=['native','vista','vista-codex'],default='native',help='vista: fresh-context API loop (legacy or vista_gui); vista-codex: upstream VISTA Codex app-server loop (vista_gui)')
    parser.add_argument('--tool-mode',choices=['gui','hybrid'],default=None)
    parser.add_argument('--eval-scheme',choices=['pure_gui','gui_harness','vista_gui','legacy'],default='gui_harness',help='GUI only, GUI plus game-specific tools/history/notes, or legacy experiments; new schemes disable crops and automatic plans')
    parser.add_argument('--public-note-channel',choices=['assistant_text','tool_argument'],default='assistant_text',help='tool_argument requires a brief public_note with each tool and carries it into subsequent contexts without extra actions')
    parser.add_argument('--observation-binding',choices=['explicit','request'],default='explicit',help='request binds actions internally to the captured paused observation; removes observation_id from model tool arguments')
    parser.add_argument('--output-limit-policy',choices=['abort','reject'],default=None,help='Paused GUI schemes default to reject: discard truncated output and request again within the existing call/time budgets. Legacy defaults to abort. Explicit abort preserves historical trial semantics.')
    parser.add_argument('--wall-seconds',type=float);parser.add_argument('--max-calls',type=int);parser.add_argument('--timeout',type=float,default=180)
    parser.add_argument('--provider-wait-budget',choices=['included','separate'],default=None,help='Defaults to separate for paused games: explicit API pacing/backoff has an allowance of 4 times the wall budget; inference and game limits remain charged. Other games default to included.')
    parser.add_argument('--resume',type=Path,help='Continue a provider-interrupted episode directory (run only): replays its recorded physical inputs on a fresh game, verifies native state, then continues with the remaining calls and active time. --output must be a new directory.')
    parser.add_argument('--inference-budget',choices=['included','excluded','normalized'],default='included',help='How successful model requests are charged to wall_seconds (paused games only). included: measured latency, the registered default, so a slow shared server shrinks the agent budget. excluded: inference never consumes active time; game_seconds and max_calls bind. normalized: prompt/completion tokens at the declared reference rates from --timing-config (docs/model-timing.md). Non-default runs are reported with standard_budget=false.')
    parser.add_argument('--timing-config',type=Path,help='schema_version 1 rate profile for --inference-budget normalized (see configs/model_timing.example.json); never calibrate it from gateway latency')
    parser.add_argument('--request-interval',type=float,default=0,help='Minimum seconds between API request starts; uses the registered provider waiting budget and never advances the game')
    args=parser.parse_args()
    from harness.eval_schemes import resolve_tool_mode
    try:args.tool_mode=resolve_tool_mode(args.eval_scheme,args.tool_mode)
    except ValueError as exc:parser.error(str(exc))
    if args.backend=='vista' and args.eval_scheme not in ('legacy','vista_gui'):parser.error('--backend vista requires --eval-scheme legacy or vista_gui')
    if args.backend=='vista-codex' and (args.eval_scheme!='vista_gui' or args.command!='run'):parser.error('--backend vista-codex requires run --eval-scheme vista_gui')
    if args.eval_scheme=='vista_gui' and args.backend not in ('vista','vista-codex'):parser.error('--eval-scheme vista_gui requires --backend vista or vista-codex')
    if not math.isfinite(args.request_interval) or args.request_interval<0:parser.error('request-interval must be finite and nonnegative')
    if args.resume is not None and args.command!='run':parser.error('--resume is available for run only')
    if (args.timing_config is not None)!=(args.inference_budget=='normalized'):parser.error('--timing-config is required by, and only valid with, --inference-budget normalized')
    if args.resume is not None and args.output is not None and args.resume.resolve()==args.output.resolve():
        parser.error('--resume needs a new --output directory; the previous episode stays unchanged')
    for v in (args.wall_seconds,args.max_calls,args.timeout):
        if v is not None and (not math.isfinite(v) or v<=0):parser.error('Budgets must be finite and positive')
    selected_catalog=None
    selected_task=task_for
    selected_doctor=doctor
    if args.task_catalog is not None:
        from . import task_sets
        from .task_set_execution import doctor as selected_doctor
        selected_catalog=task_sets.load(args.task_catalog)
        selected_task=lambda value:task_sets.select(selected_catalog,value)
    if args.command=='list':result=selected_catalog if selected_catalog is not None else catalog()
    elif args.command=='score':
        if not args.output:parser.error('score requires the existing --output run directory')
        result=rescore(args.output)
        if args.task_catalog is not None and result.get('catalog_sha256')!=hashlib.sha256(args.task_catalog.read_bytes()).hexdigest():
            raise ValueError('Requested catalog differs from the recorded task-set evaluation')
    elif args.command=='doctor':result=[selected_doctor(selected_task(args.game))] if args.game else [selected_doctor(t) for t in (selected_catalog if selected_catalog is not None else catalog())['tasks']]
    else:
        if not args.game or not args.output:parser.error('--game and a new --output are required')
        task=selected_task(args.game);preflight=selected_doctor(task)
        if not preflight['ready_for_smoke']:
            print(json.dumps(preflight,ensure_ascii=False,indent=2));return 1
        result=prepare_task(task,args.output,args.tool_mode,args.eval_scheme) if args.command=='prepare' else run_task(task,args,task_catalog=args.task_catalog)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if args.command=='doctor' and any(not row['ready_for_smoke'] for row in result):return 1
    if isinstance(result,dict) and result.get('smoke_passed') is False:return 1
    if isinstance(result,dict) and result.get('summary',{}).get('status') in ('error','request_timeout','provider_unavailable'):return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
