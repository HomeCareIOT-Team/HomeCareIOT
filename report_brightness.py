"""Generate the one-trial brightness report after brightness_upfall320.py."""
from pathlib import Path
import csv
from collections import Counter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent/'outputs/upfall320/brightness'
levels=[1.,.9,.8,.7,.5]
methods=['multiply','gamma_noise']
kinds=['none','gamma','clahe']
titles=['Multiply','Gamma + noise']
joints=['left_shoulder','right_shoulder','left_hip','right_hip']


def read(name):
    with (ROOT/name).open(newline='') as f: return list(csv.DictReader(f))


def main():
    summary=read('summary.csv')
    frames=read('frames.csv')
    assert len(summary)==108 and len(frames)==4320
    rows={(int(r['camera']),r['method'],float(r['level']),r['correction'],r['phase']):r for r in summary}
    def get(c,m,b,k='none',phase='lying'):
        return rows[c,m if b<1 else 'original',b,k,phase]
    def pct(n): return f'{100*int(n)/39:.1f}%'
    for c in [1,2]:
        for m in methods:
            for b in levels:
                for k in kinds:
                    r=get(c,m,b,k)
                    assert int(r['usable'])==int(get(c,m,b)['usable'])+int(r['gained'])-int(r['lost'])
                    assert int(r['usable'])<=int(r['boxes'])<=39
    assert [int(get(c,'multiply',.7)['usable']) for c in (1,2)]==[9,38]
    lines=['# Brightness and pose coverage','',
        '**One subject, one trial.** UP-Fall Subject 1, Activity 1, Trial 1. The cameras share the same action and differ in view, background and spatial filters. Results cannot establish general camera quality, fall alert accuracy or the response of a real Pi. Confirm on other activities and real Pi clips.','',
        '![Usable poses by brightness and correction](sweep.png)','',
        '## Lying phase','',
        'Each cell shows usable poses out of 39 followed by the rate. For corrected results, + and − count recovered and lost frames compared with the uncorrected version of that same input. The normal 1.0 control is shared.','',
        '|Camera|Input|Level|Uncorrected|Gamma lift|CLAHE|','|---|---|---:|---:|---:|---:|']
    for c in (1,2):
        for m,title in zip(methods,titles):
            for b in levels:
                if b==1 and m==methods[1]: continue
                vals=[]
                for k in kinds:
                    r=get(c,m,b,k)
                    s=f"{r['usable']} ({pct(r['usable'])})"
                    if k!='none': s+=f" +{r['gained']} −{r['lost']}"
                    vals.append(s)
                lines.append(f"|{c}|{title if b<1 else 'Normal'}|{b:.1f}|"+'|'.join(vals)+'|')
    lines+=['','## Camera 1 confidence checks','',
        'The threshold changes apply to the four required torso keypoints and the five-joint count together. The person threshold stays at 0.20. Missing selected boxes have no keypoint confidences. A lower threshold cannot recover them.','',
        '|Input|Level|No selected box|Box failed pose check|0.25|0.20|0.15|0.10|0.05|','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    failures=[]
    for m,title in zip(methods,titles):
        for b in levels:
            if b==1 and m==methods[1]: continue
            r=get(1,m,b)
            counts=[pct(r['usable_'+str(q)]) for q in [25,20,15,10,5]]
            lines.append(f"|{title if b<1 else 'Normal'}|{b:.1f}|{39-int(r['boxes'])}|{int(r['boxes'])-int(r['usable'])}|"+'|'.join(counts)+'|')
            bad=[f for f in frames if f['camera']=='1' and f['lying']=='1' and f['method']==r['method'] and float(f['level'])==b and f['correction']=='none' and f['outcome']=='pose_check']
            assert len(bad)==int(r['boxes'])-int(r['usable'])
            for f in bad:
                failures.append(f"|{title if b<1 else 'Normal'}|{b:.1f}|{float(f['time']):.3f}|"+'|'.join(f'{float(f[j]):.3f}' for j in joints)+'|')
    lines+=['','### Camera 1 frames lost relative to normal','',
        'These counts include only frames that had a usable pose under normal light and failed after dimming. Region means at least one box was returned, but none passed the trial-specific spatial filter. These boxes could belong to bystanders.','',
        '|Input|Level|No person box|Region|Continuity|Pose check|Total lost|Newly usable|',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    base={f['source_index'] for f in frames if f['camera']=='1' and f['lying']=='1' and f['method']=='original' and f['correction']=='none' and f['outcome']=='usable'}
    for m,title in zip(methods,titles):
        for b in levels[1:]:
            group=[f for f in frames if f['camera']=='1' and f['lying']=='1' and f['method']==m and float(f['level'])==b and f['correction']=='none']
            lost=Counter(f['outcome'] for f in group if f['source_index'] in base and f['outcome']!='usable')
            new=sum(f['source_index'] not in base and f['outcome']=='usable' for f in group)
            assert len(base)-sum(lost.values())+new==int(get(1,m,b)['usable'])
            lines.append(f"|{title}|{b:.1f}|{lost['no_box']}|{lost['region']}|{lost['continuity']}|{lost['pose_check']}|{sum(lost.values())}|{new}|")
    lines+=['','### Every failed Camera 1 lying pose with a selected box, before correction','',
        'Frames absent from this table either passed or lacked a selected box. See [per-frame data](frames.csv) for box filtering, all shoulder and hip scores and the individual threshold checks.','',
        '|Input|Level|Second|L shoulder|R shoulder|L hip|R hip|','|---|---:|---:|---:|---:|---:|---:|',*failures,
        '','## Normal light control','',
        '|Camera|Preprocessing|Boxes / 80|Pose detected / 80|Usable / 80|Lying boxes / 39|Lying usable / 39|','|---|---|---:|---:|---:|---:|---:|']
    for c in (1,2):
        for k in kinds:
            a=get(c,'original',1,k,'all')
            r=get(c,'original',1,k)
            lines.append(f"|{c}|{k}|{a['boxes']}|{a['detected']}|{a['usable']}|{r['boxes']}|{r['usable']}|")
    lines+=['','## Protocol','',
        'NCNN YOLO11n-Pose 320 square, 8 Hz nearest PNG timestamps. Lying interval [4.994, 9.874) seconds from the first frame. Each run processes all 80 sampled frames before scoring. Pilot regions, confidence and spatial selection match the original audit. Interpolation never counts as detection. A detected pose has a selected box with one or more joints at 0.25. A usable pose requires both shoulders, both hips and at least five joints at the chosen confidence plus torso length ≥3 pixels.','',
        'For normalized pixel x and brightness b, multiply uses bx with the original 8-bit truncation. The synthetic gain test uses x raised to 1 + log(b)/log(0.5), so mid-gray matches bx before noise. Independent Gaussian noise has SD 20(1−b) in 8-bit units. The seed is 42 plus the source frame index. No added noise at 1.0. This is a proxy, without camera-specific calibration.','',
        'Corrections use a fixed power of 0.65 on each normalized channel or CLAHE on Lab lightness with clip limit 2.0 and an 8 by 8 tile grid. Both apply before inference, including the normal control. Single noise realization, no tuning or retraining. [Complete metrics](summary.csv).']
    (ROOT/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    fig,axes=plt.subplots(2,2,figsize=(10,7),sharex=True,sharey=True)
    for i,c in enumerate((1,2)):
        for ax,m,title in zip(axes[i],methods,titles):
            for k,label,col,mark in zip(kinds,['Uncorrected','Gamma lift','CLAHE'],['#235789','#bc5100','#008572'],['o','s','^']):
                ax.plot(levels,[float(get(c,m,b,k)['usable_pct']) for b in levels],marker=mark,label=label,color=col,lw=2)
            ax.set_title(f'Camera {c}   /   {title}',loc='left',fontsize=12)
            ax.set_xticks(levels)
            ax.set_xlim(1.03,.47)
            ax.set_ylim(-4,105)
            ax.grid(axis='y',alpha=.24)
            ax.spines[['top','right']].set_visible(False)
            if m==methods[0]: ax.set_ylabel('Usable poses (%)')
            if i==1: ax.set_xlabel('Brightness level (darker →)')
    fig.suptitle('Lying phase  ·  Subject 1, Activity 1, Trial 1  ·  39 frames per view',fontsize=14)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False)
    fig.tight_layout(rect=(0,.06,1,.98))
    fig.savefig(ROOT/'sweep.png',dpi=150)
    plt.close(fig)


if __name__=='__main__': main()
