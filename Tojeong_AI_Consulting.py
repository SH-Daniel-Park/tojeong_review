
###########################################
# 사전 실행 
# pip install streamlit google-generativeai
# pip install korean_lunar_calendar requests
###########################################
# 실행
# streamlit run Tojeong_AI_Consulting.py
###########################################
# Google Gemini API Key
# AIzaSyDcWqZ29ct8w7sASlNAKBiTTPi3WCfkdfI
###########################################
import streamlit as st
import requests
import json
from datetime import datetime, timedelta

# [필수 라이브러리 체크]
try:
    from korean_lunar_calendar import KoreanLunarCalendar
except ImportError:
    st.error("🚨 `korean_lunar_calendar` 라이브러리가 없습니다.")
    st.info("터미널에 `pip install korean_lunar_calendar requests` 를 입력해서 설치해주세요.")
    st.stop()

# =============================================================================
# [설정]
# =============================================================================
st.set_page_config(page_title="AI 토정비결 인생 컨설팅", page_icon="🔮", layout="wide")
st.markdown("""<style>.main-header {font-size: 2rem; font-weight: bold; color: #2c3e50;}</style>""", unsafe_allow_html=True)

# =============================================================================
# [핵심 로직 1] 날짜 변환 (양력↔음력 쌍방향)
# =============================================================================
def find_solar_from_lunar(l_year, l_month, l_day, is_yoon):
    """
    [역변환 로직] 음력 날짜를 입력받아 해당하는 양력 날짜를 찾아냅니다.
    (해당 연도의 1월 1일부터 하루씩 대조하여 찾음)
    """
    calendar = KoreanLunarCalendar()
    # 검색 범위: 음력 연도와 같은 해의 양력 1월 1일 ~ 다음 해 2월까지 (넉넉하게)
    try:
        current_date = datetime(l_year, 1, 1)
        end_date = datetime(l_year + 1, 3, 1)
        
        while current_date < end_date:
            calendar.setSolarDate(current_date.year, current_date.month, current_date.day)
            if (calendar.lunarYear == l_year and 
                calendar.lunarMonth == l_month and 
                calendar.lunarDay == l_day and 
                calendar.isIntercalation == is_yoon):
                return current_date.year, current_date.month, current_date.day
            current_date += timedelta(days=1)
    except:
        return None # 날짜 오류 (존재하지 않는 음력 날짜 등)
    return None

def process_date_inputs(cal_type, year, month, day, is_yoon_input=False):
    """
    사용자가 양력이든 음력이든 무엇을 입력하든, 
    최종적으로 '양력'과 '음력' 두 가지 날짜를 모두 반환합니다.
    """
    calendar = KoreanLunarCalendar()
    
    # 1. 사용자가 [양력]을 입력했을 때
    if cal_type == "양력":
        s_year, s_month, s_day = year, month, day
        # 음력으로 변환
        calendar.setSolarDate(s_year, s_month, s_day)
        l_year = calendar.lunarYear
        l_month = calendar.lunarMonth
        l_day = calendar.lunarDay
        is_yoon = calendar.isIntercalation
        
    # 2. 사용자가 [음력]을 입력했을 때
    else:
        l_year, l_month, l_day = year, month, day
        is_yoon = is_yoon_input
        # 양력으로 역변환 (찾기)
        solar_result = find_solar_from_lunar(l_year, l_month, l_day, is_yoon)
        if solar_result:
            s_year, s_month, s_day = solar_result
        else:
            # 존재하지 않는 음력 날짜일 경우 (예: 윤달이 아닌데 윤달 체크 등)
            s_year, s_month, s_day = 0, 0, 0 # 오류 표시용

    return s_year, s_month, s_day, l_year, l_month, l_day, is_yoon

def calculate_authentic_gwae(birth_year, lunar_month, lunar_day):
    """[자동 산출] 2026년(병오년) 기준 정통 공식"""
    current_year = 2026
    age = current_year - birth_year + 1
    tae_se_su = 7 # 말띠 해 태세수
    
    upper = (age + tae_se_su) % 8
    if upper == 0: upper = 8
    
    middle = (lunar_month + lunar_day) % 6
    if middle == 0: middle = 6
    
    lower = (lunar_day + tae_se_su) % 3
    if lower == 0: lower = 3
    
    return f"{upper}-{middle}-{lower}", age

# =============================================================================
# [핵심 로직 2] API 통신
# =============================================================================
def get_my_models(api_key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            models = []
            if 'models' in data:
                for m in data['models']:
                    if 'generateContent' in m.get('supportedGenerationMethods', []):
                        models.append(m['name']) 
            return models, None
        return [], f"오류 {response.status_code}"
    except Exception as e:
        return [], str(e)

def generate_forecast(api_key, model_name, prompt):
    if not model_name.startswith("models/"): model_name = f"models/{model_name}"
    url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:generateContent?key={api_key}"
    headers = {'Content-Type': 'application/json'}
    data = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        response = requests.post(url, headers=headers, data=json.dumps(data))
        if response.status_code == 200:
            return response.json()['candidates'][0]['content']['parts'][0]['text']
        else:
            raise Exception(f"오류 ({response.status_code}): {response.text}")
    except Exception as e:
        raise e

# =============================================================================
# [화면 구성]
# =============================================================================
st.markdown("<div class='main-header'>🔮 2026년 AI 토정비결 (양음력 완벽 변환)</div>", unsafe_allow_html=True)

with st.sidebar:
    st.header("🔑 1. API Key 설정")
    user_api_key = st.text_input("Google API Key", type="password")
    
    if user_api_key:
        if st.button("🔍 모델 찾기"):
            try: import requests
            except: st.error("requests 설치 필요"); st.stop()
            models, err = get_my_models(user_api_key)
            if models:
                st.success(f"✅ 성공 ({len(models)}개)")
                st.session_state['my_models'] = models
            else:
                st.error(f"❌ 실패: {err}")

    selected_model = None
    if 'my_models' in st.session_state and st.session_state['my_models']:
        st.markdown("---")
        st.header("🤖 2. 모델 선택")
        idx = 0
        for i, m in enumerate(st.session_state['my_models']):
            if "gemini-1.5-flash" in m and "latest" not in m: idx = i; break
        selected_model = st.selectbox("분석 모델", st.session_state['my_models'], index=idx)

    st.markdown("---")
    st.subheader("3. 생년월일 입력")
    cal_type = st.radio("입력 기준", ["양력", "음력"], index=0, horizontal=True)
    
    curr_year = datetime.now().year
    years = list(range(1940, curr_year + 1))
    b_year = st.selectbox("연도", years, index=years.index(1960) if 1960 in years else 0)
    b_month = st.selectbox("월", list(range(1, 13)))
    b_day = st.selectbox("일", list(range(1, 32)))
    
    is_yoon_input = False
    if cal_type == "음력":
        is_yoon_input = st.checkbox("윤달(Leap Month) 입니까?")

    st.markdown("---")
    st.subheader("4. 괘 산출 방식")
    gwae_input_mode = st.radio("방식 선택", ["자동 계산 (추천)", "직접 입력 (내 괘 사용)"], index=0)
    
    user_gwae_str = None
    if gwae_input_mode == "직접 입력 (내 괘 사용)":
        st.info("알고 계신 괘 숫자를 입력하세요.")
        col_u, col_m, col_l = st.columns(3)
        with col_u: u_val = st.number_input("상(1~8)", 1, 8, 4)
        with col_m: m_val = st.number_input("중(1~6)", 1, 6, 3)
        with col_l: l_val = st.number_input("하(1~3)", 1, 3, 2)
        user_gwae_str = f"{u_val}-{m_val}-{l_val}"

# 메인 화면 로직
# 1. 날짜 양방향 변환 및 처리
s_year, s_month, s_day, l_year, l_month, l_day, is_yoon = process_date_inputs(cal_type, b_year, b_month, b_day, is_yoon_input)

# 날짜 유효성 검사 (음력 역변환 실패 시)
date_valid = True
if s_year == 0:
    date_valid = False
    st.error("❌ 입력하신 음력 날짜는 실제 달력에 존재하지 않는 날짜입니다. (윤달 여부 등을 확인해주세요)")

if date_valid:
    # 2. 괘 산출 (음력 기준)
    auto_gwae, age = calculate_authentic_gwae(b_year, l_month, l_day)

    # 3. 최종 괘 결정
    if gwae_input_mode == "직접 입력 (내 괘 사용)":
        final_gwae = user_gwae_str
        gwae_source_text = "✅ **직접 입력하신 괘를 사용합니다.**"
    else:
        final_gwae = auto_gwae
        gwae_source_text = "🤖 **음력 날짜 기준 자동 계산된 괘입니다.**"

    # 4. [중요] 양력/음력 동시 표시 정보창
    l_yoon_str = "윤달" if is_yoon else "평달"
    st.info(f"""
        **📅 날짜 변환 및 괘 산출 결과**
        
        * **☀️ 양력:** {s_year}년 {s_month}월 {s_day}일
        * **🌙 음력:** {l_year}년 {l_month}월 {l_day}일 ({l_yoon_str})
        * **나이:** {age}세 (2026년 병오년 기준)
        * **최종 토정비결 괘:** **[{final_gwae}]**
        * {gwae_source_text}
    """)

    with st.form("main_form"):
        c1, c2 = st.columns(2)
        with c1: job = st.text_input("직업", "은퇴한 공무원")
        with c2: sit = st.text_area("고민", "은퇴 자금 관리 및 건강")
        
        st.markdown("**가족 구성**")
        f1, f2 = st.columns(2)
        with f1: spouse = st.checkbox("배우자 있음", True); parents = st.checkbox("부모님 생존", False)
        with f2: children = st.checkbox("자녀 있음", True)
        
        child_txt = "없음"
        if children:
            cc1, cc2 = st.columns(2)
            with cc1: sm = st.number_input("기혼 아들", 0, 5, 0); ss = st.number_input("미혼 아들", 0, 5, 0)
            with cc2: dm = st.number_input("기혼 딸", 0, 5, 0); ds = st.number_input("미혼 딸", 0, 5, 0)
            parts = []
            if sm: parts.append(f"기혼 아들 {sm}"); 
            if ss: parts.append(f"미혼 아들 {ss}")
            if dm: parts.append(f"기혼 딸 {dm}"); 
            if ds: parts.append(f"미혼 딸 {ds}")
            if parts: child_txt = ", ".join(parts)
                
        btn = st.form_submit_button("🚀 분석 시작", type="primary")

    if btn:
        if not user_api_key or not selected_model:
            st.error("왼쪽 사이드바에서 API Key 입력 및 모델 연결을 먼저 해주세요.")
        else:
            prompt = f"""
            당신은 조선 최고의 명리학자입니다. 2026년(병오년) 운세를 봐주세요.
            
            [명리학 분석 기준]
            - **양력:** {s_year}년 {s_month}월 {s_day}일
            - **음력:** {l_year}년 {l_month}월 {l_day}일 ({l_yoon_str})
            - 나이: {age}세
            - **토정비결 괘: [{final_gwae}]**
            
            [의뢰인 현실 정보]
            - 직업: {job}, 상황: {sit}
            - 가족: 배우자 {"O" if spouse else "X"}, 부모 {"O" if parents else "X"}, 자녀 ({child_txt})
            
            [요청] 위 괘[{final_gwae}]의 원문을 기반으로, 의뢰인의 현실에 맞는 상세 조언을 마크다운으로 작성:
            1. 📜 총평 (괘의 고전적 의미 해석 포함)
            2. 💰 재물운 (투자 적기, 횡재수, 주의점)
            3. 🏢 직업/사업운 (은퇴/재취업 등)
            4. 🏡 가족운 (자녀 혼사, 배우자 관계 등)
            5. 🤝 대인관계 (귀인, 악연)
            6. 🍀 개운법 (행운색, 숫자, 로또번호 5세트)
            """
            
            try:
                with st.spinner(f"🔮 괘[{final_gwae}]를 기준으로 분석 중입니다..."):
                    result = generate_forecast(user_api_key, selected_model, prompt)
                    st.markdown("## 📋 상세 분석 결과")
                    st.markdown(result)
            except Exception as e:
                st.error(f"❌ 분석 실패: {e}")
                if "429" in str(e): st.warning("잠시 사용량이 많습니다. 1분 뒤 재시도하세요.")