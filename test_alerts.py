import unittest, tempfile
from unittest.mock import patch
import alerts as a
from pathlib import Path
class Tests(unittest.TestCase):
 def setUp(self):
  self.now=a.datetime(2026,12,28,7,tzinfo=a.IST)
  self.row=dict(company='Sample',title='Full Stack Engineer',loc='Hyderabad, India',mode='Hybrid',stamp=self.now.isoformat(),body='3-5 years React Node.js Express MongoDB Python REST APIs. 2 days in office.',url='https://jobs.ashbyhq.com/example/test/application',perm=True)
 def job(self,**changes):return a.assess(**(self.row|changes))
 def test_time(self):
  for h,ok in [(0,True),(72,True),(72.01,False),(-1,False)]:
   self.assertEqual(a.fresh((self.now-a.timedelta(hours=h)).isoformat(),self.now),ok)
 def test_hybrid(self):self.assertIn('2 days in office',self.job()['mode'])
 def test_remote(self):self.assertEqual(self.job(loc='India',mode='Remote',body=self.row['body'].split('2 days')[0])['mode'],'Remote')
 def test_conflicting_mode(self):self.assertIsNone(self.job(loc='India',mode='Remote'))
 def test_onsite(self):self.assertEqual(self.job(loc='Pune',mode='OnSite')['city'],'Pune')
 def test_reject(self):
  for reject in [dict(perm=False),dict(loc='Indiana'),dict(mode=''),dict(title='Sales Manager'),dict(body='7 years React Python'),dict(salary='4-6 LPA'),dict(url='https://example.org/jobs'),dict(body='3 years Excel')]:
   self.assertIsNone(self.job(**reject))
 def test_fit(self):self.assertGreaterEqual(self.job(salary='9-15 LPA')['score'],75)
 def test_html(self):self.assertIn('&amp;',a.digest([self.job(company='A&B')],self.now,[],1,0)[1])
 def test_duplicates(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(a,'STATE',Path(tmp)),patch.object(a,'fetch',return_value=([self.job()]*2,'')),patch.object(a,'verify',return_value=True),patch.object(a,'send') as mail:
   self.assertEqual(len(a.search(self.now)[2]),1)
   mail.side_effect=OSError
   self.assertRaises(OSError,a.run,'send')
   self.assertFalse((Path(tmp)/'sent.json').exists())
   mail.side_effect=None
   a.run('send');a.run('daily')
   self.assertEqual(mail.call_count,2)
   self.assertEqual(a.search(self.now)[2],[])
if __name__=='__main__':unittest.main()
