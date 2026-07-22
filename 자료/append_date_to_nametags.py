import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
import copy
import sys
import io

# 윈도우 터미널 출력 시 한글 깨짐 방지를 위한 설정
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def append_date_to_nametags():
    excel_path = r"C:\Users\user\Desktop\AI연수\자료\설문목록표.xlsx"
    nametag_dir = r"C:\Users\user\Desktop\AI연수\자료\이름표"
    date_str = "2026년7월20일~22일"
    
    print("[시작] 이름표 한글 파일에 연수 일정(날짜) 추가 작업을 시작합니다.")
    print(f"[정보] 날짜 텍스트: {date_str}")
    
    # 1. Read Excel data
    if not os.path.exists(excel_path):
        print(f"[오류] 설문 목록표 엑셀 파일이 없습니다: {excel_path}")
        return
    df = pd.read_excel(excel_path)
    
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
        
    # 3. Process each file
    for idx, row in df.iterrows():
        respondent = str(row['응답자']).strip()
        subject = str(row['교과']).strip()
        
        # Clean subject for filename mapping
        import re
        clean_subject = re.sub(r'[\\/*?:"<>|]', "", subject)
        clean_subject = clean_subject.replace("·", "")
        file_name = f"이름표_{respondent.replace(' ', '')}_{clean_subject}.hwpx"
        file_path = os.path.join(nametag_dir, file_name)
        
        if not os.path.exists(file_path):
            print(f"[경고] 파일을 찾을 수 없습니다: {file_name}. 건너뜁니다.")
            continue
            
        print(f"\n[일정 추가] {file_name} 처리 중...")
        
        try:
            with zipfile.ZipFile(file_path, 'r') as z_in:
                xml_data = z_in.read('Contents/section0.xml')
                
            root = ET.fromstring(xml_data)
            
            # Map parents
            parent_map = {c: p for p in root.iter() for c in p}
            
            # Find maximum paragraph ID to create new unique IDs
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
            
            # Find all name paragraphs
            target_p_nodes = []
            for p in p_nodes:
                t_nodes = get_t_nodes(p)
                p_text = "".join([t.text or "" for t in t_nodes]).strip()
                if p_text == respondent:
                    target_p_nodes.append(p)
            
            print(f"  -> [매칭 완료] 이름 문단 발견: {len(target_p_nodes)}개 (양면)")
            
            next_id = max_id + 1
            added_count = 0
            
            # Insert date paragraph after each name paragraph
            for p_node in target_p_nodes:
                parent = parent_map.get(p_node)
                if parent is None:
                    continue
                    
                # 1. Duplicate name paragraph
                new_p = copy.deepcopy(p_node)
                
                # 2. Modify text to date
                new_t_nodes = get_t_nodes(new_p)
                if new_t_nodes:
                    # Clear other text nodes if any, and set the first one to the date
                    new_t_nodes[0].text = date_str
                    for extra_t in new_t_nodes[1:]:
                        extra_t.text = ""
                else:
                    print("  -> [경고] 텍스트 노드가 없는 문단입니다. 건너뜁니다.")
                    continue
                
                # 3. Set a new unique ID
                new_p.attrib['id'] = str(next_id)
                next_id += 1
                
                # 4. Insert after the original paragraph
                idx_in_parent = list(parent).index(p_node)
                parent.insert(idx_in_parent + 1, new_p)
                added_count += 1
                
            # Serialize
            updated_xml_str = ET.tostring(root, encoding='utf-8')
            updated_xml = b'<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + updated_xml_str
            
            # Re-pack HWPX zip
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
            print(f"  -> [완료] 날짜 문단 {added_count}개 추가 완료 및 저장 성공.")
            
        except Exception as e:
            print(f"  -> [오류] 처리 실패: {e}")
            
    print(f"\n[성공] 모든 이름표 파일에 연수 날짜({date_str}) 추가가 완료되었습니다.")

if __name__ == "__main__":
    append_date_to_nametags()
