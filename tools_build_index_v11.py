"""prototype-industry-landing-v11.html → index-v11.html
사업 데이터(data-full.json)와 로고를 파일 안에 넣어, 서버 없이 파일만 열어도 사업이 보이게 만든다.
11판이나 데이터를 고친 뒤 다시 실행:  python tools_build_index_v11.py
"""
import base64, io, json

SRC, OUT = "prototype-industry-landing-v11.html", "index-v11.html"
KEEP = ("id", "file", "title", "tags", "industries", "types", "deadline_iso", "deadline_display")
META = ("지원", "규모", "마감")

d = json.load(io.open("data-full.json", encoding="utf-8"))
data = {"filters": {"types": d["filters"]["types"]}, "programs": [
    {**{k: p.get(k) for k in KEEP}, "meta": {k: (p.get("meta") or {}).get(k) for k in META}} for p in d["programs"]]}
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
logo = "data:image/png;base64," + base64.b64encode(open("logo.png", "rb").read()).decode()

s = io.open(SRC, encoding="utf-8").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a, s.count(a)); s = s.replace(a, b)
rep(s.split("\n")[1], f"<!-- 업종별 랜딩 11판 · 사업 데이터를 넣은 index (만든 날 기준 {d['updated_at'][:10]} 데이터, tools_build_index_v11.py로 다시 만듦) -->")
rep('src="logo.png"', f'src="{logo}"', 2)
rep('fetch("data-full.json").then(r => r.json()).then(d => {', 'Promise.resolve(DATA).then(d => {')
# 서버 없이 열었을 때(파일, 앱 미리보기)도 한 장 요약 링크가 열리게, 그때만 운영 주소를 앞에 붙인다
rep('const esc = s =>', 'const BASE = /^https?:$/.test(location.protocol) ? "" : "https://curation.growthhigh.co.kr/";\nconst esc = s =>')
rep('<a class="row" href="${esc(p.file)}">', '<a class="row" href="${BASE + esc(p.file)}">')
rep('ftit.href = fgo.href = p.file;', 'ftit.href = fgo.href = BASE + p.file;')
rep("<script>\n// ponytail:", f"<script>const DATA = {blob};</script>\n<script>\n// ponytail:")
io.open(OUT, "w", encoding="utf-8", newline="\n").write(s)
print(OUT, len(s.encode("utf-8")) // 1024, "KB, 사업", len(data["programs"]), "건")
