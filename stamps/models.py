from django.db import models

CONDITION_CHOICES = [
    ('new', 'Негашёная'),
    ('used', 'Гашёная'),
]


class Stamp(models.Model):
    title = models.CharField('Название марки', max_length=100)
    country = models.CharField('Страна', max_length=60)
    year = models.PositiveIntegerField('Год выпуска')
    face_value = models.DecimalField('Номинал', max_digits=10, decimal_places=2)
    series = models.CharField('Серия', max_length=100, blank=True)
    condition = models.CharField('Состояние', max_length=4, choices=CONDITION_CHOICES)
    description = models.TextField('Описание', max_length=500, blank=True)

    class Meta:
        verbose_name = 'марка'
        verbose_name_plural = 'марки'
        ordering = ['title', 'year']
        constraints = [
            models.UniqueConstraint(
                fields=['title', 'country', 'year', 'face_value', 'series', 'condition'],
                name='unique_stamp',
            ),
        ]

    def __str__(self):
        return f'{self.title} ({self.country}, {self.year})'