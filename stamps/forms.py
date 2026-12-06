from datetime import date
from decimal import Decimal
from pathlib import Path

from django import forms
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError

from .models import CONDITION_CHOICES, Stamp

FORMAT_CHOICES = [
    ('json', 'JSON'),
    ('xml', 'XML'),
]

MAX_UPLOAD_SIZE = 1024 * 1024  # 1 МБ


class BootstrapFormMixin:
    """Добавляет полям формы CSS-классы Bootstrap."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css = 'form-select' if isinstance(widget, forms.Select) else 'form-control'
            widget.attrs['class'] = f"{widget.attrs.get('class', '')} {css}".strip()


class StampForm(BootstrapFormMixin, forms.Form):
    title = forms.CharField(label='Название марки', max_length=100)
    country = forms.CharField(label='Страна', max_length=60)
    year = forms.IntegerField(label='Год выпуска', min_value=1840)
    face_value = forms.DecimalField(
        label='Номинал', min_value=Decimal('0.01'),
        max_digits=10, decimal_places=2,
    )
    series = forms.CharField(label='Серия', max_length=100, required=False)
    condition = forms.ChoiceField(label='Состояние', choices=CONDITION_CHOICES)
    description = forms.CharField(
        label='Описание', max_length=500, required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    def clean_year(self):
        year = self.cleaned_data['year']
        if year > date.today().year:
            raise ValidationError('Год не может быть в будущем.')
        return year


STORAGE_CHOICES = [
    ('file', 'В файл'),
    ('db', 'В базу данных'),
]


class StampSaveForm(StampForm):
    storage = forms.ChoiceField(
        label='Куда сохранить', choices=STORAGE_CHOICES, initial='file',
    )
    file_format = forms.ChoiceField(
        label='Формат файла', choices=FORMAT_CHOICES, required=False,
    )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('storage') == 'file' and not cleaned.get('file_format'):
            self.add_error('file_format', 'Выберите формат файла.')
        return cleaned


class StampEditForm(BootstrapFormMixin, forms.ModelForm):
    year = forms.IntegerField(label='Год выпуска', min_value=1840)
    face_value = forms.DecimalField(
        label='Номинал', min_value=Decimal('0.01'),
        max_digits=10, decimal_places=2,
    )

    class Meta:
        model = Stamp
        fields = ['title', 'country', 'year', 'face_value',
                  'series', 'condition', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}
        error_messages = {
            NON_FIELD_ERRORS: {
                'unique_together': 'Такая марка уже есть в базе данных.',
            },
        }

    def clean_year(self):
        year = self.cleaned_data['year']
        if year > date.today().year:
            raise ValidationError('Год не может быть в будущем.')
        return year


class UploadForm(BootstrapFormMixin, forms.Form):
    file = forms.FileField(label='Файл JSON или XML')

    def clean_file(self):
        f = self.cleaned_data['file']
        if Path(f.name).suffix.lower() not in ('.json', '.xml'):
            raise ValidationError('Допустимы только файлы .json и .xml.')
        if f.size > MAX_UPLOAD_SIZE:
            raise ValidationError('Файл слишком большой (максимум 1 МБ).')
        return f