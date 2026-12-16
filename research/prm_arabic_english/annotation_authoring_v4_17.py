"""Private, resumable Arabic AI derivations. No model client or human approval.

Question-specific interpretation/specifications are AI-authored separately. This
module evaluates their explicit arithmetic, preserves sources and writes records.
It does not solve arbitrary wording from source equations or claim human labels.
"""
from collections import Counter
from datetime import datetime,timezone
from fractions import Fraction
import hashlib,html,json,os,re
from pathlib import Path
from armath_audit_v1 import expression_tree,exact_value,equation_check
from native_study_v1 import digest,require


def new_json(path,value):
    with Path(path).open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())


def number(value):
    value=Fraction(value)
    return str(value.numerator) if value.denominator==1 else str(value)


def step(text,reason,label='correct',checks=()):
    return {'text_ar':text,'reason_ar':reason,'label':label,'label_origin':'AI',
        'mathematical_checks':[{'kind':'exact_rational_equality','expression':e,'expected':number(v)} for e,v in checks]}


def arithmetic_steps(expression):
    tree=expression_tree(expression,assignment=False);rows=[]
    names={'+':'الجمع','-':'الطرح','*':'الضرب','/':'القسمة','^':'رفع القوة'}
    symbols={'+':'+','-':'−','*':'×','/':'÷','^':'^'}
    def visit(t):
        if t[0]=='n':return exact_value(t)
        a=visit(t[1]);op=t[0]
        if op in ('pos','neg'):
            v=exact_value(t);expr=('+' if op=='pos' else '-')+'('+number(a)+')'
            rows.append(step(f'تطبيق الإشارة على {number(a)} يعطي {number(v)}.','إشارة الحد محفوظة دون تغيير العدد الأصلي.',checks=[(expr,v)]));return v
        b=visit(t[2]);v=exact_value(t);expr=f'({number(a)})'+('**' if op=='^' else op)+f'({number(b)})'
        rows.append(step(f'نحسب {number(a)} {symbols[op]} {number(b)} = {number(v)}.',
            f'تقييم {names[op]} بعد إنجاز ما داخل القوسين؛ المساواة مفحوصة بكسور دقيقة.',checks=[(expr,v)]));return v
    answer=visit(tree)
    return rows,number(answer)


def derivation(spec):
    """Render an explicit AI interpretation, never substitute an absent one."""
    require(isinstance(spec.get('interpretation_ar'),str) and len(spec['interpretation_ar'])>=12,'specific Arabic interpretation required')
    rows=[step(spec['interpretation_ar'],spec.get('interpretation_reason_ar','هذا هو الربط الرياضي المقترح من ألفاظ السؤال وكمياته، وليس من معادلة المصدر.'))]
    for r in spec.get('extra_steps',[]):rows.append(step(r[0],r[1]))
    if 'expression' in spec:
        calculations,value=arithmetic_steps(spec['expression']);rows+=calculations
        if not calculations:rows.append(step('القيمة المستنتجة هي '+value+'.','القيمة مستنبطة مباشرة من شرط السؤال أو من العد الموصوف.'))
        kind='exact_rational'
    elif 'symbolic_expression' in spec:
        # AI-authored symbolic constructions are independently evaluated during
        # private authoring. The standard-library audit does not pretend to prove
        # a geometric interpretation or a symbolic identity.
        value=spec['symbolic_expression'];kind='exact_symbolic'
        rows.append(step(spec['symbolic_derivation_ar'],'العلاقة الهندسية والمعطيات مكتوبة صراحة؛ الصيغة تحتفظ بπ والجذور دون تقريب مفروض.'))
    else:raise ValueError('substantive calculation required')
    if 'round_to' in spec:
        scale=Fraction(spec['round_to']);raw=Fraction(value)
        require(kind=='exact_rational' and scale>0 and raw>=0,'supported nonnegative rounding required')
        low=(raw//scale)*scale;high=low+scale;chosen=low if raw-low<high-raw else high
        rows.append(step(f'القيمة قبل التقريب {number(raw)}؛ أقرب مضاعفين لـ{number(scale)} هما {number(low)} و{number(high)}. المسافتان {number(raw-low)} و{number(high-raw)}، فنختار {number(chosen)}.',
            'المطلوب تقريب صريح؛ تقارن المسافتان بدقة، والتقريب لا يغير القيمة النقدية الأصلية.',
            checks=[(f'({number(raw)})-({number(low)})',raw-low),(f'({number(high)})-({number(raw)})',high-raw)]))
        value=number(chosen);kind='explicitly_rounded'
    alternatives=[]
    for condition,expr in spec.get('alternatives',[]):
        more,answer=arithmetic_steps(expr)
        rows.append(step('إذا '+condition+' فإن العلاقة هي '+expr+'.','استنتاج شرطي معلن؛ لا يضيف الشرط إلى نص المصدر كأنه حقيقة.'))
        rows+=more;alternatives.append({'condition_ar':condition,'expression':expr,'value':answer})
    uncertainties=list(spec.get('uncertainties',[]))
    if uncertainties:rows.append(step('؛ '.join(uncertainties),'المطلوب لا يحسمه النص وحده في هذا الموضع؛ لذلك لا تعتمد إجابة وحيدة.','uncertain'))
    for index,r in enumerate(rows,1):r['index']=index
    unit=spec.get('unit','')
    text=spec.get('answer_ar',f'الجواب وفق العلاقة الموضحة: {value}'+(' '+unit if unit else '')+'.')
    if alternatives:text+=' البدائل الشرطية: '+'؛ '.join(a['condition_ar']+' ← '+a['value']+(' '+unit if unit else '') for a in alternatives)+'.'
    if uncertainties:text+=' النتيجة مشروطة: '+'؛ '.join(uncertainties)
    return rows,{'value':value,'value_kind':kind,'text_ar':text,'unit':unit,'label_origin':'AI',
        'label':'uncertain' if uncertainties else 'correct','conditional_alternatives':alternatives},uncertainties


def make_record(source,original,selection,spec):
    rows,final,uncertainties=derivation(spec)
    source_result,_,source_value=equation_check(original['equation'])
    comparison='not_comparable'
    if final['value_kind']=='exact_rational' and source_value is not None:
        comparison='agrees' if Fraction(final['value'])==source_value else 'disagrees'
    return {'problem_id':source['problem_id'],'trace_id':source['problem_id']+':ai_solution_v4_17',
        'trace_kind':'AI_original_Arabic_solution_draft','partition':'development_only_additional1000_v4_17',
        'source_revision':selection['source_revision'],'original_source':original,
        **{k:source[k] for k in ('source_path','source_url','json_pointer','canonical_source_record_sha256','question_utf8_sha256')},
        'source_equation_sha256':source['equation_utf8_sha256'],'selection_sha256':selection['selection_sha256'],
        'selection_commit':'d97123302d6744b317751e52aa526c26c68cf6e6','dispatch_index':source['dispatch_index'],'batch':source['batch'],
        'annotation_origin':{'kind':'AI_generated','author':'ChatGPT assistant','authoring_date':'2026-12-16',
            'method':'AI question-specific interpretation and equation; deterministic exact arithmetic rendering; not an Ollama/PRM run',
            'human_authorship_claimed':False,'source_equation_exposure':True,'source_equation_used_to_derive_answer':False},
        'steps':rows,'final_answer':final,'uncertainties':uncertainties,
        'unit_check':{'kind':'AI_dimensional_reasoning_not_independent_human',
            'reason_ar':spec.get('unit_reason_ar','الوحدة المحفوظة تخص الكمية المطلوبة؛ لم تحول الأعداد أو تضف وحدة غير مذكورة دون تصريح.'),
            'requested_unit':final['unit'],'unresolved':any('وحد' in u for u in uncertainties)},
        'source_comparison':{'equation_original':original['equation'],'technical_calculation':source_result,
            'comparison':comparison,'interpretation_not_proved_by_equation_agreement':True},
        'quality_notes':spec.get('quality_notes',[]),
        'completion':'partial_uncertain_AI_draft' if uncertainties else 'complete_AI_draft',
        'benchmark_eligible':False,'training_eligible':False,'automatic_accuracy_endpoint_authorized':False,
        'frozen_96_candidate_pool_member':False,'human_annotations':[],'independent_human_status':'pending'}


def validate_record(row,source,original,selection):
    require(row['original_source']==original and original['tag']=='novel' and
        digest(original)==source['canonical_source_record_sha256']==row['canonical_source_record_sha256'],'source identity changed')
    require(row['selection_sha256']==selection['selection_sha256'] and row['problem_id']==source['problem_id'] and
        row['dispatch_index']==source['dispatch_index'] and row['batch']==source['batch'],'fixed selection changed')
    for field,key in (('question','question_utf8_sha256'),('equation','equation_utf8_sha256')):
        require(hashlib.sha256(original[field].encode()).hexdigest()==source[key],'source text hash changed')
    require(row['source_equation_sha256']==source['equation_utf8_sha256'] and
        all(row[k]==source[k] for k in ('source_path','source_url','json_pointer','question_utf8_sha256')),'source provenance changed')
    require(row['trace_id']==row['problem_id']+':ai_solution_v4_17' and row['trace_kind']=='AI_original_Arabic_solution_draft' and
        row['partition']=='development_only_additional1000_v4_17' and row['source_revision']==selection['source_revision'],'annotation scope changed')
    require(all(row[k] is False for k in ('benchmark_eligible','training_eligible','automatic_accuracy_endpoint_authorized','frozen_96_candidate_pool_member')) and
        row['human_annotations']==[] and row['independent_human_status']=='pending' and row['annotation_origin']['kind']=='AI_generated' and
        row['annotation_origin']['human_authorship_claimed'] is False and row['annotation_origin']['source_equation_used_to_derive_answer'] is False,'AI/human boundary changed')
    require(2<=len(row['steps'])<=30,'substantive bounded derivation required')
    for i,s in enumerate(row['steps'],1):
        require(s['index']==i and s['label'] in ('correct','incorrect','uncertain') and s['label_origin']=='AI' and
            re.search('[\u0600-\u06ff]',s['text_ar']) and len(s['reason_ar'])>=8,'step text/label/reason missing')
        for c in s['mathematical_checks']:
            require(c['kind']=='exact_rational_equality' and exact_value(expression_tree(c['expression'],assignment=False))==Fraction(c['expected']),'exact arithmetic failed')
    done=row['completion']=='complete_AI_draft'
    require((done and not row['uncertainties'] and all(s['label']=='correct' for s in row['steps']) and row['final_answer']['label']=='correct') or
        (row['completion']=='partial_uncertain_AI_draft' and row['uncertainties'] and row['final_answer']['label']=='uncertain' and any(s['label']=='uncertain' for s in row['steps'])),'uncertainty counted complete')
    require(row['final_answer']['label_origin']=='AI' and row['final_answer']['value'] and
        re.search('[\u0600-\u06ff]',row['final_answer']['text_ar']),'final answer absent')
    require(not re.search(r'\bTODO\b|PLACEHOLDER|لم يكتب الحل',row['final_answer']['text_ar']),'placeholder forbidden')
    return True


class Store:
    def __init__(self,root,selection,originals):
        self.root=Path(root);self.selection=selection;self.originals=originals
        self.selected={r['dispatch_index']:r for r in selection['selected']}
        require(digest({k:v for k,v in selection.items() if k!='selection_sha256'})==selection['selection_sha256'],'selection changed')
        self.root.mkdir(parents=True,exist_ok=True);(self.root/'records').mkdir(exist_ok=True)
        p=self.root/'selection.json'
        if p.exists():require(json.loads(p.read_bytes())==selection,'private selection changed')
        else:new_json(p,selection)
        self.events=self.read_events()
    def read_events(self):
        p=self.root/'annotation_ledger.jsonl';rows=[json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()] if p.exists() else []
        previous='0'*64;seen=set()
        for i,e in enumerate(rows,1):
            require(e['sequence']==i and e['previous_event_sha256']==previous and e['selection_sha256']==self.selection['selection_sha256'] and
                e['event_sha256']==digest({k:v for k,v in e.items() if k!='event_sha256'}) and e['dispatch_index'] not in seen and
                e['human_annotation_created'] is False and e['model_request_dispatched'] is False,'annotation ledger corrupt')
            r=json.loads((self.root/'records'/f"{e['dispatch_index']:04d}.json").read_bytes())
            require(digest(r)==e['record_sha256'],'annotation record changed');s=self.selected[e['dispatch_index']]
            validate_record(r,s,self.originals[s['problem_id']],self.selection)
            seen.add(e['dispatch_index']);previous=e['event_sha256']
        return rows
    def put(self,index,spec):
        source=self.selected[index];p=self.root/'records'/f'{index:04d}.json'
        if any(e['dispatch_index']==index for e in self.events):return json.loads(p.read_bytes())
        r=make_record(source,self.originals[source['problem_id']],self.selection,spec);validate_record(r,source,self.originals[source['problem_id']],self.selection)
        if p.exists():require(json.loads(p.read_bytes())==r,'orphan record differs; preserve for review')
        else:new_json(p,r)
        e={'kind':'AI_annotation_recorded_v4_17','sequence':len(self.events)+1,'dispatch_index':index,'problem_id':source['problem_id'],
            'batch':source['batch'],'previous_event_sha256':self.events[-1]['event_sha256'] if self.events else '0'*64,
            'record_sha256':digest(r),'selection_sha256':self.selection['selection_sha256'],
            'recorded_at':datetime.now(timezone.utc).isoformat(),'human_annotation_created':False,'model_request_dispatched':False}
        e['event_sha256']=digest(e)
        with (self.root/'annotation_ledger.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(e,ensure_ascii=False,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
        self.events.append(e);return r
    def summary(self):
        self.events=self.read_events();rows=[json.loads((self.root/'records'/f"{e['dispatch_index']:04d}.json").read_bytes()) for e in self.events]
        labels=Counter(s['label'] for r in rows for s in r['steps']);complete=sum(r['completion']=='complete_AI_draft' for r in rows)
        return {'selected':len(self.selected),'new_authored':len(rows),'new_complete':complete,'new_partial':len(rows)-complete,
            'remaining_unstarted':len(self.selected)-len(rows),'technically_unfinished':0,
            'new_steps':sum(labels.values()),'new_step_labels':{k:labels[k] for k in ('correct','incorrect','uncertain')},
            'independent_human_annotations':0,'new_laptop_model_operations':0,'ledger_tail_sha256':self.events[-1]['event_sha256'] if self.events else '0'*64}
