"""Local proof viewer and intake console. Photoshop work runs in a separate process."""
import sys
import json
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QUrl, QProcess, QProcessEnvironment, QSize
from PySide6.QtGui import QDesktopServices, QPixmap, QIcon
from PySide6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QComboBox, QGraphicsView, QGraphicsScene, QFileDialog, QCheckBox,
    QTabWidget, QLineEdit, QListWidget, QPlainTextEdit, QFrame, QSizePolicy)
import studio as st
import library

STYLE="""
QWidget {background:#161c1c;color:#e5e9e4;font:14px "Microsoft YaHei UI";}
QLabel#brand {font: bold 21px "Segoe UI";letter-spacing:2px;color:#efcd99}
QLabel#headline {font: bold 18px "Microsoft YaHei UI";}
QLabel#note {color:#95bfae}
QPushButton,QComboBox,QLineEdit,QListWidget,QPlainTextEdit {background:#24302f;border:1px solid #374443;border-radius:5px;padding:7px 11px;}
QPushButton:hover,QPushButton:checked {border-color:#e7bf89;color:#ffdaab}
QPushButton#primary{background:#eac695;color:#16201f;font-weight:bold}
QPushButton:disabled,QPushButton#primary:disabled {color:#778582;background:#202727;}
QGraphicsView{background:#0d1010;border:0}
QTabWidget::pane {border:0}
QTabBar::tab{border:0;padding:10px 18px;color:#abb8b3}
QTabBar::tab:selected{border-bottom:2px solid #eccb98;color:white}
QListWidget::item {padding:8px}
QListWidget::item:selected{background:#405955}
"""
def button(layout,text,fn):
    b=QPushButton(text)
    b.clicked.connect(fn)
    layout.addWidget(b)
    return b

def line(layout):
    r=QHBoxLayout()
    layout.addLayout(r)
    return r

def label(layout,text='',name=''):
    x=QLabel(text)
    x.setObjectName(name)
    x.setTextFormat(Qt.PlainText)
    layout.addWidget(x)
    return x

def local(path):
    if path and Path(path).is_file():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

def info(p):
    try:return st.read(p)
    except (OSError,ValueError):return {}

class Canvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Expanding)
        self.path=None
        self.auto=True
    def display(self,path,detail=False):
        if path!=self.path:
            self.scene().clear()
            self.path=path
            if path:
                pix=QPixmap(str(path))
                self.scene().addPixmap(pix).setTransformationMode(Qt.SmoothTransformation)
            self.scene().setSceneRect(self.scene().itemsBoundingRect())
        self.auto=not detail
        if self.auto:self.fit()
        else:
            self.resetTransform()
            self.scale(1/self.devicePixelRatioF(),1/self.devicePixelRatioF())
            self.centerOn(self.sceneRect().center())
    def fit(self):
        if self.auto and self.path:self.fitInView(self.sceneRect(),Qt.KeepAspectRatio)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.fit()

class Desk(QWidget):
    def __init__(self,job=None):
        super().__init__()
        self.setWindowTitle('FANLESS Photo Studio V3')
        self.setStyleSheet(STYLE)
        size=self.screen().availableGeometry()
        self.resize(min(1210,size.width()-36),min(810,size.height()-56))
        self.setAcceptDrops(True)
        self.profile=st.PROFILES/'desktop.json'
        self.proc=QProcess(self)
        env=QProcessEnvironment.systemEnvironment()
        env.insert('PYTHONUTF8','1')
        self.proc.setProcessEnvironment(env)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.drain)
        self.proc.finished.connect(self.finished)
        self.proc.errorOccurred.connect(lambda _:self.message.setText(self.proc.errorString()))
        self.files=[]
        self.j=None
        self.key=None
        self.token=None
        self.delivery=None
        root=QVBoxLayout(self)
        root.setContentsMargins(22,15,22,16)
        top=line(root)
        label(top,'FANLESS','brand')
        label(top,'   PHOTO STUDIO    /    03','note')
        top.addStretch()
        self.state=label(top,'','note')
        self.tabs=QTabWidget()
        root.addWidget(self.tabs,1)
        studio=QWidget()
        self.tabs.addTab(studio,'摄影工作台')
        body=QVBoxLayout(studio)
        bar=line(body)
        self.choose=button(bar,'选择照片',self.pick)
        self.input=label(bar,'也可拖入照片或任务目录')
        self.input.setMinimumWidth(80)
        self.input.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        bar.setStretch(1,1)
        self.mode=QComboBox()
        self.mode.addItems(st.MODES)
        self.mode.setCurrentText('STUDIO')
        bar.addWidget(self.mode)
        self.assume=QCheckBox('无 ICC 时按 sRGB')
        bar.addWidget(self.assume)
        self.run=button(bar,'开始显影',self.begin)
        self.run.setObjectName('primary')
        jobs=line(body)
        self.jobs=QComboBox()
        self.jobs.setMinimumWidth(200)
        self.jobs.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        jobs.addWidget(self.jobs,1)
        self.jobs.activated.connect(lambda i:self.openjob(Path(self.jobs.itemData(i))))
        button(jobs,'打开任务',self.browse)
        self.copy=button(jobs,'复制续修指令',self.prompt)
        self.psd=button(jobs,'打开 PSD',lambda:local(self.stage/'layers.psd'))
        self.report=button(jobs,'作品报告',lambda:local(self.delivery/'index.html'))
        heading=line(body)
        self.title=label(heading,'拖入照片，开始一个本地任务','headline')
        heading.addStretch()
        self.meta=label(heading,'','note')
        images=line(body)
        self.left=Canvas()
        self.right=Canvas()
        images.addWidget(self.left,1)
        images.addWidget(self.right,1)
        self.right.hide()
        body.setStretchFactor(images,1)
        controls=line(body)
        self.versions={}
        for key in ['source','base',*'ABCDE']:
            b=button(controls,{'source':'原片','base':'底稿'}.get(key,key),
                     lambda _,k=key:self.select(k))
            b.setIconSize(QSize(60,40))
            b.setCheckable(True)
            b.hide()
            self.versions[key]=b
        controls.addStretch()
        self.other=QComboBox()
        controls.addWidget(self.other)
        self.compare=button(controls,'并排对照',self.show_version)
        self.compare.setCheckable(True)
        self.other.activated.connect(self.show_version)
        self.zoom=button(controls,'100%',self.show_version)
        self.zoom.setCheckable(True)
        self.note=label(body,'照片仅存本机。显影后由 Codex 看图复核并创作各版。')
        self.note.setWordWrap(True)
        self.archive_tab()
        self.prefs_tab()
        self.log=QPlainTextEdit()
        self.log.setReadOnly(True)
        self.tabs.addTab(self.log,'执行记录')
        self.message=label(root,'','note')
        self.message.setWordWrap(True)
        initial=job or info(self.profile).get('last')
        self.index_jobs()
        if initial:self.openjob(Path(initial))
        if not self.j and self.jobs.count():self.openjob(Path(self.jobs.itemData(0)))
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(650)
        self.tick()

    def index_jobs(self):
        self.jobs.clear()
        paths=sorted(st.JOBS.glob('*/heads.json'),key=lambda p:p.stat().st_mtime,reverse=True)
        for p in paths:
            if info(p):self.jobs.addItem(p.parent.name,str(p.parent))

    def openjob(self,path):
        path=path.resolve()
        if not info(path/'job.json') or not info(path/'heads.json'):
            self.message.setText('此目录没有已完成的显影阶段')
            return
        self.j=path
        self.token=None
        self.key=None
        self.compare.setChecked(False)
        self.zoom.setChecked(False)
        idx=self.jobs.findData(str(path))
        if idx<0:
            self.jobs.insertItem(0,path.name,str(path))
            idx=0
        self.jobs.setCurrentIndex(idx)
        self.message.setText('')
        st.PROFILES.mkdir(parents=True,exist_ok=True)
        st.write(self.profile,dict(last=str(path)))
        self.tabs.setCurrentIndex(0)
        self.tick()

    def tick(self):
        busy=st.host_status()
        running=self.proc.state()!=QProcess.NotRunning
        self.state.setText(busy or ('正在读取与检查' if running else '本地工作区  ·  就绪'))
        self.run.setEnabled(bool(self.files) and not (busy or running))
        self.mode.setEnabled(not running)
        self.assume.setEnabled(not running)
        self.choose.setEnabled(not running)
        self.psd.setEnabled(bool(self.key) and not (busy or running))
        self.report.setEnabled(bool(self.delivery))
        self.copy.setEnabled(bool(self.j))
        self.compare.setEnabled(bool(self.key and self.other.count()))
        self.zoom.setEnabled(bool(self.key))
        if not self.j:return
        h=info(self.j/'heads.json')
        if not isinstance(h,dict) or not h:return
        if any(k not in self.versions or not isinstance(d,str) or (self.j/d).resolve().parent!=self.j for k,d in h.items()):return
        reports=sorted(self.j.glob('delivery-*/index.html'))
        done=reports[-1].parent if reports else None
        refs=[(self.j/d/'review.json') for d in h.values()]
        token=(h,done,[f.stat().st_mtime_ns if f.exists() else 0 for f in refs])
        if token==self.token:return
        self.token=token
        self.h=h
        self.delivery=done
        self.result=info(done/'review.json') if done else {}
        if done and (set(h).difference({'base','source'})!=set(self.result.get('versions',{})) or
                     any(h.get(k)!=v['revision'] or info(self.j/h[k]/'review.json').get('status')!='pass' for k,v in self.result.get('versions',{}).items())):
            self.delivery=None
            self.result={}
        for k,b in self.versions.items():
            b.setVisible(k in h)
            if k in h:b.setIcon(QIcon(str(self.j/h[k]/'thumb.jpg')))
        pick=self.result.get('choice',{}).get('pick')
        self.select(pick if pick in h else list(h)[-1])
        self.psd.setEnabled(not (busy or running))
        self.compare.setEnabled(self.other.count()>0)
        self.zoom.setEnabled(True)
        self.report.setEnabled(bool(self.delivery))

    def select(self,k):
        self.key=k
        old=self.other.currentData()
        self.other.clear()
        for code,b in self.versions.items():
            b.setChecked(code==k)
            if code!=k and code in self.h:self.other.addItem(b.text(),code)
        if self.other.findData(old)>=0:self.other.setCurrentIndex(self.other.findData(old))
        if not self.other.count():self.compare.setChecked(False)
        self.show_version()

    def show_version(self,*args):
        if not self.key:return
        k=self.key
        self.stage=p=self.j/self.h[k]
        full=self.zoom.isChecked()
        f='photo.jpg' if full else 'fit.jpg'
        compare=self.compare.isChecked() and self.other.count()>0
        self.right.setVisible(compare)
        self.left.display((self.j/self.h[self.other.currentData()] if compare else p)/f,full)
        self.right.display(p/f if compare else None,full)
        data=info(p/'technical.json')
        review=info(p/'review.json')
        choice=self.result.get('choice',{})
        title=(info(p/'request.json').get('plan') or {}).get('title',self.versions[k].text())
        prefix=(self.other.currentText()+'   /   ') if compare else ''
        self.title.setText(prefix+('★  ' if choice.get('pick')==k else '')+
                           choice.get('title','')+'   '+title)
        state={'pass':'复审通过','revise':'待调整','unseen':'未验收'}.get(review.get('status'),'待复审')
        self.meta.setText(' × '.join(map(str,data.get('pixels',[])))+'   ·   sRGB   ·   '+state)
        self.note.setText((choice.get('why') if choice.get('pick')==k else review.get('decision')) or '显影已完成。请复制续修指令，交给 Codex 进行视觉复审。')

    def pick(self):
        files,_=QFileDialog.getOpenFileNames(self,'导入照片','','Photos ('+' '.join('*'+x for x in st.FORMATS)+')')
        if files:self.queue(files)
    def browse(self):
        folder=QFileDialog.getExistingDirectory(self,'选择含 heads.json 的任务目录',str(st.JOBS))
        if folder:self.openjob(Path(folder))
    def dragEnterEvent(self,e):
        if self.proc.state()==QProcess.NotRunning and e.mimeData().hasUrls():e.acceptProposedAction()
    def dropEvent(self,e):
        urls=[u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if len(urls)==1 and Path(urls[0]).is_dir():self.openjob(Path(urls[0]))
        elif urls:self.queue(urls)
        e.acceptProposedAction()
    def queue(self,paths):
        self.files=[str(Path(p).resolve()) for p in paths if Path(p).suffix.lower() in st.FORMATS and Path(p).is_file()]
        self.tabs.setCurrentIndex(0)
        self.input.setText(('共 '+str(len(self.files))+' 张  ·  '+Path(self.files[0]).name) if self.files else '没有支持的照片')
        self.input.setToolTip('\n'.join(self.files))
        if len(self.files)>1:self.mode.setCurrentText('BATCH')
        self.tick()
    def begin(self):
        if not self.run.isEnabled() or st.host_status():return
        mode=self.mode.currentText()
        if (mode=='BATCH')!=(len(self.files)>1):
            self.message.setText('BATCH 需要多张照片，其他模式每次一张。')
            return
        args=['batch',*self.files] if mode=='BATCH' else ['start',*self.files,'--mode',mode]
        if self.assume.isChecked():args.append('--assume-srgb')
        self.output=b''
        self.run.setEnabled(False)
        self.message.setText('正在建立副本。请等 Photoshop 返回，避免同时操作文档。')
        self.proc.start(str(Path(sys.executable).with_name('python.exe')),['-u',str(st.HERE/'studio.py'),*args])
    def drain(self):
        raw=bytes(self.proc.readAllStandardOutput())
        self.output+=raw
        self.log.appendPlainText(raw.decode('utf8','replace').rstrip())
    def finished(self,code,*args):
        self.drain()
        jobs=[s[4:] for s in self.output.decode('utf8','replace').splitlines() if s.startswith('JOB ')]
        if code or not jobs:
            self.message.setText('显影未完成，详见执行记录。请检查 Photoshop 状态。')
            return
        self.index_jobs()
        self.openjob(st.JOBS/jobs[0])
        self.files=[]
        self.input.setText('拖入下一张照片')
        self.message.setText(f'已显影 {len(jobs)} 张。请复制续修指令，在 Codex 中继续。')
        self.tick()
    def prompt(self):
        version=st.HERE.parent.name if 'fanless-photo-studio-v2' not in self.j.parent.parent.name.lower() else 'fanless-photo-studio-v2'
        text=f'请用 \u0024{version} 续修本地任务「{self.j}」，读取现有记录，逐版看图复核，保留原件并交付。'
        if info(self.j/'job.json').get('series'):text+='先看整组联排，逐张完成该系列。'
        QApplication.clipboard().setText(text)
        self.message.setText('已复制。请粘贴到 Codex 中继续修图。')
    def closeEvent(self,e):
        if self.proc.state()!=QProcess.NotRunning:
            self.message.setText('等待本次显影返回后再关闭。')
            e.ignore()
        else:e.accept()

    def archive_tab(self):
        w=QWidget()
        self.tabs.addTab(w,'参考图库')
        layout=QVBoxLayout(w)
        self.find=QLineEdit()
        self.find.setPlaceholderText('检索题材、光线或处理策略')
        layout.addWidget(self.find)
        pair=line(layout)
        self.catalog=QListWidget()
        pair.addWidget(self.catalog,1)
        self.sample=Canvas()
        pair.addWidget(self.sample,2)
        layout.setStretchFactor(pair,1)
        self.reading=label(layout)
        self.reading.setWordWrap(True)
        self.find.textChanged.connect(self.library_list)
        self.catalog.currentRowChanged.connect(self.card)
        self.library_list()
    def library_list(self):
        self.catalog.clear()
        self.cards=[c for c in library.cards() if self.find.text().lower() in ' '.join(c[k] for k in ('title','reading','transfer','avoid')).lower()]
        self.catalog.addItems([c['title'] for c in self.cards])
        if self.cards:self.catalog.setCurrentRow(0)
        else:
            self.reading.setText('没有匹配的参考图。可用 library.py add 或 seed 导入。')
            self.sample.display(None)
    def card(self,i):
        if i<0:return
        c=self.cards[i]
        self.sample.display(Path(c['path'])/'proof.jpg')
        colors='    '.join(x['rgb']+'  '+str(round(x['pct'],1))+'%' for x in c['stats']['palette'][:5])
        self.reading.setText('\n'.join([c['reading'],c['transfer'],c['avoid'],colors,c['credit'],c['source']]))
    def prefs_tab(self):
        w=QWidget()
        self.tabs.addTab(w,'审美档案')
        layout=QVBoxLayout(w)
        label(layout,'只记录你明确给出的偏好。更正时写入相同适用范围，以最新意见为准。','note')
        self.prefs=QPlainTextEdit()
        self.prefs.setReadOnly(True)
        layout.addWidget(self.prefs,1)
        self.fields=[]
        for hint in ['适用范围，例如冬季园林','喜欢或希望避免的效果','以后如何处理']:
            box=QLineEdit()
            box.setPlaceholderText(hint)
            layout.addWidget(box)
            self.fields.append(box)
        self.save=button(layout,'保存到本机',self.remember)
        self.history()
    def history(self):
        file=st.PROFILES/'feedback.jsonl'
        if not file.exists():return
        rows=[json.loads(row) for row in file.read_text(encoding='utf8').splitlines() if row.strip()]
        self.prefs.setPlainText('\n\n'.join('  ·  '.join(str(r.get(k,'')) for k in ['at','scope','feedback','strategy']) for r in reversed(rows)))
    def remember(self):
        if not self.j or any(not b.text().strip() for b in self.fields) or info(self.j/'job.json').get('reference'):
            self.message.setText('请选择普通修图任务并完整填写三项。参考图专用分析请使用 learn。')
            return
        st.profile_add(self.j,dict(zip(['scope','feedback','strategy'],[b.text().strip() for b in self.fields])))
        for b in self.fields:b.clear()
        self.history()
        self.message.setText('已保存到本机审美档案。')

if __name__=='__main__':
    app=QApplication(sys.argv)
    desk=Desk(sys.argv[1] if len(sys.argv)>1 else None)
    desk.show()
    sys.exit(app.exec())
