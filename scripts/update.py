"""Update a profile card and a separate contribution snake. Python standard library."""
from pathlib import Path
import base64, json, os, sys, urllib.request
from datetime import date
import xml.etree.ElementTree as ET

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
USER = 'lym789'
QUERY = """query($login:String!) {
 user(login:$login) {
  repositories(ownerAffiliations:[OWNER],privacy:PUBLIC){ totalCount }
  own:repositories(ownerAffiliations:[OWNER],privacy:PUBLIC,isFork:false){ totalCount }
  contributionsCollection { contributionCalendar {
   totalContributions weeks { contributionDays { date contributionCount } }
  }}
 }
}"""

def fetch():
    data = json.dumps({'query':QUERY,'variables':{'login':USER}}).encode()
    req = urllib.request.Request('https://api.github.com/graphql', data=data,
        headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json',
                 'User-Agent':'lym789-profile'})
    with urllib.request.urlopen(req, timeout=30) as response:
        obj = json.load(response)
    if obj.get('errors'):
        raise RuntimeError([e.get('message') for e in obj['errors']])
    return obj['data']['user']

def card(numbers, mobile):
    pic = base64.b64encode((ASSETS/'bee.jpg').read_bytes()).decode('ascii')
    w,h = (350,200) if mobile else (870,130)
    pw,ph = (145,82) if mobile else (230,130)
    tx,ty = (161,37) if mobile else (256,36)
    title = '今天也在采蜜。' if mobile else '今天也在勤勤恳恳采蜜。'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        '<style>text{font-family:Arial,"PingFang SC","Microsoft YaHei",sans-serif;fill:#f0f3f6;font-weight:700}.muted{fill:#b3bdc9;font-weight:400}.number{font-style:italic;fill:#ccbbff}@media(prefers-color-scheme:light){text{fill:#17191d}.muted{fill:#495260}.number{fill:#704db6}}</style>',
        f'<clipPath id="photo"><rect width="{pw}" height="{ph}" rx="9"/></clipPath>',
        f'<image width="{pw}" height="{ph}" clip-path="url(#photo)" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,{pic}"/>',
        f'<text x="{tx}" y="{ty}" font-size="17">{title}</text>']
    if mobile:
        out.append('<text class="muted" x="161" y="61" font-size="13">GitHub · @lym789</text>')
    for i,(n,label) in enumerate(zip(numbers,['近一年贡献','公开仓库','非 Fork 仓库'])):
        x,y = (6+i*116,134) if mobile else (256+i*148,84)
        if i:
            out.append(f'<path d="M{x-18} {y-24}v50" stroke="#808998" opacity=".37"/>')
        out.extend([f'<text class="number" x="{x}" y="{y}" font-size="30">{n}</text>',
                    f'<text x="{x}" y="{y+24}" font-size="14" class="muted">{label}</text>'])
    return ''.join(out)+'</svg>'

def snake(weeks):
    # Visit the actual active days column by column, using orthogonal steps.
    trail=[(0,3)]
    side=16
    def loc(point): return f'{10+point[0]*side} {10+point[1]*side}'
    def move(x,y):
        a,b=trail[-1]
        while a!=x:
            a+=1 if x>a else -1
            trail.append((a,b))
        while b!=y:
            b+=1 if y>b else -1
            trail.append((a,b))
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="870" height="120" viewBox="0 0 {len(weeks)*side+4} 116">',
        '<style>@media(prefers-reduced-motion:reduce){.trail{display:none}}</style>']
    for col,week in enumerate(weeks):
        for day in sorted(week['contributionDays'],key=lambda d:d['date']):
            row=(date.fromisoformat(day['date']).weekday()+1)%7
            n=int(day['contributionCount'])
            tone=['#737782','#a18ad8','#cdbaff','#ffe081','#ffbd3a'][min(4,n)]
            alpha='1' if n else '.22'
            out.append(f'<rect x="{4+col*side}" y="{4+row*side}" width="12" height="12" rx="3" fill="{tone}" opacity="{alpha}"/>')
            if n: move(col,row)
    move(len(weeks)-1,3)
    trail+=trail[-2::-1]
    path='M'+' L'.join(map(loc,trail))
    duration=max(12,len(trail)*.12)
    for i in range(6,-1,-1):
        color='#ffbd3a' if i==0 else '#ffd768'
        out.append(f'<circle class="trail" cx="0" cy="0" r="{7-i*.43:g}" fill="{color}"><animateMotion dur="{duration:g}s" begin="{-duration+i*.105:g}s" repeatCount="indefinite" path="{path}"/></circle>')
    return ''.join(out)+'</svg>'

if __name__=='__main__':
    u=json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else fetch()
    calendar=u['contributionsCollection']['contributionCalendar']
    weeks=calendar['weeks']
    numbers=list(map(int,[calendar['totalContributions'],u['repositories']['totalCount'],u['own']['totalCount']]))
    if not (1<=len(weeks)<=54 and min(numbers)>=0):
        raise ValueError('Incomplete calendar')
    files={'stats.svg':card(numbers,False),'stats-mobile.svg':card(numbers,True),'snake.svg':snake(weeks)}
    for filename,svg in files.items():
        ET.fromstring(svg)
        (ASSETS/filename).write_text(svg+'\n',encoding='utf-8')
