"""Analyze time-range presence only. No videos or individual annotations are kept.
Original dataset from Xue et al., CVPR 2024, https://github.com/facebookresearch/VidOSC
This reproducer is intended for research. Consult source licence before further use.
"""
from collections import Counter,defaultdict
import csv, io, json, hashlib, urllib.request, ast, functools
from pathlib import Path
base = 'https://cdn.jsdelivr.net/gh/facebookresearch/VidOSC@59575773c97878ea30a0228f28ab00a3ee2f1ea2/data_files/'
data = {'osc_split.csv':'e7f775d84ace775861cde8e63adc22e08a9cc1c801547a4960be2f57caa0a25d',
        'howtochange_eval.csv':'93d97081b12ea0f48ccb4ecc732b970bc06d3733b06d592bd2a23eec1f945358'}
@functools.cache
def get(file):
    for prefix in (base,base.replace("cdn.jsdelivr.net","fastly.jsdelivr.net"),base):
        try:
            with urllib.request.urlopen(prefix+file, timeout=9) as f:
                raw = f.read()
        except OSError as e:
            print(type(e).__name__,prefix+file);continue
        if hashlib.sha256(raw).hexdigest()!=data[file]:raise ValueError(file)
        print("Verified",prefix+file)
        return list(csv.DictReader(io.StringIO(raw.decode('utf8'))))
    raise ConnectionError(file)
def check():
    labels, clips = [get(k) for k in data]
    keys=['initial_state','transitioning_state','end_state']
    flags=Counter()
    profiles=Counter()
    diffs=[]
    for clip in clips:
        spans=[ast.literal_eval(clip[key]) for key in keys]
        seq=sorted((float(a),float(b),k) for k,L in enumerate(spans) for a,b in L)
        profile=''.join(str(int(bool(L))) for L in spans)
        profiles[profile]+=1
        flags['invalid_span']+=any(a>b or a<0 for a,b,_ in seq)
        flags['any_repeated_stage']+=any(len(L)>1 for L in spans)
        flags['transition_multiple']+=len(spans[1])>1
        flags['stage_overlap_gt_0.05s']+=any(b>c+0.05 and k!=j for (a,b,k),(c,d,j) in zip(seq,seq[1:]))
        flags['stage_start_inversion']+=any(i>j for (_,_,i),(_,_,j) in zip(seq,seq[1:]))
        if profile=='111':
            flags['full_inversion']+=any(i>j for (_,_,i),(_,_,j) in zip(seq,seq[1:]))
            flags['full_once_only_in_order']+=len(seq)==3 and [s[2] for s in seq]==[0,1,2]
            flags['full_once_disjoint_in_order']+=len(seq)==3 and [s[2] for s in seq]==[0,1,2] and seq[0][1]<=seq[1][0] and seq[1][1]<=seq[2][0]
        if not (spans[0] and spans[2]):flags['missing_before_or_after']+=1
        flags['max_interval_exceeds_duration_by_gt_0.1s']+=any(b>float(clip['duration'])+.1 for a,b,_ in seq)
        if seq:diffs.append(max(b for _,b,_ in seq)-float(clip['duration']))
    labelset={r['osc'] for r in labels}
    evalset={r['osc'] for r in clips}
    return dict(base=base,sha256=data,category_rows=len(labels),unique_osc=len(labelset),unique_verbs=len({r['verb'] for r in labels}),
                unique_nouns=len({r['noun'] for r in labels}),eval_osc=len(evalset),eval_only_osc=len(evalset-labelset),
                clips=len(clips),unique_names=len({r['video_name'] for r in clips}),unique_source_ids=len({r['video_id'] for r in clips}),
                stage_profile_ITE=dict(sorted(profiles.items())),flags=flags, max_span_minus_duration_s=round(max(diffs),5))
if __name__=='__main__':
    r=check()
    f=Path(__file__).with_name('temporal_totals.json')
    result=json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)
    print(result)
    if f.exists() and f.read_text('utf8')!=result:raise ValueError('changed evidence; preserve existing file')
    if not f.exists():f.write_text(result,encoding='utf8')
    # A clip name can correspond to several annotation records. Do not use it as a primary key.
    clips=get('howtochange_eval.csv')
    groups=defaultdict(list)
    for row in clips:groups[row['video_name']].append(row)
    duplicate={k:v for k,v in groups.items() if len(v)>1}
    audit={'duplicate_groups':len(duplicate),'would_lose_by_name':len(clips)-len(groups),
           'rows_in_duplicate_groups':sum(map(len,duplicate.values())),
           'distinct_full_rows':len({tuple(row.values()) for row in clips}),
           'conflicting_field_group_count':{key:sum(len({r[key] for r in group})>1 for group in duplicate.values()) for key in clips[0]}}
    file=Path(__file__).with_name('key_counts.json')
    print(audit)
    if file.exists() and json.loads(file.read_text('utf8'))!=audit:raise ValueError('changed key counts')
    if not file.exists():file.write_text(json.dumps(audit,indent=2),encoding='utf8')
