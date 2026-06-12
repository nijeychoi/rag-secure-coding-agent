# 🛡️ RAG 기반 시큐어 코딩 에이전트 (RAG-based Secure Coding Agent)

> **KISA 가이드라인 및 OWASP Top 10 표준 기반의 지능형 소스코드 보안 진단 및 자율 감리 시스템**
> 본 프로젝트는 생성형 AI의 지식 한계를 극복하는 **하이브리드 RAG** 기술과, 답변의 무결성을 검증하는 **자기 성찰(Self-Reflection) 다중 에이전트** 아키텍처를 결합하여 개발된 실시간 코드 리뷰 웹 애플리케이션입니다.

---

## 🚀 주요 기능 (Key Features)

1. **컴플라이언스 기반 하이브리드 RAG 구현**
   * 한국인터넷진흥원(KISA)의 '소프트웨어 개발보안 가이드' 및 OWASP Top 10 문서를 지식 베이스로 활용합니다.
   * 소스코드 입력 시 관련 보안 조항의 컨텍스트를 정확히 추적하여 실시간으로 프롬프트에 주입합니다.
2. **2단계 자율 감리 체계 (Actor-Critic 아키텍처)**
   * **1단계 (Generator):** 코드 분석 후 KISA 지식 베이스에 근거한 취약점 진단 및 교정 코드(Secure Code)를 제안합니다.
   * **2단계 (Critic):** 화이트해커 페르소나의 독립 에이전트가 제안된 코드의 보안성, 기능 유지, 문법 정확성을 자율 감리하여 `PASS / FAIL` 최종 판정을 내립니다.
3. **런타임 오버헤드 최적화**
   * CLI 기반의 독립형 전처리 스크립트를 통해 무거운 데이터 빌드 단계를 분리하여, 웹 어플리케이션의 응답 대기 시간을 수 초 이내로 대폭 단축했습니다.

---

## 🛠️ 기술 스택 (Tech Stack)

* **LLM Engine:** Google Gemini 1.5 Flash (`gemini-flash-latest`)
* **Framework:** LangChain (`langchain-classic`, `langchain-core`, `langchain-community`)
* **Embedding:** HuggingFace (`jhgan/ko-sroberta-multitask` - 한국어 특화 모델)
* **Vector DB:** ChromaDB
* **UI Framework:** Streamlit

---

## 📂 프로젝트 구조 (Directory Structure)

```text
📂 project-root/
├── 📄 prebuild_vector_db.py       # CLI 기반 가이드라인 PDF 사전 빌드 및 벡터화 스크립트
├── 📄 app.py                      # Streamlit 웹 대시보드 및 다중 에이전트 추론 메인 코드
├── 📄 Python_securecoding_guide_2023.pdf     # KISA 지식 베이스 원본 (Python)
├── 📄 Javascript_securecoding_guide_2023.pdf # KISA 지식 베이스 원본 (JS)
├── 📂 db_python_hf/               # 사전 빌드된 파이썬 벡터 데이터베이스 (자동 생성)
├── 📂 db_javascript_hf/           # 사전 빌드된 자바스크립트 벡터 데이터베이스 (자동 생성)
└── 📂 .streamlit/
    └── 📄 secrets.toml            # 로컬 API 키 관리 (⚠️ Git 관리 제외 대상)