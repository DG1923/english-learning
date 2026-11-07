#!/usr/bin/env python3
"""Test the evidence checker itself, including deliberate bypass attempts.
Synthetic checker fixtures never qualify as real-world Voice Agent acceptance.
"""
import hashlib, json, tempfile, unittest
from pathlib import Path
import release_gate as G

ROOT=Path(__file__).resolve().parent
CAT=json.loads((ROOT/'test-cases.json').read_text())

class ValidatorSafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.art=self.root/'evidence.json'
        self.art.write_text('{"synthetic_unit_fixture": true}\n')
        self.sha=hashlib.sha256(self.art.read_bytes()).hexdigest()
        self.m=dict(gate='G0',spec_version='2.0.4-draft',catalog_version=CAT['catalog_version'],run_id='UNIT_TEST_ONLY',
                    code_commit='f'*40,dataset_revision='fixture',prompt_version='test',browser_version='test',
                    model_id='test',runtime_fingerprint='test',audio_pipeline_version='test',
                    attempts=[])
        for c in CAT['cases']:
            if c['gate']=='G0':
                self.m['attempts'].append(dict(case_id=c['id'],attempt_id=c['id']+'-a1',status='PASS',
                     trace_id='trace-'+c['id'],critical_oracle_checked=True,
                     evidence=[dict(type='ci_report',path='evidence.json',sha256=self.sha)]))
    def tearDown(self): self.tmp.cleanup()
    def errors(self,gate='G0'): return G.check(self.m,CAT,gate,self.root)
    def test_consistent_g0_metadata_can_pass(self):
        self.assertEqual([],self.errors())
    def test_skip_is_not_pass(self):
        self.m['attempts'][0]['status']='SKIP'
        self.assertIn('not PASS',' '.join(self.errors()))
    def test_xfail_is_not_pass(self):
        self.m['attempts'][0]['status']='XFAIL'
        self.assertIn('not PASS',' '.join(self.errors()))
    def test_missing_case_blocks(self):
        self.m['attempts'].pop()
        self.assertIn('missing 1 required cases',' '.join(self.errors()))
    def test_hash_mutation_blocks(self):
        self.art.write_text('{"tampered": true}\n')
        self.assertIn('hash mismatch',' '.join(self.errors()))
    def test_empty_artifact_blocks(self):
        self.art.write_text('')
        self.assertIn('nonexistent/empty',' '.join(self.errors()))
    def test_missing_trace_blocks(self):
        self.m['attempts'][0].pop('trace_id')
        self.assertIn('missing trace_id',' '.join(self.errors()))
    def test_duplicate_attempt_id_blocks(self):
        self.m['attempts'][1]['attempt_id']=self.m['attempts'][0]['attempt_id']
        self.assertIn('duplicate/missing attempt_id',' '.join(self.errors()))
    def test_path_traversal_blocks(self):
        self.m['attempts'][0]['evidence'][0]['path']='../../etc/hosts'
        self.assertIn('escapes root',' '.join(self.errors()))
    def test_raw_audio_evidence_is_rejected(self):
        errors=[]
        G.check_evidence([dict(type='device_audio',path='evidence.json',sha256=self.sha)],self.root,errors,'AUD-01')
        self.assertIn('raw audio/video evidence is prohibited',' '.join(errors))
    def test_g1_requires_all_catalog_cases(self):
        self.m['gate']='G1'
        err=' '.join(self.errors('G1'))
        self.assertIn('missing 31 required cases',err)
    def test_mock_llm_flag_blocks_g1(self):
        self.m['gate']='G1';self.m['controls']={'mock_llm':True}
        self.assertIn('anti-bypass flag mock_llm',' '.join(self.errors('G1')))
    def test_g2_needs_real_latency_samples_and_adr(self):
        self.m['gate']='G2';self.m['enabled_models']=['test-model'];self.m['metrics']={}
        err=' '.join(self.errors('G2'))
        self.assertIn('model test-model requires >=30',err)
        self.assertIn('approved ADR',err)
    def test_g2_p95_rejects_slow_samples(self):
        self.m['gate']='G2';self.m['enabled_models']=['test-model'];
        self.m['threshold_policy']={'approved':True,'adr_id':'ADR-004'}
        self.m['metrics']={'warm_first_audio_ms_by_model':{'test-model':[900]*27+[2500]*3},
            'barge_in_audio_stop_ms':[200]*30,'stale_audio_replay_events':0}
        self.assertIn('p50/p95 misses targets',' '.join(self.errors('G2')))
    def test_g3_semantic_reversal_is_blocker(self):
        self.m['gate']='G3';self.m['quality']={'human_labeled_cases':50,'corrections_reviewed':20,
                      'correct_corrections':20,'meaning_reversals':1,'invented_acoustic_diagnoses':0}
        self.assertIn('meaning reversal',' '.join(self.errors('G3')))
    def test_g4_missing_protected_approval_blocks(self):
        self.m['gate']='G4';self.m['approvals']={}
        self.assertIn('missing protected approval from qa',' '.join(self.errors('G4')))

if __name__=='__main__': unittest.main()
