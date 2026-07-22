import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
import sys
import io

# 윈도우 터미널 출력 시 한글 깨짐 방지를 위한 설정
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def get_t_nodes(element):
    return [e for e in element.iter() if e.tag.endswith('}t') or e.tag == 't']

def extract_checked_option(cell):
    t_nodes = get_t_nodes(cell)
    for t_node in t_nodes:
        text = (t_node.text or "").strip()
        if text.startswith('☑'):
            # '☑ 고등학교' -> '고등학교'
            return text[1:].strip()
    return ""

def extract_text(cell):
    t_nodes = get_t_nodes(cell)
    if t_nodes:
        return (t_nodes[0].text or "").strip()
    return ""

def parse_hwpx_files():
    hwpx_dir = r"C:\Users\user\Desktop\AI연수\자료\한글"
    output_excel_path = r"C:\Users\user\Desktop\AI연수\자료\설문목록표.xlsx"
    
    print("[시작] HWPX 파일 분석 및 엑셀 목록표 생성을 시작합니다.")
    print(f"[정보] 대상 폴더: {hwpx_dir}")
    
    if not os.path.exists(hwpx_dir):
        print(f"[오류] 대상 폴더가 존재하지 않습니다: {hwpx_dir}")
        return
        
    # Get all .hwpx files
    files = [f for f in os.listdir(hwpx_dir) if f.lower().endswith('.hwpx')]
    if not files:
        print("[경고] 폴더 내에 HWPX 파일이 존재하지 않습니다.")
        return
        
    print(f"[정보] 발견된 HWPX 파일 개수: {len(files)}개")
    
    data_list = []
    
    for file_name in files:
        file_path = os.path.join(hwpx_dir, file_name)
        print(f"\n[파일 읽기] {file_name} 분석 중...")
        
        try:
            with zipfile.ZipFile(file_path, 'r') as z:
                if 'Contents/section0.xml' not in z.namelist():
                    print(f"  -> [경고] XML 본문(Contents/section0.xml)을 찾을 수 없습니다. 건너뜁니다.")
                    continue
                xml_data = z.read('Contents/section0.xml')
                
            root = ET.fromstring(xml_data)
            
            # Find all tables
            tables = [e for e in root.iter() if e.tag.endswith('}tbl') or e.tag == 'tbl']
            if len(tables) < 2:
                print(f"  -> [경고] 테이블 구조가 올바르지 않습니다. 건너뜁니다.")
                continue
                
            tbl_header = tables[0]
            tbl_survey = tables[1]
            
            # 1. 헤더 표 (Table 0) 파싱
            rows_header = [e for e in tbl_header.iter() if e.tag.endswith('}tr') or e.tag == 'tr']
            # Row 0: Cell 2 ('응답자'), Cell 3 (응답자 값)
            cells_row0 = [e for e in rows_header[0] if e.tag.endswith('}tc') or e.tag == 'tc']
            respondent = extract_text(cells_row0[3])
            
            # Row 1: Cell 0 ('소속/학교'), Cell 1 (학교 값)
            cells_row1 = [e for e in rows_header[1] if e.tag.endswith('}tc') or e.tag == 'tc']
            school = extract_text(cells_row1[1])
            
            # 2. 설문 표 (Table 1) 파싱
            rows_survey = [e for e in tbl_survey.iter() if e.tag.endswith('}tr') or e.tag == 'tr']
            
            # Row 1: Q1 (학교급) - ☑가 붙어 있는 텍스트 추출
            q1_cell = [e for e in rows_survey[1] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
            school_grade = extract_checked_option(q1_cell)
            
            # Row 2: Q2 (교과) - 주관식 텍스트 추출
            q2_cell = [e for e in rows_survey[2] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
            subject = extract_text(q2_cell)
            
            # Row 3: Q3 (경력) - ☑가 붙어 있는 텍스트 추출
            q3_cell = [e for e in rows_survey[3] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
            career = extract_checked_option(q3_cell)
            
            print(f"  -> [추출 성공] 응답자: {respondent} | 학교: {school} | 학교급: {school_grade} | 교과: {subject} | 경력: {career}")
            
            data_list.append({
                '응답자': respondent,
                '학교': school,
                '학교급': school_grade,
                '교과': subject,
                '경력': career
            })
            
        except Exception as e:
            print(f"  -> [오류 발생] 파일 처리 중 에러가 발생했습니다: {e}")
            
    if not data_list:
        print("[경고] 수집된 데이터가 없어 엑셀 파일을 생성하지 않습니다.")
        return
        
    # Create DataFrame and save to Excel
    df = pd.DataFrame(data_list)
    # Reorder columns to match the request: 응답자, 학교, 학교급, 교과, 경력
    df = df[['응답자', '학교', '학교급', '교과', '경력']]
    
    try:
        df.to_excel(output_excel_path, index=False)
        print(f"\n[성공] 엑셀 목록표가 정상적으로 생성되었습니다.")
        print(f"[저장 완료] 파일 경로: {output_excel_path}")
    except Exception as e:
        print(f"\n[오류] 엑셀 저장 실패: {e}")

if __name__ == "__main__":
    parse_hwpx_files()
