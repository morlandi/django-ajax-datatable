
import datetime
import unittest

from django.contrib.auth import get_user_model
from django.db.models import CharField, DateField, Q
from django.db.models.functions import TruncDate
from django.test import TestCase
from django.utils import timezone

from ajax_datatable import AjaxDatatableView
from ajax_datatable.columns import Column
from ajax_datatable.filters import build_column_filter


class ColumnFilterTest(unittest.TestCase):
    def test_build_column_filter(self):
        model_field = CharField()
        column = Column(model_field=model_field, sort_field="fooo")
        column_spec = {
            'lookup_field': "foo",
        }
        filters = build_column_filter("foo", column, column_spec, "bar", True)
        self.assertEquals(filters, Q(fooofoo='bar'))

    def test_build_column_filter_multiple_field(self):
        """ Search for multiple fields """
        model_field = CharField(choices=[("foo", "boo"), ("far", "bar")])
        column = Column(model_field=model_field, sort_field="fooo")
        column_spec = {
            'lookup_field': "foo",
            'choices': "foo",
        }
        filters = build_column_filter("foo", column, column_spec, ["bar", "boo"], True)
        self.assertEquals(filters, Q(fooo__in=["far", "foo"]))


class CombinedDateSearchTest(TestCase):
    def setUp(self):
        user = get_user_model()
        for day, username in enumerate(['alice', 'bob', 'carol'], start=1):
            joined = timezone.make_aware(datetime.datetime(2026, 3, day, 12))
            user.objects.create(username=username, date_joined=joined)
        self.users = user.objects.all()

    def test_global_search_matches_text_or_datetime(self):
        view = AjaxDatatableView(
            model=get_user_model(),
            column_defs=[{'name': 'username'}, {'name': 'date_joined'}],
            search_values_separator='+',
        )
        view.initialize(None)
        matches = view.filter_queryset_all_columns('alice + 2026-03-02', self.users)
        self.assertCountEqual(matches.values_list('username', flat=True), ['alice', 'bob'])

    def test_date_column_matches_only_valid_dates(self):
        users = self.users.annotate(day=TruncDate('date_joined'))
        column = Column(model_field=DateField(), sort_field='day')
        for terms, expected in [
            (['2026-03-01', '2026-03-03'], ['alice', 'carol']),
            (['foo', 'bar'], []),
            ('2026-03-02', ['bob']),
        ]:
            with self.subTest(terms=terms):
                matches = users.filter(build_column_filter('day', column, {}, terms, False))
                self.assertCountEqual(matches.values_list('username', flat=True), expected)
