# Tao PDF tu HTML. Chay trong thu muc nay: python build.py (can playwright, pypdf, Chromium)
import os,re,pathlib
from body import P
from playwright.sync_api import sync_playwright
CSS=open('s.css',encoding='utf-8').read()
b='\n'.join(P);heads=[]
def h(m):
    l,at,t=m.group(1),m.group(2),m.group(3)
    if 'nonum' in at or 'title' in at:return m.group(0)
    i=len(heads);heads.append((int(l),re.sub('<[^>]+>','',re.sub(r'\s*\(<code>.*','',t))));return f'<h{l}{at} id=h{i}>{t}</h{l}>'
b=re.sub(r'<h([12])([^>]*)>(.*?)</h\1>',h,b)
# khong de heading/caption tach
def page(nums):
    toc=''.join(f'<a class=t{l} href="#h{i}"><span>{t}</span><i></i><b>{nums[i] if nums else 0}</b></a>' for i,(l,t) in enumerate(heads))
    return f'<!doctype html><html lang=vi><meta charset=utf-8><title>Giải thích đồ án: nhận dạng hình dạng biển báo giao thông</title><style>{CSS}</style><body>'+b.replace('@@TOC@@',toc)
OUT='../giai_thich_do_an.pdf'
TMP=pathlib.Path('x.html').resolve()   # file tam, xoa sau khi xong
def render(pg,n):
    TMP.write_text(page(n),encoding='utf-8');pg.goto(TMP.as_uri());pg.wait_for_load_state('networkidle')
    pg.pdf(path=OUT,format='A4',print_background=True,display_header_footer=True,header_template='<span></span>',footer_template='<div style="width:100%;font-size:8px;text-align:center;color:#6b7280;font-family:Liberation Sans"><span class=pageNumber></span></div>',margin=dict(top='16mm',bottom='17mm',left='20mm',right='20mm'),outline=True,tagged=True)
from pypdf import PdfReader
def nums():
    r=PdfReader(OUT);nd=r.named_destinations
    return [r.get_destination_page_number(nd[k])+1 for k in (f'/h{i}' if f'/h{i}' in nd else f'h{i}' for i in range(len(heads)))],len(r.pages)
with sync_playwright() as p:
    br=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None);pg=br.new_page()
    render(pg,None);n,k=nums();render(pg,n);n2,k2=nums();assert n==n2,(n,n2);print(k2,'pages');br.close();TMP.unlink()
