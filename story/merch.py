"""Illustrative sample-screening checks. No path authorizes release or production."""
import json
from editorial import ROOT, numeric, require


def ruleset():
    return json.loads((ROOT/'rights/products.json').read_text(encoding='utf-8'))


def sample_check(entry,rules=None):
    rules=rules or ruleset()
    profile=entry['profile']
    require(isinstance(profile,str) and profile in rules['profiles'],'未知衍生品类')
    require(isinstance(entry.get('lot'),str) and entry['lot'].strip(),'缺少批次')
    require(isinstance(entry.get('data'),dict),'缺少样品实测记录')
    group=rules['profiles'][profile]
    issues=[]
    for rule in [*rules['common'],*group['rules']]:
        val=entry['data'].get(rule['field'])
        op=rule['op']
        if op=='yes':
            ok=val is True
            expected=True
        elif op in ('count_max','max'):
            ok=numeric(val) and 0<=val<=rule['limit'] and (op!='count_max' or type(val) is int)
            expected=(f"0–{rule['limit']}" if rule['limit'] else '0')+' '+rule['unit']
        else:
            raise ValueError('未知判据操作')
        if not ok:
            if type(val) is float and not numeric(val):
                val=str(val)
            issues.append({'field':rule['field'],'item':rule['label'],'observed':val,
                           'expected':expected,'action':rule['action']})
    return {'lot':entry['lot'],'category':group['name'],'state':'HOLD' if issues else 'REVIEW',
            'production_allowed':False,'issues':issues,'rules':rules['revision']}


def examples():
    rows=json.loads((ROOT/'rights/samples.json').read_text(encoding='utf-8'))
    rules=ruleset()
    summary=[]
    for item in rows['cases']:
        record={**item,'data':{**rows['base'],**item['data']}}
        result=sample_check(record,rules)
        require(result['state']==item['expected'],'样品期望与规则不符 '+item['lot'])
        summary.append(result)
    require(len(summary)==8 and len({r['lot'] for r in summary})==8,'样品集须为八个不同批次')
    for row in rules['profiles'].values():
        require({x['state'] for x in summary if x['category']==row['name']}=={'HOLD','REVIEW'},
                '每一品类须含正反例')
    return summary
