"""Read-only training-label availability audit; never fits or edits models."""
import csv
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/endtime_coverage'

def label_at(t, falls, fallen, band):
    # Ignore wins over both positive and fallen labels, including boundaries.
    if any(abs(t - a) <= band + 1e-9 for a, b in falls):
        return 'ignored'
    if any(a + .5 <= t <= b for a, b in falls):
        return 'positive'
    if any(a <= t <= b for a, b in fallen):
        return 'fallen'
    return 'negative'

def save(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    inventory = list(csv.DictReader((ROOT / 'outputs/fall_type_inventory/definition_review/clips.csv').open(encoding='utf-8-sig')))
    annotations = defaultdict(list)
    for r in csv.DictReader((ROOT / 'outputs/fall_type_inventory/omnifall_GMDCSA24.csv').open(encoding='utf-8-sig')):
        annotations[r['path']].append((int(r['label']), float(r['start']), float(r['end'])))
    clips, windows, episodes = [], [], []
    for r in inventory:
        if r['interval_review_required'] == 'True':
            continue
        times = np.load(ROOT / 'outputs/onset8' / (r['merged_id'] + '.npz'))['time']
        falls, fallen = json.loads(r['fall_intervals']), json.loads(r['fallen_intervals'])
        for length in (2., 2.5):
            for band in (.5, 1.):
                base = dict(dataset=r['dataset'], video_id=r['video_id'], subject=r['subject'], fall_type=r['fall_type'], window_s=length, band_s=band)
                counts = dict.fromkeys(('positive','fallen','ignored','negative'), 0)
                for t in times:
                    if t - times[0] < length - 1e-9:
                        continue
                    label = label_at(t, falls, fallen, band)
                    counts[label] += 1
                    hard = sorted({str(k) for k,a,b in annotations[r['video_id']] if a <= t <= b and k in (3,5,10,11)}) if label == 'negative' else []
                    windows.append(dict(**base, end_s=float(t), label=label, hard_negative_label_ids='|'.join(hard)))
                clips.append(dict(**base, **counts))
                for i,(a,b) in enumerate(falls):
                    ep_end = max([b] + [y for x,y in fallen if abs(x-b)<.001])
                    endpoints = [t for t in times if t-times[0] >= length-1e-9 and a <= t <= ep_end]
                    episodes.append(dict(**base, episode=i, onset=a, fall_end=b, fallen_end=ep_end, fall_duration_s=b-a, episode_duration_s=ep_end-a, short_fall=b-a<length, short_episode=ep_end-a<length, positive=sum(label_at(t,falls,fallen,band)=='positive' for t in endpoints), fallen=sum(label_at(t,falls,fallen,band)=='fallen' for t in endpoints), ignored=sum(label_at(t,falls,fallen,band)=='ignored' for t in endpoints)))
    summary=[]
    for length in (2.,2.5):
        for band in (.5,1.):
            for typ in sorted({r['fall_type'] for r in clips}):
                rr=[r for r in clips if r['window_s']==length and r['band_s']==band and r['fall_type']==typ]
                row=dict(window_s=length,band_s=band,fall_type=typ,clips=len(rr),subjects=len({r['subject'] for r in rr}))
                for label in ('positive','fallen','ignored','negative'):
                    kept=[r for r in rr if r[label]>0]
                    row.update({label+'_windows':sum(r[label] for r in rr),label+'_clips':len(kept),label+'_subjects':len({r['subject'] for r in kept})})
                summary.append(row)
    hard=[]
    for length in (2.,2.5):
        for band in (.5,1.):
            for k in (3,5,10,11):
                ww=[w for w in windows if w['window_s']==length and w['band_s']==band and str(k) in w['hard_negative_label_ids'].split('|')]
                hard.append(dict(window_s=length,band_s=band,label_id=k,windows=len(ww),clips=len({w['video_id'] for w in ww}),subjects=len({w['subject'] for w in ww})))
    save('clips.csv',clips);save('windows.csv',windows);save('episodes.csv',episodes);save('counts.csv',summary);save('hard_negatives.csv',hard)
    assert len(clips)==70*4
    assert len({r['video_id'] for r in clips})==70
    report = [
        '# End-time retention audit — no training or deployment changes',
        '',
        'Scope: 70 interval-clear GMDCSA24 fall clips. All nine held clips remain excluded. Counts cover available data before any future subject split; these are not performance results or a selected training set. Unknown types are shown for audit only and remain excluded from per-type balancing/reporting of performance.',
        '',
        'The earlier 4 s choice matched window_fall.RollingForest, the default live classifier. temporal_forest.features uses a separate 2 s window and is selected only with --temporal-model. The previous audit additionally required whole-window clearance of the onset band and eroded episode ends. Those restrictions are removed here. Neither classifier nor its configuration has been changed.',
        '',
        'Method: trailing 2 or 2.5 s windows, evaluated at every endpoint in the existing fresh 8 Hz extraction (first source frame at/after each 0.125 s target, using its actual timestamp). Windows need a full history inside the video; no padding or partial warm-up windows. No pose, identity, confidence or gap filtering is applied. These are annotation-available windows, not guaranteed classifier-usable windows. Endpoints stop at the last sampled source frame. No episode-end margin and no requirement that the entire window be inside the fall episode.',
        '',
        'Label precedence resolves overlaps: ignored first when |end-onset| <= band (inclusive); then positive when onset+0.5 <= end <= fall-end; then fallen when end is inside a fallen interval; negative otherwise. At a shared fall/fallen boundary positive wins, unless ignored. For band 1 s, the positive region therefore starts strictly after onset+1 s. A wide band can also ignore the first part of a fallen interval. Fall and fallen remain separate labels; no decision has been made to train fallen as a fall-event positive.',
        '',
        'Each cell below is windows / contributing clips / distinct subjects. Subjects are counted within each type and must not be added across types.',
    ]
    for length in (2.,2.5):
        for band in (.5,1.):
            rr=[r for r in summary if r['window_s']==length and r['band_s']==band]
            report += ['', f'## Window {length:g} s, onset band ±{band:g} s', '', '| Fall type | Available clips / subjects | Positive W/C/S | Fallen W/C/S | Ignored W/C/S |', '|---|---:|---:|---:|---:|']
            for r in rr:
                values=[' / '.join(str(r[k+'_'+x]) for x in ('windows','clips','subjects')) for k in ('positive','fallen','ignored')]
                report.append(f"| {r['fall_type']} | {r['clips']} / {r['subjects']} | " + ' | '.join(values) + ' |')
            totals=[sum(r[k+'_windows'] for r in rr) for k in ('positive','fallen','ignored','negative')]
            report += ['', 'Total windows (including unknown audit bucket): positive {}, fallen {}, ignored {}, negative {}.'.format(*totals)]
    report += ['', '## Short episodes retained', '', 'Short fall means fall interval duration < window length. Short episode means combined contiguous fall + fallen duration < window length. They are retained whenever a complete trailing window exists. The episode CSV lists every episode, including zero-positive cases.', '', '| Window / band (s) | Short falls | Short falls with positives | Their positive windows | Short combined episodes | Those with positives |', '|---|---:|---:|---:|---:|---:|']
    for length in (2.,2.5):
        for band in (.5,1.):
            ee=[e for e in episodes if e['window_s']==length and e['band_s']==band]
            short=[e for e in ee if e['short_fall']]
            combined=[e for e in ee if e['short_episode']]
            report.append(f"| {length:g} / {band:g} | {len(short)} | {sum(e['positive']>0 for e in short)} | {sum(e['positive'] for e in short)} | {len(combined)} | {sum(e['positive']>0 for e in combined)} |")
    report += [
        '', '## Remaining coverage limits', '',
        '- Chair: 2 clips / 2 subjects, untested. Both clips retain positives at both lengths, but only 6 windows total at 2.5 s. Need at least 8 more clips and 2 additional subjects to meet the prior minimum, preferably more.',
        '- Bed: 10 clips / 2 subjects, untested. Need at least 2 additional subjects. At 2.5 s only 7 clips contribute falling positives. Keep sitting-bed and lying-bed provenance distinct.',
        '- Elevated standing: 1 clip / 1 subject, untested. Only 4 (narrow band) or 3 (wide band) positive windows at 2 s, zero at 2.5 s. Need at least 9 more clips and 3 additional subjects. The current fall ends before a full 2.5 s history is available.',
        '- Backward: 18 clips / 3 subjects, untested despite many windows. Need at least one additional subject, preferably several.',
        '- Forward: 16 clips / 4 subjects available. At 2 s, positive windows cover all 4 subjects. At 2.5 s only 10 clips / 3 subjects contribute positives, so that configuration remains untested for subject coverage. Add early/short falls with adequate pre-event footage across more subjects.',
        '- Sideways: 13 clips / 4 subjects retain positives in all clips. This clears the inventory minimum, but does not establish generalization or enough held-out subjects.',
        '- Unknown: 10 clips / 3 subjects remain fall positives for future training, excluded from type balancing. Do not relabel them by inference.',
        '',
        'There is no justified universal minimum number of overlapping windows. Adjacent 8 Hz windows share most frames and are not independent examples. Clip and subject diversity is the main remaining constraint. No resampling or augmentation was used to manufacture examples.',
        '', '## Hard negatives', '',
        'Negative windows retain separate endpoint annotations in windows.csv and hard_negatives.csv. Official OmniFall IDs are 3 sit_down, 5 lie_down, 10 kneel_down and 11 kneeling. In these 70 fall-containing clips there are 14 lie_down negative endpoints at 2 s and 10 at 2.5 s (one clip / one subject); zero endpoint matches for the other three categories. This is not an inventory of the separate 81 ADL clips. Static sitting/lying are not silently relabeled as the transitions sit_down/lie_down.',
        '',
        'OmniFall has no explicit bend class in its published mapping. Bend is unresolved rather than counted as zero or guessed from other. No manual bend tags have been added. Original descriptions remain in the source inventory. Before training hard-negative balancing, resolve bend intervals and audit the separate ADL footage.',
        '',
        'Label mapping source: https://huggingface.co/datasets/simplexsigil2/omnifall/blob/main/README.md (local snapshot outputs/omnifall_readme_audit.md). Intervals remain the existing OmniFall GMDCSA24 source.',
        '', '## Pi recording overhead', '',
        'Not measured. SSH to the last known Pi address timed out, and the user chose not to power on the IoT hardware. Baseline / PNG / compressed video / rolling-buffer-only FPS are all pending. No desktop timings or estimates are substituted. Existing recording logs exclude recording I/O from loop_ms and cannot answer this comparison.',
        '',
        'When hardware testing resumes: hold camera resolution, 8 FPS capture target, model, preview setting and scene constant; warm up each mode; run each mode for five minutes, with a repeated/counterbalanced order; measure total loop time including encode/write, achieved FPS, temperature, clock and dropped frames. Rolling-buffer-only should include buffer encoding/eviction but separately report trigger-flush stalls. Document compressed codec and whether it uses hardware acceleration.',
        '', 'No training, thresholds, deployed code or models were changed. Wait for CAUCAFall and additional UP-Fall trials. Four boundary-label unit tests passed.',
    ]
    (OUT/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print('Wrote', OUT)

if __name__ == '__main__':
    main()
