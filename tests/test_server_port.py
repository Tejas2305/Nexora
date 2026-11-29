import threading
import unittest

from app import server


class OneServerPerPortTests(unittest.TestCase):
    def test_a_second_server_cannot_share_a_port(self):
        first = server.Server(("127.0.0.1", 0), server.Handler)
        port = first.server_address[1]
        threading.Thread(target=first.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(OSError):
                server.Server(("127.0.0.1", port), server.Handler).server_close()
        finally:
            first.shutdown()
            first.server_close()

    def test_port_is_free_again_after_the_server_stops(self):
        first = server.Server(("127.0.0.1", 0), server.Handler)
        port = first.server_address[1]
        first.server_close()
        again = server.Server(("127.0.0.1", port), server.Handler)
        again.server_close()

    def test_main_reports_a_busy_port_instead_of_crashing(self):
        first = server.Server(("127.0.0.1", 0), server.Handler)
        try:
            self.assertEqual(server.main(first.server_address[1]), 1)
        finally:
            first.server_close()


if __name__ == "__main__":
    unittest.main()
