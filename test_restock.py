from unittest import TestCase
from unittest.mock import patch
from feasibility85 import refresh_shortfall


class Recheck(TestCase):
    def test_five_live_and_one_saved(self):
        url='https://commons.wikimedia.org/wiki/File:Desk.jpg'
        task=dict(photo_sources=[url],photos85=['desk'])
        five=[('desk',dict(source=str(i))) for i in range(5)]
        with patch('photos.commons',return_value=[dict(source=url,title='Desk.jpg',description='desk')]) as get:
            with patch('photos.metadata',side_effect=lambda x:x):
                self.assertEqual(len(refresh_shortfall(task,five)),6)
                get.assert_called_once_with({'titles':'File:Desk.jpg'})
            with patch('photos.metadata',side_effect=lambda x:None if x['source']==url else x):
                self.assertEqual(len(refresh_shortfall(task,five)),5)
