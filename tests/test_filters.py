import pytest
from django import forms
from django.urls import reverse
from django_filters import rest_framework as django_filters
from django_filters.fields import RangeField
from django_filters.widgets import RangeWidget
from inline_snapshot import snapshot
from rest_framework import status

from tests.models import (
    BasicModel,
    ForeignKeySource,
    ForeignKeyTarget,
    NestedRelatedSource,
)
from tests.serializers import NestedRelatedSourceSerializer
from tests.views import BasicModelViewSet


class CustomRangeWidget(RangeWidget):
    suffixes = ["lower", "upper"]


class IdRangeFilterSet(django_filters.FilterSet):
    id_range = django_filters.RangeFilter(field_name="id")
    custom_id_range = django_filters.RangeFilter(
        field_name="id", widget=CustomRangeWidget
    )

    class Meta:
        model = BasicModel
        fields = ()


@pytest.mark.urls("tests.urls")
class TestDjangoFilterBackend:
    @pytest.fixture
    def range_filter_url(self, monkeypatch):
        monkeypatch.setattr(
            BasicModelViewSet, "filterset_class", IdRangeFilterSet, raising=False
        )
        return reverse("basicmodel-list")

    @pytest.mark.parametrize(
        "lower_param,upper_param",
        [
            ("filter[id_range_min]", "filter[id_range_max]"),
            ("filter[custom_id_range_lower]", "filter[custom_id_range_upper]"),
        ],
    )
    def test_filter_range(self, db, client, range_filter_url, lower_param, upper_param):
        for pk in (1, 2, 3, 4):
            BasicModel.objects.create(pk=pk)

        response = client.get(
            range_filter_url, {lower_param: 2, upper_param: 3, "page[size]": 4}
        )

        assert response.status_code == status.HTTP_200_OK, response.content
        assert sorted(item["id"] for item in response.json()["data"]) == ["2", "3"]

    def test_filter_range_invalid_suffix(self, db, client, range_filter_url):
        response = client.get(range_filter_url, {"filter[id_range_unknown]": 2})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        error = response.json()["errors"][0]
        assert error["detail"] == "invalid filter[id_range_unknown]"

    def test_form_field_without_filter(self, client, range_filter_url, monkeypatch):
        class ExtraFieldForm(forms.Form):
            helper = RangeField(required=False)

        monkeypatch.setattr(IdRangeFilterSet._meta, "form", ExtraFieldForm)
        response = client.get(range_filter_url, {"filter[helper_min]": 2})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["errors"][0]["detail"] == "invalid filter[helper_min]"


@pytest.mark.urls("tests.urls")
class TestOrderingFilter:
    @pytest.mark.parametrize(
        "sort_param,expected",
        [
            # ascending sort
            ("text", ["1", "2", "3"]),
            # descending sort
            ("-text", ["3", "2", "1"]),
            # descending sort with two dashes should work
            ("--text", ["3", "2", "1"]),
        ],
    )
    def test_sort(self, db, client, sort_param, expected):
        BasicModel.objects.create(text="1")
        BasicModel.objects.create(text="3")
        BasicModel.objects.create(text="2")

        url = reverse("basicmodel-list")
        response = client.get(url, {"sort": sort_param, "page[size]": 3})
        result = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert [d["attributes"]["text"] for d in result["data"]] == expected

    @pytest.mark.parametrize(
        "sort_param,error",
        [
            (
                "nonesuch,text,-not-a-field",
                ["invalid sort parameters: nonesuch,-not-a-field"],
            )
        ],
    )
    def test_sort_invalid(self, db, client, sort_param, error):
        url = reverse("basicmodel-list")
        response = client.get(url, {"sort": sort_param, "page[size]": 3})
        result = response.json()

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert [e["detail"] for e in result["errors"]] == error

    @pytest.mark.parametrize(
        "format_type,sort_param,expected",
        [
            (False, "long_text", ["1", "2", "3"]),
            (False, "-long_text", ["3", "2", "1"]),
            ("underscore", "long_text", ["1", "2", "3"]),
            ("underscore", "-long_text", ["3", "2", "1"]),
            ("dasherize", "long-text", ["1", "2", "3"]),
            ("dasherize", "-long-text", ["3", "2", "1"]),
            ("camelize", "longText", ["1", "2", "3"]),
            ("camelize", "-longText", ["3", "2", "1"]),
            ("capitalize", "LongText", ["1", "2", "3"]),
            ("capitalize", "-LongText", ["3", "2", "1"]),
        ],
    )
    def test_sort_format(self, db, client, settings, format_type, sort_param, expected):
        settings.JSON_API_FORMAT_FIELD_NAMES = format_type

        BasicModel.objects.create(long_text="1")
        BasicModel.objects.create(long_text="3")
        BasicModel.objects.create(long_text="2")

        url = reverse("basicmodel-list")
        response = client.get(url, {"sort": sort_param, "page[size]": 3})
        result = response.json()

        assert response.status_code == status.HTTP_200_OK
        values = [d["attributes"][sort_param.lstrip("-")] for d in result["data"]]
        assert values == expected

    @pytest.mark.parametrize(
        "sort_param,expected",
        [
            ("target.name,name", ["1", "2", "3"]),
            ("-target.name,-name", ["3", "2", "1"]),
            ("target__name,name", ["1", "2", "3"]),
            ("-target__name,-name", ["3", "2", "1"]),
        ],
    )
    def test_sort_related(self, db, client, sort_param, expected):
        ForeignKeySource.objects.create(
            name="3", target=ForeignKeyTarget.objects.create(name="3")
        )
        ForeignKeySource.objects.create(
            name="1", target=ForeignKeyTarget.objects.create(name="1")
        )
        ForeignKeySource.objects.create(
            name="2", target=ForeignKeyTarget.objects.create(name="1")
        )

        url = reverse("foreignkeysource-list")
        response = client.get(url, {"sort": sort_param, "page[size]": 3})
        result = response.json()

        assert response.status_code == status.HTTP_200_OK
        values = [d["attributes"]["name"] for d in result["data"]]
        assert values == expected


@pytest.mark.urls("tests.urls")
class TestIncludedResourcesValidation:
    @pytest.mark.parametrize(
        "include_value,errors",
        [
            # invalid include
            (
                "invalid",
                snapshot(
                    {
                        "errors": [
                            {
                                "detail": (
                                    "This endpoint does not support "
                                    "the include parameter for path invalid"
                                ),
                                "status": "400",
                                "code": "parse_error",
                            }
                        ]
                    }
                ),
            ),
            # includes are valid relations but not defined in include_serializers
            (
                "m2m_sources,m2m_sources.targets",
                snapshot(
                    {
                        "errors": [
                            {
                                "detail": (
                                    "This endpoint does not support "
                                    "the include parameter for path m2m_sources"
                                ),
                                "status": "400",
                                "code": "parse_error",
                            }
                        ]
                    }
                ),
            ),
        ],
    )
    def test_validate_included_resources(
        self,
        client,
        nested_related_source,
        django_assert_num_queries,
        monkeypatch,
        include_value,
        errors,
    ):
        monkeypatch.setattr(NestedRelatedSourceSerializer, "included_serializers", {})

        with django_assert_num_queries(0):
            url = reverse("nestedrelatedsource-list")
            response = client.get(url, data={"include": include_value})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json() == errors

    def test_prefetch_includes(
        self,
        client,
        nested_related_source,
        foreign_key_source,
        foreign_key_target,
        many_to_many_targets,
        many_to_many_sources,
        django_assert_num_queries,
    ):
        # need a second nested related source for proper query testing
        source = NestedRelatedSource.objects.create(
            fk_source=foreign_key_source, fk_target=foreign_key_target
        )
        source.m2m_targets.add(*many_to_many_targets)
        source.m2m_sources.add(*many_to_many_sources)

        with django_assert_num_queries(5):
            url = reverse("nestedrelatedsource-list")
            response = client.get(
                url,
                data={
                    "include": "m2m_sources,m2m_sources.targets,m2m_targets",
                    "page[size]": 2,
                },
            )
        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()["data"]) == 2
