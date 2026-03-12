import json
from datetime import datetime
from pathlib import Path
from io import BytesIO

import streamlit as st
from docx import Document

st.set_page_config(page_title="ez_recorder", layout="wide")

UPLOAD_DIR = Path("recordings")
UPLOAD_DIR.mkdir(exist_ok=True)

TEACHER_PASSWORD = "0001"
ADMIN_PASSWORD = "0002"


# -----------------------------
# 세션 상태 초기화
# -----------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "role" not in st.session_state:
    st.session_state.role = None


def logout():
    st.session_state.logged_in = False
    st.session_state.role = None
    st.rerun()


def save_audio(
    audio_bytes,
    original_name,
    role,
    interviewer_name,
    applicant_name,
    subject,
    age,
    gender,
    interview_note,
):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    original_stem = Path(original_name).stem.replace(" ", "_")
    original_suffix = Path(original_name).suffix.lower()

    if not original_suffix:
        original_suffix = ".wav"

    filename = f"{role}_{ts}_{original_stem}{original_suffix}"
    audio_path = UPLOAD_DIR / filename

    with open(audio_path, "wb") as f:
        f.write(audio_bytes)

    metadata = {
        "saved_at": ts,
        "role": role,
        "interviewer_name": interviewer_name,
        "applicant_name": applicant_name,
        "subject": subject,
        "age": age,
        "gender": gender,
        "interview_note": interview_note,
        "audio_file": filename,
    }

    metadata_path = UPLOAD_DIR / f"{filename}.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    return audio_path


def list_teacher_files():
    files = []
    for f in UPLOAD_DIR.iterdir():
        if f.is_file() and f.name.startswith("teacher_") and not f.name.endswith(".json"):
            files.append(f)
    return sorted(files, reverse=True)


def load_metadata(audio_path):
    metadata_path = Path(str(audio_path) + ".json")
    if metadata_path.exists():
        with open(metadata_path, "r", encoding="utf-8") as f:
            return json.load(f)

    return {
        "saved_at": "",
        "role": "",
        "interviewer_name": "",
        "applicant_name": "",
        "subject": "",
        "age": "",
        "gender": "",
        "interview_note": "",
        "audio_file": audio_path.name,
    }


def build_interview_docx(metadata):
    doc = Document()

    doc.add_heading("신규채용강사 면접 기록", level=1)

    doc.add_paragraph(f"저장 시각: {metadata.get('saved_at', '')}")
    doc.add_paragraph(f"면접관 이름: {metadata.get('interviewer_name', '')}")
    doc.add_paragraph(f"지원자 이름: {metadata.get('applicant_name', '')}")
    doc.add_paragraph(f"지원 과목: {metadata.get('subject', '')}")
    doc.add_paragraph(f"지원자 나이: {metadata.get('age', '')}")
    doc.add_paragraph(f"성별: {metadata.get('gender', '')}")
    doc.add_paragraph(f"오디오 파일명: {metadata.get('audio_file', '')}")

    doc.add_paragraph("")
    doc.add_heading("면접 내용 및 비고", level=2)
    doc.add_paragraph(metadata.get("interview_note", ""))

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer


def render_audio_card(file_path, metadata, data, prefix="download"):
    applicant_name = metadata.get("applicant_name", "지원자")
    subject = metadata.get("subject", "과목미기재")
    saved_at = metadata.get("saved_at", "")

    word_buffer = build_interview_docx(metadata)
    word_filename = f"면접기록_{applicant_name}_{subject}_{saved_at}.docx".replace(" ", "_")

    with st.container(border=True):
        col1, col2 = st.columns([7, 3])

        with col1:
            st.write(f"면접관 이름: {metadata.get('interviewer_name', '')}")
            st.write(f"지원자 이름: {metadata.get('applicant_name', '')}")
            st.write(f"지원 과목: {metadata.get('subject', '')}")
            st.write(f"지원자 나이: {metadata.get('age', '')}")
            st.write(f"성별: {metadata.get('gender', '')}")
            st.write(f"면접 메모: {metadata.get('interview_note', '')}")
            st.write(f"저장 시각: {metadata.get('saved_at', '')}")
            st.write(f"파일명: {file_path.name}")

        with col2:
            st.download_button(
                "오디오 다운로드",
                data=data,
                file_name=file_path.name,
                key=f"{prefix}_audio_{file_path.name}",
            )

            st.download_button(
                "면접기록 Word 다운로드",
                data=word_buffer,
                file_name=word_filename,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key=f"{prefix}_word_{file_path.name}",
            )

        st.audio(data)


# -----------------------------
# 로그인 화면
# -----------------------------
if not st.session_state.logged_in:
    st.title("ez_recorder")
    st.markdown("신규채용강사 면접용 녹음 페이지입니다.")

    role = st.radio("접속 유형", ["면접관", "관리자"], horizontal=True)
    pw = st.text_input("비밀번호", type="password")

    if st.button("로그인", use_container_width=True):
        if role == "면접관" and pw == TEACHER_PASSWORD:
            st.session_state.logged_in = True
            st.session_state.role = "면접관"
            st.rerun()

        elif role == "관리자" and pw == ADMIN_PASSWORD:
            st.session_state.logged_in = True
            st.session_state.role = "관리자"
            st.rerun()

        else:
            st.error("비밀번호가 올바르지 않습니다.")

    st.stop()


# -----------------------------
# 공통 헤더
# -----------------------------
st.title("ez_recorder")

col1, col2 = st.columns([8, 2])
with col1:
    st.caption(f"현재 로그인: {st.session_state.role}")
with col2:
    if st.button("로그아웃", use_container_width=True):
        logout()


# =====================
# 면접관 화면
# =====================
if st.session_state.role == "면접관":

    st.subheader("신규채용강사 면접 녹음 / 업로드")
    st.markdown("### 면접 정보 입력")

    interviewer_name = st.text_input("면접관 이름")
    applicant_name = st.text_input("지원자 이름")
    subject = st.text_input("지원 과목")
    age = st.text_input("지원자 나이")
    gender = st.selectbox("성별", ["남", "여", "기타"])
    interview_note = st.text_area(
        "면접 내용 및 비고",
        placeholder="면접 내용, 특이사항, 평가 의견 등을 작성해주세요."
    )

    tab1, tab2 = st.tabs(["마이크 녹음", "파일 업로드"])

    # 마이크 녹음
    with tab1:
        st.info("현재 마이크 녹음은 Streamlit 기본 위젯 기반입니다. 네트워크가 끊겨도 녹음이 반드시 유지되도록 하려면 브라우저 로컬 녹음 방식으로 별도 전환이 필요합니다.")

        audio = st.audio_input("녹음을 시작하세요")

        if audio is not None:
            st.audio(audio)

            audio_bytes = audio.getvalue()
            filename = "interview_recording.wav"

            if st.button("녹음 저장", key="save_recording"):
                if not interviewer_name or not applicant_name or not subject:
                    st.warning("면접관 이름, 지원자 이름, 지원 과목은 필수 입력입니다.")
                else:
                    path = save_audio(
                        audio_bytes=audio_bytes,
                        original_name=filename,
                        role="teacher",
                        interviewer_name=interviewer_name,
                        applicant_name=applicant_name,
                        subject=subject,
                        age=age,
                        gender=gender,
                        interview_note=interview_note,
                    )
                    st.success(f"저장 완료: {path.name}")

            st.download_button(
                "녹음 파일 다운로드",
                data=audio_bytes,
                file_name=filename,
                mime="audio/wav",
                key="download_recording_raw",
            )

    # 파일 업로드
    with tab2:
        uploaded = st.file_uploader(
            "오디오 파일 업로드",
            type=["wav", "mp3", "m4a", "mp4"],
        )

        if uploaded is not None:
            data = uploaded.read()
            st.audio(data)

            if st.button("업로드 저장", key="save_uploaded"):
                if not interviewer_name or not applicant_name or not subject:
                    st.warning("면접관 이름, 지원자 이름, 지원 과목은 필수 입력입니다.")
                else:
                    path = save_audio(
                        audio_bytes=data,
                        original_name=uploaded.name,
                        role="teacher",
                        interviewer_name=interviewer_name,
                        applicant_name=applicant_name,
                        subject=subject,
                        age=age,
                        gender=gender,
                        interview_note=interview_note,
                    )
                    st.success(f"저장 완료: {path.name}")

    st.markdown("---")
    st.subheader("저장된 면접 녹음")

    files = list_teacher_files()

    if not files:
        st.info("저장된 파일이 없습니다.")
    else:
        for file in files:
            metadata = load_metadata(file)
            with open(file, "rb") as f:
                data = f.read()
            render_audio_card(file, metadata, data, prefix="teacher_download")


# =====================
# 관리자 화면
# =====================
elif st.session_state.role == "관리자":

    st.subheader("관리자 - 면접 녹음 파일 확인")

    files = list_teacher_files()

    if not files:
        st.info("면접관이 업로드한 파일이 없습니다.")
    else:
        for file in files:
            metadata = load_metadata(file)
            with open(file, "rb") as f:
                data = f.read()
            render_audio_card(file, metadata, data, prefix="admin_download")