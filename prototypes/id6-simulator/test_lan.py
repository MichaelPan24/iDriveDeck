import json
import threading
import unittest
from http.client import HTTPConnection
from lan import Bridge


class LinkTest(unittest.TestCase):
    def setUp(self):
        self.server = Bridge('127.0.0.1', 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def send(self, path, obj, key='', expected=200, origin=None):
        c = HTTPConnection(*self.server.server_address, timeout=3)
        c.request('POST', path, json.dumps(obj), {'Origin': origin or self.server.origin,
                  'Content-Type': 'application/json', 'Authorization': 'Bearer '+key})
        r = c.getresponse()
        self.assertEqual(expected, r.status)
        result = json.loads(r.read())
        c.close()
        return result

    def test_pair_and_sync(self):
        s = self.server
        c = HTTPConnection(*s.server_address)
        c.request('GET','/')
        html = c.getresponse().read().decode()
        c.close()
        self.assertIn('局域网模拟', html)
        for secret in (s.reader, s.writer, s.code):
            self.assertNotIn(secret, html)
        self.send('/display', {}, expected=403)
        self.send('/pair', {'code':'00000000'}, expected=403)
        self.send('/pair', {'code':s.code}, origin='http://other.invalid', expected=403)
        code = self.send('/display', {}, s.reader)['code']
        writer = self.send('/pair', {'code':code})['key']
        self.send('/pair', {'code':code}, expected=409)
        payload = dict(page=1, theme=2, target=7300, slots=list(range(9)))
        self.send('/send', payload, s.reader, 403)
        self.send('/display', {}, writer, 403)
        self.assertEqual(self.send('/send',payload,writer)['revision'],1)
        for bad in [dict(page=9), dict(slots=[0]*9), dict(theme=True), dict(target=6650),
                    dict(target=9000), dict(path='anything'), dict(slots=[32]*9)]:
            self.send('/send',dict(payload,**bad),writer,400)
        received = self.send('/display',{},s.reader)
        self.assertEqual(received['state'],payload)
        self.assertEqual(received['code'],'')
        self.send('/display',dict(revision=1),s.reader)
        self.assertEqual(self.send('/send',payload,writer)['ack'],1)
        s.last -= 6
        self.assertFalse(self.send('/display',{},s.reader)['online'])
        self.assertEqual(self.send('/send',dict(payload,target=7400),writer)['revision'],2)
        self.assertTrue(self.send('/display',{},s.reader)['online'])

    def test_limits(self):
        for _ in range(8):
            self.send('/pair',{},expected=403)
        self.send('/pair',{},expected=429)
        self.send('/send',{'s':'x'*1100},expected=400)
        with self.assertRaises(ValueError):
            Bridge('0.0.0.0',0)


if __name__=='__main__':
    unittest.main()
