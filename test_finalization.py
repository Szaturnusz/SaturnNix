import unittest, threading
from engine import download
class FinalizationTests(unittest.TestCase):
    def test_cancel_before_network(self):
        cancel=threading.Event(); cancel.set()
        with self.assertRaises(RuntimeError): download('https://youtube.com/watch?v=x','.', 'MP3',False,cancel,print)
    def test_invalid_urls(self):
        for url in ('https://user@youtube.com/watch?v=x','https://youtube.com:8080/watch?v=x','http://youtube.com/watch?v=x','https://youtube.com.example.org/'):
            with self.subTest(url=url), self.assertRaises(ValueError): download(url,'.','MP3',False,threading.Event(),print)
