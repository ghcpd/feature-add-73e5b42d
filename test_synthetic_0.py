"""Synthetic tests for JSON serialization of date objects in Flask.

These tests verify that Flask's JSON serialization correctly handles
both ``datetime.date`` and ``datetime.datetime`` objects when used
through ``flask.jsonify`` and the lower-level ``flask.json.dumps``.
"""

import datetime

import flask
from werkzeug.http import http_date


def _make_app():
    app = flask.Flask(__name__)
    app.config["TESTING"] = True
    return app


def test_jsonify_date_only():
    """Returning a bare ``datetime.date`` via ``jsonify`` must produce an
    RFC-822 date string, exactly like ``datetime.datetime``."""
    app = _make_app()

    @app.route("/")
    def index():
        return flask.jsonify(value=datetime.date(1975, 1, 5))

    with app.test_client() as client:
        resp = client.get("/")
        data = resp.get_json()
        assert data is not None, "Response should be valid JSON"
        assert "value" in data
        assert data["value"] == http_date(datetime.date(1975, 1, 5))


def test_jsonify_datetime_still_works():
    """``datetime.datetime`` objects must continue to serialize via ``jsonify``."""
    app = _make_app()

    @app.route("/")
    def index():
        return flask.jsonify(value=datetime.datetime(1973, 3, 11, 6, 30, 45))

    with app.test_client() as client:
        resp = client.get("/")
        data = resp.get_json()
        assert data is not None
        assert data["value"] == http_date(datetime.datetime(1973, 3, 11, 6, 30, 45))


def test_json_dumps_date_outside_app_context():
    """``flask.json.dumps`` should serialize ``datetime.date`` even without
    an active application context."""
    d = datetime.date(2000, 6, 15)
    result = flask.json.dumps(d)
    assert result == f'"{http_date(d)}"'


def test_json_dumps_date_inside_app_context():
    """``flask.json.dumps`` should serialize ``datetime.date`` inside an
    application context as well."""
    app = _make_app()

    with app.app_context():
        d = datetime.date(2000, 6, 15)
        result = flask.json.dumps(d)
        assert result == f'"{http_date(d)}"'


def test_date_round_trip_through_jsonify():
    """A ``datetime.date`` value round-tripped through ``jsonify`` must
    equal the ``http_date`` representation, confirming no ``TypeError``
    is raised at any point in the serialization pipeline."""
    app = _make_app()
    dates = [
        datetime.date(1999, 12, 31),
        datetime.date(2024, 2, 29),
        datetime.date(2000, 1, 1),
    ]

    for i, d in enumerate(dates):
        endpoint = f"date_view_{i}"

        def make_view(date_val):
            def view():
                return flask.jsonify(value=date_val)
            return view

        app.add_url_rule(f"/d{i}", endpoint=endpoint, view_func=make_view(d))

    with app.test_client() as client:
        for i, d in enumerate(dates):
            resp = client.get(f"/d{i}")
            assert resp.status_code == 200, (
                f"Expected 200 for date {d}, got {resp.status_code}"
            )
            assert resp.get_json()["value"] == http_date(d)
