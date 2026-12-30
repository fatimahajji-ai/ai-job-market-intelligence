import unittest
from fastapi.testclient import TestClient
from app.main import app


class APITest(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)

    def test_demo_end_to_end(self):
        demo=self.client.get('/api/demo').json()
        result=self.client.post('/api/analyze',json={'jobs_csv':demo['jobs_csv'],'profile_skills':['Python','SQL'],'sponsors_csv':demo['sponsors_csv']})
        self.assertEqual(result.status_code,200)
        self.assertEqual(len(result.json()['jobs']),16)
        self.assertTrue(result.json()['sponsor_reference_loaded'])
        self.assertTrue(any(j['sponsor_signal']=='Registry name match' for j in result.json()['jobs']))

    def test_validation(self):
        self.assertEqual(self.client.post('/api/analyze',json={'jobs_csv':'bad\nvalue\n'}).status_code,400)
        self.assertEqual(self.client.post('/api/analyze',json={}).status_code,422)

    def test_homepage_and_assets(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertIn('Job market overview',self.client.get('/').text)
        self.assertEqual(self.client.get('/static/styles.css').status_code,200)
        self.assertEqual(self.client.get('/static/jobs_template.csv').status_code,200)
        self.assertIn('Python', self.client.get('/api/skills').json()['skills'])


if __name__ == '__main__':
    unittest.main()
