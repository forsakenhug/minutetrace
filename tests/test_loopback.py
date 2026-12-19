import http.client
import json
import threading
import unittest
from unittest.mock import patch

from app import Handler, LoopbackServer

class LocalOnlyServer(unittest.TestCase):
    def test_real_bind_and_endpoint_without_reverse_dns(self):
        with patch('socket.getfqdn',side_effect=AssertionError('Reverse DNS must never run on bind')), \
             patch('socket.gethostbyaddr',side_effect=AssertionError('Address lookup must never run on bind')), \
             LoopbackServer(('127.0.0.1',0),Handler) as server:
            self.assertEqual(server.server_name,'127.0.0.1')
            self.assertEqual(server.server_port,server.server_address[1])
            self.assertGreater(server.server_port,0)
            server.addr=f'{server.server_name}:{server.server_port}'
            server.token='deliberate-test-token'
            server.arc=object()  # Language discovery does not use the meeting archive.
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            conn=http.client.HTTPConnection(server.server_name,server.server_port,timeout=5)
            try:
                conn.request('GET','/api/languages')
                result=conn.getresponse();self.assertEqual(result.status,403);result.read()
                conn.request('GET','/api/languages',headers={'Host':'another.example','Authorization':'Bearer '+server.token})
                result=conn.getresponse();self.assertEqual(result.status,403);result.read()
                conn.request('GET','/api/languages',headers={'Authorization':'Bearer '+server.token})
                result=conn.getresponse();self.assertEqual(result.status,200)
                self.assertEqual(len(json.loads(result.read())['speech']),99)
            finally:
                conn.close();server.shutdown();worker.join(timeout=5)
            self.assertFalse(worker.is_alive())
