# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

기능
    공부시간을 정제하고 과목별·기간별 통계를 출력하며, 결과.csv를 생성한다.
"""
import csv
from datetime import date

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    with open(경로, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def 과목_정규화(분류):
    """공백과 영문 별칭을 통일하여 동일 과목으로 집계한다."""
    이름 = "".join(분류.split())
    별칭 = {"English": "영어", "Math": "수학", "Programming": "프로그래밍"}
    return 별칭.get(이름, 이름)


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        if 설정["이름"] == "공부시간":
            분류 = 과목_정규화(분류)
        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값]을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] += 값
        결과[분류][1] += 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자를 큰 값부터 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)
    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = sum(값 for 날짜, 분류, 값 in 남김)
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 기간별_묶기(남김):
    """유효 기록을 ISO 주차와 연월별로 묶어 [합계, 건수]를 구한다."""
    주별 = {}
    월별 = {}
    for 날짜, 분류, 값 in 남김:
        일자 = date.fromisoformat(날짜)
        연도, 주차, _ = 일자.isocalendar()
        주 = "%04d-W%02d" % (연도, 주차)
        월 = 일자.strftime("%Y-%m")
        for 표, 기간 in ((주별, 주), (월별, 월)):
            if 기간 not in 표:
                표[기간] = [0, 0]
            표[기간][0] += 값
            표[기간][1] += 1
    return 주별, 월별


def 기간_출력하기(남김, 단위):
    """주별·월별 학습량을 시간 순서대로 비교한다."""
    주별, 월별 = 기간별_묶기(남김)
    for 제목, 표 in (("주별 공부시간", 주별), ("월별 공부시간", 월별)):
        print()
        print("[%s]" % 제목)
        print("  기간          합계(%s)    건수" % 단위)
        if not 표:
            print("  분석할 행이 없습니다")
        for 기간 in sorted(표):
            합계, 건수 = 표[기간]
            print("  %-12s %10s %6d" % (기간, format(합계, ","), 건수))


def 내보내기(묶음, 경로="결과.csv"):
    """과목별 합계·건수·최댓값을 별도의 CSV에 저장한다."""
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰기 = csv.writer(f)
        쓰기.writerow(["과목", "합계(분)", "건수", "최댓값(분)"])
        for 과목 in sorted(묶음, key=lambda k: -묶음[k][0]):
            합계, 건수, 최댓값 = 묶음[과목]
            쓰기.writerow([과목, 합계, 건수, 최댓값])


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    기간_출력하기(남김, 설정["단위"])
    내보내기(묶기(남김))
    print("\n결과.csv 저장 완료")


if __name__ == "__main__":
    main()
