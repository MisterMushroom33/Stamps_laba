import json
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from django.conf import settings

from .forms import CONDITION_CHOICES, StampForm

from .models import Stamp

FIELDS = ['title', 'country', 'year', 'face_value',
          'series', 'condition', 'description']
CONDITIONS = dict(CONDITION_CHOICES)

UNIQUE_FIELDS = ['title', 'country', 'year', 'face_value', 'series', 'condition']

SEARCH_FIELDS = ['title', 'country', 'series', 'description']

class DataError(Exception):
    def __init__(self, messages):
        self.messages = [messages] if isinstance(messages, str) else list(messages)
        super().__init__('; '.join(self.messages))


def data_dir():
    path = Path(settings.DATA_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def parse_json(raw):
    try:
        data = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DataError('Файл не является корректным JSON в кодировке UTF-8.')
    if not isinstance(data, dict) or not isinstance(data.get('stamps'), list):
        raise DataError('Корень JSON должен быть объектом со списком "stamps".')
    if not all(isinstance(item, dict) for item in data['stamps']):
        raise DataError('Каждая запись в "stamps" должна быть объектом.')
    return data['stamps']


def parse_xml(raw):
    try:
        root = SafeET.fromstring(raw)
    except (SafeET.ParseError, DefusedXmlException):
        raise DataError('Файл не является корректным и безопасным XML.')
    if root.tag != 'stamps':
        raise DataError('Корневой элемент XML должен называться <stamps>.')
    return [
        {field: (el.findtext(field) or '').strip() for field in FIELDS}
        for el in root.findall('stamp')
    ]


PARSERS = {'.json': parse_json, '.xml': parse_xml}


def validate_items(items):
    if not items:
        raise DataError('В файле нет ни одной записи.')
    cleaned, errors = [], []
    for n, item in enumerate(items, 1):
        if not all(v is None or isinstance(v, (str, int, float)) for v in item.values()):
            errors.append(f'Запись №{n}: значения должны быть строками или числами.')
            continue
        form = StampForm(item)
        if form.is_valid():
            cleaned.append({
                k: (v if isinstance(v, int) else str(v))
                for k, v in form.cleaned_data.items()
            })
        else:
            for field, errs in form.errors.items():
                label = form.fields[field].label
                errors.append(f'Запись №{n}, «{label}»: {"; ".join(errs)}')
    if errors:
        raise DataError(errors)
    return cleaned



def to_json_bytes(stamps):
    return json.dumps({'stamps': stamps}, ensure_ascii=False, indent=2).encode('utf-8')


def to_xml_bytes(stamps):
    root = ET.Element('stamps')
    for stamp in stamps:
        el = ET.SubElement(root, 'stamp')
        for field in FIELDS:
            ET.SubElement(el, field).text = str(stamp.get(field, ''))
    ET.indent(root)
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


SERIALIZERS = {'json': to_json_bytes, 'xml': to_xml_bytes}


def save_stamps(stamps, fmt):
    """Сохраняет записи в файл со сгенерированным именем, возвращает имя."""
    name = f'{uuid.uuid4().hex}.{fmt}'
    (data_dir() / name).write_bytes(SERIALIZERS[fmt](stamps))
    return name

def save_to_db(data):
    """Добавляет марку в БД. Возвращает False, если такая запись уже есть."""
    lookup = {field: data[field] for field in UNIQUE_FIELDS}
    _, created = Stamp.objects.get_or_create(
        defaults={'description': data['description']}, **lookup,
    )
    return created

def search_stamps(query):
    """Поиск без учёта регистра по текстовым полям марок из БД."""
    query = query.strip().casefold()
    stamps = Stamp.objects.all()
    if not query:
        return list(stamps)
    return [
        s for s in stamps
        if any(query in getattr(s, field).casefold() for field in SEARCH_FIELDS)
    ]

def read_all_files():
    result = []
    for path in sorted(data_dir().iterdir()):
        ext = path.suffix.lower()
        if not path.is_file() or ext not in PARSERS:
            continue
        entry = {'name': path.name, 'format': ext[1:].upper(),
                 'stamps': [], 'error': None}
        try:
            stamps = validate_items(PARSERS[ext](path.read_bytes()))
            for s in stamps:
                s['condition_label'] = CONDITIONS[s['condition']]
            entry['stamps'] = stamps
        except DataError as e:
            entry['error'] = '; '.join(e.messages)
        result.append(entry)
    return result