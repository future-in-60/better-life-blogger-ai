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
