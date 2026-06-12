import streamlit as st
import os
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_chroma import Chroma
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --- [설정] 웹 페이지 레이아웃 및 제목 ---
st.set_page_config(page_title="RAG 보안 에이전트", page_icon="🛡️", layout="wide")
st.title("🛡️ RAG 기반 시큐어 코딩 에이전트")
st.markdown("KISA 개발보안 가이드라인 및 OWASP Top 10을 기반으로 소스코드를 검증하고 자율 감리합니다.")

# --- [설정] Streamlit Secrets 기반 API 키 로드 ---
try:
    os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
except KeyError:
    st.error("❌ API 키를 찾을 수 없습니다. `.streamlit/secrets.toml` 파일을 확인해주세요.")
    st.stop()

# --- [고정값] 사전 빌드 스크립트와 동일한 설정 유지 ---
EMBEDDING_MODEL = "jhgan/ko-sroberta-multitask"

# --- [프롬프트] 2차 크리틱(Critic) 검증용 프롬프트 ---
VALIDATOR_SYSTEM_PROMPT = """
너는 대한민국 최고의 소스코드 보안 감리 전문가이자 화이트해커야.
너의 임무는 다른 AI가 제시한 [교정된 보안 코드]가 정말 안전하고 문법적으로 완벽한지 철저하게 검증(Code Audit)하는 것이다.

아래 3가지 기준을 바탕으로 자비 없이 엄격하게 평가해라:
1. 보안성 (Security Check): 원본 코드의 취약점이 완전히 해결되었는가?
2. 기능 유지 (Functionality Check): 보안을 핑계로 기존 코드의 원래 기능이나 로직이 훼손되거나 바뀌지 않았는가?
3. 문법 정확성 (Syntax Check): 괄호 누락, 오타 등 런타임 에러를 유발할 문법적 오류가 없는가?
"""

VALIDATOR_USER_PROMPT = """
[원본 취약 코드]
{original_code}

[AI가 제안한 교정 코드]
{secure_code}

위 두 코드를 비교 분석하여 최종 검증 보고서를 작성해줘.
출력 형식은 반드시 아래 형식을 지켜라:

[최종 검증 판정: PASS 또는 FAIL]
- PASS 기준: 보안, 기능, 문법이 모두 완벽함.
- FAIL 기준: 하나라도 미흡함.

[상세 검증 내용]
1. 보안성 평가:
2. 기능 유지 평가:
3. 문법 정확성 평가:
"""

# --- [함수] 1. 사전 빌드된 벡터 DB 즉시 로드 (핵심 최적화 구간) ---
@st.cache_resource
def load_prebuilt_db(lang):
    base_path = os.getcwd()
    db_path = os.path.join(base_path, f"db_{lang}_hf")
    
    # 사전 빌드된 DB가 없는 채로 앱을 켜면 에러 메시지 출력 후 가이드
    if not os.path.exists(db_path) or not os.listdir(db_path):
        st.error(f"❌ 사전 구축된 벡터 DB를 찾을 수 없습니다: {db_path}")
        st.info("💡 터미널에서 `python prebuild_vector_db.py` 를 먼저 실행하여 DB를 구축해주세요.")
        st.stop()
        
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return Chroma(persist_directory=db_path, embedding_function=embeddings)

# --- [함수] 2. 1차 보안 분석 실행 (Generator) ---
def analyze_code(db, lang, code):
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)
    
    system_prompt = """
    너는 KISA(한국인터넷진흥원) 및 OWASP 글로벌 표준을 모두 숙지한 시큐어 코딩 전문가야. 
    아래 [가이드라인 문서]에 근거하여 코드를 분석해줘.

    [가이드라인 문서]
    {context}
    """
    user_prompt = """
    분석할 {lang} 코드:
    {input}

    출력 형식:
    1. 보안 취약점 명칭 (KISA 가이드라인 항목명 및 OWASP Top 10 매핑)
    2. 가이드라인 기반 취약 이유 
    3. 교정된 코드 (Secure Code) 및 변경 사항 설명
    """
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", user_prompt)
    ])
    
    question_answer_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(
        db.as_retriever(search_kwargs={"k": 3}), 
        question_answer_chain
    )
    
    response = rag_chain.invoke({
        "input": code,
        "lang": lang.upper()
    })
    return response["answer"]

# --- [함수] 3. 2차 크리틱 AI 검증 실행 (Critic) ---
def validate_code(original_code, secure_code):
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", VALIDATOR_SYSTEM_PROMPT),
        ("human", VALIDATOR_USER_PROMPT)
    ])
    
    chain = prompt | llm | StrOutputParser()
    
    response_text = chain.invoke({
        "original_code": original_code,
        "secure_code": secure_code
    })
    return response_text


# --- 🖥️ 대화형 UI 구성 ---
with st.sidebar:
    st.header("⚙️ 환경 설정")
    target_lang = st.radio("분석 프로그래밍 언어", ("javascript", "python"), horizontal=True)
    st.success("Secrets 키 연동 완료")
    st.markdown("---")
    st.caption("🚀 CLI 전처리 스크립트 적용으로 시스템 지연 속도가 최소화되었습니다.")

# 메인 화면 영역 분할
st.subheader("📝 소스코드 입력")
user_code = st.text_area(
    label=f"분석할 {target_lang.upper()} 코드를 입력하세요.",
    height=200,
    placeholder="여기에 코드를 붙여넣으세요..."
)

if st.button("🛡️ 보안 분석 및 자율 감리 시작", type="primary"):
    if not user_code.strip():
        st.warning("⚠️ 코드를 먼저 입력해 주세요.")
    else:
        # 사전 빌드된 DB 로드 (Prebuild 상태이므로 즉시 반환)
        with st.spinner(f"📦 구축된 {target_lang.upper()} 지식 베이스를 연결 중..."):
            vector_db = load_prebuilt_db(target_lang)
            
        col1, col2 = st.columns(2)
        
        # 1단계 분석 진행
        with col1:
            st.markdown("### 📊 1차 RAG 보안 분석 결과")
            with st.spinner("🔍 가이드라인 기반 취약점 추론 중..."):
                try:
                    analysis_result = analyze_code(vector_db, target_lang, user_code)
                    st.info("✅ 1차 분석 완료")
                    st.markdown(analysis_result)
                except Exception as e:
                    st.error(f"1차 분석 중 오류 발생: {e}")
                    analysis_result = None

        # 2단계 자기 성찰 검증 진행
        if analysis_result:
            with col2:
                st.markdown("### 🔬 2차 크리틱 AI 감리 검증")
                with st.spinner("🤖 에이전트 자율 코드 검사(Self-Reflection) 진행 중..."):
                    try:
                        validation_result = validate_code(user_code, analysis_result)
                        
                        if "[최종 검증 판정: PASS]" in validation_result or "PASS" in validation_result.split('\n')[0]:
                            st.success("🎉 최종 검증 판정: PASS")
                        else:
                            st.error("🚨 최종 검증 판정: FAIL")
                            
                        st.markdown(validation_result)
                    except Exception as e:
                        st.error(f"2차 검증 중 오류 발생: {e}")