"""Generate and kernel-check finite comparison plans; no statistical estimation.

Python proposes the candidate sets. Lean independently checks each complete
candidate list by `decide` and generic soundness/completeness theorems.
"""
from pathlib import Path
import hashlib, json, subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=ROOT/'audit'
OUT.mkdir(exist_ok=True)

def cohort(name,adoption,start=2010,end=2026,missing=()):
    return {'id':name,'adoption':adoption,'observed':[s for s in range(start,end+1) if s not in missing]}

pool=[cohort('A_2013',2013),cohort('B_2015',2015),
      cohort('C_2017',2017,2012),cohort('D_2019',2019),
      cohort('E_2021',2021),cohort('F_2024',2024),
      cohort('N_never',None),cohort('S_never_late_sample',None,2016)]

def proposed(target,control,b,t,a):
    g=target['adoption']
    valid=(a>=0 and b in target['observed'] and t in target['observed']
           and g is not None and b+a<g<=t)
    def safe(s):return control['adoption'] is None or s+a<control['adoption']
    return (valid and target['id']!=control['id'] and b in control['observed']
            and t in control['observed'] and safe(b) and safe(t))

def lean_str(x):return json.dumps(x,ensure_ascii=True)
def lean_cohort(c):
    g='none' if c['adoption'] is None else '(some '+str(c['adoption'])+')'
    return '{ id := '+lean_str(c['id'])+', adoption := '+g+', observed := ['+', '.join(map(str,c['observed']))+'] }'

lines=['import LeanDidPilot','open LeanDidPilot','',
       '/- Paper-derived coarse timing declaration: baseline survey, intervention, post survey.',
       '   No data, anticipation truth, parallel trends, estimator or inference is certified. -/',
       'def cardNJ : Cohort := { id := "NJ", adoption := some 1, observed := [0, 2] }',
       'def cardPA : Cohort := { id := "PA", adoption := none, observed := [0, 2] }',
       'theorem card_krueger_declared_structure : check cardNJ cardPA 0 2 0 = true := by decide',
       '#print axioms card_krueger_declared_structure','',
       '/- The following calendars are synthetic, not extracted from any paper. -/']
for i,c in enumerate(pool):lines.append(f'def cohort{i} : Cohort := '+lean_cohort(c))
lines.append('def candidatePool : List Cohort := ['+', '.join(f'cohort{i}' for i in range(len(pool)))+']')
cases=[]
for i,target in enumerate(pool):
    if target['adoption'] is None:continue
    g=target['adoption']; a=1;b=g-a-1
    for horizon in range(6):
        t=g+horizon
        selected=[j for j,c in enumerate(pool) if proposed(target,c,b,t,a)]
        expected='['+', '.join(f'cohort{j}' for j in selected)+']'
        name=f'plan_{i}_{horizon}'
        lines.append(f'theorem {name} : discover cohort{i} candidatePool {b} {t} {a} = {expected} := by decide')
        lines.append(f'#print axioms {name}')
        cases.append({'theorem':name,'target':target['id'],'baseline':b,'period':t,'event_time':horizon,
                      'anticipation':a,'comparators':[pool[j]['id'] for j in selected],
                      'comparator_count':len(selected)})

# Negative examples diagnose genuine contract violations on declared synthetic facts.
lines += [
  'theorem rejects_already_treated : check cohort0 cohort1 2011 2016 1 = false := by decide',
  'theorem rejects_anticipating_control : check cohort0 cohort1 2011 2014 1 = false := by decide',
  'theorem rejects_missing_control_baseline : check cohort0 cohort2 2011 2013 1 = false := by decide',
  'theorem rejects_self_comparison : check cohort0 cohort0 2011 2013 1 = false := by decide',
  'theorem rejects_unsafe_target_baseline : check cohort0 cohort6 2012 2013 1 = false := by decide',
  'theorem rejects_negative_anticipation : check cohort0 cohort6 2011 2013 (-1) = false := by decide',
  'theorem rejects_target_outside_observed : check cohort5 cohort6 2022 2029 1 = false := by decide',
  'theorem never_treated_is_not_a_target : check cohort6 cohort7 2016 2018 1 = false := by decide'
]
for name in ['rejects_already_treated','rejects_anticipating_control',
             'rejects_missing_control_baseline','rejects_self_comparison',
             'rejects_unsafe_target_baseline','rejects_negative_anticipation',
             'rejects_target_outside_observed','never_treated_is_not_a_target']:
    lines.append('#print axioms '+name)
source=HERE/'PilotCases.lean'
source.write_text('\n'.join(lines)+'\n')
toolchain=(HERE/'lean-toolchain').read_text().strip()
compiler=['lean','+'+toolchain]
version=subprocess.run(compiler+['--version'],cwd=HERE,text=True,capture_output=True,check=True).stdout.strip()
# Build dependency once, then verify generated statements with the pinned toolchain.
env=dict(__import__('os').environ,LEAN_PATH=str(HERE))
first=subprocess.run(compiler+['-o','LeanDidPilot.olean','LeanDidPilot.lean'],cwd=HERE,text=True,capture_output=True)
second=subprocess.run(compiler+['PilotCases.lean'],cwd=HERE,env=env,text=True,capture_output=True) if first.returncode==0 else None
log=first.stdout+first.stderr+(second.stdout+second.stderr if second else '')
(OUT/'lean-check.log').write_text(log)
if first.returncode or second is None or second.returncode:
    raise RuntimeError('Lean verification failed; see audit/lean-check.log')
import re
axioms=set()
for group in re.findall(r'depends on axioms: \[([^\]]*)\]',log):
    axioms.update(x.strip() for x in group.split(',') if x.strip())
if axioms-{'propext','Classical.choice','Quot.sound'}:
    raise RuntimeError('Unapproved theorem dependency: '+str(axioms))

result={
  'status':'kernel_checked_finite_declarations', 'toolchain':toolchain,'lean_version':version,
  'scope':'Finite structural eligibility and complete enumeration relative to the supplied pool and one absorbing-binary/anticipation contract. No causal identification, estimation, inference, semantic extraction or data validation is proved.',
  'paper_projection':{
      'paper':'Card and Krueger (1994)',
      'theorem':'card_krueger_declared_structure',
      'encoding':'Coarse ordered times: baseline survey=0, policy=1, post survey=2; NJ adopts at 1, PA never treated within this study window; declared anticipation=0.',
      'trust_boundary':'Paper-to-schema extraction is human/agent reviewed, not formally verified. Population no anticipation and parallel trends remain unresolved. No raw data were checked.'},
  'synthetic_cohorts':pool,'synthetic_target_cells':cases,
  'target_cells_checked':len(cases),'candidate_control_checks':len(cases)*len(pool),
  'eligible_edges':sum(c['comparator_count'] for c in cases),
  'negative_cases':8,
  'generic_theorems':['check_sound','discover_sound','discover_complete','discovered_future_adoption'],
  'axioms_reported':sorted(axioms),
  'proof_dependency_scope':'Only standard Lean propext, Classical.choice and Quot.sound are reported. No sorryAx, custom axioms or native_decide is used. All generated paper/synthetic/negative declarations are compiled.',
  'files':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in ['lean-toolchain','LeanDidPilot.lean','PilotCases.lean','run_pilot.py']},
  'log_sha256':hashlib.sha256((OUT/'lean-check.log').read_bytes()).hexdigest()
}
(OUT/'lean-pilot-results.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k] for k in ['status','target_cells_checked','candidate_control_checks','eligible_edges','negative_cases']},indent=2))
