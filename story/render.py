"""Bay Lanterns production CLI. User-selected outputs go to a separate build tree."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

# Keep rasterization and encoding on one worker each.
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')

from editorial import ROOT, Script, require
from clearance import (
    check_catalog, check_inlay, load_catalog, verify_script, check_movie, verify_final,
    verify_exports, decode_check, verify_embedded_subtitles
)
from theatre import Film


def encode(film,output,width=1920,preview=False):
    script=film.script
    fps=script.story['fps']
    stride=2 if preview and fps%2==0 else 1
    fps//=stride
    frames=range(0,script.frames,stride)
    w,h=width,width*9//16
    output=Path(output)
    require(output.suffix.lower()=='.mp4','母版输出必须使用 .mp4 后缀')
    require(output.resolve()!=(ROOT/'bay-lanterns.mp4').resolve(),'静音中间件不能覆盖混音成片')
    output.parent.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='.frames-',dir=output.parent) as tmp:
        target=Path(tmp)/'preview.mp4'
        command=[
            'ffmpeg','-nostdin','-hide_banner','-loglevel','error','-filter_threads','1',
            '-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0',
            '-an','-map_metadata','-1','-vf','scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p',
            '-c:v','libx264','-threads','1','-preset','veryfast','-crf','19' if preview else '17',
            '-g',str(fps*2),'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-movflags','+faststart',str(target)]
        proc=subprocess.Popen(command,stdin=subprocess.PIPE)
        try:
            current=None
            for n,index in enumerate(frames):
                t=index/script.story['fps']
                name,_=script.shot(t)
                if name!=current:
                    print(f'{n+1:04d}/{len(frames)}  {t:05.2f}s  {name:<9}  elapsed {time.monotonic()-started:.1f}s',flush=True)
                    current=name
                proc.stdin.write(film.frame(t,width).tobytes())
            proc.stdin.close()
            rc=proc.wait()
            if rc:
                raise RuntimeError('编码失败，退出值 '+str(rc))
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            proc.wait()
            raise
        check_movie(target,script,width,fps)
        os.replace(target,output)
    print(f'OK  {w}×{h}  {fps} fps  {len(frames)} frames  {output.name}  {time.monotonic()-started:.1f}s')


def write_script(script,out):
    out.mkdir(parents=True,exist_ok=True)
    (out/'storyboard.md').write_text(script.board(),encoding='utf-8')
    (out/'subtitles.zh.srt').write_text(script.srt(),encoding='utf-8')
    print('OK  storyboard.md  subtitles.zh.srt')


def arguments():
    root=argparse.ArgumentParser(description='《湾灯记》离线制片，默认仅作内部样片。')
    commands=root.add_subparsers(dest='command',required=True)
    qc=commands.add_parser('qc',help='验证四类衍生品的演示封样规则')
    qc.add_argument('--sample',type=Path,help='单份测量记录 JSON')
    check=commands.add_parser('check',help='校验剧本、双语对白时间和演示权利范围')
    check.add_argument('--use',default='demo',help='repo_review、demo 或 rebuild')
    check.add_argument('--final',action='store_true',help='同时核验剪辑用音轨与成片')
    check.add_argument('--decode',action='store_true',help='同时解码交付成片的全部视频帧')
    for name,desc in [
        ('script','从当前剧本生成分镜表和中文字幕'),
        ('assets','生成透明素材、海报与分镜静帧图'),
        ('frame','生成指定时刻的单帧'),
        ('film','生成 H.264 静音母版')]:
        p=commands.add_parser(name,help=desc)
        p.add_argument('--output',type=Path,required=True,help='目录，单帧或母版命令则填文件路径')
        if name=='script':
            p.add_argument('--episode',type=Path,help='续集草案 JSON，默认使用本集')
        if name!='script':
            group=p.add_mutually_exclusive_group()
            group.add_argument('--inlay',type=Path,help='与来源记录绑定的透明正方形 PNG')
            group.add_argument('--drawn',action='store_true',help='用内置手绘潮线替代可选的 AI 镜心')
            p.add_argument('--inlay-rights',type=Path,help='自备贴花的来源、使用范围与 SHA-256 JSON')
        if name in {'film','frame'}:
            p.add_argument('--width',type=int,default=1920)
        if name=='frame':
            p.add_argument('--at',type=float,required=True,help='采样时刻，单位秒')
        if name=='film':
            p.add_argument('--preview',action='store_true',help='偶数帧率时每隔一帧输出，保持片长')
    return root.parse_args()


def main():
    args=arguments()
    s=Script.load(getattr(args,'episode',None))
    if args.command=='qc':
        from merch import examples, sample_check
        if args.sample:
            result=sample_check(json.loads(args.sample.read_text(encoding='utf-8')))
            print(json.dumps(result,ensure_ascii=False,indent=2))
            if result['state']=='HOLD':
                raise ValueError('样品待处理，禁止自动放行')
        else:
            rows=examples()
            for row in rows:
                print(row['lot'],row['category'],row['state'],' '.join(x['item'] for x in row['issues']))
            print('OK  8/8  production_allowed=false')
        return
    if args.command=='script':
        write_script(s,args.output)
        return
    custom=getattr(args,'inlay',None)
    drawn=getattr(args,'drawn',False)
    receipt=getattr(args,'inlay_rights',None)
    canonical=ROOT/'assets/inlay.png'
    registered=custom is None or custom.resolve()==canonical.resolve()
    if args.command!='check' and custom is None and not canonical.is_file():
        drawn=True
        print('未安装镜心 PNG，使用手绘备选图。',file=sys.stderr)
    if custom is not None and not registered:
        require(receipt,'新增贴花需提供 --inlay-rights 授权记录')
        check_inlay(custom,receipt)
    files=check_catalog(load_catalog(),getattr(args,'use','rebuild'),skip_pattern=drawn or not registered)
    film=Film(s,inlay=None if drawn else (custom or canonical))
    if args.command=='check':
        verify_script(s)
        exports=verify_exports(args.use)
        if args.final or args.decode:
            verify_final(s)
        if args.decode:
            verify_embedded_subtitles(ROOT/'bay-lanterns.mp4')
            print(json.dumps(decode_check(ROOT/'bay-lanterns.mp4',s.frames)))
        print(f"OK  {len(s.starts)} shots  {len(s.story['dialogue'])} lines  {s.frames} frames  {files} sources  {exports} exports  {args.use}  final={args.final or args.decode}")
        return
    if args.command=='assets':
        from plates import export
        write_script(s,args.output)
        export(film,args.output/'assets')
        return
    require(320<=args.width<=3840 and args.width%32==0,'宽度须为 320–3840 之间的 32 的倍数')
    if args.command=='frame':
        require(args.output.suffix.lower() in {'.png','.jpg','.jpeg'},'单帧须为 PNG 或 JPEG')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        film.frame(args.at,args.width).save(args.output,quality=95)
        print('OK ',args.output.name)
    if args.command=='film':
        encode(film,args.output,args.width,args.preview)


if __name__=='__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('ERROR',exc,file=sys.stderr)
        sys.exit(2)
