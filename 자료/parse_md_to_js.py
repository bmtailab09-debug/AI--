import re
import json

def parse_md():
    filepath = r"c:\Users\user\Desktop\AI연수\자료\설비보전기사 필기 모의고사 260721.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Split by subject
    subjects = re.split(r'## (제\d+과목: [^\n\)]+(?:\([^\)]+\))?)', content)
    
    questions = []
    
    # subjects will be [header_stuff, subject1_title, subject1_content, subject2_title, subject2_content, ...]
    for i in range(1, len(subjects), 2):
        subject_title = subjects[i].strip()
        # Clean subject title
        subject_title = re.sub(r'\s*\(\s*문항\s*\d+~\d+\s*\)?', '', subject_title).strip()
        subject_title = re.sub(r'\s*$', '', subject_title).strip()
        subject_content = subjects[i+1]
        
        # Split subject content by questions
        # Question pattern: ### \d+\. ...
        q_blocks = re.split(r'### (\d+)\. ', subject_content)
        
        # q_blocks will be [intro_stuff, q1_num, q1_content, q2_num, q2_content, ...]
        for j in range(1, len(q_blocks), 2):
            q_num = int(q_blocks[j])
            q_text_and_details = q_blocks[j+1].strip()
            
            # Extract question text: up to options or answer block
            # Options start with ①
            opt_start = q_text_and_details.find('①')
            if opt_start == -1:
                continue
                
            q_text = q_text_and_details[:opt_start].strip()
            
            # Extract options
            options_text = q_text_and_details[opt_start:]
            # We want to extract ① ..., ② ..., ③ ..., ④ ...
            # Let's search for the patterns
            opt1_match = re.search(r'①\s*(.*?)(?=②|③|④|\* \*\*정답|\Z)', options_text, re.DOTALL)
            opt2_match = re.search(r'②\s*(.*?)(?=①|③|④|\* \*\*정답|\Z)', options_text, re.DOTALL)
            opt3_match = re.search(r'③\s*(.*?)(?=①|②|④|\* \*\*정답|\Z)', options_text, re.DOTALL)
            opt4_match = re.search(r'④\s*(.*?)(?=①|②|③|\* \*\*정답|\Z)', options_text, re.DOTALL)
            
            options = [
                opt1_match.group(1).strip() if opt1_match else "",
                opt2_match.group(1).strip() if opt2_match else "",
                opt3_match.group(1).strip() if opt3_match else "",
                opt4_match.group(1).strip() if opt4_match else ""
            ]
            
            # Clean trailing spaces/backslashes/newlines from options
            for k in range(len(options)):
                options[k] = options[k].replace('  \n', '\n').strip()
                # Remove trailing newlines or md linebreaks
                options[k] = re.sub(r'\s*\\$', '', options[k]) # remove markdown linebreaks if any
                options[k] = options[k].strip()

            # Extract answer
            ans_match = re.search(r'\*\s*\*\*정답:\*\*\s*([①②③④\d]+)', q_text_and_details)
            ans_str = ans_match.group(1).strip() if ans_match else ""
            
            # Convert circle number to integer 1-4
            ans_map = {'①': 1, '②': 2, '③': 3, '④': 4, '1': 1, '2': 2, '3': 3, '4': 4}
            answer = ans_map.get(ans_str, 0)
            
            # Extract explanation
            exp_match = re.search(r'\*\s*\*\*상세 해설:\*\*\s*(.*?)(?=\*\s*\*\*학습 포인트|\Z|\n\s*\n\s*\*)', q_text_and_details, re.DOTALL)
            explanation = exp_match.group(1).strip() if exp_match else ""
            explanation = re.sub(r'\s*---\s*$', '', explanation).strip()
            
            # Extract study point if any
            sp_match = re.search(r'\*\s*\*\*학습 포인트:\*\*\s*(.*?)(?=\Z|\n\s*\n\s*\*)', q_text_and_details, re.DOTALL)
            study_point = sp_match.group(1).strip() if sp_match else ""
            study_point = re.sub(r'\s*---\s*$', '', study_point).strip()
            
            questions.append({
                "id": q_num,
                "subject": subject_title,
                "question": q_text,
                "options": options,
                "answer": answer,
                "explanation": explanation,
                "studyPoint": study_point
            })
            
    # Write to questions_data.js
    js_content = f"const QUESTIONS = {json.dumps(questions, ensure_ascii=False, indent=2)};"
    with open(r"c:\Users\user\Desktop\AI연수\자료\questions_data.js", "w", encoding="utf-8") as f:
        f.write(js_content)
        
    print(f"Successfully parsed {len(questions)} questions!")

if __name__ == "__main__":
    parse_md()
