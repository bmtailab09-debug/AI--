# -*- coding: utf-8 -*-
import os
import sys
import subprocess

# Ensure console supports UTF-8 on Windows
if sys.platform.startswith('win'):
    try:
        import codecs
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stdin.reconfigure(encoding='utf-8')
    except AttributeError:
        # Fallback for older python versions
        pass

def install_and_import(package, import_name=None):
    if import_name is None:
        import_name = package
    try:
        __import__(import_name)
    except ImportError:
        print(f"[{package}] 라이브러리가 필요합니다. 자동으로 설치를 시작합니다...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"[{package}] 설치가 완료되었습니다.\n")
        except Exception as e:
            print(f"[{package}] 설치 중 에러가 발생했습니다: {e}")
            print(f"수동으로 'pip install {package}'를 실행해 주세요.")
            sys.exit(1)

# Check and install dependencies
install_and_import("pypdf", "pypdf")
install_and_import("google-generativeai", "google.generativeai")

import pypdf
import google.generativeai as genai

def list_pdf_files():
    """List all PDF files in the current directory and its parent directories to make file selection easy."""
    pdf_files = []
    # Search current directory
    for file in os.listdir('.'):
        if file.lower().endswith('.pdf'):
            pdf_files.append((file, '.'))
            
    # Search html subfolder or parent directory if applicable
    if os.path.exists('html'):
        for file in os.listdir('html'):
            if file.lower().endswith('.pdf'):
                pdf_files.append((os.path.join('html', file), 'html'))
                
    return pdf_files

def extract_text_from_pdf(pdf_path):
    """Extract all text from the PDF file using pypdf."""
    print(f"\n[{os.path.basename(pdf_path)}] 파일에서 텍스트를 추출하는 중입니다...")
    try:
        reader = pypdf.PdfReader(pdf_path)
        total_pages = len(reader.pages)
        text_content = []
        
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_content.append(f"--- PAGE {i+1} ---\n{page_text}")
            print(f"페이지 읽는 중: {i+1}/{total_pages}", end="\r")
        print(f"\n텍스트 추출 완료! (총 {total_pages} 페이지)")
        return "\n".join(text_content)
    except Exception as e:
        print(f"PDF 텍스트 추출 중 오류가 발생했습니다: {e}")
        return None

def generate_quiz_markdown(pdf_text, api_key, doc_type, num_questions=20):
    """Use Gemini 2.5 Flash to generate mock exam in markdown format."""
    print("\nGemini API를 통해 모의고사를 생성하는 중입니다. 잠시만 기다려주세요...")
    
    # Configure API
    genai.configure(api_key=api_key)
    
    # Selection of system prompt based on user request type
    if doc_type == "1":
        # Existing exam PDF
        system_instruction = (
            "당신은 시험 문제 구조화 전문가입니다. 제공되는 텍스트는 기존 시험지(기출문제 또는 모의고사)의 텍스트입니다. "
            "이 텍스트를 분석하여 아래 명시된 마크다운 형식의 퀴즈 문제 목록으로 정확하게 변환해 주세요.\n\n"
            "규칙:\n"
            "1. 텍스트 내에 존재하는 과목 구분(예: 제1과목: 설비관리)을 식별하여 '## 제N과목: 과목명'으로 표시하세요. (예: ## 제1과목: 설비관리)\n"
            "2. 각 문제의 번호와 본문, 그리고 ①, ②, ③, ④ 선지를 정확하게 추출해 '### [번호]. [질문]' 형식으로 시작하게 하세요.\n"
            "3. 선지 기호는 반드시 원문자 ①, ②, ③, ④를 사용하세요.\n"
            "4. 각 문제마다 정답을 분석하여 '* **정답:** ①' (선택한 정답의 원문자) 형식으로 적으세요.\n"
            "5. 각 문제마다 상세한 해설을 적고 '* **상세 해설:** 해설 내용' 형식으로 표시하세요.\n"
            "6. 문제에 관련된 핵심 요약이나 팁을 '* **학습 포인트:** 내용' 형식으로 적어주세요.\n"
            "7. 문제 사이에는 반드시 '---' 구분선을 넣으세요.\n"
            "8. 텍스트에 수학 공식, 기호, 수식이 포함된 경우, 반드시 LaTeX 문법을 사용하여 인라인 수식은 '\\( 수식 \\)'로, 블록 수식은 '$$ 수식 $$'로 변환해 주세요. (예: \\( 0.5 \\times 10^3 \\))\n"
            "9. 원본 텍스트의 문제를 누락 없이 최대한 많이 변환해 주세요."
        )
        prompt = f"다음은 시험지에서 추출한 텍스트입니다. 이 내용을 분석하여 마크다운 문제 형식으로 구조화해 주세요:\n\n{pdf_text}"
    else:
        # General learning material PDF
        system_instruction = (
            "당신은 시험 출제 위원 및 전문 강사입니다. 제공되는 텍스트는 학습 자료(교재, 논문, 가이드 등)입니다. "
            "이 자료의 핵심 내용을 파악하고 중요한 개념들을 평가할 수 있는 고품질의 객관식 모의고사 문제를 출제해 주세요.\n\n"
            "규칙:\n"
            "1. 본문 내용을 토대로 대과목 또는 핵심 주제를 구분하여 '## 제N과목: 과목명'으로 표시하세요. (예: ## 제1과목: AI 윤리와 편향)\n"
            "2. 총 {num_questions}개의 객관식(4지선다형) 문제를 출제하세요. 번호는 1번부터 순서대로 매깁니다.\n"
            "3. 선지 기호는 반드시 원문자 ①, ②, ③, ④를 사용하세요. 정답이 명확하고 타당한 오답 선지를 구성하세요.\n"
            "4. 각 문제마다 정답을 지정하여 '* **정답:** ①' (지정한 정답의 원문자) 형식으로 적으세요.\n"
            "5. 오답 선지가 왜 틀렸는지와 정답 선지의 근거를 설명하는 상세한 해설을 적고 '* **상세 해설:** 해설 내용' 형식으로 표시하세요.\n"
            "6. 문제 풀이에 도움을 주는 핵심 학습 개념이나 공식 요약을 '* **학습 포인트:** 내용' 형식으로 적어주세요.\n"
            "7. 문제 사이에는 반드시 '---' 구분선을 넣으세요.\n"
            "8. 본문에 수학 공식이나 계산이 들어갈 수 있는 경우, 반드시 LaTeX 문법을 사용하여 인라인 수식은 '\\( 수식 \\)'로, 블록 수식은 '$$ 수식 $$'로 변환해 주세요.\n"
            "9. 오직 한국어로만 작성해 주세요."
        ).format(num_questions=num_questions)
        prompt = f"다음은 학습 자료의 텍스트입니다. 이 내용을 바탕으로 총 {num_questions}개의 객관식 모의고사 문제를 출제해 주세요:\n\n{pdf_text}"

    # Setup model (Gemini 2.5 Flash matches large context and fast generation)
    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        system_instruction=system_instruction
    )
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Gemini API 호출 중 오류가 발생했습니다: {e}")
        return None

def main():
    print("=" * 60)
    print("      PDF 기반 모의고사 마크다운 생성기 (Gemini API)")
    print("=" * 60)
    
    # 1. Select PDF File
    pdf_files = list_pdf_files()
    selected_pdf = None
    
    if pdf_files:
        print("\n[!] 현재 폴더에서 감지된 PDF 파일 목록:")
        for idx, (file, folder) in enumerate(pdf_files):
            print(f"  {idx + 1}. {file}")
        print("  0. 다른 경로 직접 입력")
        
        choice = input("\n변환할 PDF 번호를 선택해 주세요: ").strip()
        if choice.isdigit():
            val = int(choice)
            if 0 < val <= len(pdf_files):
                selected_pdf = pdf_files[val - 1][0]
            elif val == 0:
                selected_pdf = input("PDF 파일의 전체 경로를 입력해 주세요: ").strip()
        else:
            selected_pdf = choice
    else:
        selected_pdf = input("\n[!] 현재 폴더에 PDF가 없습니다. PDF 파일 경로를 직접 입력해 주세요: ").strip()
        
    if not selected_pdf or not os.path.exists(selected_pdf):
        print(f"오류: 입력하신 파일 경로 '{selected_pdf}'가 존재하지 않습니다.")
        return

    # 2. Get API Key
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("\n[!] Gemini API Key가 감지되지 않았습니다.")
        print("API Key가 없으시면 https://aistudio.google.com/ 에서 무료로 발급받으실 수 있습니다.")
        api_key = input("Gemini API Key를 입력해 주세요: ").strip()
        
    if not api_key:
        print("오류: API Key 없이는 프로그램을 진행할 수 없습니다.")
        return

    # 3. Choose conversion mode
    print("\n" + "-" * 40)
    print(" 변환 모드를 선택해 주세요:")
    print("  1. 기존 기출문제/모의고사 PDF를 마크다운으로 깔끔하게 정리 (구조화 모드)")
    print("  2. 일반 설명/교재 PDF 자료를 분석하여 새 모의고사 문제 출제 (출제 모드)")
    print("-" * 40)
    doc_type = input("선택 (1 또는 2): ").strip()
    
    if doc_type not in ["1", "2"]:
        print("잘못된 선택입니다. 기본값인 [2. 출제 모드]로 진행합니다.")
        doc_type = "2"
        
    num_questions = 20
    if doc_type == "2":
        num_q_input = input("출제할 문제 수를 입력해 주세요 (기본값: 20): ").strip()
        if num_q_input.isdigit() and int(num_q_input) > 0:
            num_questions = int(num_q_input)

    # 4. Extract Text
    pdf_text = extract_text_from_pdf(selected_pdf)
    if not pdf_text:
        print("오류: PDF에서 텍스트를 추출하지 못했습니다.")
        return
        
    # Prevent exceeding input token limits (though 2.5 Flash is 1M, safety check)
    approx_chars = len(pdf_text)
    print(f"추출된 텍스트 크기: 약 {approx_chars}자")
    if approx_chars > 300000:
        print("[경고] 텍스트 양이 매우 많습니다. 파싱에 시간이 걸릴 수 있습니다.")

    # 5. Call API
    markdown_result = generate_quiz_markdown(pdf_text, api_key, doc_type, num_questions)
    
    if not markdown_result:
        print("오류: 퀴즈 마크다운 생성에 실패했습니다.")
        return
        
    # 6. Save Output
    base_name = os.path.splitext(os.path.basename(selected_pdf))[0]
    output_filename = f"{base_name}_quiz.md"
    
    # Save in same directory as the PDF
    pdf_dir = os.path.dirname(os.path.abspath(selected_pdf))
    output_path = os.path.join(pdf_dir, output_filename)
    
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(markdown_result)
        print("\n" + "=" * 60)
        print("🎉 축하합니다! 모의고사 마크다운 파일이 성공적으로 생성되었습니다.")
        print(f"📂 저장 경로: {output_path}")
        print("💡 생성된 마크다운 파일을 퀴즈 웹 앱(quiz.html)에 업로드하여 문제를 풀어보세요!")
        print("=" * 60)
    except Exception as e:
        print(f"결과 파일 저장 중 에러가 발생했습니다: {e}")

if __name__ == "__main__":
    main()
