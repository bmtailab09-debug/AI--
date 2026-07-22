import os
import zipfile
import pandas as pd
import sys
import io
import re
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

# 윈도우 터미널 출력 시 한글 깨짐 방지를 위한 설정
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def generate_pptx_nametags():
    excel_path = r"C:\Users\user\Desktop\AI연수\자료\설문목록표.xlsx"
    template_hwpx = r"C:\Users\user\Desktop\AI연수\자료\이름표.hwpx"
    bg_image_path = r"C:\Users\user\Desktop\AI연수\자료\이름표_배경.png"
    output_pptx_path = r"C:\Users\user\Desktop\AI연수\자료\이름표_합본.pptx"
    
    print("[시작] 파워포인트(PPTX) 이름표 슬라이드 생성을 시작합니다.")
    
    # 1. Extract background image from HWPX
    if not os.path.exists(template_hwpx):
        print(f"[오류] 한글 이름표 템플릿 파일이 없습니다: {template_hwpx}")
        return
        
    try:
        print("[배경 이미지] HWPX 템플릿에서 이름표 배경 카드를 추출하고 있습니다...")
        with zipfile.ZipFile(template_hwpx, 'r') as z:
            if 'BinData/image1.png' in z.namelist():
                with open(bg_image_path, 'wb') as f:
                    f.write(z.read('BinData/image1.png'))
                print(f"  -> 추출 완료: {bg_image_path}")
            else:
                print("[경고] HWPX 아카이브 내부에서 BinData/image1.png 배경 이미지를 찾지 못했습니다.")
    except Exception as e:
        print(f"[오류] 배경 이미지 추출 실패: {e}")
        
    # 2. Read Excel data
    if not os.path.exists(excel_path):
        print(f"[오류] 설문 목록표 엑셀 파일이 없습니다: {excel_path}")
        return
    df = pd.read_excel(excel_path)
    print(f"[정보] 엑셀 데이터 로드 완료. 총 {len(df)}명의 교사 정보를 확인했습니다.")
    
    # 3. Create presentation
    prs = Presentation()
    
    # Set slide dimensions to widescreen (16:9)
    # Width: 13.33 inches, Height: 7.5 inches
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)
    
    # 4. Generate slides
    for idx, row in df.iterrows():
        respondent = str(row['응답자']).strip()
        subject = str(row['교과']).strip()
        
        print(f"\n[슬라이드 {idx + 1} 생성] {respondent} ({subject}) 이름표 구성 중...")
        
        # Use a blank layout (usually layout index 6 is blank, but let's select layout safely)
        blank_slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(blank_slide_layout)
        
        # 4.1 Place background card image at the center of the slide
        # Dimensions: 10 inches wide, 6.25 inches high
        card_width = Inches(10.0)
        card_height = Inches(6.25)
        card_left = (prs.slide_width - card_width) / 2
        card_top = (prs.slide_height - card_height) / 2
        
        if os.path.exists(bg_image_path):
            slide.shapes.add_picture(bg_image_path, card_left, card_top, width=card_width, height=card_height)
        
        # 4.2 Overlay textbox for text formatting
        # Place text box inside the card area
        tb_left = card_left + Inches(0.5)
        tb_top = card_top + Inches(1.2)
        tb_width = card_width - Inches(1.0)
        tb_height = card_height - Inches(2.4)
        
        txBox = slide.shapes.add_textbox(tb_left, tb_top, tb_width, tb_height)
        tf = txBox.text_frame
        tf.word_wrap = True
        
        # Text Frame Margins to zero for clean layout alignment
        tf.margin_top = Inches(0)
        tf.margin_bottom = Inches(0)
        tf.margin_left = Inches(0)
        tf.margin_right = Inches(0)
        
        # --- First Paragraph: Subject ---
        p_subject = tf.paragraphs[0]
        p_subject.text = subject
        p_subject.alignment = PP_ALIGN.CENTER
        p_subject.space_after = Pt(45)  # Space between subject and name
        
        run_sub = p_subject.runs[0]
        run_sub.font.name = '맑은 고딕'
        run_sub.font.size = Pt(38)
        run_sub.font.bold = True
        run_sub.font.color.rgb = RGBColor(0, 51, 102)  # Dark Blue
        
        # --- Second Paragraph: Name ---
        p_name = tf.add_paragraph()
        p_name.text = respondent
        p_name.alignment = PP_ALIGN.CENTER
        
        run_name = p_name.runs[0]
        run_name.font.name = '맑은 고딕'
        run_name.font.size = Pt(66)
        run_name.font.bold = True
        run_name.font.color.rgb = RGBColor(51, 51, 51)  # Charcoal
        
        print(f"  -> [성공] {respondent} 슬라이드 배치 완료.")
        
    # 5. Save PPTX
    try:
        prs.save(output_pptx_path)
        print(f"\n[성공] 파워포인트 이름표 합본 파일이 생성되었습니다.")
        print(f"[저장 완료] 파일 경로: {output_pptx_path}")
    except Exception as e:
        print(f"\n[오류] PPTX 파일 저장 실패: {e}")
        
if __name__ == "__main__":
    generate_pptx_nametags()
