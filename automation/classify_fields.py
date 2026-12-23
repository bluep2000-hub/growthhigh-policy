"""검토서 HTML에서 목록 거르기용 칸을 뽑는다 (클라이언트페이지 「추천 지원사업」 담당자 편집에서 사용).

  tgt  대상(개요)          max  지원 내용(개요의 「최대 지원」)    no  신청 불가(개요)
  form 기업 형태 [창업기업|소상공인|중소기업]   reg  지역 한정 (빈 목록 = 전국)   exp  수출 실적 필요

값이 없으면 빈 값이다(= 제한 없음으로 취급). 입주형 사업의 입주 위치는 지역 한정으로 보지 않는다.

  python automation/classify_fields.py            data-full.json 전체를 다시 채운다
  python automation/classify_fields.py --check    바뀔 건수만 출력
"""
import re, html, json, os, sys

FIELDS = ("tgt", "max", "no", "form", "reg", "exp")

def txt(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
SIDO={'서울':'서울','부산':'부산','대구':'대구','인천':'인천','광주':'광주','대전':'대전','울산':'울산','세종':'세종','경기':'경기','강원':'강원','충북':'충북','충청북':'충북','충남':'충남','충청남':'충남','전북':'전북','전라북':'전북','전남':'전남','전라남':'전남','경북':'경북','경상북':'경북','경남':'경남','경상남':'경남','제주':'제주'}
LOCK=r'소재|본사|사업장|주소|관내|도내|시내|구내|지역 ?기업|지역 ?내'
GU='강남 강동 강북 강서 관악 광진 구로 금천 노원 도봉 동대문 동작 마포 서대문 서초 성동 성북 송파 양천 영등포 용산 은평 종로 중랑'.split()
GG='수원 성남 고양 용인 부천 안산 안양 남양주 화성 평택 의정부 시흥 파주 김포 광명 광주 군포 하남 오산 이천 안성 의왕 양주 구리 포천 여주 동두천 과천 가평 양평 연천'.split()
def region(lines,title):
    found=[]
    for l in lines:
        if not re.search(LOCK,l): continue
        for k,v in SIDO.items():
            if re.search(k+r'(특별시|광역시|특별자치시|특별자치도|도|시)?(?![가-힣]{0,1}대학)',l) and v not in found: found.append(v)
    sub=''
    for l in lines:
        m=re.search(r'(^|[ (])('+'|'.join(GU)+r')구', l)
        if m and (re.search(LOCK,l) or l is lines[0]):
            sub='서울 '+m.group(2)+'구'; found=[x for x in found if x!='서울']+['서울'] if '서울' not in found else found; break
        m=re.search(r'(^|[ (])('+'|'.join(GG)+r')시?(에)? ?(소재|내|관내)', l)
        if m and m.group(2)!='광주':
            sub='경기 '+m.group(2); found=found if '경기' in found else found+['경기']; break
    if sub: found=[sub]+[x for x in found if x!=sub.split()[0]]
    m=re.match(r'^\s*[\[(]([가-힣]{2,3})[\])]',title)
    if m and m.group(1) in SIDO and SIDO[m.group(1)] not in found: found.append(SIDO[m.group(1)])
    return found

def classify(t):
    """검토서 HTML 글 → 칸 dict"""
    gl={a.strip():txt(b) for a,b in re.findall(r'<dt>([^<]*)</dt><dd>(.*?)</dd>',t)}
    m=re.search(r'<h1[^>]*>(.*?)</h1>',t,re.S) or re.search(r'<title>(.*?)</title>',t)
    title=txt(m.group(1)) if m else ''
    groups=re.findall(r'(?s)<summary class="group-title">(.*?)</summary>(.*?)</details>',t)
    qual=[];excl=[]
    for g,b in groups:
        items=[txt(x) for x in re.findall(r'(?s)<li[^>]*>(.*?)</li>',b)]
        g=txt(g)
        if re.search('제외|불가',g): excl+=items
        elif re.search('가점|우대',g): pass
        else: qual+=items
    tgt=gl.get('대상','')
    base=tgt or ' '.join(qual)
    form=[]
    if re.search(r'예비 ?창업|창업 ?기업|창업자|창업 ?\d+ ?년|(업력|설립|사업 ?개시) ?\d+ ?년 ?(이내|미만)|스타트업|초기 ?창업|창업팀',base): form.append('창업기업')
    if re.search(r'소상공인|소공인',base): form.append('소상공인')
    if re.search(r'중소(?!벤처기업부)|중견|중기업|(?<!연구)소기업',base) and not (form==['소상공인'] and not re.search(r'중소 ?기업|중견',tgt) and not re.search(r'중기업|(?<!연구)소기업',tgt)): form.append('중소기업')
    if form==['창업기업'] and re.search(r'(전국|국내|모든) ?기업',tgt): form.append('중소기업')
    allq=' '.join([tgt]+[q for q in qual if not re.search(r'증명원|증명서|서류|제출',q)])
    exp = bool(re.search(r'수출 ?실적|수출액|수출 ?(중소)?기업|직수출|수출 ?\d|수출 ?(유망|선도)|수출 ?업체',allq)) and not re.search(r'수출 ?초보|내수|수출 ?(경험 ?없|희망|예정|계획)|수출\(예정\)|수출액 ?\$?0',allq)
    reg=region([tgt]+qual,title)
    reg=[r for r in reg if r]
    if re.search(r'(?<!비)수도권 ?(소재|기업|내)',' '.join([tgt]+qual)) and '비수도권' not in ' '.join([tgt]+qual): reg=['수도권']
    return {'tgt':tgt,'max':gl.get('최대 지원',''),'no':gl.get('신청 불가',''),'form':form,'exp':exp,'reg':reg}


def apply(entry, html_text):
    """항목에 칸을 덮어쓴다. 바뀌었으면 True"""
    new = classify(html_text)
    changed = any(entry.get(k) != new[k] for k in FIELDS)
    entry.update(new)
    return changed


def backfill(repo, write=True):
    path = os.path.join(repo, "data-full.json")
    raw = open(path, encoding="utf-8", newline="").read()
    data = json.loads(raw)
    n = miss = 0
    for p in data["programs"]:
        f = os.path.join(repo, p["file"])
        if not os.path.isfile(f):
            miss += 1
            continue
        n += apply(p, open(f, encoding="utf-8").read())
    if write and n:
        out = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
        if "\r\n" in raw:
            out = out.replace("\n", "\r\n")
        open(path, "w", encoding="utf-8", newline="").write(out)
    return n, miss, len(data["programs"])


def _selfcheck():
    one = lambda tgt, li="": classify(f"<h1>x</h1><dl><dt>대상</dt><dd>{tgt}</dd></dl>"
        f'<details><summary class="group-title">기업 자격</summary><ul><li>{li}</li></ul></details>')
    assert one("서울 소재 중소기업")["reg"] == ["서울"]
    assert one("5인 이상 기업", "수도권/비수도권 소재")["reg"] == []
    assert one("본사 또는 공장이 부천시에 소재한 중소기업")["reg"] == ["경기 부천"]
    assert one("중기업·소기업·소상공인")["form"] == ["소상공인", "중소기업"]
    assert one("연구개발특구법상 연구소기업")["form"] == []
    assert one("가공식품 수출(예정)업체")["exp"] is False
    assert one("수출 실적 보유 중소기업")["exp"] is True


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    _selfcheck()
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    n, miss, total = backfill(repo, write="--check" not in sys.argv)
    print(f"전체 {total}건 · 바뀐 항목 {n}건 · 검토서 없음 {miss}건")
