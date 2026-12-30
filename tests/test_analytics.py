import unittest
from app.analytics import analyze, extract_skills, import_jobs, import_sponsors, normalize_company, score_match, safe_url

HEADER='title,company,country,description,location,posted_date,url\n'


class SkillTests(unittest.TestCase):
    def test_extract_aliases_and_boundaries(self):
        found=extract_skills('Python, PySpark, sklearn, natural language processing, JavaScript and GitHub Actions.')
        self.assertIn('Apache Spark',found)
        self.assertIn('scikit-learn',found)
        self.assertIn('NLP',found)
        self.assertIn('JavaScript',found)
        self.assertIn('GitHub Actions',found)
        self.assertNotIn('Java',found)
        self.assertNotIn('Git',found)

    def test_match_coverage(self):
        score, matches, gaps=score_match(['Python','SQL','Docker'],['python','SQL'])
        self.assertEqual(score,67)
        self.assertEqual(matches,['Python','SQL'])
        self.assertEqual(gaps,['Docker'])
        self.assertEqual(score_match([],['SQL']),(None,[],[]))
        self.assertEqual(score_match(['SQL'],[])[0],0)

    def test_normalize_company(self):
        self.assertEqual(normalize_company('  EXÁMPLE   B.V. '),'example b v')
        self.assertNotEqual(normalize_company('Example B.V.'),normalize_company('Example Holding B.V.'))


class ImportTests(unittest.TestCase):
    def test_required_columns(self):
        with self.assertRaisesRegex(ValueError,'Missing vacancy columns'):
            import_jobs('company,title\nX,Y\n')

    def test_quality_dedup_validation(self):
        data=HEADER+'Analyst,Example,NL,SQL,Delft,2026-12-01,https://example.com/job/1\nAnalyst,Example,NL,SQL,Delft,2026-12-01,https://example.com/job/1\n,Example,NL,SQL,Delft,,\nEngineer,Other,BE,Python,Ghent,invalid,\n'
        jobs, q=import_jobs(data)
        self.assertEqual(q,{'input_rows':4,'valid_jobs':2,'invalid_rows':1,'duplicates_removed':1,'invalid_dates':1})
        self.assertEqual(jobs[0]['country'],'Netherlands')
        self.assertEqual(jobs[1]['posted_date'],'')

    def test_european_delimiter(self):
        rows,_=import_jobs('title;company;country;description\nAnalyst;Test;BE;Excel\n')
        self.assertEqual(rows[0]['country'],'Belgium')

    def test_malformed_and_empty_csv(self):
        for data in ['', 'title,title,country,description\nA,B,C,D\n', HEADER+'A,B,C,D,E,F,G,H\n']:
            with self.assertRaises(ValueError):
                import_jobs(data)

    def test_sponsor_large_registry(self):
        csv='company\n'+'\n'.join(f'Example {i} BV' for i in range(3864))
        self.assertEqual(len(import_sponsors(csv)),3864)

    def test_bad_sponsor_header(self):
        with self.assertRaisesRegex(ValueError,'Sponsor CSV needs a company'):
            import_sponsors('wrong\nA\n')

    def test_url_safety(self):
        for value in ['javascript:alert(1)','file:///etc/passwd','https://user:pass@example.com','']:
            self.assertEqual(safe_url(value),'')
        self.assertEqual(safe_url('https://example.com/a'),'https://example.com/a')


class AnalysisTests(unittest.TestCase):
    def test_sponsor_signals(self):
        data=HEADER+'Engineer,Example B.V.,NL,Python,Delft,,\nAnalyst,Other,NL,SQL,Amsterdam,,\nData Analyst,Example B.V.,BE,SQL,Ghent,,\n'
        result=analyze(data,['Python','SQL'],'company\nEXAMPLE B.V.\n')
        signals={j['title']:j['sponsor_signal'] for j in result['jobs']}
        self.assertEqual(signals,{'Engineer':'Registry name match','Analyst':'No exact match','Data Analyst':'Not applicable'})
        no_reference=analyze(data,['Python'])
        self.assertEqual(next(j for j in no_reference['jobs'] if j['title']=='Engineer')['sponsor_signal'],'Not checked')

    def test_demand_sorting_and_no_skill(self):
        data=HEADER+'Engineer,Example,NL,Python and SQL,Delft,,\nManager,Other,BE,Communication,Ghent,,\nAnalyst,Other,BE,SQL,Ghent,,\n'
        result=analyze(data,['SQL'])
        self.assertEqual(result['skill_demand'][0],{'skill':'SQL','count':2})
        self.assertEqual([j['match_score'] for j in result['jobs']],[100,50,None])


if __name__ == '__main__':
    unittest.main()
