import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
import sys
import io
import re

# 윈도우 터미널 출력 시 한글 깨짐 방지를 위한 설정
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def generate_nametag_files():
    excel_path = r"C:\Users\user\Desktop\AI연수\자료\설문목록표.xlsx"
    template_path = r"C:\Users\user\Desktop\AI연수\자료\이름표.hwpx"
    output_dir = r"C:\Users\user\Desktop\AI연수\자료\이름표"
    
    print("[시작] 이름표 HWPX 파일 생성을 시작합니다.")
    
    # 1. Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    print(f"[정보] 저장 폴더: {output_dir}")
    
    # 2. Read Excel summary
    if not os.path.exists(excel_path):
        print(f"[오류] 설문 목록표 엑셀 파일이 없습니다: {excel_path}")
        return
    df = pd.read_excel(excel_path)
    print(f"[정보] 엑셀 데이터 로드 완료. 총 {len(df)}명의 교사 정보를 확인했습니다.")
    
    # 3. Register namespaces for HWPX
    namespaces = {
        'ha': 'http://www.hancom.co.kr/hwpml/2011/app',
        'hp': 'http://www.hancom.co.kr/hwpml/2011/paragraph',
        'hp10': 'http://www.hancom.co.kr/hwpml/2016/paragraph',
        'hs': 'http://www.hancom.co.kr/hwpml/2011/section',
        'hc': 'http://www.hancom.co.kr/hwpml/2011/core',
        'hh': 'http://www.hancom.co.kr/hwpml/2011/head',
        'hhs': 'http://www.hancom.co.kr/hwpml/2011/history',
        'hm': 'http://www.hancom.co.kr/hwpml/2011/master-page',
        'hpf': 'http://www.hancom.co.kr/schema/2011/hpf',
        'dc': 'http://purl.org/dc/elements/1.1/',
        'opf': 'http://www.idpf.org/2007/opf/',
        'ooxmlchart': 'http://www.hancom.co.kr/hwpml/2016/ooxmlchart',
        'hwpunitchar': 'http://www.hancom.co.kr/hwpml/2016/HwpUnitChar',
        'epub': 'http://www.idpf.org/2007/ops',
        'config': 'urn:oasis:names:tc:opendocument:xmlns:config:1.0'
    }
    for prefix, uri in namespaces.items():
        ET.register_namespace(prefix, uri)
        
    # 4. Process each row in the DataFrame
    for idx, row in df.iterrows():
        respondent = str(row['응답자']).strip()  # '교사 1' 등
        subject = str(row['교과']).strip()        # '정보·컴퓨터' 등
        
        # Clean file name
        clean_subject = re.sub(r'[\\/*?:"<>|]', "", subject)
        clean_subject = clean_subject.replace("·", "")
        file_name = f"이름표_{respondent.replace(' ', '')}_{clean_subject}.hwpx"
        output_file_path = os.path.join(output_dir, file_name)
        
        print(f"\n[파일 생성] {file_name} 제작 중...")
        
        # Read XML template
        with zipfile.ZipFile(template_path, 'r') as z_in:
            xml_data = z_in.read('Contents/section0.xml')
            
        root = ET.fromstring(xml_data)
        
        # Loop through all elements and replace text nodes
        replace_count_subject = 0
        replace_count_name = 0
        
        for elem in root.iter():
            if elem.tag.endswith('}t') or elem.tag == 't':
                text = elem.text or ""
                # Replace subject
                if text.strip() == '국어':
                    elem.text = subject
                    replace_count_subject += 1
                # Replace name
                elif text.strip() == '교사 1':
                    elem.text = respondent
                    replace_count_name += 1
                    
        print(f"  -> [매칭 완료] 교과명 치환: {replace_count_subject}개, 이름 치환: {replace_count_name}개")
        
        # Serialize the updated XML
        updated_xml_str = ET.tostring(root, encoding='utf-8')
        updated_xml = b'<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + updated_xml_str
        
        # Copy template file and substitute Contents/section0.xml
        import shutil
        shutil.copy2(template_path, output_file_path)
        
        temp_file_path = output_file_path + ".tmp"
        with zipfile.ZipFile(output_file_path, 'r') as z_in:
            with zipfile.ZipFile(temp_file_path, 'w', compression=zipfile.ZIP_DEFLATED) as z_out:
                for item in z_in.infolist():
                    if item.filename == 'Contents/section0.xml':
                        z_out.writestr(item, updated_xml)
                    else:
                        z_out.writestr(item, z_in.read(item.filename))
                        
        os.remove(output_file_path)
        os.rename(temp_file_path, output_file_path)
        print(f"  -> [저장 완료] {file_name}")
        
    print(f"\n[성공] 모든 이름표 한글 파일이 정상적으로 생성되었습니다.")
    print(f"[저장 디렉토리] {output_dir}")

if __name__ == "__main__":
    generate_nametag_files()
