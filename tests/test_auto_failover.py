import json
import threading
import time
import unittest
from unittest.mock import Mock, patch

import app
import auto_failover as af
import quality_selection


def profile(name, protocol="vless"):
    return {"protocol": protocol, "name": name, "outbound": {"tag": name}}


class FailoverTest(unittest.TestCase):
    def setUp(self):
        self.cancel = threading.Event()
        self.ssh = Mock()
        self.profiles = {name: profile(name) for name in ("active", "slow", "best")}
        self.active = "active"
        self.switch = Mock(return_value=True)
        self.monitor = af.Monitor(self.ssh, self.cancel, lambda: self.profiles,
                                  lambda: self.active, Mock(), self.switch, Mock())
        self.monitor.engine = "xray"
        self.ssh.run.side_effect = lambda command, **kwargs: (
            (0, '{"outbounds":[{"tag":"active"}]}', "") if command.startswith("cat ") else self.ssh.run.return_value
        )
        self.monitor.ranked = ["deleted", "active", "best", "slow"]
        self.ssh.run.return_value = (0, "xray down", "")
        patcher = patch.object(quality_selection, "reachable", return_value=True)
        self.probe = patcher.start()
        self.addCleanup(patcher.stop)

    def test_idle_healthy_and_not_due(self):
        self.ssh.run.return_value = (0, "xray up", "")
        self.monitor.check()
        self.monitor.check()
        self.ssh.run.assert_called_once()
        self.probe.assert_not_called()
        self.switch.assert_not_called()

    def test_recover_and_hold(self):
        self.probe.side_effect = lambda ssh, p: p["name"] == "best"
        self.monitor.check()
        self.switch.assert_called_once_with("best", self.profiles["best"])
        self.assertFalse(self.monitor.available("active"))
        self.assertGreater(self.monitor.hold_until, time.monotonic())
        self.assertFalse(self.monitor.down)

    def test_cancel_during_reserve_probe(self):
        def stop(ssh, p):
            self.cancel.set()
            return True

        self.probe.side_effect = stop
        self.monitor.check()
        self.switch.assert_not_called()

    def test_recovered_before_write(self):
        self.ssh.run.side_effect = [(0, "xray down", ""), (0, "{}", ""), (0, "xray up", "")]
        self.monitor.check()
        self.switch.assert_not_called()
        self.assertFalse(self.monitor.down)

    def test_no_failed_replacement_is_applied(self):
        self.probe.return_value = False
        self.monitor.check()
        self.assertTrue(self.monitor.down)
        self.switch.assert_not_called()
        self.assertGreater(self.monitor.next_check, time.monotonic())
        self.probe.return_value = True
        self.monitor.check(force=True)
        self.switch.assert_called_once()

    def test_ssh_failure_full_vpn_and_off(self):
        self.ssh.run.side_effect = [ConnectionError(), (0, "full", ""), (0, "off", "")]
        with self.assertRaises(ConnectionError):
            self.monitor.check()
        with self.assertRaises(RuntimeError):
            self.monitor.check()
        self.monitor.check()
        self.probe.assert_not_called()
        self.switch.assert_not_called()

    def test_failed_activation_tries_another(self):
        self.switch.side_effect = [False, True]
        self.monitor.check()
        self.assertEqual(self.switch.call_count, 2)
        self.assertFalse(self.monitor.down)

    def test_distributed_across_subscriptions_excluding_http(self):
        manager = app.ManagerApp.__new__(app.ManagerApp)
        manager.subscriptions = [
            {"profiles": [profile("A"), profile("B"), profile("C", "http")]},
            {"profiles": [profile("D"), profile("A")]},
        ]
        self.assertEqual([x["name"] for x in manager.auto_profiles(True).values()], ["A", "D", "B"])
        self.assertEqual(len(manager.auto_profiles(False)), 4)

    def test_startup_match(self):
        self.ssh.run.side_effect = None
        self.ssh.run.return_value = (0, json.dumps({"outbounds": [{"tag": "best"}]}), "")
        self.assertEqual(af.current_key(self.ssh, "xray"), app.ManagerApp.profile_key(profile("best")))
        self.ssh.read_file.return_value = 'server: "hysteria2://example.test"'
        self.assertEqual(af.current_key(self.ssh, "hysteria"),
                         app.ManagerApp.profile_key({"uri": "hysteria2://example.test"}))

    def test_monitor_runs_while_latency_measurements_are_pending(self):
        gate = threading.Event()
        started = threading.Event()

        def probe(p):
            started.set()
            if not gate.wait(3):
                raise AssertionError("blocking probe starved monitor")
            return 10

        def tick():
            if started.is_set() and not gate.is_set():
                self.monitor.check(force=True)
                gate.set()

        results = list(af.parallel_results(self.profiles.items(), probe, self.cancel, tick))
        self.assertEqual(len(results), 3)
        self.switch.assert_called_once()

    def test_quality_keeps_two_round_confirmation_while_healthy(self):
        manager = app.ManagerApp.__new__(app.ManagerApp)
        manager.root = manager.auto_status = Mock()
        manager.subscriptions = [{"profiles": list(self.profiles.values())}]
        manager.auto_current = manager.profile_key(self.profiles["active"])
        manager.auto_profile = self.profiles["active"]
        self.ssh.run.return_value = (0, "xray up", "")
        self.ssh.measure_proxy_latency.return_value = 50
        quality = quality_selection.QualitySelection()
        def speed(ssh, p):
            return quality_selection.Sample(50, 100 if p["name"] == "best" else 10)

        with patch.object(quality_selection, "measure", side_effect=speed):
            manager.auto_round(self.ssh, quality, self.cancel, self.switch, False, self.monitor)
            self.switch.assert_not_called()
            manager.auto_round(self.ssh, quality, self.cancel, self.switch, False, self.monitor)
            self.switch.assert_called_once_with(manager.profile_key(profile("best")), profile("best"), "proxy_quality")

    def test_auto_worker_fails_over_before_refresh_in_both_modes(self):
        for mode in ("latency", "quality"):
            with self.subTest(mode=mode):
                manager = app.ManagerApp.__new__(app.ManagerApp)
                manager.root = Mock()
                manager.root.after.side_effect = lambda delay, callback, *args: callback(*args)
                manager.ssh = self.ssh
                manager.can_reconnect_router = True
                manager.auto_current = None
                manager.auto_profile = None
                manager.auto_cancel = None
                manager.auto_interval = lambda: 15
                manager.ping_running = False
                manager.closing = threading.Event()
                manager.auto_mode_buttons = []
                manager.subscriptions = [{"profiles": [profile("active"), profile("best")]}]
                for name in ("auto_status", "auto_button", "auto_mode", "auto_follow_voice",
                             "auto_keep_awake", "log", "switch_general", "switch_discord_voice",
                             "record_event", "engine_var"):
                    setattr(manager, name, Mock())
                manager.auto_mode.get.return_value = mode
                manager.auto_keep_awake.get.return_value = False
                manager.auto_follow_voice.get.return_value = True
                done = threading.Event()
                def stop(cancel, tick):
                    cancel.set()
                    done.set()
                manager.refresh_auto_subscriptions = stop
                self.ssh.run.side_effect = [(0, "xray down", ""),
                                            (0, '{"outbounds":[{"tag":"active"}]}', ""),
                                            (0, "xray down", ""), (0, "", "")]
                manager.toggle_auto()
                self.assertTrue(done.wait(3))
                manager.switch_general.assert_called_once_with(self.ssh, profile("best"))
                manager.switch_discord_voice.assert_called_once_with(self.ssh, profile("best"))
                manager.record_event.assert_any_call("proxy_failover")


if __name__ == "__main__":
    unittest.main()
