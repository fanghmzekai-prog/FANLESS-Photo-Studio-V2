"""Windows Qt integration. Pass a completed job directory, optionally --develop PHOTO [PHOTO ...]."""
import argparse,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.agents/skills/fanless-photo-studio-v3/scripts'))
from desktop import Desk,QApplication,Qt,QUrl,QProcess,st
from PySide6.QtTest import QTest
from PySide6.QtCore import QPointF,QMimeData
from PySide6.QtGui import QDropEvent,QDragEnterEvent

def drop(w,files):
    mime=QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(Path(p).resolve())) for p in files])
    for cls in (QDragEnterEvent,QDropEvent):
        e=cls(QPointF(55,60),Qt.CopyAction,mime,Qt.LeftButton,Qt.NoModifier)
        QApplication.sendEvent(w,e)
        assert e.isAccepted()

def click(b):
    assert b.isEnabled()
    QTest.mouseClick(b,Qt.LeftButton)
    QTest.qWait(100)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job')
    parser.add_argument('--develop',nargs='+')
    parser.add_argument('--assume-srgb',action='store_true')
    opts=parser.parse_args()
    app=QApplication([])
    with tempfile.TemporaryDirectory() as tmp,patch.object(st,'PROFILES',Path(tmp)):
        desk=Desk(opts.job)
        desk.show()
        QTest.qWait(300)
        assert desk.report.isEnabled() and desk.key==desk.result['choice']['pick']
        for mode in st.MODES:
            desk.mode.setCurrentText(mode)
            assert desk.mode.currentText()==mode
        for key in desk.h:
            click(desk.versions[key])
            assert desk.stage.name==desk.h[key]
        click(desk.compare)
        assert desk.right.isVisible() and desk.left.path!=desk.right.path
        click(desk.zoom)
        assert abs(desk.left.transform().m11()*desk.devicePixelRatioF()-1)<.001
        assert desk.right.path.name=='photo.jpg'
        click(desk.zoom)
        desk.tabs.setCurrentIndex(1)
        if desk.cards:
            desk.find.setText(desk.cards[0]['title'])
            assert desk.catalog.count()==1 and desk.sample.path.exists()
        desk.tabs.setCurrentIndex(2)
        for b in desk.fields:b.setText('temporary test')
        click(desk.save)
        assert 'temporary test' in desk.prefs.toPlainText()
        drop(desk,[opts.job])
        assert desk.j==Path(opts.job).resolve()
        if opts.develop:
            desk.mode.setCurrentText('QUICK')
            desk.assume.setChecked(opts.assume_srgb)
            drop(desk,opts.develop)
            assert len(desk.files)==len(opts.develop)
            click(desk.run)
            print('Processing in Photoshop',flush=True)
            assert not desk.run.isEnabled()
            while desk.proc.state()!=QProcess.NotRunning:QTest.qWait(80)
            QTest.qWait(300)
            print(desk.log.toPlainText())
            assert desk.proc.exitCode()==0 and desk.key=='source' and not desk.files
            assert desk.left.path.is_file() and (desk.stage/'layers.psd').is_file()
            job=st.read(desk.j/'job.json')
            if len(opts.develop)>1:
                assert (ROOT/'series'/job['series']/'contact.jpg').is_file()
        desk.close()
        print('Qt integration passed')
