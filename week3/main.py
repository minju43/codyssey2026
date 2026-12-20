import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple
# 파이썬은 변수에 아무거나 막 넣을 수 있는데, "여기엔 리스트만 들어와야 해!"라고 명시(타입 힌트)해서 버그를 막아주는 도구들

EPSILON = 1e-9 #10의 -9을 뜻함. 미세한 부동소수점 오차를 무시하기 위한 기준점
BENCHMARK_ITERATIONS = 10 # 성능 측정을 할 때 한 번만 재면 튀는 값이 나올 수 있으니 10번 반복해서 평균을 내겠다는 뜻

# 1. 라벨 정규화 및 유틸리티
def normalize_label(raw_label: Any) -> Optional[str]:
    #아무 타입이나 받아서 raw_lable에 저장하고 str이나 None으로 반환하겠다는 뜻
    """다양한 표기(+, cross, x, X 등)를 표준 라벨('Cross', 'X')로 정규화"""
    if not isinstance(raw_label, str): #만약 들어온 값이 문자열이 아니면?
        return None #처리할 수 없음 None
    cleaned = raw_label.strip().lower() #strip()으로 양옆 공백을 자르고 .lower()로 대문자를 전부 소문자로 바꿈
    if cleaned in ("+", "cross"): # 정리된 글자가 +나 cross 중 하나라면
        return "Cross" #Cross로 통일해서 돌려줌
    if cleaned in ("x",): #만약 x라면
        return "X" # X로 돌려줌
    return None # 위에 해당하지 않는 이상한 글자면 None을 돌려줌


def validate_matrix(matrix: Any, expected_size: Optional[int] = None) -> Tuple[bool, str, int]:
    # 기대하는 크기를 입력받는데, 만약 안 넣어 주면 기본값으로 None을 씀
    # 결과물은 튜플로 성공여부, 메시지, 크기를 돌려줌
    """2차원 정사각 행렬 여부 및 숫자 타입 검증"""
    if not isinstance(matrix, list) or len(matrix) == 0:
        # 들어온 게 리스트[]가 아니거나 텅 빈 리스트라면 에러
        return False, "데이터가 비어 있거나 리스트 형식이 아닙니다.", 0

    n = len(matrix) # 바깥 리스트의 길이 = 행(세로줄)의 개수
    if expected_size is not None and n != expected_size:
        # 우리가 기대한 크기가 있는데 행 개수가 다르면 에러
        return False, f"행 크기 불일치 (기대: {expected_size}, 실제: {n})", n

    for r_idx, row in enumerate(matrix):
        #enumerate를 쓰면 인덱스와 내용물을 같이 뽑아줌
        if not isinstance(row, list) or len(row) != n:
            # 안쪽 줄이 리스트가 아니거나 가로칸 수가 세로칸 수랑 다르면 에러(정사각형이 아닐 때 에러)
            actual_cols = len(row) if isinstance(row, list) else -1
            # 에러 메시지에 띄워주기 위해 실제 가로칸 수를 구함
            return False, f"{r_idx + 1}행 열 크기 불일치 (기대: {n}, 실제: {actual_cols})", n
        # r_idx + 1을 해서 몇 번째 줄이 틀렸는지 알려 줌
        for val in row:
            # 가로칸 안의 숫자를 하나씩 꺼냄
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                #숫자가 아니거나 불리안이면 에러
                # 파이썬은 True = 1, False = 0이기 때문에 꼭 불리언인지 따로 확인해야 됨
                return False, f"{r_idx + 1}행에 숫자가 아닌 값이 포함되어 있습니다.", n

    return True, "OK", n
    # 모든 관문을 통과하면 정상 판정


def generate_pattern(n: int, label: str) -> List[List[float]]:
    # 첫 번째 투입구 이름이 n, 여기에 int만 넣어야 함
    # 두 번째 투입구 이름은 label, 여기에는 str만 넣어라
    # 가로, 세로 크기랑 어떤 모양의 그림을 그릴지
    """[보너스] N×N 크기의 Cross 또는 X 표준 패턴/필터 자동 생성"""
    norm = normalize_label(label)
    # 입력받은 라벨을 표준 이름으로 바꾸기
    matrix = [[0.0 for _ in range(n)] for _ in range(n)]
    # 0.0을 n개 나열한 한 줄을 만듦(언더바는 반복문 변수를 안 쓸 때 쓰는 기호
    # 바깥쪽 for 문: 방금 만든 그 한줄을 다시 세로로 n번 복사해서 쌓음
    # 결과적으로 모든 칸이 0.0으로 채워진 NxN 모눈종이가 만들어짐
    mid = n // 2
    # 소수점을 버리고 나누는 기호 -> 정중앙 번호를 가리킴

    if norm == "Cross":
        for i in range(n):
            matrix[mid][i] = 1.0
            matrix[i][mid] = 1.0
    elif norm == "X":
        for i in range(n):
            matrix[i][i] = 1.0
            matrix[i][n - 1 - i] = 1.0
    else:
        raise ValueError(f"지원하지 않는 라벨입니다: {label}")
        # 일부러 에러를 띄우는 명령어, 이상한 라벨이 들어오면 경고를 띄움
    return matrix

# 2. MAC 연산 및 판정 엔진 (외부 라이브러리 미사용)
def mac_2d(pattern: List[List[float]], filt: List[List[float]]) -> float:
    """2차원 중첩 반복문 기반 MAC(Multiply-Accumulate) 연산"""
    n = len(pattern) #배열의 한 변 길이 계산
    total = 0.0 # 합계를 담은 빈 통
    for i in range(n): # 모든 칸 방문
        for j in range(n):
            total += pattern[i][j] * filt[i][j]
            # 패턴의 [i][j]값고 필터의 [i][j]값을 곱해서 total에 더해줌
    return total


def flatten_matrix(matrix: List[List[float]]) -> List[float]:
    """[보너스] 2차원 배열을 길이 N^2의 1차원 배열로 평탄화"""
    flat: List[float] = []
    # 1차원으로 펼친 숫자들을 담을 빈 리스트
    for row in matrix:
        for val in row:
            flat.append(val)
    return flat

def mac_1d(flat_pattern: List[float], flat_filt: List[float]) -> float:
    """[보너스] 1차원 배열 단일 루프 기반 MAC 연산"""
    total = 0.0
    for i in range(len(flat_pattern)):
        total += flat_pattern[i] * flat_filt[i]
    return total

def decide_winner( # 두 필터의 점수 중 무엇이 더 높은지 판정
    score_a: float,
    score_b: float,
    label_a: str = "A",
    label_b: str = "B",
    undecided_label: str = "UNDECIDED",
    eps: float = EPSILON,
) -> str:
    # abs()는 절대값. A 점수 - B 점수가 양수든 음수든 절대적인 차이를 구함
    # 이 차이가 eps(0.000000001)보다 작으면 사실상 같은 점수라고 치고 동점 처리
    """허용오차(epsilon) 기반 점수 비교 및 판정"""
    if abs(score_a - score_b) < eps:
        # 부동소수점 오차를 없애기 위해 점수 차가 10억분의 1보다 작으면 동점(UNDDECIDED/판정불가)
        return undecided_label
    return label_a if score_a > score_b else label_b
    # 확실히 차이가 난다면, score_a가 크면 label_a("Cross")를, 아니면 label_b("X")를 줌

def measure_mac_time_ms(
    pattern: List[List[float]],
    filter_a: List[List[float]],
    filter_b: List[List[float]],
    iterations: int = BENCHMARK_ITERATIONS,
) -> float:
    """I/O를 제외한 순수 MAC 연산(두 필터 계산 기준) 평균 소요 시간(ms) 측정"""
    start = time.perf_counter() # 현재 시각을 초 단위로 정밀하게 찍기
    for _ in range(iterations): # 10번 동안 mac_2d를 필터 A, 필터 B에 대해 반복 실행
        mac_2d(pattern, filter_a)
        mac_2d(pattern, filter_b)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    # 끝난 시각에서 시작 시각을 빼면 걸린 시간이 나옴 여기에 1000.0을 곱해 밀리초 단위로 변환
    return elapsed_ms / iterations
    # 10번 돌린 총 시간을 10으로 나눠서 1회 평균 시간을 구함


# 3. 모드 1: 사용자 입력 (3×3)
def read_matrix_from_console(name: str, size: int = 3) -> List[List[float]]:
    """콘솔에서 size×size 행렬을 입력받고 행/열 및 숫자 파싱 검증 수행"""
    while True:
        # break를 만날 때까지 영원히 반복하는 무한 루프, 입력이 틀리면 처음부터 다시 시킴
        print(f"{name} ({size}줄 입력, 공백 구분)")
        matrix: List[List[float]] = []
        # 입력받은 숫자들을 담을 빈 리스트
        valid = True
        # 사용자가 잘 입력했다는 가정 하에 진행
        
        for row_idx in range(size):
            raw_line = input(f"  {row_idx + 1}행 > ").strip()
            # 입력을 받고 양옆 엔터나 공백을 뗌
            # 엔터를 누를 때까지 기다렸다가 그 글자를 가져옴
            tokens = raw_line.split()
            # .split() 공백을 기준으로 글자를 쪼갬
            # 공백 기준 조각을 나눴을 때 개수가 3개가 아니라면 valid = False로 변경, break로 빠져나가서 처음부터 다시 입력받음
            if len(tokens) != size:
                # 입력 개수가 다르다면?
                print(f"입력 형식 오류: 각 줄에 {size}개의 숫자를 공백으로 구분해 입력하세요.\n")
                valid = False
                # 잘 입력하지 않았다고 판정
                break
            try:
                row = [float(tok) for tok in tokens]
                # 쪼개진 글자들을 숫자로 변환해 리스트로 묶음
                matrix.append(row)
                # 완성된 숫자 한 줄을 matrix에 끼워 넣음
            except ValueError:
                # str이 입력되어 ValueError가 발생하면 프로그램이 죽지 않고 잡아서 재입력을 유도
                print(f"입력 형식 오류: 숫자만 입력해야 합니다. 각 줄에 {size}개의 숫자를 입력하세요.\n")
                valid = False
                break

        if valid:
        # 에러 없이 3줄을 다 입력했고, valid가 여전히 True라면
            return matrix
            # 완성된 행렬을 돌려주고 무한 루프 탈출

def run_mode_user_input() -> None:
    # 위 함수들을 순서대로 호출
    size = 3
    print("\n---------------------------------------")
    print(" [1] 필터 입력")
    print("---------------------------------------")
    filter_a = read_matrix_from_console("필터 A", size)
    print()
    filter_b = read_matrix_from_console("필터 B", size)

    print("\n[저장 확인] 필터 A, 필터 B (3×3) 저장 완료")

    print("\n---------------------------------------")
    print(" [2] 패턴 입력")
    print("---------------------------------------")
    pattern = read_matrix_from_console("패턴", size)

    # MAC 연산 및 시간 측정
    score_a = mac_2d(pattern, filter_a)
    score_b = mac_2d(pattern, filter_b)
    avg_ms = measure_mac_time_ms(pattern, filter_a, filter_b, BENCHMARK_ITERATIONS)
    verdict = decide_winner(score_a, score_b, "A", "B", "판정 불가")

    print("\n---------------------------------------")
    print(" [3] MAC 결과")
    print("---------------------------------------")
    print(f"A 점수: {score_a}")
    print(f"B 점수: {score_b}")
    print(f"연산 시간(평균/{BENCHMARK_ITERATIONS}회): {avg_ms:.4f} ms")
    if verdict == "판정 불가":
        print(f"판정: 판정 불가 (|A - B| < {EPSILON})")
    else:
        print(f"판정: {verdict}")

    print("\n---------------------------------------")
    print(f" [4] 성능 분석 (평균/{BENCHMARK_ITERATIONS}회)")
    print("---------------------------------------")
    print(f"{'크기':<10}{'평균 시간(ms)':<16}{'연산 횟수(N²)'}")
    # 10칸의 공간을 확보하고 글자를 왼쪽으로 정렬하라
    print("-" * 40)
    print(f"{'3×3':<10}{avg_ms:<16.4f}{size * size}")
    # 16칸 공간을 확보해서 왼쪽 정렬을 하고 소수점 아래 넷째 자리까지만 반올림해서 보여 달라


# ==========================================
# 4. 모드 2: data.json 일괄 분석 및 성능 평가
# ==========================================
def extract_size_from_key(key: str) -> Optional[int]:
    """'size_5_1' 또는 'size_13' 형태의 키에서 정수 N 추출"""
    parts = key.strip().split("_")
    # 언더바를 기준으로 글자를 쪼갬
    # size_5_1 -> ['size', '5', '1'] / size_13 -> ['size', '13']
    if len(parts) >= 2 and parts[0].lower() == "size":
        # 조각이 2개 이상이고 첫 번째 조각이 size라면 통과
        try:
            return int(parts[1])
        # 두 번째 조각을 정수로 바꿔서 돌려줌
        except ValueError:
            return None
    return None


def run_mode_json_analysis(filepath: str = "data.json") -> None:
    if not os.path.exists(filepath): #파일이 아예 존재하지 않으면 안내문 출력
        print(f"\n[오류] '{filepath}' 파일을 찾을 수 없습니다. 실행 경로를 확인해주세요.")
        return

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            # 파일을 읽기 전용으로 한글이 안 깨지는 방식으로 열어서 f라는 별명으로 부르겠다
            data = json.load(f)
            # JSON 파일 안의 텍스트를 파이썬의 딕셔너리로 싹 변환해 data에 넣음
    except (json.JSONDecodeError, OSError) as e:
        # 파일 내용이 깨져 있으면 안전하게 잡아서 종료
        print(f"\n[오류] JSON 파일을 읽는 중 문제가 발생했습니다: {e}")
        return
    # JSON 안에 filters나 patterns 키가 없을 수 있으니 .get()을 써서 없으면 빈 딕셔너리를 가져오게 방어
    raw_filters = data.get("filters", {})
    raw_patterns = data.get("patterns", {})
    # data 딕셔너리에서 filters 키의 값과 patterns 키의 값을 꺼내서 각각 raw_filters, raw_patterns에 저장 / 만약 없이면 빈 딕셔너리를 대신 가져옴

    print("\n#---------------------------------------")
    print("# [1] 필터 로드")
    print("#---------------------------------------")

    # normalized_filters[N] = {"Cross": matrix, "X": matrix}
    normalized_filters: Dict[int, Dict[str, List[List[float]]]] = {}

    if isinstance(raw_filters, dict):
        for size_key, filter_group in raw_filters.items():
            # 딕셔너리.items()를 쓰면 (키, 값) 튜플을 하나씩 꺼내 줌
            # size_key: "size_5_1" / filter_group: {"Cross": [...], "X": [...]}
            n = extract_size_from_key(size_key)
            if n is None or not isinstance(filter_group, dict):
                print(f"✗ {size_key}: 잘못된 필터 키 또는 구조")
                continue

            loaded_labels: Dict[str, List[List[float]]] = {}
            for raw_lbl, matrix in filter_group.items():
                # raw_lbl과 실제 행렬을 꺼내 이름을 정규화하고 모양을 검사한 뒤 합격하면 loaded_labels에 담음
                std_lbl = normalize_label(raw_lbl)
                if std_lbl is None:
                    continue
                ok, msg, _ = validate_matrix(matrix, expected_size=n)
                # 행렬 크기가 맞는지 검사
                if ok:
                    loaded_labels[std_lbl] = matrix
                else:
                    print(f"✗ {size_key} ({raw_lbl}): 검증 실패 - {msg}")

            if "Cross" in loaded_labels and "X" in loaded_labels:
                normalized_filters[n] = loaded_labels
                # Cross와 X가 모두 제대로 있는 세트만 normalized_filters 라는 상자에 담아둠 -> 누락되면 X 표시를 띄우고 건너뜀
                # 임시 상자 안에 "Cross"와 "X"가 모두 들어있으면, 그걸 normalized_filters[N]에 넣어줌
                print(f"✓ {size_key:<8} 필터 로드 완료 (Cross, X)")
            else:
                print(f"✗ {size_key:<8} 필수 필터(Cross, X) 누락")

    print("\n---------------------------------------")
    print(" [2] 패턴 분석 (라벨 정규화 적용)")
    print("---------------------------------------")

    # patterns가 dict인 경우와 list인 경우 모두 대응
    # 외부에서 받아오는 JSON 파일은 딕셔너리({}) 형태 또는 리스트 ([]) 형태일 수 있음. 프로그램이 두 경우를 모두 하나의 형태로 통일하는 작업.
    pattern_items: List[Tuple[str, Any]] = []
    if isinstance(raw_patterns, dict):
        pattern_items = list(raw_patterns.items())
        # 딕셔너리라면 (키, 값) 형태의 튜플 리스트로 변환
    elif isinstance(raw_patterns, list):
        for idx, item in enumerate(raw_patterns):
            case_id = item.get("id") or item.get("name") or f"case_{idx + 1}"
            # 만약 리스트 형태라면 키가 없으므로 데이터 안에 있는 "id"나 "name"을 찾아보고, 그것도 없으면 case_1, case_2라는 임시 이름을 강제로 붙임
            pattern_items.append((case_id, item))

    total_count = 0
    pass_count = 0
    fail_cases: List[Tuple[str, str]] = []
    sample_inputs_by_size: Dict[int, List[List[float]]] = {}

    #raw_patterns가 딕셔너리일 수도 있고 리스트일 수도 있음. 어느 쪽이든 처리할 수 있게 리스트로 모양을 맞춤
    for case_id, item in pattern_items:
        # 문제지의 문제를 하나씩 꺼냄
        # case_id는 문제 번호("size_5_1"), item은 문제 내용 {input: [...], expected: "Cross"} 형태의 딕셔너리
        # [방어막 1] 패턴 항목이 딕셔너리가 아니면 쳐냄
        total_count += 1
        print(f"--- {case_id} ---")

        if not isinstance(item, dict):
            reason = "스키마 오류: 패턴 항목이 객체(dict) 형식이 아님"
            print(f"판정: ERROR | FAIL ({reason})")
            fail_cases.append((case_id, reason))
            continue # 이 문제는 건너뛰어서 채점 코드는 보지 말고 즉시 다음 문제로

        # [방어막 2] 키에서 숫자를 못 뽑아내면 쳐냄
        n = extract_size_from_key(case_id)
        if n is None:
            reason = f"키 규칙 오류: '{case_id}'에서 크기 N을 추출할 수 없음"
            print(f"판정: ERROR | FAIL ({reason})")
            fail_cases.append((case_id, reason))
            continue

        # [방어막 3] 뽑아낸 숫자에 맞는 필터를 아까 normalized_fileters 상자에 안 담아 두면 쳐냄
        if n not in normalized_filters:
            reason = f"필터 누락: size_{n}에 해당하는 정상 필터가 없음"
            print(f"판정: ERROR | FAIL ({reason})")
            fail_cases.append((case_id, reason))
            continue

        # [방어막 4] 정답을 표준 이름으로 못 바꾸면 쳐냄
        matrix = item.get("input")
        ok, msg, _ = validate_matrix(matrix, expected_size=n)
        if not ok:
            reason = f"크기/데이터 불일치 ({msg})"
            print(f"판정: ERROR | FAIL ({reason})")
            fail_cases.append((case_id, reason))
            continue

        # 성능 측정용 샘플 저장
        if n not in sample_inputs_by_size:
            sample_inputs_by_size[n] = matrix
            # 속도 측정을 위해 크기별로 정상적인 문제 행렬 하나를 샘플 보관함에 복사

        raw_expected = item.get("expected")
        expected_label = normalize_label(raw_expected)
        if expected_label is None:
            reason = f"라벨 정규화 불가: expected='{raw_expected}'"
            print(f"판정: ERROR | FAIL ({reason})")
            fail_cases.append((case_id, reason))
            continue

        cross_filter = normalized_filters[n]["Cross"]
        x_filter = normalized_filters[n]["X"]

        #cross_score, x_score 계산 후 decide_winner에 넣음.
        cross_score = mac_2d(matrix, cross_filter)
        x_score = mac_2d(matrix, x_filter)
        # 문제행렬을 Cross 필터와 X 필터에 각각 넣어서 점수를 계산
        verdict = decide_winner(cross_score, x_score, "Cross", "X", "UNDECIDED")
        # 누가 이겼는지 판정 결과를 verdict에 저장
        print(f"Cross 점수: {cross_score}")
        print(f"X 점수: {x_score}")

        if verdict == expected_label: #판정 결과와 파일에 적힌 정답이 같으면 통과
            # 판정 결과와 정답이 같으면 pass_count를 1 증가시키고 PASS 메시지를 출력
            # 다르면 fail_cases에 (문제번호, 이유) 튜플을 추가하고 FAIL 메시지를 출력
            pass_count += 1
            print(f"판정: {verdict} | expected: {expected_label} | PASS")
        else: # 다르면 동점인지, 아예 달라서 틀린 건지
            if verdict == "UNDECIDED":
                reason = f"동점(UNDECIDED) 처리 규칙 (|Cross - X| < {EPSILON}), expected={expected_label}"
            else:
                reason = f"오분류 (판정={verdict}, expected={expected_label})"
            fail_cases.append((case_id, reason))
            print(f"판정: {verdict} | expected: {expected_label} | FAIL ({reason})")

    # 3. 성능 분석 (3x3 포함, 5x5, 13x13, 25x25)
    print("\n---------------------------------------")
    print(f" [3] 성능 분석 (평균/{BENCHMARK_ITERATIONS}회)")
    print("---------------------------------------")
    print(f"{'크기':<10}{'평균 시간(ms)':<16}{'연산 횟수(N²)'}")
    print("-" * 40)

    # [3, 5, 13, 25]: 무조건 속도를 측정하고 싶은 기본 타겟 크기
    # list(normalized_filters.keys()): JSON 파일에서 읽어온 필터들의 크기(예: [5, 13])
    # +: 두 리스트를 하나로 합침. 결과: [3, 5, 13, 25, 5, 13] -> set(): 중복 제거 -> sorted(): 오름차순 정렬
    target_sizes = sorted(set([3, 5, 13, 25] + list(normalized_filters.keys())))
    # 기본 크기 [3, 5, 13, 25]와 JSON에서 읽어온 필터 크기를 합쳐서 중복 제거 후 오름차순 정렬(작은 숫자부터)
    # for 문을 돌며 target_sizes를 하나씩 꺼냄
    # if 부분: 몰래 채집해둔 진짜 샘플과 진짜 필터가 존재하면 그걸 사용
    # else 부분: 3x3이거나 JSON에 없는 크기라면 generate_pattern()으로 패턴과 필터를 생성
    for n in target_sizes:
        if n in normalized_filters and n in sample_inputs_by_size:
            pat = sample_inputs_by_size[n]
            fa = normalized_filters[n]["Cross"]
            fb = normalized_filters[n]["X"]
        else:
            # 3x3 또는 JSON에 없는 크기는 패턴 생성기로 벤치마크 수행
            pat = generate_pattern(n, "Cross")
            fa = generate_pattern(n, "Cross")
            fb = generate_pattern(n, "X")

        avg_ms = measure_mac_time_ms(pat, fa, fb, BENCHMARK_ITERATIONS)
        print(f"{f'{n}×{n}':<10}{avg_ms:<16.4f}{n * n}")

    # 4. 보너스: 2D vs 1D 배열 메모리 접근 최적화 비교 (25x25 기준)
    # 차이가 가장 극명하게 나도록 제일 큰 25x25 크기로 실험
    bench_n = 25
    pat_2d = sample_inputs_by_size.get(bench_n, generate_pattern(bench_n, "Cross"))
    # 25x25 크기의 샘플이 있으면 꺼내 쓰고, 없으면 generate_pattern()으로 새로 만들어서 사용
    fa_2d = normalized_filters.get(bench_n, {}).get("Cross", generate_pattern(bench_n, "Cross"))
    fb_2d = normalized_filters.get(bench_n, {}).get("X", generate_pattern(bench_n, "X"))
    # .get(키, 기본값): 딕셔너리에서 데이터를 꺼내는 가장 안전한 방법. bench_n(25) 샘플이 있으면 꺼내고, 없으면 에러를 뿜는 대신 오른쪽의 generate_pattern()으로 새로 만들어서 사용

    pat_1d = flatten_matrix(pat_2d)
    fa_1d = flatten_matrix(fa_2d)
    fb_1d = flatten_matrix(fb_2d)

    t_2d = measure_mac_time_ms(pat_2d, fa_2d, fb_2d, 100)
    start_1d = time.perf_counter()
    for _ in range(100):
        mac_1d(pat_1d, fa_1d)
        mac_1d(pat_1d, fb_1d)
    t_1d = ((time.perf_counter() - start_1d) * 1000.0) / 100

    print("\n---------------------------------------")
    print(" [보너스] 메모리 접근 최적화 비교 (25×25, 100회 평균)")
    print("---------------------------------------")
    print(f"2차원 중첩 리스트(2D) 평균 시간: {t_2d:.4f} ms")
    print(f"1차원 평탄화 리스트(1D) 평균 시간: {t_1d:.4f} ms")

    # 5. 결과 요약
    print("\n---------------------------------------")
    print(" [4] 결과 요약")
    print("---------------------------------------")
    print(f"총 테스트: {total_count}개")
    print(f"통과: {pass_count}개")
    print(f"실패: {len(fail_cases)}개")

    if fail_cases:
        print("\n실패 케이스:")
        for cid, reason in fail_cases:
            print(f"- {cid}: {reason}")


# ==========================================
# 5. 메인 진입점
# ==========================================
def main() -> None:
    print("=== Mini NPU Simulator ===")
    print("[모드 선택]")
    print("1. 사용자 입력 (3x3)")
    print("2. data.json 분석")

    while True:
        choice = input("선택: ").strip()
        if choice == "1":
            run_mode_user_input()
            break
        elif choice == "2":
            run_mode_json_analysis("data.json")
            break
        else:
            print("잘못된 선택입니다. 1 또는 2를 입력하세요.")


if __name__ == "__main__":
    main()
# 다른 파이썬 파일에서 import로 가져다 쓰고 싶을 때, 이 파일을 import 한 게 아니라 터미널에서 직접 실행했을 때만 main()을 호출하도록 하는 장치