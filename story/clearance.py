"""Deterministic editorial preflight. A passing demo check never grants a licence."""
import hashlib
import json
from pathlib import Path
import subprocess
from fractions import Fraction

from editorial import ROOT, require, timecode

PURPOSES = {'repo_review','demo','rebuild'}
CATALOG = ROOT/'rights/catalog.json'
FIELDS = ('title','source','scope','review','confirmed')
MANDATORY = {
    'story': {'episode.json'},
    'characters': {'cast.py'},
    'lock': {'motifs.py'},
    'scenery': {'bay.py','harbor.py','chart.py'},
    'motion': {'theatre.py','vector.py','press.py','plates.py'},
    'pattern': {'assets/inlay.png'},
    'dub': {'mix.m4a','subtitles.en.srt'},
}
SENSITIVE = ('real_people','real_venues','real_history','real_craft_claims')
OUT_OF_SCOPE = ('traditional_archetypes','religious_site_names','third_party_materials')


def fingerprint(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda:source.read(1<<20),b''):
            value.update(chunk)
    return value.hexdigest()


def check_rights(row,purpose):
    require(isinstance(row,dict) and all(key in row for key in FIELDS),'素材缺少来源、范围或审阅字段')
    require(isinstance(row['title'],str) and row['title'].strip(),'素材标题不能为空')
    require(isinstance(row['source'],str) and row['source'].strip(),'授权来源不能为空')
    scope=row['scope']
    require(isinstance(scope,list) and scope and all(isinstance(x,str) and x in PURPOSES for x in scope),
            '使用范围须为已定义的非空演示用途列表')
    require(purpose in PURPOSES and purpose in scope,'申请用途不在样片授权范围内')
    require(row['review']=='demo_only' and row['confirmed'] is True,'尚未核对演示权限')


def check_catalog(catalog,purpose='demo',verify_digests=True,skip_pattern=False):
    require(catalog['schema']==1,'不支持的台账版本')
    require(set(catalog['excluded'])==set(OUT_OF_SCOPE),'传统文化与第三方权利排除项不完整')
    require(catalog['public_release'] is False and catalog['merchandising'] is False,
            '演示记录不能授予发行或衍生生产许可')
    require(all(catalog['disclosures'].get(k) is False for k in SENSITIVE),'真实人物、场所、历史或技艺主张须另行审核')
    require(catalog['disclosures']['ai_assisted'] is True and catalog['disclosures']['fiction'] is True,
            '缺少虚构或 AI 辅助标识')
    groups=set()
    files=set()
    for row in catalog['materials']:
        check_rights(row,purpose)
        ident=row['id']
        require(ident not in groups,'素材编号重复')
        groups.add(ident)
        paths=row['files']
        require(isinstance(paths,dict) and paths and all(isinstance(k,str) for k in paths),
                '缺少素材版本指纹')
        require(MANDATORY.get(ident,set())<=set(paths),'台账未覆盖必要源文件')
        for relative,digest in paths.items():
            path=ROOT/relative
            require(not Path(relative).is_absolute() and '..' not in Path(relative).parts
                    and path.resolve().is_relative_to(ROOT),'素材路径越界')
            require(relative not in files,'素材重复登记')
            files.add(relative)
            require(isinstance(digest,str) and len(digest)==64 and set(digest)<=set('0123456789abcdef'),'缺少素材摘要')
            if verify_digests and not (skip_pattern and ident=='pattern'):
                require(path.is_file(),'缺少已登记素材 '+relative)
                require(fingerprint(path)==digest,'已登记素材发生变化，需复核来源及范围 '+relative)
    require(set(MANDATORY)==groups,'素材分组缺失或未登记')
    return len(files)


def load_catalog(path=CATALOG):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def check_inlay(path,receipt,purpose='rebuild'):
    row=load_catalog(receipt)
    check_rights(row,purpose)
    require(fingerprint(path)==row.get('sha256'),'自备贴花与授权记录不匹配')
    require(row.get('fiction_only') is True and row.get('ai_disclosed') is True,
            '自备贴花需要确认虚构使用边界及来源标识')


def verify_script(script):
    require((ROOT/'subtitles.zh.srt').read_text(encoding='utf-8')==script.srt(),'中文字幕与剧本不一致')
    require((ROOT/'storyboard.md').read_text(encoding='utf-8')==script.board(),'分镜表与剧本不一致')
    entries=(ROOT/'subtitles.en.srt').read_text(encoding='utf-8').strip().split('\n\n')
    require(len(entries)==len(script.story['dialogue']),'中英对白条数不一致')
    for i,(block,row) in enumerate(zip(entries,script.story['dialogue']),1):
        lines=block.splitlines()
        expected=f"{timecode(row['start'])} --> {timecode(row['end'])}"
        require(len(lines)>=3 and lines[0]==str(i) and lines[1]==expected and lines[2].strip(),
                f'英语字幕与对白时间不一致，第 {i} 段')


def probe(path):
    require(Path(path).is_file(),'缺少媒体文件 '+Path(path).name)
    args=['ffprobe','-v','error','-of','json','-show_entries',
          'stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,duration,sample_rate,channels,pix_fmt:stream_tags=language',str(path)]
    raw=subprocess.run(args,check=True,capture_output=True,text=True)
    return json.loads(raw.stdout)['streams']


def check_movie(path,script,width=1920,fps=None,audio=False):
    fps=fps or script.story['fps']
    streams=probe(path)
    videos=[r for r in streams if r['codec_type']=='video']
    sounds=[r for r in streams if r['codec_type']=='audio']
    require(len(videos)==1 and len(sounds)==int(audio),'媒体流条数不正确')
    track=videos[0]
    require(track['width']==width and track['height']==width*9//16,'画面尺寸不正确')
    require(track['codec_name']=='h264' and track['pix_fmt']=='yuv420p','要求 H.264 yuv420p')
    require(Fraction(track['avg_frame_rate'])==fps and int(track['nb_frames'])==round(fps*script.story['seconds']),
            '帧率或总帧数不正确')
    require(abs(float(track['duration'])-script.story['seconds'])<.02,'画面时长不正确')
    if audio:
        check_audio(sounds[0],script)
        subtitles=[r for r in streams if r['codec_type']=='subtitle']
        require(len(subtitles)==1 and subtitles[0]['codec_name']=='mov_text','缺少可切换的英语字幕')
        require(all(r.get('tags',{}).get('language')=='eng' for r in [sounds[0],subtitles[0]]),
                '配音和字幕的英语语言标记不一致')
        require(abs(float(subtitles[0]['duration'])-script.story['dialogue'][-1]['end'])<.03,
                '内嵌字幕截止时刻与末句不符')
    return track


def check_audio(track,script):
    require(track['codec_name']=='aac' and track.get('channels')==2 and track.get('sample_rate')=='48000',
            '要求 AAC 双声道 48 kHz')
    require(abs(float(track['duration'])-script.story['seconds'])<.065,'声音时长不正确')


def verify_final(script):
    mix=probe(ROOT/'mix.m4a')
    require(len(mix)==1 and mix[0]['codec_type']=='audio','混音文件应为纯音轨')
    check_audio(mix[0],script)
    return check_movie(ROOT/'bay-lanterns.mp4',script,audio=True)


EXPORTED = {
    'zhaowan.svg','zhaowan-signal.svg','zhaowan-reach.svg','zhaowan-guide.jpg',
    'tinghui.svg','tinghui-signal.svg','tinghui-reach.svg','tinghui-guide.jpg',
    'open-ring.svg','tide-lock.svg','ear-petal.svg','packet.svg','lantern.svg',
    'board.jpg','poster.jpg'
}


def verify_exports(purpose='demo'):
    data=load_catalog(ROOT/'rights/exports.json')
    require(set(data['assets'])==EXPORTED,'独立视觉素材清单不完整')
    scopes={r['id']:set(r['scope']) for r in load_catalog()['materials']}
    for name,row in data['assets'].items():
        check_rights(row,purpose)
        require(row['source_ids'] and set(row['source_ids'])<=set(MANDATORY),'衍生素材引用了未知源')
        require(all(set(row['scope'])<=scopes[k] for k in row['source_ids']),'导出权限超出源素材允许范围')
        require(fingerprint(ROOT/'assets'/name)==row['sha256'],'导出素材已变更 '+name)
    return len(data['assets'])


def decode_check(path,frames):
    # Preserve every decoded timestamp. A reduced grayscale frame is sufficient
    # for reporting repeated neighbours and locating a fully interrupted stream.
    args=['ffmpeg','-v','error','-xerror','-threads','1','-filter_threads','1',
          '-i',str(path),'-map','0:v:0','-an','-sn','-dn',
          '-vf','scale=128:72:flags=area,format=gray','-fps_mode','passthrough',
          '-threads','1','-f','rawvideo','pipe:1']
    raw=subprocess.run(args,check=True,capture_output=True).stdout
    stride=128*72
    require(len(raw)==frames*stride,'解码总帧数与剧本不一致')
    repeated=0
    values=[]
    previous=None
    for n in range(frames):
        data=raw[n*stride:(n+1)*stride]
        values.append(sum(data)/stride)
        repeated+=int(data==previous)
        previous=data
    return {'decoded':frames,'same_adjacent':repeated,'brightest_frame':values.index(max(values))}


def verify_embedded_subtitles(path):
    command=['ffmpeg','-v','error','-threads','1','-i',str(path),'-map','0:s:0','-f','srt','pipe:1']
    embedded=subprocess.run(command,capture_output=True,check=True,text=True,encoding='utf-8').stdout
    expected=(ROOT/'subtitles.en.srt').read_text(encoding='utf-8')
    require(embedded.strip()==expected.strip(),'内嵌英语字幕和独立文件不一致')
