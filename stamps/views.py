from pathlib import Path

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import StampSaveForm, UploadForm
from .models import Stamp
from .services import (PARSERS, DataError, read_all_files,
                       save_stamps, save_to_db, search_stamps,
                       validate_items)


def stamp_add(request):
    form = StampSaveForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        data = dict(form.cleaned_data)
        storage = data.pop('storage')
        fmt = data.pop('file_format')
        if storage == 'db':
            if save_to_db(data):
                messages.success(request, 'Марка сохранена в базу данных.')
                return redirect(reverse('stamp_list') + '?source=db')
            messages.error(request, 'Такая марка уже есть в базе данных, запись не добавлена.')
        else:
            stamp = {k: (v if isinstance(v, int) else str(v)) for k, v in data.items()}
            name = save_stamps([stamp], fmt)
            messages.success(request, f'Данные сохранены в файл {name}.')
            return redirect('stamp_list')
    return render(request, 'stamps/form.html', {
        'form': form, 'title': 'Добавить марку', 'button': 'Сохранить',
    })


def stamp_upload(request):
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        uploaded = form.cleaned_data['file']
        ext = Path(uploaded.name).suffix.lower()
        try:
            stamps = validate_items(PARSERS[ext](uploaded.read()))
        except DataError as e:
            for msg in e.messages:
                messages.error(request, msg)
            messages.error(request, 'Файл не прошёл проверку и был отклонён (не сохранён).')
        else:
            name = save_stamps(stamps, ext[1:])
            messages.success(request, f'Файл принят и сохранён как {name}.')
            return redirect('stamp_list')
    return render(request, 'stamps/form.html', {
        'form': form, 'title': 'Загрузить файл', 'button': 'Загрузить',
        'multipart': True,
    })


def stamp_list(request):
    source = request.GET.get('source', 'files')
    if source == 'db':
        return render(request, 'stamps/list.html', {
            'source': 'db', 'stamps': Stamp.objects.all(),
        })
    return render(request, 'stamps/list.html', {
        'source': 'files', 'files': read_all_files(),
    })

    def stamp_search(request):
    stamps = search_stamps(request.GET.get('q', ''))
    return render(request, 'stamps/_stamp_rows.html', {'stamps': stamps})