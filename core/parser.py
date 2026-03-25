"""文件解析逻辑"""
import re


def read_file(file_path):
    """尝试多种编码读取文件"""
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, LookupError):
            continue
    return None


def parse_markdown(file_path):
    """解析 Markdown 格式的题目文件"""
    content = read_file(file_path)
    if content is None:
        return None, None
    
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    lines = content.split("\n")

    def is_question_heading(text):
        text = text.strip()
        if re.search(r'\d', text): 
            return True
        if '：' in text or ':' in text: 
            return True
        if '？' in text or '?' in text: 
            return True
        return False

    has_h2_questions = any(
        (m := re.match(r'^#{2}\s+(.+)$', l)) and
        not re.match(r'^#{3}', l) and
        is_question_heading(m.group(1))
        for l in lines
    )
    question_level = 2 if has_h2_questions else 3
    new_qs, new_as = [], []
    current_q, current_a_lines = None, []

    def flush():
        if current_q is not None:
            a = "\n".join(current_a_lines).strip()
            new_qs.append(current_q)
            new_as.append(a if a else "（暂无答案）")

    for line in lines:
        m2 = re.match(r'^#{2}\s+(.+)$', line)
        m3 = re.match(r'^#{3}\s+(.+)$', line)
        is_h2 = bool(m2) and not bool(m3)
        is_h3 = bool(m3)
        if question_level == 2 and is_h2:
            heading = m2.group(1).strip()
            flush()
            current_q, current_a_lines = (heading, []) if is_question_heading(heading) else (None, [])
        elif question_level == 3 and is_h3:
            heading = m3.group(1).strip()
            flush()
            current_q, current_a_lines = (heading, []) if is_question_heading(heading) else (None, [])
        elif question_level == 3 and is_h2:
            flush()
            current_q, current_a_lines = None, []
        else:
            if current_q is not None:
                current_a_lines.append(line)
    flush()

    return new_qs if new_qs else None, new_as if new_qs else None


def parse_text(file_path):
    """解析 TXT 格式的题目文件"""
    content = read_file(file_path)
    if content is None:
        return None, None, 0
    
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    blocks = content.split("\n\n")
    new_qs, new_as, skipped = [], [], 0
    
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        blines = block.split("\n")
        q_line = next((l for l in blines if l.startswith("题目：") or l.startswith("题目:")), None)
        a_line = next((l for l in blines if l.startswith("答案：") or l.startswith("答案:")), None)
        if q_line and a_line:
            new_qs.append(q_line.replace("题目：", "", 1).replace("题目:", "", 1).strip())
            new_as.append(a_line.replace("答案：", "", 1).replace("答案:", "", 1).strip())
        else:
            skipped += 1
    
    return (new_qs if new_qs else None, new_as if new_qs else None, skipped)


def validate_exported_markdown(file_path, expected_count=None):
    """校验导出的 Markdown 是否可被当前解析器正确解析。"""
    qs, ans = parse_markdown(file_path)
    parsed_count = len(qs) if qs else 0

    if expected_count is None:
        return {
            "ok": parsed_count > 0,
            "parsed_count": parsed_count,
            "expected_count": None,
            "message": "解析成功" if parsed_count > 0 else "未解析到任何题目",
        }

    ok = parsed_count == expected_count
    return {
        "ok": ok,
        "parsed_count": parsed_count,
        "expected_count": expected_count,
        "message": "解析数量一致" if ok else f"解析数量不一致：期望 {expected_count}，实际 {parsed_count}",
    }
