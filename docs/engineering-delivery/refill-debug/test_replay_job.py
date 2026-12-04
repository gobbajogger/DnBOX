import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock
from replay_job import JobError, execute

KIT = {"manifest_sha256":"a"*64,"short":{"shot_ms":4580,"through_edge":324},"clock_mhz":360}
PLAN = [
 {"phases":["boot_setup","guest_playback","export"],"argv":["runner","--mhz","360","--shot","4580"],"timeout":120},
 {"phases":["verification"],"argv":["verify"],"timeout":30},
]
class ReplayJobTest(TestCase):
    def setUp(self):
        self.t=TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
        self.plan=self.root/"plan.json"
        self.plan.write_text(json.dumps(PLAN))
        (self.root/"runs/n1/raw").mkdir(parents=True)
        (self.root/"runs/n1/logs").mkdir()
        self.verify=Mock(return_value=KIT)
        self.reserve=Mock(return_value={"raw_dir":"runs/n1/raw","log_dir":"runs/n1/logs"})
        self.close=Mock()
        self.phases=Mock(return_value={"ok":True})
        self.artifacts=Mock(return_value={"execution":"sram"})
    def call(self):
        return execute(self.root, "n1", "dot", "a"*64, self.plan, 2**27, 2**27,
                       kit_check=self.verify,reserve_run=self.reserve,close_run=self.close,
                       phase_runner=self.phases, artifact_check=self.artifacts, runner_path=lambda _: Path("/runner"))
    def test_success_owns_output_and_closes(self):
        r=self.call()
        self.assertTrue(r["ok"])
        self.assertTrue((self.root/"runs/n1/logs/walltime.json").exists())
        self.assertEqual(self.phases.call_args.args[0][0]["cwd"],str(self.root/"runs/n1/raw"))
        self.artifacts.assert_called_once()
        self.close.assert_called_once_with(self.root,"n1","dot","finished")
    def test_unsafe_long_guest_blocks_before_allocation(self):
        p=json.loads(json.dumps(PLAN));p[0]["argv"][-1]="60000";self.plan.write_text(json.dumps(p))
        with self.assertRaisesRegex(JobError,"shot"):
            self.call()
        self.reserve.assert_not_called()
    def test_failed_verification_retains_failed_receipt_and_closes_blocked(self):
        self.phases.return_value={"ok":False,"commands":[{"status":"failed"}]}
        self.assertFalse(self.call()["ok"])
        self.close.assert_called_once_with(self.root,"n1","dot","blocked")
        self.assertTrue((self.root/"runs/n1/logs/walltime.json").exists())
    def test_input_drift_blocks(self):
        self.verify.return_value={"manifest_sha256":"b"*64,"short":{"shot_ms":4580,"through_edge":324},"clock_mhz":360}
        with self.assertRaisesRegex(JobError,"manifest hash"):
            self.call()
        self.reserve.assert_not_called()
    def test_missing_verification_blocks(self):
        self.plan.write_text(json.dumps(PLAN[:1]))
        with self.assertRaisesRegex(JobError,"verification"):
            self.call()
        self.phases.assert_not_called()

    def test_wrong_clock_blocks_before_reservation(self):
        p=json.loads(json.dumps(PLAN))
        p[0]["argv"][2]="240"
        self.plan.write_text(json.dumps(p))
        with self.assertRaisesRegex(JobError,"guest clock"):
            self.call()
        self.reserve.assert_not_called()

    def test_missing_runtime_witness_closes_blocked_not_finished(self):
        self.artifacts.side_effect=JobError("missing runtime SRAM witness")
        with self.assertRaisesRegex(JobError,"missing runtime SRAM"):
            self.call()
        self.close.assert_called_once_with(self.root,"n1","dot","blocked")
        self.assertTrue((self.root/"runs/n1/logs/walltime.json").is_file())
