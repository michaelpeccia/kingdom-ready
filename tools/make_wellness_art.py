"""Draws the pictures for the Modern Roots Life gear cards into img/gear/.
Run from the repo root: python3 tools/make_wellness_art.py
These are our own drawings: the store's photos need its written permission."""
import os
D='img/gear/'
def leaf(x,y,r,c,s=1): return f'<path transform="translate({x} {y}) rotate({r}) scale({s})" d="M0 0C-13 -12 -11 -30 0 -40C11 -30 13 -12 0 0z" fill="{c}"/>'
M={
'salt':'<path d="M-15 9L-9 -7L2 9zM-1 9L8 -13L17 9z" fill="#5f8fb5"/><circle cx="-12" cy="-12" r="2.5" fill="#5f8fb5"/><circle cx="-2" cy="-16" r="2.5" fill="#5f8fb5"/>',
'citrus':'<circle r="16" fill="#f08a2c"/><circle r="12.5" fill="#ffe0a8"/>'+''.join(f'<path transform="rotate({a})" d="M0 -2L-4.5 -11H4.5z" fill="#f08a2c"/>' for a in range(0,360,60)),
'berry':'<circle cx="-7" cy="5" r="9" fill="#c22f45"/><circle cx="8" cy="4" r="9" fill="#dd4a55"/>'+leaf(1,-4,25,'#3f8a4c',.4),
'bolt':'<path d="M4 -18L-12 3H-1L-5 18L12 -5H1z" fill="#e0a030"/>',
'moon':'<path d="M6 -16A17 17 0 1 0 14 10A14 14 0 0 1 6 -16z" fill="#5a62a8"/>',
'sun':'<circle r="8" fill="#e8a02c"/>'+''.join(f'<path transform="rotate({a})" d="M0 -12V-18" stroke="#e8a02c" stroke-width="3.4" stroke-linecap="round"/>' for a in range(0,360,45)),
'drop':'<path d="M0 -18C10 -5 13 0 13 6A13 13 0 0 1 -13 6C-13 0 -10 -5 0 -18z" fill="#3d9fdb"/>',
'fish':'<path d="M-17 0Q-2 -14 10 0L18 -8V8L10 0Q-2 14 -17 0z" fill="#3f7fb5"/><circle cx="-9" cy="-2" r="2" fill="#fff"/>',
'wheat':'<path d="M0 18V-8" stroke="#c98a1f" stroke-width="3"/>'+''.join(f'<ellipse cx="{sx*6}" cy="{y}" rx="3.4" ry="6" transform="rotate({sx*35} {sx*6} {y})" fill="#c98a1f"/>' for y in(8,0,-8) for sx in(-1,1))+'<ellipse cy="-15" rx="3.4" ry="6" fill="#c98a1f"/>',
'hex':'<path d="M0 -17L15 -8.500V8.500L0 17L-15 8.500V-8.500z" fill="#c4703a"/><path d="M0 -8L7 -4V4L0 8L-7 4V-4z" fill="#fff"/>',
'b':'<text y="12" text-anchor="middle" font-family="Arial,sans-serif" font-weight="700" font-size="34" fill="#a8455e">B</text>',
'k':'<text y="12" text-anchor="middle" font-family="Arial,sans-serif" font-weight="700" font-size="34" fill="#6a55a0">K</text>',
'gut':'<path d="M-12 -10H8Q14 -10 14 -5T8 0H-7Q-13 0 -13 5T-7 10H12" fill="none" stroke="#c4607a" stroke-width="6" stroke-linecap="round"/>',
'bugs':''.join(f'<rect x="-7" y="-4" width="14" height="8" rx="4" transform="translate({x} {y}) rotate({r})" fill="{c}"/>' for x,y,r,c in((-8,-8,30,'#3fae74'),(8,-5,-40,'#1f7a4c'),(-5,8,-20,'#1f7a4c'),(9,10,25,'#3fae74'))),
'seeds':''.join(f'<ellipse cx="{x}" cy="{y}" rx="4" ry="6.500" transform="rotate({r} {x} {y})" fill="#8a5a34"/>' for x,y,r in((-10,-6,20),(1,-11,-15),(10,-3,30),(-4,4,-30),(6,10,10),(-12,11,40))),
'tooth':'<path d="M-13 -9Q-9 -18 0 -13Q9 -18 13 -9Q14 0 8 6L6 17Q3 18 0 5Q-3 18 -6 17L-8 6Q-14 0 -13 -9z" fill="#4aa7a2"/>',
'coal':'<path d="M-16 8L-12 -5L-2 -9L4 2L0 12L-11 13z" fill="#2c303a"/><path d="M1 11L5 0L14 -3L18 7L11 13z" fill="#4a4f5c"/><path d="M-3 -11L4 -17L12 -12L10 -5L5 -2z" fill="#3a3f4a"/>',
'cap':'<g transform="rotate(40)"><rect x="-17" y="-8" width="34" height="16" rx="8" fill="#d8dde6"/><path d="M0 -8H9A8 8 0 0 1 9 8H0z" fill="#8f9aa8"/></g>',
'scoop':'<path d="M-15 -2H9A12 12 0 0 1 -15 -2z" fill="#a97b50"/><path d="M8 -1L19 -9" stroke="#a97b50" stroke-width="4" stroke-linecap="round"/><path d="M-12 -4Q-3 -17 6 -4z" fill="#d9b88f"/>',
'leaf':leaf(0,18,-22,'#3f8a4c',.85)+leaf(1,18,24,'#62ad62',.75),
'mint':leaf(0,17,0,'#3aa58a',.85)+leaf(0,15,-48,'#5cc4a8',.65)+leaf(0,15,48,'#5cc4a8',.65),
'rosemary':'<path d="M0 18V-16" stroke="#4d7a4a" stroke-width="3"/>'+''.join(f'<path d="M0 {y}L{s*11} {y-8}" stroke="#6a9a5c" stroke-width="4" stroke-linecap="round"/>' for y in(13,5,-3,-11) for s in(-1,1)),
'lemon':'<ellipse rx="17" ry="12" transform="rotate(-20)" fill="#f2c830"/>'+leaf(10,-8,40,'#3f8a4c',.45),
'dove':'<path d="M-9 14H9L6 5H-6z" fill="#b98a3a"/><path d="M0 3Q-9 -6 0 -18Q9 -6 0 3z" fill="#f0a63c"/>',
'pen':'<rect x="-12" y="-16" width="24" height="32" rx="3" fill="#eef1f5" stroke="#5f7f9c" stroke-width="2.500"/><path d="M-6 -8H6M-6 -1H6M-6 6H2" stroke="#5f7f9c" stroke-width="2.500"/>',
}
sh='<ellipse cy="2" rx="{}" ry="5" fill="#000" opacity=".28"/>'
def pouch(x,y,s,m,c): return f'<g transform="translate({x} {y}) scale({s})">{sh.format(48)}<path d="M-38 -112H38L43 -4Q0 4 -43 -4z" fill="url(#k)"/><path d="M-38 -112H38V-102H-38z" fill="#5a5f6c"/><rect x="-32" y="-80" width="64" height="60" rx="6" fill="#fffdf6"/><rect x="-32" y="-80" width="64" height="11" rx="5" fill="{c}"/><g transform="translate(0 -44) scale(.95)">{M[m]}</g></g>'
def bottle(x,y,s,m,c): return f'<g transform="translate({x} {y}) scale({s})">{sh.format(38)}<rect x="-33" y="-88" width="66" height="88" rx="10" fill="url(#k)"/><rect x="-25" y="-110" width="50" height="22" rx="4" fill="#4a4f5c"/><path d="M-17 -108V-90M-8 -108V-90M1 -108V-90M10 -108V-90M18 -108V-90" stroke="#2c303a" stroke-width="2"/><rect x="-33" y="-72" width="66" height="56" fill="#fffdf6"/><rect x="-33" y="-72" width="66" height="8" fill="{c}"/><g transform="translate(0 -39) scale(.95)">{M[m]}</g></g>'
def jar(x,y,s,m,c): return f'<g transform="translate({x} {y}) scale({s})">{sh.format(56)}<rect x="-50" y="-58" width="100" height="58" rx="11" fill="url(#k)"/><rect x="-53" y="-76" width="106" height="21" rx="6" fill="#4a4f5c"/><rect x="-50" y="-46" width="100" height="6" fill="{c}"/><circle cy="-21" r="19" fill="#fffdf6"/><g transform="translate(0 -21) scale(.78)">{M[m]}</g></g>'
def svg(name,bg,body):
    open(D+name+'.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220"><defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{bg[0]}"/><stop offset="1" stop-color="{bg[1]}"/></linearGradient><linearGradient id="k" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3b3f4b"/><stop offset="1" stop-color="#15171d"/></linearGradient></defs><rect width="320" height="220" fill="url(#bg)"/><path d="M0 174Q96 158 192 172T320 170V220H0z" fill="#000" opacity=".16"/>{body}</svg>')
N=('#f3dca0','#b8853c');V=('#bcd6ee','#46719e');G=('#cfe3b0','#5b8a4c');L=('#dccdec','#7a62a0');P=('#f0cdbb','#a8604a')
def big(m): return f'<g transform="translate(248 128) scale(1.9)" opacity=".95"><circle r="24" fill="#fff" opacity=".72"/>{M[m]}</g>'
for n,bg,f,m,c in [
('mrl-salt',N,pouch,'salt','#5f8fb5'),('mrl-adrenal',N,pouch,'citrus','#f08a2c'),('mrl-camu',N,pouch,'berry','#c22f45'),('mrl-collagen',N,pouch,'scoop','#a97b50'),
('mrl-electro',V,pouch,'drop','#3d9fdb'),('mrl-potassium',V,pouch,'k','#6a55a0'),('mrl-mag-night',V,bottle,'moon','#5a62a8'),('mrl-mag-day',V,bottle,'sun','#e8a02c'),('mrl-b',V,pouch,'b','#a8455e'),('mrl-cod',V,bottle,'fish','#3f7fb5'),('mrl-copper',V,bottle,'hex','#c4703a'),('mrl-wheat',V,bottle,'wheat','#c98a1f'),
('mrl-biotic',G,pouch,'bugs','#1f7a4c'),('mrl-digest',G,bottle,'gut','#c4607a'),('mrl-fiber',G,pouch,'seeds','#8a5a34'),('mrl-oral',G,pouch,'tooth','#4aa7a2'),('mrl-detox',G,pouch,'coal','#3a3f4a'),('mrl-caps',G,pouch,'cap','#8f9aa8')]:
    svg(n,bg,f(112,198,1.35,m,c)+big(m))
for n,m,c in [('mrl-mint','mint','#3aa58a'),('mrl-rosemary','rosemary','#6a9a5c'),('mrl-lemon','lemon','#f2c830'),('mrl-frank','dove','#b98a3a')]:
    svg(n,L,jar(112,192,1.5,m,c)+big(m))
svg('mrl-mix3',L,jar(82,196,1.05,'mint','#3aa58a')+jar(238,196,1.05,'lemon','#f2c830')+jar(160,118,1.05,'rosemary','#6a9a5c'))
row=[(pouch,'salt','#5f8fb5'),(bottle,'moon','#5a62a8'),(pouch,'citrus','#f08a2c'),(bottle,'fish','#3f7fb5'),(pouch,'bugs','#1f7a4c'),(bottle,'sun','#e8a02c'),(pouch,'seeds','#8a5a34'),(bottle,'gut','#c4607a'),(pouch,'scoop','#a97b50')]
def group(k,per,s):
    o='';rows=[row[i:i+per] for i in range(0,k,per)]
    for r,items in enumerate(rows):
        y=198-(len(rows)-1-r)*(92*s+14 if len(rows)>1 else 0); step=300/len(items)
        o+=''.join(f(10+step*(i+.5),y,s,m,c) for i,(f,m,c) in enumerate(items))
    return o
svg('mrl-pack4',P,group(4,4,.86)); svg('mrl-pack6',P,group(6,3,.78)); svg('mrl-pack8',P,group(8,4,.78)); svg('mrl-pack9',P,group(9,5,.74))
svg('mrl-log',P,'<g transform="translate(160 112) scale(4.6)">'+M['pen']+'</g>')
svg('cat-nutri',N,pouch(70,178,.95,'salt','#5f8fb5')+pouch(160,178,1.05,'citrus','#f08a2c')+pouch(250,178,.95,'berry','#c22f45'))
svg('cat-vits',V,bottle(74,198,1.2,'moon','#5a62a8')+bottle(160,198,1.4,'sun','#e8a02c')+bottle(246,198,1.2,'fish','#3f7fb5'))
svg('cat-gut',G,pouch(92,198,1.3,'bugs','#1f7a4c')+bottle(220,198,1.4,'gut','#c4607a'))
svg('cat-lotion',L,jar(104,196,1.35,'mint','#3aa58a')+jar(240,196,1.1,'lemon','#f2c830'))
svg('cat-store',G,pouch(40,178,.8,'salt','#5f8fb5')+bottle(100,178,.85,'moon','#5a62a8')+jar(166,178,.75,'mint','#3aa58a')+pouch(230,178,.8,'berry','#c22f45')+bottle(286,178,.85,'fish','#3f7fb5'))
svg('cat-packs',P,group(4,4,.9))
