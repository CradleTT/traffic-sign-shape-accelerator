# Helper ve SVG don gian
C={'b':('#eaf2fb','#1f5f99'),'g':('#e8f5ee','#2e7d5b'),'y':('#fdf5dc','#b7860b'),'p':('#f2ebfa','#6c3fa0'),'r':('#fdecea','#c0392b'),'n':('#f5f6f7','#6b7280'),'w':('#fff','#6b7280')}
class S:
    def __init__(s,w,h,width='100%'):
        s.w,s.h=w,h;s.o=[f'<svg viewBox="0 0 {w} {h}" style="width:{width}" xmlns="http://www.w3.org/2000/svg" font-family="Liberation Sans"><defs><marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="#374151"/></marker></defs>']
    def box(s,x,y,w,h,t,sub=(),c='b',fs=14,r=6,ss=11.5):
        f,k=C[c];s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{k}" stroke-width="1.4"/>')
        if isinstance(sub,str):sub=[sub] if sub else []
        fs*=1.12;ss*=1.22
        n=len(sub);y0=y+h/2-(n*16)/2+fs*.35
        s.o.append(f'<text x="{x+w/2}" y="{y0}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{k}">{t}</text>')
        for i,l in enumerate(sub): s.o.append(f'<text x="{x+w/2}" y="{y0+16*(i+1)}" text-anchor="middle" font-size="{ss}" fill="#374151">{l}</text>')
    def frame(s,x,y,w,h,t,c,tx=12):
        f,k=C[c];s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{f}" fill-opacity=".4" stroke="{k}" stroke-dasharray="5 4"/><text x="{x+tx}" y="{y+20}" font-size="15" font-weight="700" fill="{k}">{t}</text>')
    def ar(s,*p,d=False,m=True):
        s.o.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in p)}" fill="none" stroke="#374151" stroke-width="1.5" {"stroke-dasharray=\'5 4\'" if d else ""} {"marker-end=\'url(#a)\'" if m else ""}/>')
    def t(s,x,y,t,fs=11.5,a='middle',c='#374151',b=400,mono=False):
        fs*=1.2
        s.o.append(f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{fs}" fill="{c}" font-weight="{b}" {"font-family=\'Liberation Mono\'" if mono else ""}>{t}</text>')
    def dia(s,x,y,w,h,ls,c='n'):
        f,k=C[c];s.o.append(f'<polygon points="{x},{y+h/2} {x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h}" fill="{f}" stroke="{k}" stroke-width="1.4"/>')
        for i,l in enumerate(ls): s.t(x+w/2,y+h/2+4+(i-(len(ls)-1)/2)*15,l,12)
    def rect(s,x,y,w,h,f='#fff',k='#9ca3af',sw=1): s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" stroke="{k}" stroke-width="{sw}"/>')
    def out(s): return ''.join(s.o)+'</svg>'

def overall():
    s=S(960,416)
    s.frame(5,5,950,170,'Stage 1: tiền xử lý và dò cạnh (stage1_top)','b')
    s.box(25,45,135,50,'Master FSM','đếm x, y, địa chỉ','p');s.box(25,115,135,46,'Image BRAM','128×128×4 bit','y')
    s.ar((92,95),(92,115))
    xs=[200,390,580,770];n=[('Line buffer','+ cửa sổ 3×3 (W=128)','y'),('Gaussian cross','làm mượt, chia 8','b'),('Line buffer','+ cửa sổ 3×3 (W=126)','y'),('Gradient cross','so với ngưỡng T = 3','b')]
    for x,(a,b,c) in zip(xs,n): s.box(x,108,160,58,a,b,c)
    s.ar((160,138),(200,138))
    for i in range(3): s.ar((xs[i]+160,138),(xs[i+1],138))
    s.frame(5,222,950,188,'Stage 2: parallel shape recognition (stage2_top)','g',150)
    s.box(250,257,240,56,'Integral projection unit','P_H[y], P_V[x], max','g');s.box(250,337,240,56,'Multiplierless extent unit','RL[y], RR[y], HAS[y]','g')
    s.box(560,279,220,92,'Hardware shape decision',['lọc nền, đo độ rộng,','cây quyết định'],'p')
    s.ar((850,166),(850,206),(130,206),(130,285),(250,285));s.ar((130,285),(130,365),(250,365));s.t(490,198,'edge_pixel, edge_valid, edge_x, edge_y (1 pixel mỗi clock)',12,c='#c0392b')
    s.ar((490,285),(525,285),(525,307),(560,307));s.ar((490,365),(525,365),(525,343),(560,343))
    s.ar((780,325),(840,325));s.t(846,322,'shape_class',12,'start',b=700);s.t(846,339,'[2:0]',12,'start')
    s.ar((160,60),(943,60),(943,245),(670,245),(670,279),d=True);s.t(560,54,'frame_end: báo hết ảnh, cho phép ra quyết định',12)
    return s.out()

def fsm():
    s=S(960,150);st=[('IDLE','1 clock'),('PREFILL','đọc 2 hàng đầu','256 clock'),('COMPUTE','đọc 126 hàng còn lại','16.128 clock'),('FLUSH','chờ pipeline rỗng','11 clock'),('DONE','giữ kết quả','đến khi reset')]
    for i,(t,*b) in enumerate(st):
        x=10+i*194;s.box(x,40,160,72,t,b,'p',r=30)
        if i<4:s.ar((x+160,76),(x+194,76))
    for i,l in enumerate(['luôn luôn','x=127, y=1','x=127, y=127','edge_last']): s.t(187+i*194,28,l,11.5,c='#6c3fa0')
    s.t(866,136,'kèm xung frame_end',11.5,c='#c0392b')
    return s.out()

def linebuf():
    s=S(960,312)
    s.box(10,170,120,50,'Pixel vào','hàng i','n')
    s.box(200,95,190,50,'lb1','nhớ hàng i−1 (128 ô)','y');s.box(200,20,190,50,'lb0','nhớ hàng i−2 (128 ô)','y')
    s.ar((130,195),(560,195));s.ar((160,195),(160,120),(200,120));s.ar((390,120),(560,120));s.ar((420,120),(420,82),(295,82),(295,70));s.ar((390,45),(560,45))
    s.t(480,38,'hàng i−2');s.t(480,113,'hàng i−1');s.t(480,188,'hàng i')
    for r,y in enumerate((20,95,170)):
        for c in range(3):
            cross=(r,c) in((0,1),(1,0),(1,1),(1,2),(2,1));x=770-c*100
            s.box(x-10,y,80,50,f'p{r}{2-c}','','b' if cross else 'n')
            if c<2:s.ar((x-10,y+25),(x-30,y+25))
    # du lieu vao cot moi (ben phai)
    s.o=[o for o in s.o]
    return s.out()

def linebuf2():
    s=S(960,270)
    s.box(10,175,110,50,'Pixel vào','hàng i','n');s.box(190,100,180,50,'lb1','nhớ hàng i−1','y');s.box(190,25,180,50,'lb0','nhớ hàng i−2','y')
    s.ar((120,200),(500,200));s.ar((150,200),(150,125),(190,125));s.ar((370,125),(500,125));s.ar((400,125),(400,87),(280,87),(280,75));s.ar((370,50),(500,50))
    for y,l in((44,'hàng i−2'),(119,'hàng i−1'),(194,'hàng i')): s.t(450,y,l)
    for r,y in enumerate((25,100,175)):
        for k,c in enumerate((2,1,0)):
            x=500+k*150;s.box(x,y,100,50,f'p{r}{c}','','b' if r==1 or c==1 else 'n')
            if k<2:s.ar((x+100,y+25),(x+150,y+25))
    for x,l in((550,'cột mới nhất'),(700,'cột giữa'),(850,'cột cũ nhất')): s.t(x,16,l,11.5,c='#6b7280')
    s.t(700,256,'9 thanh ghi dịch. Ô xanh = 5 điểm của cross mask; 4 góc không dùng.',12)
    return s.out()

def gauss():
    s=S(960,225)
    s.box(10,15,120,40,'p10, p12','','n',13);s.box(10,85,120,40,'p01, p21','','n',13);s.box(10,155,120,40,'p11','','n',13)
    s.box(190,15,130,40,'cộng','','b',13);s.box(190,85,130,40,'cộng','','b',13);s.box(190,155,130,40,'&lt;&lt; 2, cộng 4','','b',13)
    for y in(35,105,175): s.ar((130,y),(190,y));s.ar((320,y),(380,y))
    s.box(380,12,90,186,'Thanh ghi',['tầng 1'],'y',13);s.box(530,75,110,60,'cộng 3 số','','b',13);s.ar((470,105),(530,105));s.ar((640,105),(690,105))
    s.box(690,75,80,60,'&gt;&gt; 3','chia 8','b',14);s.ar((770,105),(810,105));s.box(810,60,90,90,'Thanh ghi','tầng 2','y',13);s.ar((900,105),(945,105));s.t(928,95,'g',14,b=700)
    return s.out()

def grad():
    s=S(960,190)
    s.box(10,20,120,44,'p10, p12','','n',13);s.box(10,115,120,44,'p01, p21','','n',13)
    s.box(180,14,170,56,'|p12 − p10|','so sánh rồi trừ','b',13);s.box(180,109,170,56,'|p21 − p01|','so sánh rồi trừ','b',13)
    for y in(42,137): s.ar((130,y),(180,y));s.ar((350,y),(400,y))
    s.box(400,14,90,151,'Thanh ghi','tầng 1','y',13);s.ar((490,90),(540,90));s.box(540,62,80,56,'cộng','d: 0..30','b',13);s.ar((620,90),(670,90))
    s.box(670,62,110,56,'d ≥ T ?','T = 3','r',14);s.ar((780,90),(815,90));s.box(815,45,90,90,'Thanh ghi','tầng 2','y',13);s.ar((905,90),(950,90));s.t(912,38,'edge_pixel',12.5,b=700)
    return s.out()

def plus1():
    s=S(960,160);x0=60
    for i in range(14):
        on=4<=i<=9;edge=i in(4,9);x=x0+i*60
        s.rect(x,40,60,50,'#1f5f99' if edge else '#cfe0f2' if on else '#fff');s.t(x+30,70,str(20+i),13,c='#fff' if edge else '#374151',b=700 if on else 400)
    s.t(x0+4*60+30,30,'RL = 24',13,b=700,c='#1f5f99');s.t(x0+9*60+30,30,'RR = 29',13,b=700,c='#1f5f99')
    a,b=x0+240,x0+600;s.ar((a+30,106),(b-30,106));s.t((a+b)/2,125,'29 − 24 = 5: số bước nhảy từ ô 24 đến ô 29',12)
    s.t((a+b)/2,148,'29 − 24 + 1 = 6: số ô thật sự bị chiếm (24, 25, 26, 27, 28, 29)',12.5,b=700,c='#c0392b')
    return s.out()

def hsdfsm():
    s=S(960,175);st=[('IDLE','chờ frame_end'),('LO','tìm y0, x0'),('HI','tìm y1, x1'),('CHECK','cỡ, tỉ lệ'),('SAMPLE','đo r1, r2, r4, r8'),('DECIDE','cây quyết định'),('DONE','giữ kết quả')]
    ck=['1','k1','k2','1','21','1','']
    for i,(t,b) in enumerate(st):
        x=5+i*137;s.box(x,30,120,58,t,b,'p',13,18,11)
        if i<6:s.ar((x+120,59),(x+137,59));s.t(x+60,20,ck[i]+' clock',11.5,c='#6c3fa0')
    s.ar((65,88),(65,145),(870,145),(870,88),d=True);s.t(260,139,'không có edge nào: 000');s.ar((476,88),(476,145),d=True,m=False);s.t(650,139,'quá nhỏ: 000,  quá dẹt: 111')
    return s.out()

def tree():
    s=S(960,372)
    N=[('r8/W &lt; 13/16','001 Tam giác','r'),('r1/W ≥ 11/16','011 Vuông','b'),('r2/W &lt; 7/16','100 Thoi','p'),('r4/W &lt; 14/16','101 Bát giác','g')]
    for i,(q,r,c) in enumerate(N):
        x=5+i*192;y=8+i*56
        s.dia(x,y,176,76,[q]);s.box(x+14,312,148,48,r,'',c,13.5);s.ar((x+88,y+76),(x+88,312));s.t(x+92,y+92,'đúng',11.5,'start')
        if i<3:s.ar((x+176,y+38),(x+280,y+38),(x+280,y+56))
        else:s.ar((x+176,y+38),(x+276,y+38),(x+276,312))
        s.t(x+178,y+30,'sai',11.5,'start')
    s.box(790,312,150,48,'010 Tròn','','y',13.5)
    return s.out()
