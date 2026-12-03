import os
import gzip
import pathlib
import unittest
from normalize import BASE_SHA,COPY_SHA,LINEAR_SHA,REGIONS,signature,sample_state,terminal_light_state,verify_pair

def pointer(name):
    return os.environ["DNBOX_FIXTURE_" + name.upper().replace("-", "_")]
def bytes_at(data, addr, offset=0, n=4):
    a=addr+offset-0x1c00000
    return data[a:a+n]

class Normalize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=pathlib.Path(pointer("tag33-pro"))/"build"
        cls.base=p/"nightly-direct-pro/smk37/x0x.elf"
        cls.copy=p/"tailcopy-trial/nightly-direct-pro/smk37/x0x.elf"
        linear=pathlib.Path(pointer("linear-verb-native"))/"replay-root"
        cls.linear=linear/"build/nightly-direct-pro/smk37/x0x.elf"
        refs=[(pointer("samelayout"),"observe-light"),(pointer("tailcopy-native"),"replay-root/check-light"),
              (linear,"check-light")]
        cls.ram=[gzip.open(pathlib.Path(root)/run/"run/ram.bin.gz","rb").read() for root,run in refs]

    def test_actual_elf_target_payloads(self):
        self.assertEqual(len(verify_pair(self.base,self.copy)),6)
        self.assertEqual(verify_pair(self.base,self.copy),verify_pair(self.base,self.linear))
        with self.assertRaisesRegex(ValueError,"unexpected ELF"): verify_pair(self.copy,self.base)

    def test_actual_terminal_state(self):
        l,*candidates=[terminal_light_state(data,sha) for data,sha in zip(self.ram,(BASE_SHA,COPY_SHA,LINEAR_SHA))]
        for r in candidates:
            self.assertEqual({"d909","d808"},{k for k in l if l[k]!=r[k]})

    def test_wrong_target_for_outlined_elf(self):
        a,n=REGIONS["original_bass"]
        data=bytearray(bytes_at(self.ram[2],a,0,n))
        data[0x934:0x938]=(0x206f7f0).to_bytes(4,"little")
        with self.assertRaisesRegex(ValueError,r"original_bass\+0x934"): signature("original_bass",data,LINEAR_SHA)

    def test_different_pointer_invalid_even_valid_elsewhere(self):
        a,n=REGIONS["original_bass"]
        data=bytearray(bytes_at(self.ram[0],a,0,n))
        for val in (0,0x206f7f0,0x206f7ba,0x2000020):
            data[0x934:0x938]=val.to_bytes(4,"little")
            with self.assertRaisesRegex(ValueError,"unexpected pointer"): signature("original_bass",data,BASE_SHA)

    def test_address_like_scalar_not_masked(self):
        a,n=REGIONS["d808"]
        data=bytearray(bytes_at(self.ram[0],a,0,n))
        prior=signature("d808",data,BASE_SHA)
        data[4:8]=(0x206f7b0).to_bytes(4,"little")
        self.assertNotEqual(prior,signature("d808",data,BASE_SHA))
        data[4:8]=(0x206f7f0).to_bytes(4,"little")
        self.assertNotEqual(prior,signature("d808",data,BASE_SHA))

    def test_external_delay_backing_is_not_in_fx_struct_but_is_scored(self):
        data=bytearray(self.ram[0])
        before=sample_state(data,BASE_SHA,span_name="stage0")
        data[0x14764]^=1
        after=sample_state(data,BASE_SHA,span_name="stage0")
        self.assertEqual({"_delay_ring_contents"},{k for k in before if before[k]!=after[k]})

    def test_reject_unknown_lease_size(self):
        a,n=REGIONS["fx"]
        data=bytearray(bytes_at(self.ram[1],a,0,n))
        data[0x4704]^=1
        with self.assertRaisesRegex(ValueError,"geometry"): signature("fx",data,COPY_SHA)

if __name__=="__main__": unittest.main()
