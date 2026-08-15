import streamlit as st
import re

st.set_page_config(page_title="서·논술형 답안 자동 채점 시스템", layout="wide")

# ==========================================
# 1. 채점 기준 및 로직 데이터베이스
# ==========================================

# 설명 방법별 표지어/구조 키워드 및 모범 예시 정의
METHOD_RULES = {
    "세트 1": {
        "정의": {
            "patterns": [r"이란", r"말한다", r"부른다", r"뜻한다"],
            "example": "사회적 억제란 어렵고 복잡한 과제를 할 때 타인이 있으면 효율이 떨어지는 현상을 말한다."
        },
        "예시": {
            "patterns": [r"예를 들어", r"예로는", r"등이 있다", r"와 같은"],
            "example": "예를 들어 평소 친숙하고 좋아하는 과목은 공부 모임을 만들어 함께 학습하는 것이 좋다."
        },
        "인과": {
            "patterns": [r"때문에", r"하므로", r"해서", r"따라서", r"그 결과"],
            "example": "어렵고 복잡한 과제는 충분히 연습하며 익숙해져야 하므로 혼자 집중하는 시간을 가져야 한다."
        },
        "대조": {
            "patterns": [r"반면", r"달리", r"차이점", r"그렇지 않고", r"반대로"],
            "example": "쉬운 과제는 함께할 때 효율적인 반면, 지나치게 어려운 과제는 혼자 집중할 때 효율적이다."
        },
        "구분": {
            "patterns": [r"나뉜다", r"구분된다", r"분류된다", r"나눌 수 있다"],
            "example": "학습 과제는 특성에 따라 쉬운 과제와 도전이 필요한 어려운 과제로 구분할 수 있다."
        }
    },
    "세트 2": {
        "정의": {
            "patterns": [r"이란", r"말한다", r"부른다", r"뜻한다"],
            "example": "정전기란 전하가 정지 상태로 있어 그 분포가 시간적으로 변화하지 않는 전기를 말한다."
        },
        "대조": {
            "patterns": [r"달리", r"반면", r"차이", r"다르게"],
            "example": "실생활 전기는 전하가 이동하여 위험하지만, 정전기는 전하가 머물러 있어 위험하지 않다."
        },
        "인과": {
            "patterns": [r"때문에", r"하므로", r"따라서", r"그 결과"],
            "example": "정전기는 전압이 높지만 전하가 이동하지 않고 머물러 있기 때문에 인체에 위험하지 않다."
        },
        "분석": {
            "patterns": [r"이루어져", r"요소", r"구성", r"부분"],
            "example": "정전기는 '조용하다'는 뜻의 한자 '정'과 '전기'라는 요소로 이루어져 있다."
        }
    },
    "세트 3": {
        "예시": {
            "patterns": [r"대표적", r"예를 들어", r"작품이 있다", r"사례로"],
            "example": "대표적인 예로 인공 지능이 1만 5,000점의 초상화를 토대로 그린 「에드몽 드 벨라미」가 있다."
        },
        "대조": {
            "patterns": [r"반면", r"달리", r"차이", r"하지만"],
            "example": "인간의 예술은 감정과 철학이 담겨 있는 반면, 인공 지능의 그림은 고유한 감정과 철학이 없다."
        },
        "인과": {
            "patterns": [r"때문에", r"하므로", r"따라서", r"그 결과"],
            "example": "인공 지능은 고유한 감정과 독자적 철학이 없기 때문에 진정한 예술로 보기는 어렵다."
        }
    }
}

# ==========================================
# 2. 문항별 채점 로직 함수
# ==========================================

def grade_set1(q1_a, q1_b, q1_c, q2_m1, q2_t1, q2_m2, q2_t2, q3_v, q3_ve, q3_a, q3_ae):
    results = {}
    
    # --- [서·논술형 1] ---
    # ㉠ 검증 (쉬운 과제 / 적은 노력 / 친숙)
    c1 = any(k in q1_a for k in ["쉬운", "노력", "부담", "낮은", "친숙", "좋아하"])
    results['1번-㉠'] = {"통과": c1, "피드백": "통과" if c1 else "오답: '쉬운 취미', '적은 노력의 과제', '친숙한 과목' 등 난이도/노력 관련 특성이 누락되었습니다."}
    
    # ㉡ 검증 (혼자 + 차분/집중/익숙/연습)
    has_alone = "혼자" in q1_b or "스스로" in q1_b or "개인" in q1_b
    has_focus = any(k in q1_b for k in ["집중", "차분", "연습", "익숙", "몰입"])
    c2 = has_alone and has_focus
    misconception_1b = "함께" in q1_b or "모임" in q1_b
    if misconception_1b:
        results['1번-㉡'] = {"통과": False, "피드백": "오개념 오류: 어려운 과제는 모임이 아닌 '혼자 차분히 집중'해야 합니다."}
    else:
        results['1번-㉡'] = {"통과": c2, "피드백": "통과" if c2 else "오답: '혼자'와 '차분히 집중/연습'이라는 핵심 환경 요소가 모두 포함되어야 합니다."}
        
    # ㉢ 검증 (사회적 억제 - 엄격)
    c3 = "사회적 억제" in q1_c.replace(" ", "")
    results['1번-㉢'] = {"통과": c3, "피드백": "통과" if c3 else "오답: 정확한 학술 용어인 '사회적 억제'를 기재해야 합니다."}

    # --- [서·논술형 2] ---
    # 중복 검사
    m1_clean = q2_m1.replace("와 ", "").replace("과 ", "").strip()
    m2_clean = q2_m2.replace("와 ", "").replace("과 ", "").strip()
    
    if m1_clean == m2_clean:
        results['2번 문항'] = {"통과": False, "피드백": f"오답: 서로 다른 2가지 방법을 써야 합니다. (중복 사용: {q2_m1})"}
    else:
        # 문장 1 검증
        rules = METHOD_RULES["세트 1"]
        m1_matched = any(p in q2_t1 for p in rules.get(q2_m1, {}).get("patterns", []))
        m2_matched = any(p in q2_t2 for p in rules.get(q2_m2, {}).get("patterns", []))
        
        # 지문 내용 키워드 확인
        content1_ok = any(k in q2_t1 for k in ["쉬운", "어려운", "과제", "혼자", "함께", "도서관", "모임", "집중", "효율"])
        content2_ok = any(k in q2_t2 for k in ["쉬운", "어려운", "과제", "혼자", "함께", "도서관", "모임", "집중", "효율"])
        
        if not m1_matched:
            fb = f"(1)번 문장에 '{q2_m1}'의 서술 방식/표지어가 명확히 드러나지 않습니다."
        elif not m2_matched:
            fb = f"(2)번 문장에 '{q2_m2}'의 서술 방식/표지어가 명확히 드러나지 않습니다."
        elif not (content1_ok and content2_ok):
            fb = "오답: 본문 내용 키워드를 활용하여 문장을 구성해야 합니다."
        else:
            fb = "통과: 서로 다른 2가지 설명 방법의 특성과 본문 내용이 모두 올바르게 적용되었습니다."
            
        results['2번 문항'] = {"통과": (m1_matched and m2_matched and content1_ok and content2_ok), "피드백": fb}

    # --- [서·논술형 3] ---
    # 시각 요소 Ⓐ (혼자, 독립 공간, 집중 연출)
    v_ok = any(k in q3_v for k in ["혼자", "1인", "방", "개인", "책상", "클로즈업", "단독"])
    v_err = any(k in q3_v for k in ["친구", "도서관 모임", "여럿", "대화", "미소"])
    
    # 시각 효과 (본문 근거: 혼자 집중, 연습, 효율 상승)
    ve_ok = any(k in q3_ve for k in ["혼자", "차분", "집중", "익숙", "연습", "효율"]) and any(k in q3_ve for k in ["어려운", "도전", "복잡"])
    
    if v_err:
        results['3번-시각'] = {"통과": False, "피드백": "오개념 오류: [장면 2]는 어려운 과제 상황이므로 여럿이 모인 장면이 아닌 '혼자 집중하는 장면'이어야 합니다."}
    elif not v_ok:
        results['3번-시각'] = {"통과": False, "피드백": "오답: 시각 요소에 '혼자/독립된 공간/집중하는 모습' 연출 계획이 부족합니다."}
    elif not ve_ok:
        results['3번-시각'] = {"통과": False, "피드백": "오답: 연출 효과에 '어려운 과제일수록 혼자 집중해야 한다'는 본문 근거가 명시되지 않았습니다."}
    else:
        results['3번-시각'] = {"통과": True, "피드백": "통과"}

    # 청각 요소 Ⓑ (차분, 정적, 시계, 필기음)
    a_ok = any(k in q3_a for k in ["잔잔", "차분", "정적", "초침", "연필", "필기", "숨소리", "조용"])
    a_err = any(k in q3_a for k in ["경쾌", "신나는", "빠른", "발소리", "웃음소리"])
    
    # 청각 효과 (본문 근거: 방해 차단, 몰입, 차분한 환경)
    ae_ok = any(k in q3_ae for k in ["차분", "집중", "몰입", "방해", "정적", "연습", "익숙"])
    
    if a_err:
        results['3번-청각'] = {"통과": False, "피드백": "오개념 오류: [장면 2]는 고요한 집중이 필요한 상황이므로 경쾌한 소리는 부적절합니다."}
    elif not a_ok:
        results['3번-청각'] = {"통과": False, "피드백": "오답: 청각 요소에 '차분하고 정적인 음향' 연출 계획이 부족합니다."}
    elif not ae_ok:
        results['3번-청각'] = {"통과": False, "피드백": "오답: 연출 효과에 '차분한 환경 조성을 통한 몰입/집중'이라는 본문 근거가 부족합니다."}
    else:
        results['3번-청각'] = {"통과": True, "피드백": "통과"}

    return results

def grade_set2(q1_a, q1_b, q1_c, q2_m1, q2_t1, q2_m2, q2_t2, q3_v, q3_ve, q3_a, q3_ae):
    results = {}
    # --- [서·논술형 1] ---
    c1 = "고여" in q1_a and ("높은" in q1_a or "산" in q1_a or "머물" in q1_a)
    results['1번-㉠'] = {"통과": c1, "피드백": "통과" if c1 else "오답: '높은 곳에 고여 있는 물'의 핵심 속성(높은 곳 + 고인 물)이 들어가야 합니다."}
    
    c2 = any(k in q1_b for k in ["머물", "정지", "움직이지", "이동하지 않", "흐르지 않"])
    if "이동함" in q1_b or "흐름" in q1_b:
        results['1번-㉡'] = {"통과": False, "피드백": "오개념 오류: 정전기는 전하가 이동하지 않고 머물러 있습니다."}
    else:
        results['1번-㉡'] = {"통과": c2, "피드백": "통과" if c2 else "오답: '전하가 머물러 있음/정지 상태'의 의미가 포함되어야 합니다."}
        
    c3 = any(k in q1_c for k in ["위험하지 않", "위험 없음", "피해 없음", "안전"])
    if "위험함" in q1_c or "감전" in q1_c:
        results['1번-㉢'] = {"통과": False, "피드백": "오개념 오류: 정전기는 전압은 높지만 전하가 흐르지 않아 위험하지 않습니다."}
    else:
        results['1번-㉢'] = {"통과": c3, "피드백": "통과" if c3 else "오답: '위험하지 않음/피해가 없음'이 드러나야 합니다."}

    # --- [서·논술형 2] ---
    m1_clean = q2_m1.replace("와 ", "").replace("과 ", "").strip()
    m2_clean = q2_m2.replace("와 ", "").replace("과 ", "").strip()
    
    if m1_clean == m2_clean:
        results['2번 문항'] = {"통과": False, "피드백": f"오답: 서로 다른 2가지 방법을 써야 합니다. (중복: {q2_m1})"}
    else:
        rules = METHOD_RULES["세트 2"]
        m1_matched = any(p in q2_t1 for p in rules.get(q2_m1, {}).get("patterns", []))
        m2_matched = any(p in q2_t2 for p in rules.get(q2_m2, {}).get("patterns", []))
        c_ok = any(k in q2_t1 + q2_t2 for k in ["정전기", "전하", "전압", "머물", "전기", "위험"])
        
        if not m1_matched:
            fb = f"(1)번 문장에 '{q2_m1}'의 서술 방식/표지어가 부족합니다."
        elif not m2_matched:
            fb = f"(2)번 문장에 '{q2_m2}'의 서술 방식/표지어가 부족합니다."
        elif not c_ok:
            fb = "오답: 본문의 정전기 관련 과학적 특성 내용이 누락되었습니다."
        else:
            fb = "통과: 조건에 부합하는 설명 방법과 본문 내용이 조화롭게 서술되었습니다."
        results['2번 문항'] = {"통과": (m1_matched and m2_matched and c_ok), "피드백": fb}

    # --- [서·논술형 3] ---
    v_ok = any(k in q3_v for k in ["높은", "절벽", "산", "호수", "웅덩이", "고여", "멈춘", "정적"])
    ve_ok = any(k in q3_ve for k in ["전압", "높은 곳"]) and any(k in q3_ve for k in ["머물", "정지", "흐르지 않", "위험하지 않", "피해"])
    
    results['3번-시각'] = {"통과": (v_ok and ve_ok), "피드백": "통과" if (v_ok and ve_ok) else "오답: 시각 요소(높은 곳/고인 물)와 본문 근거(높은 전압/흐르지 않아 위험 없음) 연결이 미흡합니다."}
    
    a_ok = any(k in q3_a for k in ["고요", "정적", "소리 없는", "잠잠", "무음", "잔잔"])
    ae_ok = any(k in q3_ae for k in ["흐르지 않", "머물", "정지", "움직이지 않", "피해 없음", "위험하지 않"])
    
    results['3번-청각'] = {"통과": (a_ok and ae_ok), "피드백": "통과" if (a_ok and ae_ok) else "오답: 청각 요소(고요함/무음)와 본문 근거(전하가 이동하지 않아 안전함) 연결이 부족합니다."}

    return results

def grade_set3(q1_a, q1_b, q1_c, q2_m1, q2_t1, q2_m2, q2_t2, q3_v, q3_ve, q3_a, q3_ae):
    results = {}
    # --- [서·논술형 1] ---
    c1 = "로봇" in q1_a and any(k in q1_a for k in ["피겨", "스케이팅", "실수 없이", "완벽"])
    results['1번-㉠'] = {"통과": c1, "피드백": "통과" if c1 else "오답: '실수 없이 완벽하지만 울림이 없는 로봇의 피겨 스케이팅' 비유가 들어가야 합니다."}
    
    has_reason = any(k in q1_b for k in ["감정", "철학", "이야기", "경험", "관점"])
    has_verdict = any(k in q1_b for k in ["어렵다", "아니다", "볼 수 없다", "예술이 아님"])
    c2 = has_reason and has_verdict
    results['1번-㉡'] = {"통과": c2, "피드백": "통과" if c2 else "오답: '감정/독자적 철학 부재'라는 [근거]와 '예술로 보기 어렵다'는 [결론]이 함께 서술되어야 합니다."}
    
    c3 = any(k in q1_c for k in ["변화", "확장", "상징적", "의미", "새로운"])
    if "가치 없음" in q1_c or "쓰레기" in q1_c:
        results['1번-㉢'] = {"통과": False, "피드백": "오개념 오류: 본문에서는 AI 그림이 미술계 변화 및 예술 범주 확장의 상징적 가치가 있다고 인정했습니다."}
    else:
        results['1번-㉢'] = {"통과": c3, "피드백": "통과" if c3 else "오답: '미술계 변화 / 예술 범주 확장 / 상징적 가치' 중 하나 이상의 가치가 기술되어야 합니다."}

    # --- [서·논술형 2] ---
    m1_clean = q2_m1.replace("와 ", "").replace("과 ", "").strip()
    m2_clean = q2_m2.replace("와 ", "").replace("과 ", "").strip()
    
    if m1_clean == m2_clean:
        results['2번 문항'] = {"통과": False, "피드백": f"오답: 서로 다른 2가지 방법을 써야 합니다. (중복: {q2_m1})"}
    else:
        rules = METHOD_RULES["세트 3"]
        m1_matched = any(p in q2_t1 for p in rules.get(q2_m1, {}).get("patterns", []))
        m2_matched = any(p in q2_t2 for p in rules.get(q2_m2, {}).get("patterns", []))
        c_ok = any(k in q2_t1 + q2_t2 for k in ["인공 지능", "AI", "벨라미", "감정", "철학", "예술", "작품"])
        
        if not m1_matched:
            fb = f"(1)번 문장에 '{q2_m1}'의 서술 특성이 충분하지 않습니다."
        elif not m2_matched:
            fb = f"(2)번 문장에 '{q2_m2}'의 서술 특성이 충분하지 않습니다."
        elif not c_ok:
            fb = "오답: 본문의 AI 그림/예술 관련 핵심 내용이 부족합니다."
        else:
            fb = "통과: 본문 핵심 내용과 선택한 설명 방법의 특성이 잘 드러났습니다."
        results['2번 문항'] = {"통과": (m1_matched and m2_matched and c_ok), "피드백": fb}

    # --- [서·논술형 3] ---
    v_ok = any(k in q3_v for k in ["선수", "인간", "땀", "열정", "표정", "눈물", "클로즈업", "화가", "작가"])
    ve_ok = any(k in q3_ve for k in ["노력", "열정", "삶", "경험", "감정", "마음", "울림", "감동"])
    results['3번-시각'] = {"통과": (v_ok and ve_ok), "피드백": "통과" if (v_ok and ve_ok) else "오답: 시각 요소(선수의 열정/땀방울)와 본문 근거(인간의 감정과 경험이 감동을 줌) 연결이 미흡합니다."}
    
    a_ok = any(k in q3_a for k in ["숨소리", "박수", "환호", "오케스트라", "감동적", "웅장한", "따뜻한"])
    ae_ok = any(k in q3_ae for k in ["감정", "울림", "공감", "감동", "전달", "인간"])
    results['3번-청각'] = {"통과": (a_ok and ae_ok), "피드백": "통과" if (a_ok and ae_ok) else "오답: 청각 요소(숨소리/환호/감동 선율)와 본문 근거(인간의 감정 공유 및 울림) 연결이 미흡합니다."}

    return results

# ==========================================
# 3. Streamlit 화면 UI 구성
# ==========================================

st.title("📝 서·논술형 모의고사 자동 채점 및 피드백 시스템")
st.caption("2022 개정 교육과정 국어과 성취기준 [9국03-01], [9국06-03] 기반 정밀 채점")

selected_set = st.sidebar.selectbox("📂 문항 세트 선택", ["세트 1 (사회적 촉진/억제)", "세트 2 (정전기의 특성)", "세트 3 (AI와 예술)"])

st.markdown("---")

if "세트 1" in selected_set:
    st.subheader("【세트 1】 사회적 촉진과 사회적 억제 (학습 전략)")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 1. 표 요약 답안 입력")
        q1_a = st.text_input("㉠ 과제의 특성:", placeholder="예: 비교적 쉬운 취미나 큰 노력이 들지 않는 과제")
        q1_b = st.text_input("㉡ 효율적인 환경 및 방법:", placeholder="예: 충분히 연습하며 익숙해질 때까지 혼자 집중함")
        q1_c = st.text_input("㉢ 관련된 심리 현상:", placeholder="예: 사회적 억제")
        
        st.markdown("#### 2. 설명 방법 활용 문장 작성")
        m_opts = ["정의", "예시", "인과", "대조", "구분"]
        c2_1, c2_2 = st.columns([1, 3])
        with c2_1:
            q2_m1 = st.selectbox("(1) 선택 방법", m_opts, index=3)
        with c2_2:
            q2_t1 = st.text_input("(1) 작성 문장", placeholder="예: 쉬운 과제는 함께할 때 효율적인 반면, 복잡한 과제는 혼자 집중해야 한다.")
            
        c2_3, c2_4 = st.columns([1, 3])
        with c2_3:
            q2_m2 = st.selectbox("(2) 선택 방법", m_opts, index=1)
        with c2_4:
            q2_t2 = st.text_input("(2) 작성 문장", placeholder="예: 예를 들어 평소 친숙하고 좋아하는 과목은 공부 모임을 만들어 함께 학습한다.")

    with col2:
        st.markdown("#### 3. 복합양식성 영상 기획안 ([장면 2] 어려운 과제)")
        q3_v = st.text_area("시각 요소(Ⓐ) 연출 계획:", placeholder="예: 조용한 방 안에서 학생 한 명이 책상에 앉아 과제에 몰입하는 모습을 클로즈업한다.")
        q3_ve = st.text_area("시각 요소(Ⓐ) 연출 효과 (본문 근거 필수):", placeholder="예: 어려운 과제는 외부 방해 없이 혼자 차분히 집중해야 익숙해지고 효율이 오른다는 점을 보여준다.")
        q3_a = st.text_area("청각 요소(Ⓑ) 연출 계획:", placeholder="예: 경쾌한 음악을 끄고 잔잔한 배경음과 함께 사각거리는 연필 소리를 들려준다.")
        q3_ae = st.text_area("청각 요소(Ⓑ) 연출 효과 (본문 근거 필수):", placeholder="예: 정적인 분위기를 조성하여 복잡한 과제를 해결할 때 필요한 집중과 연습의 중요성을 느끼게 한다.")

    if st.button("🚀 세트 1 답안 채점하기", type="primary"):
        res = grade_set1(q1_a, q1_b, q1_c, q2_m1, q2_t1, q2_m2, q2_t2, q3_v, q3_ve, q3_a, q3_ae)
        st.markdown("### 📊 채점 결과 리포트")
        for k, v in res.items():
            if v["통과"]:
                st.success(f"**[{k}] 통과(정답)** - {v['피드백']}")
            else:
                st.error(f"**[{k}] 감점/오답** - {v['피드백']}")

elif "세트 2" in selected_set:
    st.subheader("【세트 2】 정전기의 과학적 특성")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 1. 표 요약 답안 입력")
        q1_a = st.text_input("㉠ 정전기 비유:", placeholder="예: 높은 곳에 고여 있는 물")
        q1_b = st.text_input("㉡ 전하의 상태:", placeholder="예: 전하가 이동하지 않고 머물러 있음")
        q1_c = st.text_input("㉢ 위험성:", placeholder="예: 위험하지 않음")
        
        st.markdown("#### 2. 설명 방법 활용 문장 작성")
        m_opts = ["정의", "대조", "인과", "분석"]
        c2_1, c2_2 = st.columns([1, 3])
        with c2_1:
            q2_m1 = st.selectbox("(1) 선택 방법", m_opts, index=0)
        with c2_2:
            q2_t1 = st.text_input("(1) 작성 문장", placeholder="예: 정전기란 전하가 정지 상태로 머물러 있는 전기를 말한다.")
        c2_3, c2_4 = st.columns([1, 3])
        with c2_3:
            q2_m2 = st.selectbox("(2) 선택 방법", m_opts, index=1)
        with c2_4:
            q2_t2 = st.text_input("(2) 작성 문장", placeholder="예: 실생활 전기는 전하가 이동하지만 정전기는 머물러 있어 위험하지 않다.")

    with col2:
        st.markdown("#### 3. 영상 기획안 ([장면 2] 정전기 - 고인 물)")
        q3_v = st.text_area("시각 요소(Ⓐ) 연출 계획:", placeholder="예: 높은 산꼭대기에 고여 있는 잔잔한 호수 그래픽을 보여준다.")
        q3_ve = st.text_area("시각 요소(Ⓐ) 연출 효과:", placeholder="예: 전압은 높지만 전하가 머물러 있어 위험하지 않다는 비유를 직관적으로 전달한다.")
        q3_a = st.text_area("청각 요소(Ⓑ) 연출 계획:", placeholder="예: 거센 물소리를 없애고 고요하고 정적인 무음 상태를 유지한다.")
        q3_ae = st.text_area("청각 요소(Ⓑ) 연출 효과:", placeholder="예: 전하가 이동하지 않아 아무런 피해가 발생하지 않는 정적인 특성을 청각적으로 체감시킨다.")

    if st.button("🚀 세트 2 답안 채점하기", type="primary"):
        res = grade_set2(q1_a, q1_b, q1_c, q2_m1, q2_t1, q2_m2, q2_t2, q3_v, q3_ve, q3_a, q3_ae)
        st.markdown("### 📊 채점 결과 리포트")
        for k, v in res.items():
            if v["통과"]:
                st.success(f"**[{k}] 통과(정답)** - {v['피드백']}")
            else:
                st.error(f"**[{k}] 감점/오답** - {v['피드백']}")

elif "세트 3" in selected_set:
    st.subheader("【세트 3】 생성형 AI 그림과 진정한 예술")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 1. 표 요약 답안 입력")
        q1_a = st.text_input("㉠ 올림픽 경기 비유:", placeholder="예: 로봇의 완벽한 피겨 스케이팅")
        q1_b = st.text_input("㉡ 예술 인정 여부 및 근거:", placeholder="예: 독자적 감정과 철학이 없으므로 예술로 보기 어렵다.")
        q1_c = st.text_input("㉢ 예술로서의 가치:", placeholder="예: 미술계에 변화를 주고 예술 범주를 확장하는 상징적 가치가 있다.")
        
        st.markdown("#### 2. 설명 방법 활용 문장 작성")
        m_opts = ["예시", "대조", "인과"]
        c2_1, c2_2 = st.columns([1, 3])
        with c2_1:
            q2_m1 = st.selectbox("(1) 선택 방법", m_opts, index=0)
        with c2_2:
            q2_t1 = st.text_input("(1) 작성 문장", placeholder="예: 대표적인 예로 인공 지능이 초상화 데이터를 학습해 그린 「에드몽 드 벨라미」가 있다.")
        c2_3, c2_4 = st.columns([1, 3])
        with c2_3:
            q2_m2 = st.selectbox("(2) 선택 방법", m_opts, index=1)
        with c2_4:
            q2_t2 = st.text_input("(2) 작성 문장", placeholder="예: 인간의 예술은 감정이 담긴 반면, AI의 그림은 고유한 철학과 감정이 없다.")

    with col2:
        st.markdown("#### 3. 영상 기획안 ([장면 2] 진정한 예술)")
        q3_v = st.text_area("시각 요소(Ⓐ) 연출 계획:", placeholder="예: 인간 선수가 땀 흘리며 열정적으로 연기하고 감격하는 표정을 클로즈업한다.")
        q3_ve = st.text_area("시각 요소(Ⓐ) 연출 효과:", placeholder="예: 작가의 삶의 경험과 열정이 담긴 작품만이 관객에게 감동을 준다는 점을 부각한다.")
        q3_a = st.text_area("청각 요소(Ⓑ) 연출 계획:", placeholder="예: 거친 숨소리와 함께 웅장한 오케스트라 음악과 관객의 환호성을 들려준다.")
        q3_ae = st.text_area("청각 요소(Ⓑ) 연출 효과:", placeholder="예: 기계 기술과 달리 인간의 열정과 감정만이 사람의 마음을 울릴 수 있음을 체감하게 한다.")

    if st.button("🚀 세트 3 답안 채점하기", type="primary"):
        res = grade_set3(q1_a, q1_b, q1_c, q2_m1, q2_t1, q2_m2, q2_t2, q3_v, q3_ve, q3_a, q3_ae)
        st.markdown("### 📊 채점 결과 리포트")
        for k, v in res.items():
            if v["통과"]:
                st.success(f"**[{k}] 통과(정답)** - {v['피드백']}")
            else:
                st.error(f"**[{k}] 감점/오답** - {v['피드백']}")

# ==========================================
# 4. 하단 설명 방법별 모범 답안 가이드 (아코디언)
# ==========================================
st.markdown("---")
with st.expander("💡 [선생님/학생 참고용] 설명 방법별 선택지 모범 답안 전체 보기"):
    st.markdown("""
    **[세트 1] 사회적 촉진/억제**
    * **정의:** 사회적 억제란 어렵고 복잡한 과제를 할 때 타인이 있으면 효율이 떨어지는 현상을 말한다.
    * **예시:** 예를 들어 평소 친숙하고 좋아하는 과목은 공부 모임을 만들어 함께 학습하는 것이 좋다.
    * **인과:** 어렵고 복잡한 과제는 충분히 연습하며 익숙해져야 하므로 혼자 집중하는 시간을 가져야 한다.
    * **대조:** 쉬운 과제는 함께할 때 효율적인 반면, 지나치게 어려운 과제는 혼자 집중할 때 효율적이다.
    * **구분:** 학습 과제는 특성에 따라 쉬운 과제와 도전이 필요한 어려운 과제로 구분할 수 있다.

    **[세트 2] 정전기의 특성**
    * **정의:** 정전기란 전하가 정지 상태로 있어 그 분포가 시간적으로 변화하지 않는 전기를 말한다.
    * **대조:** 실생활 전기는 전하가 이동하여 위험하지만, 정전기는 전하가 머물러 있어 위험하지 않다.
    * **인과:** 정전기는 전압이 높지만 전하가 이동하지 않고 머물러 있기 때문에 인체에 위험하지 않다.
    * **분석:** 정전기는 '조용하다'는 뜻의 한자 '정'과 '전기'라는 요소로 이루어져 있다.

    **[세트 3] AI와 예술**
    * **예시:** 대표적인 예로 인공 지능이 1만 5,000점의 초상화를 토대로 그린 「에드몽 드 벨라미」가 있다.
    * **대조:** 인간의 예술은 감정과 철학이 담겨 있는 반면, 인공 지능의 그림은 고유한 감정과 철학이 없다.
    * **인과:** 인공 지능은 고유한 감정과 독자적 철학이 없기 때문에 진정한 예술로 보기는 어렵다.
    """)