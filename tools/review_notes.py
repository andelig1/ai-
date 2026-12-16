"""Editor-only review notes. Never store these in work/zh or the game tree."""
import json
import os
import tempfile


def load_notes(path):
    try:
        with open(path, encoding='utf-8-sig') as stream:
            data = json.load(stream)
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict) or data.get('version') != 1:
        raise ValueError('备注文件格式不正确（需要 version: 1）')
    notes = data.get('notes')
    if not isinstance(notes, dict):
        raise ValueError('备注文件缺少 notes 对象')
    for uid, note in notes.items():
        if (not isinstance(note, dict) or not isinstance(note.get('text'), str)
                or note.get('status') not in ('pending', 'resolved', 'skipped')
                or ('translation' in note and not isinstance(note['translation'], str))):
            raise ValueError('备注格式不正确：%s' % uid)
    return notes


def save_note(path, uid, note):
    # Read again so marking one note never erases notes added since startup.
    notes = load_notes(path)
    notes[uid] = note
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.review-notes-', suffix='.tmp', dir=folder)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            json.dump({'version': 1, 'notes': notes}, stream,
                      ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return notes


def note_state(note, translation):
    if not note:
        return ''
    if 'translation' in note and note['translation'] != translation:
        return '译文已变'
    return {'resolved': '已审', 'skipped': '未处理'}.get(note['status'], '待审')
