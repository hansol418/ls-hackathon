"""판정 기준표 1차(43행) + EV 릴레이 공식 사양 → ERD judgement_criteria 시드.
입력: 02-판정기준표-1차.xlsx  출력: CSV(시드), XLSX(검토용), 점검 결과 출력
사용(저장소 맨 위에서): python docs/research/data/tools/build_criteria_seed.py docs/research/data/02-판정기준표-1차.xlsx docs/research/data/seed
코드 규칙 예외: 앱 코드가 아니라 시드를 다시 만드는 기록용 스크립트라, 행 표를 한 줄씩 적는 add()의 매개변수가 4개를 넘는다.
"""
import sys, os, csv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SRC_XLSX, OUTDIR = sys.argv[1], sys.argv[2]
VERSION = "v0.3-2026-11-25"
LS_URL = "https://www.lsems.com/ko/business/ev-relay/info/download/catalog/EV_Relay_Catalog_EN_241105.pdf"
LS_STD = "LS e-Mobility HV DC Relay Catalog 2024-11"
ISO4_2023_URL = "https://cdn.standards.iteh.ai/samples/77580/566a2608296348ef944168a85dc51bab/ISO-16750-4-2023.pdf"

COLS = ["part_family", "standard", "clause", "condition_key", "min", "min_inclusive", "max", "max_inclusive",
        "value", "unit", "source_url", "evidence_level", "version_label"]
REVIEW_EXTRA = ["1차 기준 ID", "시험명(한)", "메모"]
rows = []  # dict

def add(pf, std, clause, key, unit, src, ev, mn=None, mx=None, val=None, mni=True, mxi=True, rid="", ko="", note=""):
    rows.append({
        "part_family": pf, "standard": std, "clause": clause, "condition_key": key,
        "min": mn, "min_inclusive": (mni if mn is not None else None),
        "max": mx, "max_inclusive": (mxi if mx is not None else None),
        "value": val, "unit": unit, "source_url": src, "evidence_level": ev, "version_label": VERSION,
        "1차 기준 ID": rid, "시험명(한)": ko, "메모": note})

# ---------- 1) 1차 기준표 변환 ----------
wb = openpyxl.load_workbook(SRC_XLSX, data_only=False)
src_ws = wb["출처"]
SRCURL = {}
for r in src_ws.iter_rows(min_row=2, values_only=True):
    if r[0] and r[2]: SRCURL[str(r[0]).strip()] = str(r[2]).strip()
ws = wb["판정기준표"]
hdr = [c.value for c in ws[1]]
H = {h: i for i, h in enumerate(hdr)}

UNIT = {"℃": "degC", "V": "V", "MΩ": "MOhm", "V/m": "V_m", "mA": "mA", "m/s²": "m_s2", "dB(A)": "dBA", "개": "count",
        "시간": "h", "분": "min", "초": "s"}
VAR = {"공급 전압": "voltage", "인가 전압": "voltage", "시험 전압": "voltage", "인가 전압 크기": "voltage",
       "절연저항": "insulation_resistance", "전계 세기": "field_strength", "주입 전류": "current",
       "방출 전압": "transient_emission_voltage", "방출 전압 크기": "transient_emission_voltage",
       "온도": "temperature", "시간": "duration", "가속도 rms": "acceleration", "가속도": "acceleration",
       "소음": "noise", "시료 수": "sample_size"}
EVID = {"직접 확인": "confirmed", "확인": "confirmed", "검색": "researched"}
skipped = []
for r in ws.iter_rows(min_row=2, values_only=True):
    rid = r[H["기준 ID"]]
    if not rid: continue
    src_id = str(r[H["출처 ID"]] or "")
    dep = str(r[H["부품 의존"]] or "")
    std = str(r[H["규격·판"]] or "")
    if src_id == "B2-2":  # 에어컨 클러치 코일 예시: 우리 시연 부품이 아니라 시드에서 뺀다
        skipped.append(rid); continue
    pf = "wiper_motor" if (src_id == "B2-1" or dep == "모터류") else "common"
    key = VAR.get(str(r[H["판정 변수"]]))
    if rid == "M-S01": key = "acceleration"
    clause = str(r[H["시험명(영·규격 표기)"]])
    ko = str(r[H["시험명(한)"]])
    ev = EVID.get(str(r[H["확인 수준"]]), "assumed")
    url = SRCURL.get(src_id, "")
    how = str(r[H["판정 방식"]] or "")
    lo, hi, unit = r[H["하한"]], r[H["상한"]], UNIT.get(str(r[H["단위"]]), str(r[H["단위"]]))
    memo = str(r[H["조건 메모"]] or "")
    if key == "duration" and lo is None and r[H["유지 시간"]] not in (None, ""):
        lo, unit = r[H["유지 시간"]], UNIT.get(str(r[H["시간 단위"]]), str(r[H["시간 단위"]]))
    if key:
        if how in ("범위 포함", "허용 오차 안"):
            add(pf, std, clause, key, unit, url, ev, mn=lo, mx=hi, rid=rid, ko=ko, note=memo)
        elif how == "최소 이상":
            add(pf, std, clause, key, unit, url, ev, mn=lo, rid=rid, ko=ko, note=memo)
        elif how == "최대 이하":
            v = lo if lo is not None else hi
            add(pf, std, clause, key, unit, url, ev, mx=v, rid=rid, ko=ko, note=memo)
    t, tu = r[H["유지 시간"]], r[H["시간 단위"]]
    if t not in (None, "") and key != "duration":
        add(pf, std, clause, "duration", UNIT.get(str(tu), str(tu)), url, ev, mn=t, rid=rid, ko=ko, note="유지 시간(이상)")
    cyc = r[H["사이클 수"]]
    if cyc not in (None, ""):
        add(pf, std, clause, "cycles", "count", url, ev, mn=cyc, rid=rid, ko=ko, note="사이클 수(이상)")

# ---------- 2) ISO 16750-4:2023 (EV 릴레이 샘플에 쓴 값) ----------
add("common", "ISO 16750-4:2023", "5.1.1.1.2 Low temperature storage (Test Ab)", "temperature", "degC", ISO4_2023_URL, "confirmed", mx=-40, ko="저온보존시험", note="원문: -40 °C, 24 h(DUT 사양에 따로 없으면)")
add("common", "ISO 16750-4:2023", "5.1.1.1.2 Low temperature storage (Test Ab)", "duration", "h", ISO4_2023_URL, "confirmed", mn=24, ko="저온보존시험")
add("common", "ISO 16750-4:2023", "5.1.2.1.2 High temperature storage (Test Bb)", "temperature", "degC", ISO4_2023_URL, "confirmed", mn=85, ko="고온보존시험", note="원문: 85 °C, 48 h(DUT 사양에 따로 없으면)")
add("common", "ISO 16750-4:2023", "5.1.2.1.2 High temperature storage (Test Bb)", "duration", "h", ISO4_2023_URL, "confirmed", mn=48, ko="고온보존시험")
add("common", "ISO 16750-4:2023", "5.3.1.2 Temperature cycling", "cycles", "count", ISO4_2023_URL, "confirmed", mn=30, ko="온도사이클시험", note="30사이클(소형·경량 DUT)")
add("common", "ISO 16750-4:2023", "5.3.1.2 Temperature cycling", "temperature", "degC", ISO4_2023_URL, "assumed", mn=-40, mx=85, ko="온도사이클시험", note="-40/+85 ℃는 표 1 코드 G와 LS 사용 온도를 합친 파생값(가정)")

# ---------- 3) LS EV 릴레이 공식 사양 (카탈로그 6·8쪽, 그림으로 열 확인) ----------
def ls(model, clause, key, unit, ko, **kw):
    add("ev_relay", LS_STD, f"{model}: {clause}", key, unit, LS_URL, "confirmed", ko=ko, **kw)

for model, rated_v, drop, ins_v, diel, elife in [
    ("GER-M100ST", 1000, 0.02, 1000, 3000, [(800, 50, 3000), (1000, 40, 3000), (600, 60, 3000), (1000, 50, 1000)]),
    ("GER-100ST", 500, 0.01, 500, 2500, [(450, 200, 100)]),
]:
    p = 8 if model == "GER-M100ST" else 6
    ls(model, "Rated operating voltage", "supply_voltage", "V", "정격 동작 전압", val=rated_v, note=f"카탈로그 {p}쪽")
    ls(model, "Continuous carry current", "current", "A", "연속 통전 전류", val=100)
    ls(model, "Contact voltage drop (initial)", "contact_voltage_drop", "V", "접점 전압강하", mx=drop, note="@20 A")
    ls(model, "Short-time current 2 min", "current", "A", "단시간 통전", mn=225, note="35 mm², 85 ℃, 온도상승 65 K 이하")
    ls(model, "Short-time current 2 min", "duration", "min", "단시간 통전", mn=2)
    ls(model, "Operating time", "operate_time", "ms", "동작 시간", mx=50, note="20 ℃")
    ls(model, "Release time", "release_time", "ms", "복귀 시간", mx=30, note="20 ℃")
    ls(model, "Insulation resistance (HV-LV, HV-HV)", "insulation_resistance", "MOhm", "절연저항시험", mn=100)
    ls(model, "Insulation resistance (HV-LV, HV-HV)", "applied_voltage", "V", "절연저항시험", val=ins_v, note="측정 전압(DC)")
    ls(model, "Dielectric strength (HV-LV, HV-HV)", "applied_voltage", "Vrms", "내전압시험", mn=diel, note="교류 실효값. 직류(VDC) 시험과는 변환하지 않는다(확인 필요: 단위 변환 불가)")
    ls(model, "Dielectric strength (HV-LV, HV-HV)", "duration", "min", "내전압시험", mn=1)
    ls(model, "Dielectric strength (HV-LV, HV-HV)", "leakage_current", "mA", "내전압시험", mx=10)
    ls(model, "Shock functional", "acceleration", "m_s2", "충격시험(기능)", mn=196, note="20 G, 11 ms 반정현파, Relay on")
    ls(model, "Shock functional", "pulse_duration", "ms", "충격시험(기능)", val=11)
    ls(model, "Shock destructive", "acceleration", "m_s2", "충격시험(파괴)", mn=490, note="50 G, 9 ms 반정현파")
    ls(model, "Shock destructive", "pulse_duration", "ms", "충격시험(파괴)", val=9)
    ls(model, "Vibration functional", "frequency", "Hz", "진동시험(기능)", mn=10, mx=1000)
    ls(model, "Vibration functional", "acceleration", "g", "진동시험(기능)", mn=1.0, note="원문 단위 G 유지(m_s2로 변환 가능)")
    ls(model, "Vibration functional", "duration", "h", "진동시험(기능)", mn=8, note="X·Y·Z 축마다")
    ls(model, "Vibration functional", "axes_count", "count", "진동시험(기능)", mn=3, note="X, Y, Z")
    ls(model, "Vibration destructive", "frequency", "Hz", "진동시험(내구)", mn=10, mx=200, note="10 Hz 단위 계단")
    ls(model, "Vibration destructive", "acceleration", "g", "진동시험(내구)", mn=4.5)
    ls(model, "Vibration destructive", "duration", "h", "진동시험(내구)", mn=4, note="X·Y·Z 축마다")
    ls(model, "Vibration destructive", "axes_count", "count", "진동시험(내구)", mn=3, note="X, Y, Z")
    ls(model, "Mechanical life", "operations", "count", "기계적 수명시험", mn=200000)
    for v, a, n in elife:
        c = f"Electrical life {a} A @{v} VDC"
        ls(model, c, "current", "A", "전기적 수명시험", val=a)
        ls(model, c, "applied_voltage", "V", "전기적 수명시험", val=v, note="DC. 개폐 부하 전압은 시험에서 걸어 주는 전압(Q-101)")
        ls(model, c, "operations", "count", "전기적 수명시험", mn=n)
    ls(model, "Max. cut-off current", "current", "A", "차단시험", val=1000)
    ls(model, "Max. cut-off current", "applied_voltage", "V", "차단시험", val=450, note="DC. 차단 전압은 시험에서 걸어 주는 전압(Q-101)")
    ls(model, "Max. cut-off current", "operations", "count", "차단시험", mn=1)
    ls(model, "Ambient operating conditions", "temperature", "degC", "사용 온도", mn=-40, mx=85)
    ls(model, "Ambient operating conditions", "humidity", "pctRH", "사용 습도", mn=5, mx=95)

# ---------- 3-1) 11/25 Spec 결정: voltage를 공급(supply)·인가(applied)로 나눈다 ----------
APPLIED_CLAUSE = ("overvoltage", "jump start", "reverse polarity")   # 인가·과전압 시험
for r in rows:
    if r["condition_key"] == "voltage":
        r["condition_key"] = "applied_voltage" if any(w in r["clause"].lower() for w in APPLIED_CLAUSE) else "supply_voltage"

# ---------- 4) 점검 ----------
errs = []
seen = set()
for i, r in enumerate(rows, 1):
    k = (r["part_family"], r["standard"], r["clause"], r["condition_key"], r["version_label"])
    if k in seen: errs.append(f"중복 {i}: {k}")
    seen.add(k)
    if r["min"] is None and r["max"] is None and r["value"] is None: errs.append(f"값 없음 {i}: {k}")
    if r["evidence_level"] not in ("confirmed", "researched", "assumed"): errs.append(f"근거 수준 {i}")
    for b, v in (("min_inclusive", "min"), ("max_inclusive", "max")):
        if (r[v] is None) != (r[b] is None): errs.append(f"경계 표시 {i}")
    for v in ("min", "max", "value"):
        if r[v] is not None and not isinstance(r[v], (int, float)): errs.append(f"숫자 아님 {i} {v}={r[v]!r}")
print("rows", len(rows), "skipped(클러치 코일)", skipped, "errors", errs[:10])
assert not errs

# ---------- 5) 출력 ----------
def fmt(v):
    if v is None: return ""
    if isinstance(v, bool): return "true" if v else "false"
    return v
with open(os.path.join(OUTDIR, "judgement_criteria_seed_v0.3.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(COLS)
    for r in rows: w.writerow([fmt(r[c]) for c in COLS])
wb2 = openpyxl.Workbook(); s = wb2.active; s.title = "시드(검토용)"
thin = Side(style="thin", color="999999"); B = Border(left=thin, right=thin, top=thin, bottom=thin)
allc = ["no"] + COLS + REVIEW_EXTRA
s.append(allc)
for c in s[1]: c.fill = PatternFill("solid", fgColor="1F3864"); c.font = Font(color="FFFFFF", bold=True); c.border = B
for i, r in enumerate(rows, 1): s.append([i] + [fmt(r[c]) for c in COLS] + [r[c] for c in REVIEW_EXTRA])
for i, wdt in enumerate([5, 12, 30, 40, 22, 8, 8, 8, 8, 8, 9, 30, 11, 18, 10, 18, 40], 1):
    s.column_dimensions[get_column_letter(i)].width = wdt
s.freeze_panes = "A2"
summ = wb2.create_sheet("요약")
from collections import Counter
summ.append(["part_family", "행 수", "confirmed", "researched", "assumed"])
for pf in sorted({r["part_family"] for r in rows}):
    rs = [r for r in rows if r["part_family"] == pf]
    c = Counter(r["evidence_level"] for r in rs)
    summ.append([pf, len(rs), c["confirmed"], c["researched"], c["assumed"]])
summ.append([]); summ.append(["condition_key", "행 수"])
for k, n in sorted(Counter(r["condition_key"] for r in rows).items()): summ.append([k, n])
wb2.save(os.path.join(OUTDIR, "judgement_criteria_seed_v0.3.xlsx"))
print("ok")
