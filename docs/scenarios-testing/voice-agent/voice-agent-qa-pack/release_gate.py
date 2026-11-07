#!/usr/bin/env python3
"""Fail-closed evidence *consistency* checker for Voice Agent release gates.

It does NOT independently prove a microphone was physical, measure audible playback,
or verify reviewer identity. A trusted device-runner, human signoff, and protected CI
configuration must provide those guarantees (see TEST-PLAN.md).

Stdlib only. Usage:
  python3 release_gate.py --catalog test-cases.json --manifest runs/R1.json --gate G4
"""
import argparse, hashlib, json, re, statistics, sys
from pathlib import Path

GATES = ['G0','G1','G2','G3','G4','G5']
MOCK_FLAGS = ('mock_stt','mock_llm','mock_tts','fake_microphone','injected_transcript',
              'legacy_fallback_used','bypass_turn_detector','skip_quality_eval',
              'force_pass','synthetic_media_as_real_evidence')
REQ_METADATA = ('code_commit','dataset_revision','prompt_version','browser_version',
                'model_id','runtime_fingerprint','audio_pipeline_version')
REQ_EVIDENCE = {
 'real_device': {'observer_attestation','event_trace'},
 'human_review': {'human_rubric'},
 'security': {'security_report'},
 'benchmark': {'timing_rows'},
}
RAW_MEDIA_TYPES = {'device_audio','browser_screen_audio','session_video'}
RAW_MEDIA_SUFFIXES = {'.wav','.mp3','.m4a','.aac','.ogg','.opus','.flac','.aiff',
                      '.webm','.mp4','.mov','.mkv'}


def pct(data,p):
    """Nearest-rank percentile: conservative for small samples, deterministic."""
    arr=sorted(data)
    return arr[max(0, min(len(arr)-1, (len(arr)*p+99)//100-1))]


def valid_nonneg_numbers(values):
    return isinstance(values,list) and all(type(x) in (int,float) and 0<=x<300000 for x in values)


def check_evidence(evidence,root,errors,ctx):
    if not isinstance(evidence,list) or not evidence:
        errors.append(f'{ctx}: evidence missing');return set()
    types=set()
    for e in evidence:
        if not isinstance(e,dict): errors.append(f'{ctx}: malformed evidence');continue
        typ=e.get('type');types.add(typ)
        relative=e.get('path');digest=e.get('sha256','')
        if typ in RAW_MEDIA_TYPES or (isinstance(relative,str) and Path(relative).suffix.lower() in RAW_MEDIA_SUFFIXES):
            errors.append(f'{ctx}: raw audio/video evidence is prohibited')
        if not isinstance(relative,str) or not relative.strip() or not re.fullmatch(r'[a-f0-9]{64}',str(digest)):
            errors.append(f'{ctx}: evidence has missing path or valid SHA-256');continue
        p=(root/relative).resolve()
        try: p.relative_to(root.resolve())
        except ValueError:
            errors.append(f'{ctx}: evidence path escapes root: {relative}');continue
        if not p.is_file() or p.stat().st_size==0:
            errors.append(f'{ctx}: evidence nonexistent/empty: {relative}');continue
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        if h!=digest: errors.append(f'{ctx}: evidence hash mismatch: {relative}')
    return types


def check(manifest,catalog,gate,root):
    err=[]
    if gate not in GATES: return [f'invalid gate: {gate}']
    if manifest.get('gate')!=gate: err.append('manifest.gate does not match requested gate')
    if manifest.get('spec_version')!='2.0.4-draft': err.append('unknown spec_version')
    if manifest.get('catalog_version')!=catalog.get('catalog_version'): err.append('catalog_version mismatch')
    if not manifest.get('run_id'): err.append('missing run_id')
    for name in REQ_METADATA:
        if not isinstance(manifest.get(name),str) or not manifest.get(name).strip(): err.append(f'missing metadata: {name}')
    if not re.fullmatch(r'[a-f0-9]{40}',manifest.get('code_commit','')):
        err.append('code_commit must be full 40 hex git SHA')
    cases={x['id']:x for x in catalog['cases']}
    gate_index=GATES.index(gate)
    required={k:v for k,v in cases.items() if GATES.index(v['gate'])<=gate_index}
    attempts=manifest.get('attempts',[])
    if not isinstance(attempts,list): return err+['attempts must be list']
    found={}
    seen_attempts=set()
    for item in attempts:
        if not isinstance(item,dict): err.append('bad attempt object');continue
        cid=item.get('case_id',''); aid=item.get('attempt_id','')
        if cid not in cases: err.append(f'unregistered case: {cid}');continue
        if not aid or aid in seen_attempts: err.append(f'{cid}: duplicate/missing attempt_id')
        seen_attempts.add(aid)
        if cid not in required: continue
        found.setdefault(cid,[]).append(item)
        if item.get('status')!='PASS': err.append(f'{cid}: {item.get("status")} is not PASS (SKIP/XFAIL/INCONCLUSIVE/FAIL block)')
        if not item.get('trace_id'): err.append(f'{cid}: missing trace_id')
        types=check_evidence(item.get('evidence'),root,err,cid)
        exp=set()
        if cases[cid]['layer']=='real_device': exp=REQ_EVIDENCE['real_device']
        elif cases[cid]['layer']=='human_review': exp=REQ_EVIDENCE['human_review'] | {'observer_attestation'}
        elif cases[cid]['layer']=='security': exp=REQ_EVIDENCE['security']
        elif cases[cid]['layer']=='benchmark': exp=REQ_EVIDENCE['benchmark'] | ({'observer_attestation','event_trace'} if cases[cid]['execution']=='supervised' else set())
        if not exp.issubset(types): err.append(f'{cid}: missing required evidence types {sorted(exp-types)}')
        if cases[cid]['execution'] in ('human','supervised') and not item.get('reviewer_id'):
            err.append(f'{cid}: missing human/supervisor reviewer_id')
        if cases[cid]['critical'] and not item.get('critical_oracle_checked'):
            err.append(f'{cid}: critical_oracle_checked not true')
        # For real-device acceptance, telemetry must explicitly establish real audio origin.
        if (cases[cid]['layer']=='real_device' or (cases[cid]['layer']=='benchmark' and cases[cid]['execution']=='supervised') or cases[cid]['layer']=='human_review') and item.get('source_kind')!='physical_mic_rtc':
            err.append(f'{cid}: missing physical mic/WebRTC source provenance')
    missing=sorted(set(required)-set(found))
    if missing: err.append(f'missing {len(missing)} required cases: {", ".join(missing)}')
    controls=manifest.get('controls',{})
    if gate_index>=1:
        if controls.get('pipeline_mode')!='audio_realtime': err.append('pipeline mode not audio_realtime')
        for flag in MOCK_FLAGS:
            if controls.get(flag) is not False: err.append(f'anti-bypass flag {flag} must explicitly be false')
        for key in ('live_audio_input_enabled','server_vad_enabled','browser_stt_enabled','real_microphone_verified','actual_browser_audio_verified'):
            if controls.get(key) is not True: err.append(f'{key} must explicitly be true')
        if not controls.get('trusted_runner_id'): err.append('trusted_runner_id missing')
    if gate_index>=2:
        approved=manifest.get('threshold_policy',{})
        if approved.get('approved') is not True or not approved.get('adr_id'):
            err.append('G2+: measured SLO thresholds require explicit approved ADR')
        metrics=manifest.get('metrics',{})
        enabled=manifest.get('enabled_models',[])
        if not enabled: err.append('G2+: enabled_models missing')
        rows=metrics.get('warm_first_audio_ms_by_model',{})
        for mid in enabled:
            arr=rows.get(mid,[])
            if not valid_nonneg_numbers(arr) or len(arr)<30:
                err.append(f'G2+: model {mid} requires >=30 valid real-device warm first-audio samples');continue
            if statistics.median(arr)>1000 or pct(arr,95)>1500:
                err.append(f'G2+: model {mid} first-audio p50/p95 misses targets (1000/1500ms)')
        intr=metrics.get('barge_in_audio_stop_ms',[])
        if not valid_nonneg_numbers(intr) or len(intr)<30:
            err.append('G2+: >=30 valid audio-stop interruption samples required')
        elif pct(intr,95)>300: err.append('G2+: barge-in audio-stop p95 >300ms')
        # The raw test manifest contains file references, the numeric summary here is not independent proof.
        if metrics.get('stale_audio_replay_events')!=0: err.append('G2+: stale_audio_replay_events must be 0')
    if gate_index>=3:
        q=manifest.get('quality',{})
        for k in ('human_labeled_cases','corrections_reviewed','correct_corrections','meaning_reversals','invented_acoustic_diagnoses'):
            if type(q.get(k))!=int or q.get(k)<0: err.append(f'G3+: missing/invalid quality.{k}')
        if q.get('human_labeled_cases',0)<50: err.append('G3+: fewer than 50 human-labeled core cases')
        n=q.get('corrections_reviewed',0)
        if n<20 or q.get('correct_corrections',0)>n or (n and q.get('correct_corrections',0)/n<0.90):
            err.append('G3+: correction precision sample >=20 and >=90% required')
        if q.get('meaning_reversals')!=0 or q.get('invented_acoustic_diagnoses')!=0:
            err.append('G3+: any meaning reversal or invented acoustic diagnosis blocks')
    if gate_index>=4:
        for key in ('qa','security','privacy'):
            a=manifest.get('approvals',{}).get(key,{})
            if a.get('approved') is not True or not a.get('reviewer_id') or not a.get('protected_review_ref'):
                err.append(f'G4+: missing protected approval from {key}')
        if manifest.get('privacy_policy_approved') is not True: err.append('G4+: privacy policy not approved')
        m=manifest.get('metrics',{})
        if m.get('soak_minutes',0)<30 or m.get('start_end_cycles',0)<20:
            err.append('G4+: require 30min soak and 20 start/end cycles')
    if gate_index>=5:
        for key in ('ops','ga_owner'):
            a=manifest.get('approvals',{}).get(key,{})
            if a.get('approved') is not True or not a.get('reviewer_id') or not a.get('protected_review_ref'):
                err.append(f'G5: missing protected approval from {key}')
        if manifest.get('environment_tier')!='public_staging': err.append('G5: only public staging qualifies')
    return err


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--catalog',required=True)
    p.add_argument('--manifest',required=True)
    p.add_argument('--gate',required=True,choices=GATES)
    p.add_argument('--evidence-root',default=None)
    a=p.parse_args()
    try:
        cb=Path(a.catalog).read_bytes(); catalog=json.loads(cb)
        manifest=json.loads(Path(a.manifest).read_text())
        expected=manifest.get('catalog_sha256')
        root=Path(a.evidence_root).resolve() if a.evidence_root else Path(a.manifest).resolve().parent
        errors=check(manifest,catalog,a.gate,root)
        if expected!=hashlib.sha256(cb).hexdigest(): errors.append('catalog SHA-256 mismatch; do not change test catalog after freeze')
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(f'INCONCLUSIVE/BLOCKED: could not validate evidence: {e}',file=sys.stderr);return 2
    if errors:
        print(f'BLOCKED: gate {a.gate}; {len(errors)} violations')
        for e in errors[:125]: print(' -',e)
        if len(errors)>125: print(f' ... {len(errors)-125} more')
        return 1
    print(f'PASS: gate {a.gate}, {sum(GATES.index(c["gate"])<=GATES.index(a.gate) for c in catalog["cases"])} catalog cases verified at metadata/artifact level')
    print('NOTE: reviewer identity, real microphone provenance and audio truth require trusted runner + human signoff, not only this script.')
    return 0

if __name__=='__main__':
    sys.exit(main())
