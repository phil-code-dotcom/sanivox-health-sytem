import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.upload_analysis import (
    MAX_UPLOAD_BYTES,
    MAX_UPLOAD_SYSTEMS,
    analyze_upload,
    parse_upload,
)


VALID_CSV = """system_id,system_name,country,period,icu_occupancy_pct,ed_4hr_pct,elective_wait_weeks
SYS-001,Example System,Example Country,2020-Q1,70,90,4
SYS-001,Example System,Example Country,2020-Q2,80,82,6
SYS-002,Second System,Example Country,2020-Q1,60,88,8
SYS-002,Second System,Example Country,2020-Q2,65,86,9
"""


@pytest.fixture
def api_client():
    with TestClient(app) as client:
        yield client


def test_parse_upload_accepts_utf8_bom_and_calculates_trends():
    rows = parse_upload(("\ufeff" + VALID_CSV).encode("utf-8"))
    result = analyze_upload(VALID_CSV.encode("utf-8"))

    assert len(rows) == 4
    assert result["system_count"] == 2
    first_system = result["summaries"][0]
    assert first_system["mean_icu_occupancy_pct"] == 75
    assert first_system["change_icu_occupancy_pct"] == 10
    assert first_system["change_ed_4hr_pct"] == -8
    assert first_system["change_elective_wait_weeks"] == 2


def test_upload_template_is_downloadable(api_client):
    response = api_client.get("/api/upload/template")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment; filename=sanivox-upload-template.csv" in response.headers["content-disposition"]
    assert response.text.startswith("system_id,system_name,country,period,")


def test_preview_validates_upload_and_returns_limited_sample(api_client):
    response = api_client.post(
        "/api/upload/preview",
        content=VALID_CSV,
        headers={"content-type": "text/csv"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["row_count"] == 4
    assert response.json()["data"]["system_count"] == 2
    assert len(response.json()["data"]["preview"]) == 4


@pytest.mark.parametrize(
    ("csv_text", "expected_error"),
    [
        (
            "system_id,system_name,country,period,icu_occupancy_pct,ed_4hr_pct\n"
            "SYS-001,Example,Country,2020-Q1,70,90\n",
            "Missing columns: elective_wait_weeks.",
        ),
        (
            VALID_CSV.replace(
                "elective_wait_weeks\n",
                "elective_wait_weeks,notes\n",
                1,
            ),
            "Unsupported columns: notes.",
        ),
        (
            VALID_CSV.replace(
                "SYS-001,Example System,Example Country,2020-Q2,80,82,6",
                "SYS-001,Example System,Example Country,2020-Q1,80,82,6",
            ),
            "duplicates system_id and period",
        ),
        (
            VALID_CSV.replace(",70,90,4", ",101,90,4"),
            "out-of-range value for icu_occupancy_pct",
        ),
        (
            VALID_CSV.replace("2020-Q2", "2020-Q5"),
            "invalid period",
        ),
    ],
)
def test_upload_rejects_invalid_csv(api_client, csv_text, expected_error):
    response = api_client.post(
        "/api/upload/analyze",
        content=csv_text,
        headers={"content-type": "text/csv"},
    )

    assert response.status_code == 422
    assert expected_error in response.json()["detail"]


def test_upload_requires_two_periods_per_system(api_client):
    csv_text = "\n".join(VALID_CSV.splitlines()[:2]) + "\n"
    response = api_client.post(
        "/api/upload/analyze",
        content=csv_text,
        headers={"content-type": "text/csv"},
    )

    assert response.status_code == 422
    assert "at least two different periods" in response.json()["detail"]


def test_upload_enforces_content_type_and_size_limit(api_client):
    wrong_type = api_client.post(
        "/api/upload/preview",
        content=VALID_CSV,
        headers={"content-type": "application/json"},
    )
    oversized = api_client.post(
        "/api/upload/preview",
        content=b"a" * (MAX_UPLOAD_BYTES + 1),
        headers={"content-type": "text/csv"},
    )

    assert wrong_type.status_code == 415
    assert oversized.status_code == 413


def test_upload_enforces_system_limit(api_client):
    rows = [
        "system_id,system_name,country,period,icu_occupancy_pct,ed_4hr_pct,elective_wait_weeks"
    ]
    rows.extend(
        f"SYS-{index:04},System {index},Example Country,2020-Q1,70,90,4"
        for index in range(MAX_UPLOAD_SYSTEMS + 1)
    )
    response = api_client.post(
        "/api/upload/preview",
        content="\n".join(rows),
        headers={"content-type": "text/csv"},
    )

    assert response.status_code == 422
    assert "exceeds the 500-system limit" in response.json()["detail"]
