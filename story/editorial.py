"""Episode contract, bilingual cast registry and deterministic subtitle timing."""
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
import json
import math

ROOT = Path(__file__).resolve().parent


def require(value, why):
    if not value:
        raise ValueError(why)


def numeric(x):
    return type(x) in {int,float} and math.isfinite(x)


@dataclass
class Script:
    story: dict

    def __post_init__(self):
        d = self.story
        require(all(isinstance(d.get(k),str) and d[k].strip() for k in ('series','title','language')), '缺少剧名、集名或语言')
        require(type(d['fps']) is int and 1 <= d['fps'] <= 60, '帧率须为 1–60 的整数')
        require(numeric(d['seconds']) and 0 < d['seconds'] <= 600, '单集片长须在 0 到 600 秒之间')
        self.frames = round(d['seconds'] * d['fps'])
        require(abs(self.frames-d['seconds']*d['fps'])<1e-6, '片长应对齐帧边界')
        require(set(d['cast']) == {'zhaowan','tinghui'}, '双角色标识不完整')
        for actor in d['cast'].values():
            require(all(isinstance(actor.get(k),str) and actor[k].strip()
                        for k in ('name','pinyin','ability','prop','voice')), '角色资料不完整')
        self.starts = [x['at'] for x in d['shots']]
        require(self.starts and self.starts[0]==0, '首镜起点必须为零')
        for row, end in zip(d['shots'], self.starts[1:]+[d['seconds']]):
            require(numeric(row['at']) and numeric(end) and row['at'] < end, '镜头时间须递增')
            require(abs(row['at']*d['fps']-round(row['at']*d['fps'])) < 1e-6, '镜头须对齐帧边界')
            require(all(row[k].strip() for k in ('scene','lens','action')), '缺少镜头编号、景别或动作')
        require(d['shots'][-1]['scene']=='credit' and self.starts[-1]+4<=d['seconds'], '须保留至少四秒的片尾')
        legal = ''.join(d['credits'])
        require(len(d['credits'])==3 and all(s in legal for s in (
            '原创虚构','AI 辅助','不涉及真实人物或场所','不主张独占','传统文化原型','宗教场所名称')), '片尾缺少来源、虚构或非独占说明')
        prev=0
        for row in d['dialogue']:
            require(row['speaker'] in d['cast'], '未知说话人')
            require(numeric(row['start']) and numeric(row['end']) and
                    prev <= row['start'] < row['end'] <= self.starts[-1], '对白重叠或越界')
            require(isinstance(row['text'],str) and 0<len(row['text'].strip())<=25
                    and '\n' not in row['text'], '中文字幕须为一行且不超过 25 字')
            prev=row['end']
        prev=-1
        for beat in d['beats']:
            require(numeric(beat['at']) and 0<=beat['at'] and prev<beat['at']<self.starts[-1] and beat['cue'].strip(), '提示点时间错误')
            prev=beat['at']
        if d.get('episode')==1:
            order=('第三盏灭','求救·短','求救·短','求救·长','瓣入镜环','第三盏亮','平安·短','平安·短','平安·长')
            require(tuple(x['cue'] for x in d['beats'])==order,'第一集叩击与动作节点缺失或错序')
            expected=('dusk','listen','listen','knock','join','light','safe','safe','safe')
            require(tuple(self.shot(x['at'])[0] for x in d['beats'])==expected,'第一集动作节点与镜头错位')

    @classmethod
    def load(cls,path=None):
        path = Path(path) if path else ROOT/'episode.json'
        return cls(json.loads(path.read_text(encoding='utf-8')))

    def shot(self,t):
        if not 0 <= t < self.story['seconds']:
            raise ValueError('Frame outside the episode')
        n=bisect_right(self.starts, t)-1
        start, end=self.starts[n], (self.starts+[self.story['seconds']])[n+1]
        return self.story['shots'][n]['scene'], (t-start)/(end-start)

    def dialogue(self,t):
        return next((q for q in self.story['dialogue'] if q['start'] <= t < q['end']),None)

    def srt(self):
        rows = [*self.story['dialogue'], {
            'start': self.starts[-1], 'end':self.story['seconds'], 'text':'\n'.join(self.story['credits'])
        }]
        return '\n'.join(f"{i}\n{timecode(q['start'])} --> {timecode(q['end'])}\n{q['text']}\n"
                         for i,q in enumerate(rows,1))

    def board(self):
        d = self.story
        rows=['# '+d['series']+' · '+d['title']+'｜分镜与对白','',
              f"{d['seconds']} 秒，{d['fps']} 帧／秒，16∶9。区间起点包含本帧，终点交给下一镜。号码对应静帧图。", '',
              '![分镜静帧](assets/board.jpg)', '',
              '| 镜 | 起止（秒） | 景别与剪辑 | 镜内动作 | 台词与提示 |',
              '|---|---|---|---|---|']
        for n, (shot,end) in enumerate(zip(d['shots'],self.starts[1:]+[d['seconds']]),1):
            cues=[]
            for q in d['dialogue']:
                if q['start'] < end and q['end']>shot['at']:
                    name=d['cast'][q['speaker']]['name']
                    carry='承上镜 · ' if q['start'] < shot['at'] else ''
                    cues.append(f"{carry}{q['start']:.2f}–{q['end']:.2f} {name}「{q['text']}」")
            cues.extend(f"{x['at']:.2f} {x['cue']}" for x in d['beats'] if shot['at'] <= x['at']<end)
            rows.append(f"| {n:02d} | {shot['at']:.2f}–{end:.2f} | {shot['lens']} | {shot['action']} | {'<br>'.join(cues)} |")
        rows+=['','## 片尾','',*['- '+x for x in d['credits']],'',
               '静音母版按对白窗口驱动口型、提前反应和延后收口。最终混录时以录音波形复核切口。两短一长是故事内的虚构约定，不能作为真实航行或求救指令。','']
        return '\n'.join(rows)


def timecode(t):
    h,remainder=divmod(round(t*1000),3600000)
    m,remainder=divmod(remainder,60000)
    s,ms=divmod(remainder,1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
