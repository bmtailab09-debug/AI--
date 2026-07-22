import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
import re

def normalize(text):
    if not text:
        return ""
    text = str(text).strip()
    text = text.replace(" ", "")
    text = text.replace("~", "∼")  # Excel's ~ -> HWPX's ∼
    text = text.replace("·", "")   # Remove middle dots to match safely
    return text

def generate_hwpx_files():
    xlsx_path = r"C:\Users\user\Desktop\AI연수\자료\기계공고응답.xlsx"
    template_path = r"C:\Users\user\Desktop\AI연수\자료\한글양식.hwpx"
    output_dir = r"C:\Users\user\Desktop\AI연수\자료\한글"
    
    # 1. Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    print(f"Created output directory: {output_dir}")
    
    # 2. Read Excel responses
    if not os.path.exists(xlsx_path):
        print(f"Error: Excel file not found at {xlsx_path}")
        return
    df = pd.read_excel(xlsx_path)
    print(f"Successfully read Excel file. Total rows: {len(df)}")
    
    # 3. Register namespaces for HWPX XML editing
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
        
    # Helper to find text nodes (tag ends with 't')
    def get_t_nodes(element):
        return [e for e in element.iter() if e.tag.endswith('}t') or e.tag == 't']
        
    # 4. Loop through each row in the Excel sheet
    for idx, row in df.iterrows():
        teacher_id = idx + 1
        timestamp = str(row['타임스탬프'])
        
        # Clean date from timestamp (e.g., '2026-07-19')
        date_str = timestamp.split(' ')[0] if ' ' in timestamp else timestamp[:10]
        
        # Gather responses for filename
        subject_resp = str(row['2. 현재 담당하고 있는 교과 또는 업무 분야는 무엇입니까? (복수 선택 가능)'])
        # Clean subject for filename (remove special chars)
        clean_subject = re.sub(r'[\\/*?:"<>|]', "", subject_resp).strip()
        clean_subject = clean_subject.replace("·", "")
        
        file_name = f"설문응답_교사{teacher_id}_{clean_subject}.hwpx"
        output_file_path = os.path.join(output_dir, file_name)
        
        print(f"\nProcessing Row {idx} -> Generating: {file_name}")
        
        # Read the template's XML content
        with zipfile.ZipFile(template_path, 'r') as z_in:
            xml_data = z_in.read('Contents/section0.xml')
            
        root = ET.fromstring(xml_data)
        
        # Find all tables
        # Tables are represented by the tag ending with 'tbl'
        tables = [e for e in root.iter() if e.tag.endswith('}tbl') or e.tag == 'tbl']
        if len(tables) < 2:
            print("Error: Could not find both Table 0 and Table 1 in the template HWPX.")
            continue
            
        tbl_header = tables[0]
        tbl_survey = tables[1]
        
        # --- A. Populate Header Table (Table 0) ---
        # rows in Table 0:
        rows_header = [e for e in tbl_header.iter() if e.tag.endswith('}tr') or e.tag == 'tr']
        
        # Row 0: Cell 1 (Date), Cell 3 (Respondent)
        cells_row0 = [e for e in rows_header[0] if e.tag.endswith('}tc') or e.tag == 'tc']
        
        # Fill Date
        t_nodes_date = get_t_nodes(cells_row0[1])
        if t_nodes_date:
            t_nodes_date[0].text = date_str
            
        # Fill Respondent
        t_nodes_resp = get_t_nodes(cells_row0[3])
        if t_nodes_resp:
            t_nodes_resp[0].text = f"교사 {teacher_id}"
            
        # Row 1: Cell 1 (School)
        cells_row1 = [e for e in rows_header[1] if e.tag.endswith('}tc') or e.tag == 'tc']
        t_nodes_school = get_t_nodes(cells_row1[1])
        if t_nodes_school:
            t_nodes_school[0].text = "기계공업고등학교"
            
        # --- B. Populate Survey Table (Table 1) ---
        rows_survey = [e for e in tbl_survey.iter() if e.tag.endswith('}tr') or e.tag == 'tr']
        
        # Helper to process checkbox options in a cell
        def fill_checkboxes(cell, excel_value, is_multiple=False):
            if pd.isna(excel_value):
                return
            
            # Split excel responses if multiple options are possible
            if is_multiple:
                responses = [normalize(val) for val in str(excel_value).split(',')]
            else:
                responses = [normalize(excel_value)]
                
            t_nodes = get_t_nodes(cell)
            for t_node in t_nodes:
                text = t_node.text or ""
                if text.startswith('□'):
                    option_text = text[1:].strip()
                    normalized_option = normalize(option_text)
                    
                    # Match options
                    match_found = False
                    for resp in responses:
                        if normalized_option == resp:
                            match_found = True
                            break
                    
                    if match_found:
                        t_node.text = '☑ ' + option_text
        
        # Helper to process open text in a cell
        def fill_text(cell, excel_value):
            t_nodes = get_t_nodes(cell)
            val_str = str(excel_value) if not pd.isna(excel_value) else ""
            if t_nodes:
                t_nodes[0].text = val_str
            
        # Row 1: Q1 (School grade) - Single Choice
        q1_cell = [e for e in rows_survey[1] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
        fill_checkboxes(q1_cell, row['1. 현재 근무하고 있는 학교급은 무엇입니까?'], is_multiple=False)
        
        # Row 2: Q2 (Subject/Field) - Short Answer
        q2_cell = [e for e in rows_survey[2] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
        fill_text(q2_cell, row['2. 현재 담당하고 있는 교과 또는 업무 분야는 무엇입니까? (복수 선택 가능)'])
        
        # Row 3: Q3 (Career experience) - Single Choice
        q3_cell = [e for e in rows_survey[3] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
        fill_checkboxes(q3_cell, row['3. 교직 경력은 어떻게 됩니까?'], is_multiple=False)
        
        # Row 4: Q4 (School role/responsibility) - Short Answer
        q4_cell = [e for e in rows_survey[4] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
        fill_text(q4_cell, row['4. 현재 학교에서 담당하고 있는 주요 보직 또는 역할은 무엇입니까? (복수 선택 가능)'])
        
        # Row 5: Q5 (AI usage experience) - Single Choice
        q5_cell = [e for e in rows_survey[5] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
        fill_checkboxes(q5_cell, row['5. 생성형 AI 도구를 업무에 사용해 본 경험은 어느 정도입니까?'], is_multiple=False)
        
        # Row 6: Q6 (AI tools used) - Multiple Choice
        q6_cell = [e for e in rows_survey[6] if e.tag.endswith('}tc') or e.tag == 'tc'][2]
        fill_checkboxes(q6_cell, row['6. 현재 사용하고 있는 AI 도구는 무엇입니까? (복수 선택 가능)'], is_multiple=True)
        
        # Serialize the updated XML
        updated_xml_str = ET.tostring(root, encoding='utf-8')
        # Insert XML declaration
        updated_xml = b'<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + updated_xml_str
        
        # 5. Pack everything back into the target .hwpx (zip) file
        # We copy the template file to the output file first, then replace section0.xml
        import shutil
        shutil.copy2(template_path, output_file_path)
        
        temp_file_path = output_file_path + ".tmp"
        with zipfile.ZipFile(output_file_path, 'r') as z_in:
            with zipfile.ZipFile(temp_file_path, 'w', compression=zipfile.ZIP_DEFLATED) as z_out:
                for item in z_in.infolist():
                    if item.filename == 'Contents/section0.xml':
                        # Write modified XML
                        z_out.writestr(item, updated_xml)
                    else:
                        # Copy original file as-is
                        z_out.writestr(item, z_in.read(item.filename))
                        
        # Replace original file with temporary file
        os.remove(output_file_path)
        os.rename(temp_file_path, output_file_path)
        print(f"Saved: {file_name}")

if __name__ == "__main__":
    generate_hwpx_files()
