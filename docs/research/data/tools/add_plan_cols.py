"""DVP&R 시트에 시험 계획 칸(담당·계획 시작·계획 완료·실제 완료·상태)을 넣는다.

한솔 요청(11/25 17:38, 원준 지적): 결과만 있으면 성적서에 가깝다. 이름은 DVP&R 그대로, 칸만 더한다.
- '시료수' 뒤, '성적서 번호' 앞에 5칸을 넣는다(현업 DVP&R: 시험 → 기준 → 시료 → 담당·일정 → 결과).
- 일정은 행 순서로 정한다. 검증 갭 여부와 무관하게 정해 정답 힌트가 되지 않게 한다.
- 합·불 칸이 비어 있으면(결과 미기록) 상태 '진행 중', 실제 완료 빈칸. 그 밖은(불합격 포함) '완료'.
사용: python add_plan_cols.py <xlsx> <시트 이름> <DV 시작일 YYYY-MM-DD> [<시트 이름> <시작일> ...]
이미 "상태" 칸이 있는 시트는 건너뛴다(여러 번 돌려도 같다).
"""
import sys
import datetime as dt
from copy import copy
import openpyxl
from openpyxl.utils import get_column_letter

NEW = ["담당", "계획 시작", "계획 완료", "실제 완료", "상태"]
WIDTH = [12, 11, 11, 11, 8]
TEAM = {"내환경성시험": "환경시험팀", "기본성능시험": "전기시험팀", "전기적특성시험": "전기시험팀",
        "기계적특성시험": "신뢰성시험팀", "수명평가시험": "신뢰성시험팀", "기계적시험": "신뢰성시험팀"}


def process(ws, start):
    hdr_row = next(i for i, r in enumerate(ws.iter_rows(values_only=True), 1) if r and r[0] == "시험 번호")
    headers = [c.value for c in ws[hdr_row]]
    if "상태" in headers:
        return 0
    at = headers.index("성적서 번호") + 1          # 1부터 세는 열 번호, 이 앞에 넣는다
    i_kind, i_pass = headers.index("시험 구분"), headers.index("합·불")
    widths = {c: ws.column_dimensions[get_column_letter(c)].width for c in range(1, ws.max_column + 1)}
    ws.insert_cols(at, len(NEW))
    for c, w in widths.items():                     # 밀린 열 너비 되돌리기
        ws.column_dimensions[get_column_letter(c if c < at else c + len(NEW))].width = w
    for k, w in enumerate(WIDTH):
        ws.column_dimensions[get_column_letter(at + k)].width = w
    n = 0
    for r in range(hdr_row, ws.max_row + 1):
        ref = ws.cell(r, at - 1)                    # 시료수 칸 서식을 따라 한다
        row_vals = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
        if r > hdr_row and (not row_vals[0] or str(row_vals[0]).startswith("※")):
            continue
        for k in range(len(NEW)):
            cell = ws.cell(r, at + k)
            if ref.has_style:
                cell.font, cell.border, cell.fill = copy(ref.font), copy(ref.border), copy(ref.fill)
                cell.alignment = copy(ref.alignment)
        if r == hdr_row:
            for k, name in enumerate(NEW):
                ws.cell(r, at + k).value = name
            continue
        kind = str(row_vals[i_kind] or "")
        verdict = row_vals[i_pass + len(NEW)]
        p_start = start + dt.timedelta(days=7 * (n // 3))      # 3행씩 한 주 간격으로 착수
        p_end = p_start + dt.timedelta(days=13)
        actual = p_end + dt.timedelta(days=(n * 5) % 4 - 1)      # -1~+2일, 행 번호로만 정함
        done = verdict not in (None, "")
        vals = [TEAM.get(kind, "시험팀"), p_start.isoformat(), p_end.isoformat(),
                actual.isoformat() if done else "", "완료" if done else "진행 중"]
        for k, v in enumerate(vals):
            ws.cell(r, at + k).value = v
        n += 1
    return n


def main(argv):
    path, pairs = argv[0], argv[1:]
    wb = openpyxl.load_workbook(path)
    for name, start in zip(pairs[0::2], pairs[1::2]):
        rows = process(wb[name], dt.date.fromisoformat(start))
        print(f"{path} [{name}] {rows}행")
    wb.save(path)


if __name__ == "__main__":
    main(sys.argv[1:])
