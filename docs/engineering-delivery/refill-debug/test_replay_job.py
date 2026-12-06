import json
import hashlib
import subprocess
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock
from replay_job import JobError, execute
from replay_walltime import run_phases

KIT = {"manifest_sha256":"a"*64,"short":{"shot_ms":4580,"through_edge":324},"clock_mhz":360}
PLAN = [
 {"phases":["boot_setup","guest_playback","export"],"argv":["runner","--fwsc","run.fwsc","--flash","flash.bin","--usb","--lcd-only","--mhz","360","--shot","4580"],"timeout":120},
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
        self.kit_dir=self.root/"kits"/("a"*64)
        self.kit_dir.mkdir(parents=True)
        files={"transport":"3550:SEQ PLAY\n","forward_midi":"4400:913058\n",
               "forward_staged_firmware":"correct build","forward_nor":"correct NOR"}
        for role, contents in files.items():
            (self.kit_dir/role).write_text(contents)
        pins={role:{"name":role,"sha256":hashlib.sha256(text.encode()).hexdigest()}
              for role,text in files.items()}
        self.kit_dir.joinpath("manifest.json").write_text(json.dumps({
            "common":{"transport":pins.pop("transport")},
            "short":{"artifacts":pins}}))
        self.raw=self.root/"runs/n1/raw"
        self.raw.joinpath("run.fwsc").write_text(files["forward_staged_firmware"])
        self.raw.joinpath("flash.bin").write_text(files["forward_nor"])
        self.kit_hash=hashlib.sha256(self.kit_dir.joinpath("manifest.json").read_bytes()).hexdigest()
        self.kit_dir.rename(self.kit_dir.with_name(self.kit_hash))
        self.verify=Mock(return_value={**KIT,"manifest_sha256":self.kit_hash})
        self.reserve=Mock(return_value={"raw_dir":"runs/n1/raw","log_dir":"runs/n1/logs"})
        self.close=Mock()
        def pass_phases(steps, *, before_step):
            for step in steps:
                before_step(step)
            return self.phases.return_value
        self.phases=Mock(return_value={"ok":True},side_effect=pass_phases)
        self.artifacts=Mock(return_value={"execution":"sram"})
    def call(self):
        return execute(self.root, "n1", "dot", self.kit_hash, self.plan, 2**27, 2**27, placement="forward",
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
        p[0]["argv"][p[0]["argv"].index("--mhz") + 1]="240"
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

    def test_stale_staged_firmware_never_starts_runner(self):
        self.raw.joinpath("run.fwsc").write_text("stale build")
        launcher=Mock(return_value=subprocess.CompletedProcess([],0))
        self.phases=partial(run_phases, run=launcher)
        with self.assertRaisesRegex(JobError, "staged firmware"):
            self.call()
        launcher.assert_not_called()
        self.close.assert_called_once_with(self.root,"n1","dot","blocked")

    def test_pinned_tapes_reach_the_real_launch_boundary(self):
        launches=[]
        def spawn(argv, *, env, **_):
            launches.append((argv[0],env.get("FM1_USB_SEND"),env.get("FM1_BENCH_KEYS")))
            return subprocess.CompletedProcess(argv,0)
        self.phases=partial(run_phases,run=spawn)
        self.assertTrue(self.call()["ok"])
        self.assertEqual(launches[0],("/runner","4400:913058","3550:SEQ PLAY"))
        receipt=json.loads(self.raw.joinpath("input-admission.json").read_text())
        self.assertEqual(receipt["placement"],"forward")
        self.assertEqual(receipt["kit_manifest_sha256"],self.kit_hash)

    def test_plan_cannot_substitute_different_midi(self):
        p=json.loads(json.dumps(PLAN))
        p[0]["env"]={"FM1_USB_SEND":"4400:923058"}
        self.plan.write_text(json.dumps(p))
        with self.assertRaisesRegex(JobError, "pinned tape"):
            self.call()
        self.reserve.assert_not_called()
