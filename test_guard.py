import json
import runpy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

module = runpy.run_path(str(Path(__file__).with_name("xmrig-guard")))


class ThermalTests(unittest.TestCase):
    def setUp(self):
        self.miner = Mock()
        self.miner.paused.return_value = False
        self.guard = module["Guard"](self.miner, 75, 65, 30)

    def test_thresholds_and_continuous_cooling(self):
        self.guard.step(74.9, 0)
        self.miner.command.assert_not_called()
        self.guard.step(75, 1)
        self.miner.command.assert_called_once_with("pause")
        self.miner.paused.return_value = True
        for now, temp in [(2, 80), (3, 65), (30, 66), (31, 64), (60, 65)]:
            self.guard.step(temp, now)
        self.assertEqual(self.miner.command.call_count, 1)
        self.guard.step(65, 61)
        self.miner.command.assert_called_with("resume")
        self.assertFalse(self.guard.owned)

    def test_existing_pause(self):
        self.miner.paused.return_value = True
        for now, temp in enumerate([80, None, 60, 60]):
            self.guard.step(temp, now * 60)
        self.miner.command.assert_not_called()

    def test_sensor_loss(self):
        self.guard.step(None, 0)
        self.miner.command.assert_called_once_with("pause")
        self.miner.paused.return_value = True
        self.guard.step(60, 1)
        self.guard.step(None, 30)
        self.guard.step(60, 40)
        self.miner.command.assert_called_once_with("pause")

    def test_failed_pause(self):
        self.miner.command.side_effect = OSError()
        with self.assertRaises(OSError):
            self.guard.step(80, 0)
        self.assertFalse(self.guard.owned)

    def test_external_resume_while_hot(self):
        self.guard.step(80, 0)
        self.guard.step(80, 2)
        self.assertEqual(self.miner.command.call_count, 2)

    def test_hwmon(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i, driver in enumerate(["coretemp", "k10temp", "acpitz"]):
                folder = root / f"hwmon{i}"
                folder.mkdir()
                (folder / "name").write_text(driver + "\n")
                (folder / "temp1_input").write_text(str(50000 + 10000 * i))
            paths = module["discover"](root)
            self.assertEqual(module["hottest"](paths), 60)
            for bad in ["0", "broken", "-4000", "250000"]:
                paths[0].write_text(bad)
                with self.assertRaises(ValueError):
                    module["hottest"](paths)
            paths[0].unlink()
            with self.assertRaises(OSError):
                module["hottest"](paths)
            with self.assertRaises(ValueError):
                module["hottest"]([])


class ApiTests(unittest.TestCase):
    def setUp(self):
        patcher = patch("http.client.HTTPConnection")
        self.http = patcher.start()
        self.addCleanup(patcher.stop)
        self.conn = self.http.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.miner = module["Miner"](18088, "test")

    def test_protocol(self):
        self.response.read.return_value = b'{"paused":false}'
        self.assertFalse(self.miner.paused())
        self.http.assert_called_once_with("127.0.0.1", 18088, timeout=3)
        self.conn.request.assert_called_with("GET", "/2/summary",
                                            headers={"Authorization": "Bearer test"})
        self.response.read.return_value = b'{"id":1,"result":{"status":"OK"}}'
        for action in ["pause", "resume"]:
            self.miner.command(action)
            verb, path, body, headers = self.conn.request.call_args.args
            self.assertEqual((verb, path), ("POST", "/json_rpc"))
            self.assertEqual(json.loads(body), {"jsonrpc": "2.0", "id": 1, "method": action})
            self.assertEqual(headers["Authorization"], "Bearer test")

    def test_bad_responses(self):
        for body in [b'{"paused":0}', b'{"error":{}}', b'[]', b'invalid']:
            self.response.read.return_value = body
            with self.assertRaises(ValueError):
                self.miner.paused()
        self.response.read.return_value = b'{}'
        with self.assertRaises(ValueError):
            self.miner.command("resume")
        for status in [302, 401, 500]:
            self.response.status = status
            with self.assertRaises(ValueError):
                self.miner.paused()
        self.conn.close.assert_called()


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        from io import StringIO
        with patch("sys.argv", ["xmrig-guard", *args]), patch("sys.stdout", new=StringIO()) as out:
            self.assertEqual(module["main"](), 0)
            return out.getvalue()

    @patch("http.client.HTTPConnection")
    def test_demo(self, connection):
        output = self.run_cli("--demo", "--high", "80", "--low", "60", "--cooldown", "4")
        self.assertIn("80.0 °C    PAUSE", output)
        self.assertIn("19s     60.0 °C    RESUME", output)
        connection.assert_not_called()

    @patch("http.client.HTTPConnection")
    def test_offline_modes(self, connection):
        with tempfile.TemporaryDirectory() as tmp:
            sensor = Path(tmp) / "sensor"
            sensor.write_text("78500")
            self.assertIn("CPU max 78.5 °C", self.run_cli("--check", "--sensor", str(sensor)))
            with patch("time.sleep", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                self.run_cli("--monitor", "--sensor", str(sensor))
        connection.assert_not_called()

    @patch.dict("os.environ", XMRIG_TOKEN="test")
    @patch("http.client.HTTPConnection")
    def test_status_read_only(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"paused":true}'
        with tempfile.TemporaryDirectory() as tmp:
            sensor = Path(tmp) / "sensor"
            sensor.write_text("80000")
            self.assertIn("XMRig paused", self.run_cli("--status", "--sensor", str(sensor)))
        connection.return_value.request.assert_called_once_with(
            "GET", "/2/summary", headers={"Authorization": "Bearer test"})
