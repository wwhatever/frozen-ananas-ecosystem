import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import json
from PIL import Image
from creative_lab import run

class FrozenAnanasTests(unittest.TestCase):
    def test_demo_entries_do_not_count(self):
        entry={'works':[{'status':'published','demo':True,'published_at':datetime.now(timezone.utc).isoformat()}]}
        self.assertEqual(run.count_today(entry),0)
    def test_real_entry_counts(self):
        entry={'works':[{'status':'published','demo':False,'published_at':datetime.now(timezone.utc).isoformat()}]}
        self.assertEqual(run.count_today(entry),1)
    def test_fingerprint_stable(self):
        im=Image.new('RGB',(100,100),'red')
        self.assertEqual(run.fingerprint(im),run.fingerprint(im.copy()))
    def test_preflight_rejects_unresolved_generic_defaults(self):
        concept={'title':'Example','idea':'Concept','obvious_outputs':['Generic skyline','Glowing orb'],'conceptual_necessity':'Required relationship'}
        response={'approved':True,'conceptual_strength':9,'distinctiveness':9,
                  'strongest_objection':'Risk that the imagery is overly familiar.',
                  'concrete_surprise':'Unusual relationship of these separate visual systems.',
                  'source_connection':'Two separate knowledge domains inform the structure.',
                  'unresolved_defaults':['Generic skyline']}
        payload={'output':[{'content':[{'type':'output_text','text':json.dumps(response)}]}]}
        with patch.object(run,'api',return_value=payload):
            self.assertFalse(run.preflight(concept,[])['approved'])
        response['unresolved_defaults']=[]
        payload['output'][0]['content'][0]['text']=json.dumps(response)
        with patch.object(run,'api',return_value=payload):
            self.assertTrue(run.preflight(concept,[])['approved'])

    def test_image_critic_allows_transformed_familiar_motifs(self):
        concept={'title':'Example','idea':'A visual hypothesis','obvious_outputs':['Glowing ring','Landscape'],
                 'conceptual_necessity':'The form exposes a nonliteral connection.'}
        response={'approved':True,'composition':8,'distinctiveness':8,'immersive_impact':8,
                  'technical_quality':8,'conceptual_strength':9,'issues':[],'blocking_issues':[],
                  'predictable_elements':['familiar circle'], 'unresolved_defaults':[],
                  'surprise_evidence':'The familiar circle is substantially transformed through the underlying concept.',
                  'strongest_case_against':'The form could still resemble familiar abstract imagery.',
                  'reason':'Specific concept transformation verified.'}
        payload={'output':[{'content':[{'type':'output_text','text':json.dumps(response)}]}]}
        with patch.object(run,'api',return_value=payload):
            self.assertTrue(run.critique(Image.new('RGB',(1024,1024),'gray'),concept)['approved'])
        response['unresolved_defaults']=['familiar circle']
        payload['output'][0]['content'][0]['text']=json.dumps(response)
        with patch.object(run,'api',return_value=payload):
            self.assertFalse(run.critique(Image.new('RGB',(1024,1024),'gray'),concept)['approved'])

    def test_dry_run_avoids_api(self):
        with patch.object(run,'MODE','dry-run'),patch.object(run,'api',side_effect=AssertionError('Paid request')):
            run.main()

if __name__ == '__main__':
    unittest.main()
