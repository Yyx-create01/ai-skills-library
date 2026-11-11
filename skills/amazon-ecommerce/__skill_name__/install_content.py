from pathlib import Path
import argparse,json,shutil,sys,hashlib,subprocess,re
import yaml
sys.stdout.reconfigure(encoding='utf-8')
parser=argparse.ArgumentParser();parser.add_argument('--path',required=True);args=parser.parse_args()
stage=Path(__file__).resolve().parent;target=Path(args.path).resolve();root=Path('D:/CodexData/.codex/skills').resolve()
assert target.parent==root and target.name.startswith('artifact-template-amazon-performance-plan'),target
assert (target/'artifact-template.json').is_file() and (target/'assets/reference.xlsx').is_file()
skill=(stage/'SKILL.md').read_text(encoding='utf-8').replace('__SKILL_NAME__',target.name)
(target/'SKILL.md').write_text(skill,encoding='utf-8')
(target/'references').mkdir(exist_ok=True)
for p in (stage/'references').glob('*.md'):shutil.copy2(p,target/'references'/p.name)
metadata=target/'agents/openai.yaml';data=yaml.safe_load(metadata.read_text(encoding='utf-8'))
data['interface']['short_description']='按父体和子体反推销量、点击、广告费、订单利润与B/C端活动计划'
data['interface']['default_prompt']=f'用 ${target.name}，根据我的目标和历史报表制作月度业绩计划，拆分子体目标、B/C端SP/SB预算、订单利润和分阶段日均。'
assert set(data)=={'interface','policy'}
lines=['interface:',*[f'  {k}: {json.dumps(v,ensure_ascii=False)}' for k,v in data['interface'].items()],'policy:',*[f'  {k}: {str(v).lower()}' for k,v in data['policy'].items()]]
metadata.write_text('\n'.join(lines)+'\n',encoding='utf-8')
manifest=json.loads((target/'artifact-template.json').read_text(encoding='utf-8'))
reference=Path('C:/Users/Administrator/Desktop/复盘项目/outputs/october-plan/10月业绩计划-子体点击与利润反推.xlsx')
assert hashlib.sha256(reference.read_bytes()).digest()==hashlib.sha256((target/'assets/reference.xlsx').read_bytes()).digest()
assert len(list((target/'references').glob('*.md')))==5
for p in [target/'SKILL.md',*(target/'references').glob('*.md')]:
 text=p.read_text(encoding='utf-8');assert '__SKILL_NAME__' not in text
 for link in re.findall(r'\]\(([^)]+\.md)\)',text):assert (p.parent/link).exists(),(p,link)
result=subprocess.run([sys.executable,'-X','utf8','D:/CodexData/.codex/skills/.system/skill-creator/scripts/quick_validate.py',str(target)],capture_output=True,text=True,encoding='utf-8')
print(result.stdout);assert result.returncode==0,result.stderr
print(json.dumps({'skillName':target.name,'skillPath':str(target),'retainedReferenceUnchanged':True,'referenceGuides':5,'manifest':manifest},ensure_ascii=False))
