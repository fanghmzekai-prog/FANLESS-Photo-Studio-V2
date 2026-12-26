"""Offline checks. No photos, Photoshop, plug-in files or connected account required."""
import io
import re
import stat
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".agents/skills/fanless-photo-studio-v3/scripts"))
import studio as st
import gallery
from quality import Image, SRGB
from share import share


def fixture(path, level=45):
    exif = Image.Exif()
    exif[271] = 'Fixture'
    data = Image.linear_gradient('L').resize((400, 320))
    band = Image.new('L', data.size, level)
    Image.merge("RGB", (band, data, data)).save(path, icc_profile=SRGB, exif=exif)


def mock_host(payload, folder):
    # Stand-ins test versioning and reporting only. No PSD or Nik claims.
    level = {"source": 30, "base": 45, "A": 60, "B": 75, "C": 90}
    fixture(folder / 'photo.jpg', level[folder.name.split('-')[0]])
    (folder / 'layers.psd').write_bytes(b'fixture only')
    (folder / 'host.txt').write_text('TEST DOUBLE\nDONE', encoding='utf8')


class StudioTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.tmp = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        stack.enter_context(redirect_stdout(io.StringIO()))
        stack.enter_context(patch.multiple(st, ROOT=self.tmp, JOBS=self.tmp/'jobs',
                                          PROFILES=self.tmp/'profiles', run_host=mock_host))
        self.src = self.tmp / "test.jpg"
        fixture(self.src)

    def tearDown(self):
        for f in self.tmp.glob('jobs/*/archive/*'):
            f.chmod(stat.S_IWRITE | stat.S_IREAD)

    def approve(self, j, key):
        review = dict.fromkeys(st.VIEWS, 'test fixture')
        review.update(status='pass', revision=st.head(j, key).name)
        if key == 'source':
            review['analysis'] = dict.fromkeys(st.EDITORIAL, 'test fixture')
        elif key != 'base':
            review.update(scores=[1]*7, use='test', weakness='test')
        st.review(j, key, review)

    def test_three_branches_and_gallery(self):
        j = st.start(self.src)
        self.assertEqual(st.sha(self.src), st.sha(j/'archive'/self.src.name))
        self.assertEqual(st.sha(self.src), st.sha(j/'input'/self.src.name))
        self.approve(j, 'source')
        for key, kind in zip(('base', 'A', 'B', 'C'), ('vibrance','hue','curves','bw')):
            op = dict(name='test', kind=kind, channels={'rgb':[0,0,255,252]}, mix=[40]*6)
            st.step(j, key, dict(intent='test', title=key, ops=[op]))
            self.approve(j, key)
            if key != 'base':
                self.assertEqual(st.chain(j, st.head(j,key))[1], st.head(j,'base'))
        gallery.publish(j, dict(title='Test', pick='B', why='test', comparison='test', remaining='test'))
        out = next(j.glob('delivery-*'))
        self.assertEqual(set(st.read(out/'review.json')['versions']), set('ABC'))
        for path in re.findall(r'(?:href|src)="([^"]+)"', (out/'index.html').read_text(encoding='utf8')):
            target = (out/unquote(path)).resolve()
            self.assertTrue(target.is_relative_to(j) and target.is_file(), path)

    def test_reviews_and_integrity(self):
        j = st.start(self.src)
        d = st.head(j, 'source')
        with self.assertRaises(ValueError):
            st.approved(d)
        with self.assertRaises(ValueError):
            st.review(j, 'source', dict(revision='stale', status='revise', decision='test'))
        self.approve(j, 'source')
        (d/'photo.jpg').write_bytes(b'modified')
        with self.assertRaises(ValueError):
            st.validate_files(d)

    def test_competition_and_paths(self):
        for kind in ('nik', 'blur', 'composite', 'sky', 'generate', 'remove'):
            with self.assertRaises(ValueError):
                st.validate_ops([dict(kind=kind, name='test')], 'COMPETITION', self.tmp)
        with self.assertRaises(ValueError):
            st.job('..')
        self.src.with_suffix('.xmp').touch()
        with self.assertRaises(ValueError):
            st.start(self.src, mode='COMPETITION', xmp=True)

    def test_nik_requires_matching_config(self):
        with patch.object(st, 'config_events', return_value={}):
            with self.assertRaises(ValueError):
                st.validate_ops([dict(kind='nik', name='test', plugin='color', ui=True)], 'STUDIO', self.tmp)
        with patch.object(st, 'config_events', return_value=set(st.EVENTS.values())):
            with self.assertRaises(ValueError):
                st.validate_ops([dict(kind='nik', name='test', plugin='output')], 'STUDIO', self.tmp)

    def test_share_preserves_pixels_and_icc(self):
        dest = self.tmp / 'share.jpg'
        share(self.src, dest)
        with Image.open(dest) as clean, Image.open(self.src) as before:
            self.assertTrue(before.getexif())
            self.assertFalse(clean.getexif())
            self.assertEqual(clean.info['icc_profile'], SRGB)
            self.assertEqual(before.tobytes(), clean.tobytes())
        with self.assertRaises(FileExistsError):
            share(self.src, dest)

    def test_profile_and_contract(self):
        self.assertEqual(len(st.MODES), 6)
        self.assertEqual(sum(st.CAPS), 100)
        j = st.start(self.src)
        st.profile_add(j, dict(scope='fixture', feedback='test', strategy='test'))
        self.assertEqual(st.read(st.PROFILES/'feedback.jsonl')['job'], j.name)
        for doc in [ROOT/'README.md', st.HERE.parent/'SKILL.md', *st.HERE.parent.glob('references/*.md')]:
            for path in re.findall(r'\]\(([^)]+)\)', doc.read_text(encoding='utf8')):
                if not path.startswith(('https://', '#')):
                    self.assertTrue((doc.parent / path).is_file(), path)



    def test_blind_packet(self):
        import jury
        j=st.start(self.src)
        self.approve(j,'source')
        for key in ('base','A','B'):
            st.step(j,key,dict(intent='test',title=key,ops=[dict(kind='vibrance',name='test',amount=1)]))
            self.approve(j,key)
        with patch.object(jury,'ROOT',self.tmp):
            packet=jury.prepare(j)
            self.assertEqual(len(list(packet.iterdir())),6)
            for f in packet.iterdir():
                self.assertRegex(f.name,r'^P0[12]-(view|detail|small)\.png$')
                with Image.open(f) as im:self.assertFalse(im.getexif())
            item=dict(scores=[1]*7,strength='read',risk='read',detail='read')
            vote=dict(reviewer='test',reason='test',pick='P01',ratings={'P01':item,'P02':item})
            test=next(packet.iterdir())
            saved=test.read_bytes()
            test.write_bytes(b'x')
            with self.assertRaises(ValueError):jury.submit(packet,vote)
            test.write_bytes(saved)
            self.assertIn(jury.submit(packet,vote)['pick'],['A','B'])
            with self.assertRaises(FileExistsError):jury.submit(packet,vote)

    def test_mask_and_authentication(self):
        import numpy as np
        import regions
        image=np.full((240,240,3),[180,100,80],dtype='uint8')
        zone=dict(kind='skin',box=[.2,.2,.8,.8],protect=[[.5,.5,.11,.11]])
        alpha=regions.draw_mask(image,zone)
        self.assertTrue(alpha[120,120]==0 and alpha[80,80]>240 and alpha[5,5]==0)
        patchop={'kind':'spot','name':'test','radius':4,'from':[.1,.2],'to':[.15,.2]}
        with self.assertRaises(ValueError):st.validate_ops([patchop],'STUDIO',self.tmp)
        patchop['authorization']='fixture'
        st.validate_ops([patchop],'STUDIO',self.tmp)
        with self.assertRaises(ValueError):st.validate_ops([patchop],'COMPETITION',self.tmp)
        with self.assertRaises(ValueError):st.validate_ops([dict(kind='frequency',name='test',radius=4,smooth=45)],'STUDIO',self.tmp)
        with self.assertRaises(ValueError):
            st.validate_ops([dict(kind='hue',name='test',mask=dict(zone=zone,regionFile='bad'))],'STUDIO',self.tmp)

    def test_reference_cards(self):
        import library
        with patch.object(library,'HOME',self.tmp/'library'):
            notes=dict.fromkeys(['credit','reading','avoid','transfer','source'],'fixture')
            library.add(self.src,dict(title='blue',**notes))
            c,=library.cards()
            self.assertEqual(library.match(c['stats'],'blue')[0]['distance'],0)
            self.assertFalse(library.match(c['stats'],'yellow'))
            self.assertEqual(c['sha256'],st.sha(self.src))

    def test_host_state(self):
        self.assertFalse(st.host_status())
        st.write(self.tmp/'busy.json',dict(folder=str(self.tmp)))
        p=self.tmp/'host.txt'
        p.write_text('WAIT_NIK\tcolor\tfilter\n',encoding='utf8')
        self.assertIn('color',st.host_status())
        with self.assertRaises(ValueError):
            with st.exclusive():self.fail()
        p.write_text('RETURN_NIK\tColor Efex Pro 5\nNIK\tcolor\tsmart\n',encoding='utf8')
        self.assertIn('Color Efex Pro 5',st.host_status())

    def test_preset_integrity(self):
        import nik_tune as nt
        import base64,json
        def blob(cfg):
            buf=base64.b64encode(json.dumps(cfg).encode()+bytes([0])).decode()+chr(0)
            body=len(buf).to_bytes(4,'big')+buf.encode('utf-16-be')
            return bytes([0,0,0,16])+st.EVENTS['color'].encode()+b'confTEXT'+body+b'parsTEXT'+body
        raw=blob(dict(ColorEfexActive=True,ColorEfexParams=[dict(ClassicalSoftFocus=dict(DisableFilter=False,strength=.45))]))
        new=nt.tune(raw,st.EVENTS['color'],dict(strength=.2))
        self.assertEqual(nt.unpack(new)[0]['ColorEfexParams'][0]['ClassicalSoftFocus']['strength'],.2)
        with self.assertRaises(ValueError):nt.tune(raw,st.EVENTS['color'],dict(strength=2))
        with self.assertRaises(ValueError):nt.unpack(raw[:-1])

if __name__ == '__main__':
    unittest.main(verbosity=2)
