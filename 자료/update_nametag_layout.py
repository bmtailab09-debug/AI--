import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
import copy
import sys
import io
import re

# 윈도우 터미널 출력 시 한글 깨짐 방지를 위한 설정
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def update_nametag_layout():
    excel_path = r"C:\Users\user\Desktop\AI연수\자료\설문목록표.xlsx"
    template_path = r"C:\Users\user\Desktop\AI연수\자료\이름표.hwpx"
    nametag_dir = r"C:\Users\user\Desktop\AI연수\자료\이름표"
    merged_output_path = r"C:\Users\user\Desktop\AI연수\자료\이름표_합본.hwpx"
    new_date = "2026.07.20(월)~22(수)"
    
    print("[시작] 이름표 레이아웃 수정 및 일정(날짜) 변경 작업을 시작합니다.")
    print(f"[정보] 새 날짜 텍스트: {new_date}")
    
    # Ensure directory exists
    os.makedirs(nametag_dir, exist_ok=True)
    
    # 1. Read Excel summary
    if not os.path.exists(excel_path):
        print(f"[오류] 설문 목록표 엑셀 파일이 없습니다: {excel_path}")
        return
    df = pd.read_excel(excel_path)
    print(f"[정보] 엑셀 데이터 로드 완료. 총 {len(df)}명의 교사 정보를 확인했습니다.")
    
    # 2. Register namespaces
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
        
    def get_t_nodes(element):
        return [e for e in element.iter() if e.tag.endswith('}t') or e.tag == 't']
        
    generated_files = []
    
    # 3. Regenerate individual files with new layout
    for idx, row in df.iterrows():
        respondent = str(row['응답자']).strip()  # '교사 1' 등
        subject = str(row['교과']).strip()        # '정보·컴퓨터' 등
        
        # Clean subject for filename mapping
        clean_subject = re.sub(r'[\\/*?:"<>|]', "", subject)
        clean_subject = clean_subject.replace("·", "")
        file_name = f"이름표_{respondent.replace(' ', '')}_{clean_subject}.hwpx"
        file_path = os.path.join(nametag_dir, file_name)
        
        print(f"\n[개별 파일 갱신] {file_name} 제작 중...")
        
        try:
            with zipfile.ZipFile(template_path, 'r') as z_in:
                xml_data = z_in.read('Contents/section0.xml')
                
            root = ET.fromstring(xml_data)
            
            # Map parents
            parent_map = {c: p for p in root.iter() for c in p}
            
            # Find maximum paragraph ID
            p_nodes = list(root.findall('.//{http://www.hancom.co.kr/hwpml/2011/paragraph}p'))
            max_id = 0
            for p in p_nodes:
                p_id_str = p.attrib.get('id', '0')
                try:
                    p_id = int(p_id_str)
                    if p_id > max_id:
                        max_id = p_id
                except ValueError:
                    pass
            
            # 3.1 Replace Subject text (originally '국어')
            for elem in root.iter():
                if elem.tag.endswith('}t') or elem.tag == 't':
                    if (elem.text or "").strip() == '국어':
                        elem.text = subject
            
            # 3.2 Find name paragraphs (originally '교사 1')
            target_p_nodes = []
            for p in p_nodes:
                t_nodes = get_t_nodes(p)
                p_text = "".join([t.text or "" for t in t_nodes]).strip()
                if p_text == '교사 1':
                    target_p_nodes.append(p)
            
            # 3.3 Insert new date paragraph BEFORE each name paragraph, and set name to respondent
            next_id = max_id + 1
            for p_node in target_p_nodes:
                parent = parent_map.get(p_node)
                if parent is None:
                    continue
                
                # Update original name paragraph text to new respondent name (e.g. '교사 1' -> '교사 2')
                t_nodes = get_t_nodes(p_node)
                if t_nodes:
                    t_nodes[0].text = respondent
                    for extra_t in t_nodes[1:]:
                        extra_t.text = ""
                
                # Duplicate name paragraph to use as date paragraph
                date_p = copy.deepcopy(p_node)
                date_t_nodes = get_t_nodes(date_p)
                if date_t_nodes:
                    date_t_nodes[0].text = new_date
                    for extra_t in date_t_nodes[1:]:
                        extra_t.text = ""
                
                # Set a unique ID for the date paragraph
                date_p.attrib['id'] = str(next_id)
                next_id += 1
                
                # Insert the date paragraph BEFORE the name paragraph
                idx_in_parent = list(parent).index(p_node)
                parent.insert(idx_in_parent, date_p)
                
            # Serialize
            updated_xml_str = ET.tostring(root, encoding='utf-8')
            updated_xml = b'<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + updated_xml_str
            
            # Copy template file and substitute Contents/section0.xml
            import shutil
            shutil.copy2(template_path, file_path)
            
            temp_file_path = file_path + ".tmp"
            with zipfile.ZipFile(file_path, 'r') as z_in:
                with zipfile.ZipFile(temp_file_path, 'w', compression=zipfile.ZIP_DEFLATED) as z_out:
                    for item in z_in.infolist():
                        if item.filename == 'Contents/section0.xml':
                            z_out.writestr(item, updated_xml)
                        else:
                            z_out.writestr(item, z_in.read(item.filename))
                            
            os.remove(file_path)
            os.rename(temp_file_path, file_path)
            print(f"  -> [성공] 교과-날짜-이름 순서로 레이아웃 재배치 및 파일 저장 완료.")
            generated_files.append(file_name)
            
        except Exception as e:
            print(f"  -> [오류] {file_name} 처리 중 에러 발생: {e}")
            
    # 4. Re-merge the updated files into a single unified HWPX
    print("\n[합본 파일 병합] 갱신된 개별 이름표 파일들을 병합합니다.")
    
    # Sort files by teacher number in filename
    def extract_number(filename):
        match = re.search(r'교사(\d+)', filename)
        return int(match.group(1)) if match else 999
        
    generated_files.sort(key=extract_number)
    
    if not generated_files:
        print("[경고] 생성된 개별 이름표 파일이 없어 병합하지 않습니다.")
        return
        
    base_file_name = generated_files[0]
    base_file_path = os.path.join(nametag_dir, base_file_name)
    
    try:
        with zipfile.ZipFile(base_file_path, 'r') as z:
            base_xml_data = z.read('Contents/section0.xml')
        main_root = ET.fromstring(base_xml_data)
        
        for i in range(1, len(generated_files)):
            sub_file_name = generated_files[i]
            sub_file_path = os.path.join(nametag_dir, sub_file_name)
            print(f"[병합 중] {sub_file_name} 데이터를 합치는 중...")
            
            with zipfile.ZipFile(sub_file_path, 'r') as z_sub:
                sub_xml_data = z_sub.read('Contents/section0.xml')
            sub_root = ET.fromstring(sub_xml_data)
            
            sub_p_nodes = [c for c in sub_root if c.tag.endswith('}p') or c.tag == 'p']
            if sub_p_nodes:
                sub_p_nodes[0].attrib['pageBreak'] = '1'
                for p_node in sub_p_nodes:
                    main_root.append(copy.deepcopy(p_node))
                    
        # Normalize all paragraph IDs in merged document
        print("[ID 보정] 합본 문서 문단 ID 정규화 중...")
        all_p_nodes = [e for e in main_root.iter() if e.tag.endswith('}p') or e.tag == 'p']
        for idx, p_node in enumerate(all_p_nodes):
            p_node.attrib['id'] = str(idx + 1)
            
        merged_xml_str = ET.tostring(main_root, encoding='utf-8')
        merged_xml = b'<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + merged_xml_str
        
        # Build unified HWPX
        import shutil
        shutil.copy2(base_file_path, merged_output_path)
        
        temp_file_path = merged_output_path + ".tmp"
        with zipfile.ZipFile(merged_output_path, 'r') as z_in:
            with zipfile.ZipFile(temp_file_path, 'w', compression=zipfile.ZIP_DEFLATED) as z_out:
                for item in z_in.infolist():
                    if item.filename == 'Contents/section0.xml':
                        z_out.writestr(item, merged_xml)
                    else:
                        z_out.writestr(item, z_in.read(item.filename))
                        
        os.remove(merged_output_path)
        os.rename(temp_file_path, merged_output_path)
        print(f"[성공] 병합 완료! 저장된 합본 파일: {merged_output_path}")
        
    except Exception as e:
        print(f"[오류] 병합 빌드 중 에러 발생: {e}")

if __name__ == "__main__":
    update_nametag_layout()
