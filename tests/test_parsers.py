import json
from io import BytesIO

import pytest
from rest_framework.exceptions import ParseError

from rest_framework_json_api.parsers import JSONParser
from rest_framework_json_api.utils import format_value
from tests.views import BasicModelViewSet


class TestJSONParser:
    @pytest.fixture
    def parser(self):
        return JSONParser()

    @pytest.fixture
    def parse(self, parser):
        def parse_wrapper(data, parser_context):
            stream = BytesIO(json.dumps(data).encode("utf-8"))
            return parser.parse(stream, None, parser_context)

        return parse_wrapper

    @pytest.fixture
    def parser_context(self, rf):
        return {"request": rf.post("/"), "kwargs": {}, "view": BasicModelViewSet()}

    @pytest.mark.parametrize(
        "format_field_names",
        [
            False,
            "dasherize",
            "camelize",
            "capitalize",
            "underscore",
        ],
    )
    def test_parse_formats_field_names(
        self,
        settings,
        format_field_names,
        parse,
        parser_context,
    ):
        settings.JSON_API_FORMAT_FIELD_NAMES = format_field_names

        data = {
            "data": {
                "id": "123",
                "type": "BasicModel",
                "attributes": {
                    format_value("test_attribute", format_field_names): "test-value"
                },
                "relationships": {
                    format_value("test_relationship", format_field_names): {
                        "data": {"type": "TestRelationship", "id": "123"}
                    }
                },
            }
        }

        result = parse(data, parser_context)
        assert result == {
            "id": "123",
            "type": "BasicModel",
            "test_attribute": "test-value",
            "test_relationship": {"id": "123", "type": "TestRelationship"},
        }

    def test_parse_extracts_meta(self, parse, parser_context):
        data = {
            "data": {
                "type": "BasicModel",
            },
            "meta": {"random_key": "random_value"},
        }

        result = parse(data, parser_context)
        assert result["_meta"] == data["meta"]

    def test_parse_with_default_arguments(self, parse):
        data = {
            "data": {
                "type": "BasicModel",
            },
        }
        result = parse(data, None)
        assert result == {"type": "BasicModel"}

    def test_parse_preserves_json_value_field_names(
        self, settings, parse, parser_context
    ):
        settings.JSON_API_FORMAT_FIELD_NAMES = "dasherize"

        data = {
            "data": {
                "type": "BasicModel",
                "attributes": {"json-value": {"JsonKey": "JsonValue"}},
            },
        }

        result = parse(data, parser_context)
        assert result["json_value"] == {"JsonKey": "JsonValue"}

    def test_parse_raises_error_on_empty_data(self, parse, parser_context):
        data = []

        with pytest.raises(ParseError) as excinfo:
            parse(data, parser_context)
        assert "Received document does not contain primary data" == str(excinfo.value)

    def test_parse_fails_on_list_of_objects(self, parse, parser_context):
        data = {
            "data": [
                {
                    "type": "BasicModel",
                    "attributes": {"json-value": {"JsonKey": "JsonValue"}},
                }
            ],
        }

        with pytest.raises(ParseError) as excinfo:
            parse(data, parser_context)

        assert (
            "Received data is not a valid JSON:API Resource Identifier Object"
            == str(excinfo.value)
        )

    def test_parse_fails_when_id_is_missing_on_patch(self, rf, parse, parser_context):
        parser_context["request"] = rf.patch("/")
        data = {
            "data": {
                "type": "BasicModel",
            },
        }

        with pytest.raises(ParseError) as excinfo:
            parse(data, parser_context)

        assert "The resource identifier object must contain an 'id' member" == str(
            excinfo.value
        )

    @pytest.mark.parametrize(
        "relationship",
        [
            None,
            "test-relationship",
            1,
            1.5,
            True,
            [],
            [{"type": "TestRelationship", "id": "123"}],
        ],
        ids=["null", "string", "integer", "float", "boolean", "empty list", "list"],
    )
    def test_parse_fails_on_malformed_relationship(
        self, parse, parser_context, relationship
    ):
        """A relationship must be a relationship object, not any other value."""
        data = {
            "data": {
                "type": "BasicModel",
                "relationships": {"test_relationship": relationship},
            },
        }

        with pytest.raises(ParseError) as excinfo:
            parse(data, parser_context)

        assert (
            "Received relationship 'test_relationship' is not a valid "
            "JSON:API Relationship Object" == str(excinfo.value)
        )

    @pytest.mark.parametrize(
        "relationships",
        ["relationships", 1, True, [{"data": None}]],
        ids=["string", "integer", "boolean", "list"],
    )
    def test_parse_fails_on_malformed_relationships_member(
        self, parse, parser_context, relationships
    ):
        data = {
            "data": {
                "type": "BasicModel",
                "relationships": relationships,
            },
        }

        with pytest.raises(ParseError) as excinfo:
            parse(data, parser_context)

        assert (
            "Received 'relationships' member is not a valid JSON:API "
            "Relationships Object" == str(excinfo.value)
        )

    @pytest.mark.parametrize(
        "attributes",
        ["attributes", 1, True, [1, 2], [["text", "Text"]]],
        ids=["string", "integer", "boolean", "list of scalars", "list of pairs"],
    )
    def test_parse_fails_on_malformed_attributes_member(
        self, parse, parser_context, attributes
    ):
        data = {
            "data": {
                "type": "BasicModel",
                "attributes": attributes,
            },
        }

        with pytest.raises(ParseError) as excinfo:
            parse(data, parser_context)

        assert (
            "Received 'attributes' member is not a valid JSON:API "
            "Attributes Object" == str(excinfo.value)
        )

    @pytest.mark.parametrize(
        "member",
        [None, [], {}, 0, ""],
        ids=["null", "empty list", "empty object", "zero", "empty string"],
    )
    def test_parse_treats_falsy_members_as_absent(self, parse, parser_context, member):
        """A falsy `attributes`/`relationships` member still means no member."""
        data = {
            "data": {
                "type": "BasicModel",
                "attributes": member,
                "relationships": member,
            },
        }

        result = parse(data, parser_context)

        assert result == {"type": "BasicModel"}
