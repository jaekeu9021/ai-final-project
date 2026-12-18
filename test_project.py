# -*- coding: utf-8 -*-
"""공부시간 데이터의 정상·예외·경계값과 수정한 버그를 검사한다."""
from pathlib import Path
from tempfile import TemporaryDirectory

import config
from main import 읽기, 정제

설정 = config.설정()


def 행(시간, 과목="영어", 날짜="2026-03-02"):
    return {"날짜": 날짜, "과목": 과목, "시간": 시간}


def test_정상_행은_남는다():
    남김, 버림 = 정제([행("60")], 설정)
    assert 남김 == [("2026-03-02", "영어", 60)]
    assert sum(버림.values()) == 0


def test_빈칸과_숫자가_아닌_값은_버린다():
    남김, 버림 = 정제([행(""), 행(" "), 행(None), 행("abc"), 행("1.5")], 설정)
    assert 남김 == []
    assert 버림["수치가 비어 있음"] == 3
    assert 버림["숫자가 아님"] == 2
    assert 버림["범위 밖"] == 0


def test_경계값_600은_유효하다():
    # 0, 599, 600은 인정하고 -1, 601은 제외한다.
    남김, 버림 = 정제([행(str(값)) for 값 in (-1, 0, 599, 600, 601)], 설정)
    assert [값 for 날짜, 과목, 값 in 남김] == [0, 599, 600]
    assert 버림["범위 밖"] == 2


def test_같은_과목은_하나로_묶인다():
    원본 = [행("60", "수학"), 행("30", "수 학"), 행("30", "Math"),
          행("20", "English"), 행("10", "영 어")]
    남김, 버림 = 정제(원본, 설정)
    합계 = {}
    for 날짜, 과목, 값 in 남김:
        합계[과목] = 합계.get(과목, 0) + 값
    assert 합계 == {"수학": 120, "영어": 30}
    assert sum(버림.values()) == 0


def test_없는_파일의_예외를_숨기지_않는다():
    with TemporaryDirectory() as 폴더:
        없는_경로 = Path(폴더) / "없는파일.csv"
        try:
            읽기(없는_경로)
        except FileNotFoundError:
            pass
        else:
            assert False, "파일이 없는데 FileNotFoundError가 발생하지 않았다."


def test_주별과_월별_합계가_정확하다():
    from main import 기간별_묶기

    남김 = [("2026-03-29", "영어", 10), ("2026-03-30", "수학", 20),
          ("2026-04-01", "영어", 30)]
    주별, 월별 = 기간별_묶기(남김)
    assert 주별 == {"2026-W13": [10, 1], "2026-W14": [50, 2]}
    assert 월별 == {"2026-03": [30, 2], "2026-04": [30, 1]}
    assert 기간별_묶기([]) == ({}, {})


def test_CSV에는_정확한_집계가_기록된다():
    import csv
    from main import 묶기, 내보내기

    묶음 = 묶기([("2026-03-02", "영어", 10), ("2026-03-03", "영어", 20),
                ("2026-03-04", "수학", 5)])
    assert 묶음 == {"영어": [30, 2, 20], "수학": [5, 1, 5]}
    with TemporaryDirectory() as 폴더:
        경로 = Path(폴더) / "결과.csv"
        내보내기(묶음, 경로)
        with 경로.open(encoding="utf-8-sig", newline="") as f:
            assert list(csv.reader(f)) == [
                ["과목", "합계(분)", "건수", "최댓값(분)"],
                ["영어", "30", "2", "20"],
                ["수학", "5", "1", "5"],
            ]
        assert 경로.read_bytes().startswith(b"\xef\xbb\xbf")
