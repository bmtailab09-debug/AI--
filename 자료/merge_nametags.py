import os
import zipfile
import xml.etree.ElementTree as ET
import copy
import sys
import io
import re

# 윈도우 터미널 출력 시 한글 깨짐 방지를 위한 설정
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def merge_nametag_files():
    nametag_dir = r"C:\Users\user\Desktop\AI연수\자료\이름표"
    output_file_path = r"C:\Users\user\Desktop\AI연수\자료\이름표_합본.hwpx"
    
    print("[시작] 개별 이름표 한글 파일들을 하나로 병합하는 작업을 시작합니다.")
    print(f"[정보] 대상 폴더: {nametag_dir}")
    
    if not os.path.exists(nametag_dir):
        print(f"[오류] 이름표 폴더가 존재하지 않습니다: {nametag_dir}")
        return
        
    # Get and sort all name tag files (이름표_교사1_*.hwpx, 이름표_교사2_*.hwpx, ...)
    files = [f for f in os.listdir(nametag_dir) if f.lower().endswith('.hwpx')]
    
    # Sort files by the teacher number in filename
    def extract_number(filename):
        match = re.search(r'교사(\d+)', filename)
        return int(match.group(1)) if match else 999
        
    files.sort(key=extract_number)
    
    if not files:
        print("[경고] 폴더 내에 HWPX 파일이 존재하지 않습니다.")
        return
        
    print(f"[정보] 발견된 이름표 파일 개수: {len(files)}개")
    print(f"[정보] 정렬된 병합 순서: {files}")
    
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
        
    # 3. Read the first file as the base document
    base_file_name = files[0]
    base_file_path = os.path.join(nametag_dir, base_file_name)
    print(f"\n[기본 파일 설정] {base_file_name}을 기본 구조로 사용합니다.")
    
    with zipfile.ZipFile(base_file_path, 'r') as z:
        base_xml_data = z.read('Contents/section0.xml')
        
    main_root = ET.fromstring(base_xml_data)
    
    # 4. Append paragraphs from files 2 to N
    for i in range(1, len(files)):
        sub_file_name = files[i]
        sub_file_path = os.path.join(nametag_dir, sub_file_name)
        print(f"[병합 중] {sub_file_name}의 데이터를 연결하고 있습니다...")
        
        try:
            with zipfile.ZipFile(sub_file_path, 'r') as z_sub:
                sub_xml_data = z_sub.read('Contents/section0.xml')
            sub_root = ET.fromstring(sub_xml_data)
            
            # Find top-level paragraphs inside the sub-document root (section)
            # ElementTree root tag represents <hs:sec>
            # Its direct children that are paragraphs <hp:p> need to be appended
            sub_p_nodes = [c for c in sub_root if c.tag.endswith('}p') or c.tag == 'p']
            
            if sub_p_nodes:
                # Set pageBreak="1" on the first paragraph of this sub-document to force a new page
                sub_p_nodes[0].attrib['pageBreak'] = '1'
                
                # Append copies of all top-level paragraphs to main_root
                for p_node in sub_p_nodes:
                    main_root.append(copy.deepcopy(p_node))
            else:
                print(f"  -> [경고] {sub_file_name}에 단락 데이터가 존재하지 않습니다.")
                
        except Exception as e:
            print(f"  -> [오류] {sub_file_name} 파싱 실패: {e}")
            
    # 5. Normalize IDs for all paragraph (<hp:p>) tags in the merged document
    print("\n[ID 보정] 합본 문서 내 모든 문단 ID를 재배열하여 오류를 예방합니다.")
    all_p_nodes = [e for e in main_root.iter() if e.tag.endswith('}p') or e.tag == 'p']
    for idx, p_node in enumerate(all_p_nodes):
        p_node.attrib['id'] = str(idx + 1)
    print(f"  -> 총 {len(all_p_nodes)}개 문단 ID 부여 완료.")
    
    # Serialize XML
    merged_xml_str = ET.tostring(main_root, encoding='utf-8')
    merged_xml = b'<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + merged_xml_str
    
    # 6. Copy the base HWPX to the target path and replace section0.xml
    print(f"\n[저장 중] 최종 합본 파일을 빌드하고 있습니다...")
    import shutil
    shutil.copy2(base_file_path, output_file_path)
    
    temp_file_path = output_file_path + ".tmp"
    with zipfile.ZipFile(output_file_path, 'r') as z_in:
        with zipfile.ZipFile(temp_file_path, 'w', compression=zipfile.ZIP_DEFLATED) as z_out:
            for item in z_in.infolist():
                if item.filename == 'Contents/section0.xml':
                    z_out.writestr(item, merged_xml)
                else:
                    z_out.writestr(item, z_in.read(item.filename))
                    
    os.remove(output_file_path)
    os.rename(temp_file_path, output_file_path)
    
    print("[성공] 모든 이름표 파일이 정상적으로 병합되었습니다.")
    print(f"[저장 파일] {output_file_path}")

if __name__ == "__main__":
    merge_nametag_files()
