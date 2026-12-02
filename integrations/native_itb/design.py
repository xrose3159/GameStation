"""Hand-selected original battle templates, not random campaign runs."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
PROTOCOL='itb-single-battle-objectives-v1'
# ID, original mission, original map, island, difficulty, optional native bonus,
# mechanism, title, design rationale. Normal=1, Hard=2 in the native engine.
CHOICES=[
 ('train','Mission_Train','train0',0,1,None,'native','列车护送','狭长铁路与建筑形成冲突；清理轨道、推离威胁，不能只追求击杀。'),
 ('satellites','Mission_Satellite','any18',0,1,None,'native','卫星发射','两个发射点的限时保护，兼顾电网与目标先后顺序。'),
 ('tanks','Mission_Tanks','any31',0,1,None,'native','坦克维修','先保护不能行动的单位，修好后把额外单位纳入行动规划。'),
 ('dam','Mission_Dam','opendam14',0,2,6,'dam','炸坝泄洪','主动摧毁原生水坝，利用洪水完成原生击杀目标，同时避免牺牲机甲。'),
 ('terraform','Mission_Terraform','terraformer5',1,1,None,'native','地形改造','保护并操作任务设备；设备行动与常规防守共享回合资源。'),
 ('lightning','Mission_Lightning','sand3',1,1,6,'kills','雷暴区域','读取环境打击预告，把环境伤害用于完成原生击杀目标。'),
 ('cataclysm','Mission_Cataclysm','sand5',1,2,6,'kills','地面崩塌','地图逐列消失，提前迁移机甲并利用坠落完成击杀目标。'),
 ('bombs','Mission_Bomb','any20',1,2,None,'native','原型炸弹','保护两个会爆炸的任务单位，控制敌人攻击方向与连锁损害。'),
 ('freeze-bots','Mission_FreezeBots','snow10',2,1,None,'native','冻结机器人','目标要求冻结并保留敌对机器人；杀死所有敌人并非正确策略。'),
 ('freeze-mines','Mission_FreezeMines','snow3',2,1,5,'blocks','冷冻地雷','利用冰冻地雷改变单位状态，同时完成原生堵洞目标。'),
 ('snowstorm','Mission_SnowStorm','snow2',2,2,5,'blocks','暴风雪','预判冻结区域，安排解冻与攻击顺序，同时封堵生成点。'),
 ('robot-factories','Mission_Factory','snow0',2,2,None,'native','机器人工厂','需要保护会继续产生敌对机器人的设施，处理目标与威胁的冲突。'),
 ('acid-vats','Mission_Barrels','any23',3,1,None,'native','酸液罐','摧毁指定酸液罐并处理地形与伤害变化，兼顾周围建筑。'),
 ('acid-tank','Mission_AcidTank','acid12',3,2,None,'acid','酸液坦克','用支援单位先施加酸液，再安排击杀，形成跨单位配合。'),
 ('disposal','Mission_Disposal','disposal15',3,2,None,'disposal','废物处理','操作处理装置清除全部山体，利用其攻击范围应对额外敌人。'),
 ('teleporters','Mission_Teleporter','acid8',3,2,5,'blocks','传送网络','把成对传送门纳入移动与推拉规划，完成原生堵洞目标。'),
 ('scorpion-leader','Mission_ScorpionBoss','grass7',0,2,None,'boss','蝎子首领','应对高生命近战首领、范围攻击与企业总部保护目标。'),
 ('firefly-leader','Mission_FireflyBoss','snow5',2,2,None,'boss','萤火虫首领','应对高生命远程首领，利用射线、阻挡和转移仇恨保护总部。'),
]

def tasks():
    maps={m['id']:m for m in json.loads((ROOT/'tasks/into-the-breach/original-maps-v1.json').read_text())['maps']}
    fixture_path=ROOT/'tasks/into-the-breach/fixtures-v1.json'
    fixtures=json.loads(fixture_path.read_text())['fixtures'] if fixture_path.exists() else {}
    result=[]
    for i,(key,mission,map_id,island,difficulty,bonus,mechanism,title,reason) in enumerate(CHOICES):
        m=maps[map_id]
        required='train' if key=='train' else 'dam' if key=='dam' else 'terraformer' if key=='terraform' else 'cataclysm' if key=='cataclysm' else 'disposal' if key=='disposal' else 'satellite' if key in ('satellites','tanks','bombs','acid-vats') else 'generic'
        assert required in m['tags'],(mission,map_id,required)
        tid='itb-'+key+'-v1'
        result.append({'id':tid,'base_task_id':tid,'game':'into_the_breach','origin':'external',
            'implementation':'native_itb','title':'Into the Breach：'+title,
            'objective':'Play one original battle from deployment. Protect the power grid, complete the displayed mission objectives, and preserve all three mechs. No mission restart or campaign continuation. Native undo movement and the single reset-turn allowance are permitted.',
            'difficulty':('normal' if difficulty==1 else 'hard')+'-design-hypothesis','difficulty_reason':reason,
            'clock':'decision_pause_60hz','wall_seconds':7200,'max_calls':800,'game_seconds':1200,
            'entry':{'type':'original_single_battle','mission':mission,'map':map_id,'island':island,
                     'difficulty':difficulty,'seed':20261020+i,'bonus':bonus,'version':'1.2.93',
                     'squad':['PunchMech','TankMech','ArtiMech'],'loadout':'native starting Rift Walkers; no reactor upgrades',
                     'initial_grid':5,'grid_defense_percent':15,'advanced_content':False,'start':'deployment'},
            'map_sha256':m['sha256'],'mechanism':mechanism,'fixture':fixtures.get(tid),
            'score':'S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss\'s starting HP. Missing native evidence is unavailable.',
            'scoring_protocol':PROTOCOL,'qualification':'integration_candidate; manual task selection, native fixture binding and per-task qualification tracked separately'})
    return result

def main():
    out=ROOT/'tasks/into-the-breach/battle-tasks-v1.json'
    out.write_text(json.dumps({'schema':'itb-original-battles-v1','version':'1.2.93',
        'protocol':PROTOCOL,'tasks':tasks()},ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
