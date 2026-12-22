"""Render the public profile's contribution calendar with only Python's standard library."""
from datetime import datetime, timedelta, timezone, date
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen


def fetch_days():
    now = datetime.now(timezone.utc)
    end = now.date()
    start = end - timedelta(days=29)
    query = """query($login:String!, $from:DateTime!, $to:DateTime!) {
      user(login:$login) {
        contributionsCollection(from:$from, to:$to) {
          contributionCalendar { weeks { contributionDays { date contributionCount } } }
        }
      }
    }"""
    variables = {"login": os.environ["PROFILE"], "from": f"{start}T00:00:00Z",
                 "to": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    req = Request("https://api.github.com/graphql",
                  data=json.dumps(dict(query=query, variables=variables)).encode(),
                  headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                           "Content-Type": "application/json"})
    with urlopen(req, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    dates = [(start + timedelta(days=i)).isoformat() for i in range(30)]
    return [(day, counts[day]) for day in dates]


def render(days):
    dates = [date.fromisoformat(d) for d, _ in days]
    values = [v for _, v in days]
    if len(days) != 30 or any(type(v) != int or v < 0 for v in values) or any(
            d != dates[0] + timedelta(days=i) for i, d in enumerate(dates)):
        raise ValueError("Expected 30 consecutive days")
    cream,accent,muted="#ddd9c9","#ff875c","#969db9"
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 350" shape-rendering="crispEdges">',
         f'<title>{sum(values)} contributions from {dates[0]} to {dates[-1]}. Peak: {max(values)}</title>',
         '<rect width="960" height="350" fill="#101427"/>',
         """<style>
@keyframes ride{from{transform:translateX(-240px)}to{transform:translateX(960px)}}
@keyframes wag{0%,50%{transform:translateY(0)}51%,100%{transform:translateY(-3px)}}
@media (prefers-reduced-motion:no-preference){
#train{animation:ride 8s linear infinite}
#tail{animation:wag 1.3s steps(1) infinite}
}</style><defs><clipPath id="crop"><rect width="960" height="222"/></clipPath></defs>"""]
    glyphs=dict(zip("0123456789/ABCDEFGHILMNORSTUVY ",[
        "75557","26227","71747","71717","55711","74717","74757","71111","75757","75717","11244",
        "25755","65656","74447","65556","74647","74644","74557","55755","72227","44447","57755","65555","75557","65655","74717","72222","55557","55552","55222","00000"]))
    def label(x,y,string,c=cream,size=3):
        path=[]
        for ch in string:
            for row,bits in enumerate(glyphs[ch]):
                for col in range(3):
                    if int(bits,16)&(4>>col):
                        path.append(f'M{x+size*col} {y+row*size}h{size}v{size}h-{size}z')
            x+=4*size
        svg.append(f'<path fill="{c}" d="{"".join(path)}"/>')
    label(35,22,'NIGHT CITY')
    total=str(sum(values))
    label(926-12*(len(total)+14),22,total,accent)
    label(773,22,'CONTRIBUTIONS')
    peak=values.index(max(values))
    scale=max(1,(max(values)+39)//40)
    svg.append('<g transform="translate(0 48)">')
    import random
    rng=random.Random(333)
    def box(x,y,w,h,c):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
    for k in range(103):
        x,y=rng.randrange(65,928),rng.randrange(7,155)
        box(x,y,2,2,rng.choice(['#586382','#353957','#969db9']))
        if k%14==0:
            box(x-2,y,6,2,cream)
            box(x,y-2,2,6,cream)
    moon=300 if peak>10 else 650
    for layer,c in enumerate(['#1c2340','#292e50']):
        x=63
        while x<923:
            w=rng.randrange(9,28)
            h=rng.randrange(18,88)-layer*15
            box(x,222-h,w,h,c)
            if rng.random()<.5: box(x+3,210-h,2,12,c)
            for z in range(4,h-4,7):
                if rng.random()<.45:box(x+4,222-h+z,3,2,'#414569')
            x+=w+2
    for tick in range(0,41,5):
        n=str(tick*scale)
        y=222-4*tick
        size=3 if len(n)<=3 else 2
        label(46-4*size*len(n),y-5*size//2,n,'#a2a6ad' if tick%10==0 else muted,size)
        svg.append(f'<path d="M51 {y}h6v1h-6z" fill="#79808a"/>')
        if tick%10==0 and tick:
            svg.append(f'<path d="M64 {y}H926" stroke="#737ea4" stroke-dasharray="7 5"/>')
    for r,w in enumerate([4,8,10,10,12,12,12,12,10,10,8,4]):
        box(moon-w*3,28+6*r,w*6,6,'#ffce8c' if r<8 else '#f6a36f')
    for dx,y,w in [(-60,80,52),(-44,76,18),(4,90,60),(28,86,20)]:
        box(moon+dx,y,w,4,'#343552')
    svg.append('<g clip-path="url(#crop)">')
    for i,v in enumerate(values):
        x=64+29*i
        height=(v+scale-1)//scale
        y=222-height*4
        svg.append(f'<g class="bar" style="animation-delay:{i*.045:.3f}s"><title>{dates[i]}: {v}</title>')
        if v:
            hot=i==peak
            box(x-1,y,24,height*4,'#a34442' if hot else ['#48528a','#395f79','#63568a'][i%3])
            box(x+17,y,6,height*4,'#673449' if hot else '#31385b')
            box(x-2,y,26,2,accent if hot else '#afbade')
            for j in range(height):
                for lane in range(3):
                    lit=rng.random()<.52
                    shade=('#ffde89' if hot else ['#9de0ea','#fbce92','#d2bcff'][i%3]) if lit else '#222842'
                    box(x+1+lane*6,219-j*4,4,2,shade)
        if i==peak and v:
            svg.append(f'<g transform="translate({x} {y-28})" fill="{accent}"><path d="M0 0h3v3h3v3h9V3h3V0h3v15h-3v6h3v6H0v-6h3v-6H0zM18 24h12v3H18z"/><path id="tail" d="M27 27v-9h3v-6h6v3h-3v6h-3v6z"/><path fill="#101427" d="M3 9h3v3H3zM12 9h3v3h-3z"/></g>')
        svg.append('</g>')
    svg.append('</g>')
    box(62,222,898,5,'#161d34')
    svg.append('<g transform="translate(0 5)">')
    box(0,228,960,28,'#161d34')
    box(62,217,898,2,'#7c7296')
    for x in range(0,960,58):
        box(x,256,8,12,'#363951')
        box(x-4,256,16,4,'#363951')
    svg.append('<g id="train">')
    for k in range(3):
        x=80*k
        box(x,231,77,19,cream)
        box(x+3,229,71,2,'#9d9cad')
        box(x,244,77,4,'#f06e49')
        for j in range(8):
            box(x+3+9*j,234,7,7,'#ffe298' if j%3 else '#454661')
        for dx in [8,58]:box(x+dx,250,12,3,'#090d17')
    box(235,243,3,3,'#fffadb')
    svg.append('</g>')
    box(0,253,960,4,'#605d77')
    svg.append('</g>')
    for i in range(30):
        if i in (0,7,14,21,29):
            label(max(35,min(870,46+29*i)),278,dates[i].strftime('%m/%d'),muted)
    return "\n".join(svg+['</g></svg>'])


if __name__ == "__main__":
    image = render(fetch_days())
    Path("assets").mkdir(exist_ok=True)
    Path("assets/night-city.svg").write_text(image, encoding="utf-8")
