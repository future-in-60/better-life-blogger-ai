import hashlib, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock,patch
from recovery85 import retained
from photos import add_photos


class Recovery(unittest.TestCase):
    def test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=b'original'
            digest=hashlib.sha256(data).hexdigest()
            m=dict(src=digest[:24]+'.webp',sha256=digest,visual_approved=True,author='author',license='https://creativecommons.org/licenses/by/4.0/',source='https://commons.wikimedia.org/wiki/File:Example.jpg')
            path=Path(tmp)/m['src']
            path.write_bytes(data)
            self.assertEqual(list(retained(Path(tmp),[m])),[(data,m)])
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                list(retained(Path(tmp),[m]))

    def test_no_visual_recheck(self):
        items=[(b,dict(source=str(i),title='Cloud',sha256=hashlib.sha256(b).hexdigest(),query='cloud',section='intro',visual_approved=True,attribution='source',license='url')) for i,b in enumerate([b'a',b'b'])]
        verify=Mock()
        verify.batch.calls=0
        with patch('photos.candidates',return_value=[]),patch('photos.store',return_value='local'):
            body,count=add_photos('<h2>Cloud</h2>','Storm','preview',verifier=verify,retained=items)
        self.assertEqual(count,2)
        verify.batch.assert_not_called()

    def test_institution_and_relevance(self):
        from feasibility85 import screen
        from research import allowed
        self.assertTrue(allowed('https://www.apa.org/topics'))
        self.assertFalse(allowed('https://www.apa.org.notexample.org/topics'))
        item=dict(terms85=['partner'])
        pages={f'https://college{i}.edu/guide':'\n'.join(f'When a partner shares a concern here is some advice to follow for this conversation {i} {j}' for j in range(9)) for i in range(3)}
        pages['https://bad.edu/article']='unrelated '*200
        pages['https://mirror.edu/article']=pages['https://college0.edu/guide']
        accepted,report=screen(item,pages)
        self.assertEqual(len(accepted),3)
        self.assertEqual(report['potential'],27)

    def test_preflight_before_model(self):
        from feasibility85 import shortlist
        with patch('feasibility85.collect',return_value={}),patch('feasibility85.pictures') as search,patch('feasibility85.atomic'):
            self.assertEqual(shortlist([dict(guide='x',question='topic',photos85=['people'],category='Relationships')],{},'Relationships'),[])
            search.assert_not_called()

    def test_provider_backoff(self):
        import photos,requests
        error=requests.HTTPError(response=Mock(status_code=429))
        with patch('photos.offline_providers',set()),patch('photos.get',side_effect=error) as get,patch('photos.commons',return_value=[]):
            list(photos.candidates('conversation'))
            list(photos.candidates('friendship'))
            get.assert_called_once()
            self.assertEqual(photos.offline_providers,{'openverse'})
