"""Hand-selected original kitchens; native directory identity beats scene suffixes."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / 'tasks/overcooked2/original-level-catalog-v1.json'
PROTOCOL = 'overcooked2-native-net-score-v1'

# Directory indices, not inferred internal filenames. No tutorial or 25-minute finale.
SELECTION = [
    (3, '1-3', 'introductory', '生熟食区分|煮饭并行|共享台面',
     '虾刺身与黄瓜寿司并存，提供少量配方但不同加工链的低门槛锚点。'),
    (4, '1-4', 'intermediate', '共享中间产物|配方辨认|餐盘周转',
     '两种寿司共享米饭和海苔，考察批量准备与按单组装的区分。'),
    (7, '2-1', 'intermediate', '油炸计时|单品与组合餐|双厨师调度',
     '鸡块、薯条与组合餐共用炸制工序；不能把加工完成等同于订单完成。'),
    (9, '2-3', 'intermediate', '双锅并行|意面配料匹配|空间调度',
     '肉酱和蘑菇意面需要协调主食、配料两条热加工链。'),
    (10, '2-4', 'advanced', '投掷与交接|多工序装配|锅具回收',
     '矿区肉/蘑菇卷饼；米饭、馅料、饼皮的流水线与交接形成新的操作负担。'),
    (12, '2-6', 'advanced', '烹饪与装配解耦|可选配料|瓶颈调度',
     '矿区两种汉堡，比较已有批量能力能否迁移到另一种配料和容器组织。'),
    (13, '3-1', 'intermediate', '先装配后烘烤|炉位管理|工作区切换',
     '单一玛格丽特披萨引入先装配再烤的流程；不把菜谱多寡当作唯一难度。'),
    (15, '3-3', 'advanced', '烤箱队列|附加配料|热食回收',
     '两种披萨增加配料分支，与 3-1 构成有意的工序迁移对照。'),
    (16, '3-4', 'advanced', '多配方辨认|共享肉饼|装配准确性',
     '四种汉堡共享肉饼但配菜不同，重点是订单匹配和多中间产物管理。'),
    (19, '4-1', 'advanced', '五配方切换|生熟混合|短时吞吐',
     '刺身与多种寿司混排，原生 180 秒要求在短局中迅速建立有效产线。'),
    (20, '4-2', 'advanced', '异构产线|冷食与油炸|工作切换',
     '沙拉与炸物同局出现，必须在无需热加工和需热加工订单之间分配注意力。'),
    (24, '4-6', 'advanced', '三种馅料|容器冲突|订单顺序',
     '三种卷饼增加原料分支，用相同菜系检验后期厨房的资源协调。'),
    (25, '5-1', 'expert', '移动平台|跨区交接|异构产线',
     '原生 MovingPlatform4 场景混合寿司与汉堡，考察动态物流与跨配方调度。'),
    (28, '5-4', 'advanced', '搅拌与煎制|设备串联|半成品管理',
     '原味/巧克力煎饼需要搅拌后煎制，与披萨的装配后烘烤区分。'),
    (29, '5-5', 'expert', '移动平台|多锅并行|三种意面',
     '原生 MovingPlatform2 的三种意面，把已出现的热加工链放入动态运输约束。'),
    (32, '6-2', 'expert', '共享搅拌器|分流烘烤与煎制|五配方管理',
     '煎饼和三种蛋糕共用部分原料/设备，但后续加工不同，考察复杂流水线。'),
    (34, '6-4', 'expert', '移动平台|烤箱与煎锅|六配方切换',
     '原生 MovingPlatform3 混合披萨和汉堡，组合两类产线与运输约束。'),
    (38, 'Kevin-2', 'advanced', '搅拌与蒸制|不同加工链|工位交接',
     '四种蒸食引入主线缺少的蒸制工序，补充机制覆盖，而非再取一个相似寿司关。'),
]

SCORING_TEXT = (
    'Native net score = base meal points + native tips - expired-order deductions. '
    'Clamp negative totals to zero; continuously interpolate knots '
    '(0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); '
    'cap at 100. Use the final acknowledged state of one attempt, never the peak. '
    'If the active wall budget ends the run before the round ends or the simulation cap is used, multiply by played simulation frames / simulation cap. '
    'No separate survival, chopping, movement, completion or tip bonus. '
    'Four-star is a native reference target; the run uses normal campaign rules, not NG+.')


def tasks():
    catalog = json.loads(CATALOG.read_text())
    levels = {l['index']: l for l in catalog['levels']
              if l['directory'] == 'CoopGameSceneDirectory' and l['players'] == 1}
    result = []
    for index, label, demand, skills, reason in SELECTION:
        level = levels[index]
        thresholds = [level[k] for k in ('one_star','two_star','three_star','four_star')]
        if not 0 < thresholds[0] < thresholds[1] < thresholds[2] < thresholds[3]:
            raise ValueError('Invalid native single-player score boundaries')
        task_id = 'overcooked2-' + label.lower() + '-v1'
        result.append({
            'id': task_id, 'base_task_id': task_id, 'game': 'overcooked2',
            'origin': 'external', 'implementation': 'native_overcooked2',
            'title': 'Overcooked! 2：' + label,
            'objective': 'Play this original kitchen in single-player campaign mode. Switch between both chefs, read visible orders, prepare and deliver correct meals, and maximize net score before the native round ends. No restart. Inference time is paused.',
            'difficulty': demand + '-design-hypothesis', 'difficulty_reason': reason,
            'skills': skills.split('|'),
            'control_scope':'one_agent_switching_two_chefs',
            'kitchen_structure':{
                'transport':'moving_platform_cross_zone' if index in (25,29,34) else 'native_layout_survey_pending',
                'processing_skills':skills.split('|'),
                'qualification':'Transport labels use the registered original moving-platform scene for 5-1, 5-5, 6-4; other geometry awaits a native survey.'},
            'clock': 'decision_pause_60hz',
            'wall_seconds': 14400, 'max_calls': 2400,
            'game_seconds': int(level['time_limit']) + 60,
            'entry': {'type': 'original_campaign_kitchen', 'dlc': -1,
                      'directory': level['directory'], 'level_index': index, 'label': label,
                      'scene': level['scene'], 'players': 1, 'chefs': 2,
                      'new_game_plus': False, 'version': catalog['version'],
                      'rng_seed': 20261020},
            'native_contract': {k: level[k] for k in ('config','config_type','time_limit',
                                'recipes_before_timer','recipes','one_star','two_star','three_star','four_star')},
            'original_assembly_sha256': catalog['original_assembly_sha256'],
            'score': SCORING_TEXT, 'scoring_protocol': PROTOCOL, 'fixture': None,
            'budget_policy': 'One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score. The budget is game time: if the active wall budget ends the episode before the round ends or the simulation cap is used, the normalized score of the current net score is multiplied by the played fraction of the simulation cap (unplayed game time scores zero).',
            'qualification': 'integration_candidate; task selection and score contract locked; per-level execution/calibration delegated to later qualification',
        })
    return result


def write():
    out = ROOT / 'tasks/overcooked2/campaign-tasks-v1.json'
    data = {'schema': 'overcooked2-native-tasks-v1', 'status': 'candidate',
            'task_count': len(SELECTION), 'tasks': tasks()}
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    return data


if __name__ == '__main__':
    print(json.dumps({'tasks':len(write()['tasks'])}))
