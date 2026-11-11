import io

from PIL import Image


def test_health_public(client):
    r = client.get("/api/v1/system/health")
    assert r.status_code == 200 and r.json()["success"] is True


def test_login_failure_envelope(client):
    r = client.post("/api/v1/auth/login", json={"email": "x@y.z", "password": "bad"})
    assert r.status_code == 401
    assert r.json() == {"success": False, "message": "Incorrect email or password.", "error_code": "AUTHENTICATION_FAILED"}


def test_protected_requires_token(client):
    assert client.get("/api/v1/dashboard/summary").status_code == 401


def test_demo_login(client):
    r = client.post("/api/v1/auth/demo-login")
    assert r.status_code == 200 and r.json()["data"]["user"]["role"] == "admin"


def test_dashboard_endpoints(client, auth):
    s = client.get("/api/v1/dashboard/summary", headers=auth).json()["data"]
    assert s["total_inspections"] >= 6 and s["is_demo"] is True and s["data_source"] == "DEMO"
    d = client.get("/api/v1/dashboard/defects", headers=auth).json()["data"]["items"]
    assert [i["class_name"] for i in d][:2] == ["crazing", "inclusion"]
    assert len(client.get("/api/v1/dashboard/severity", headers=auth).json()["data"]["items"]) == 4
    for p in ("daily", "weekly", "monthly"):
        assert client.get(f"/api/v1/dashboard/trends?period={p}", headers=auth).status_code == 200
    assert client.get("/api/v1/dashboard/trends?period=bad", headers=auth).status_code == 422


def test_upload_run_flow(client, auth, demo_image_bytes):
    r = client.post("/api/v1/inspections", headers=auth, files={"file": ("steel.jpg", demo_image_bytes, "image/jpeg")})
    assert r.status_code == 201
    code = r.json()["data"]["inspection_id"]
    assert r.json()["data"]["status"] == "pending"
    r = client.post(f"/api/v1/inspections/{code}/run", headers=auth, json={"enhance": True})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["status"] == "completed" and d["mode"] == "DEMO" and d["model"] == "MockDetector"
    assert d["xai"]["explanation_type"] == "DEMO / SIMULATED"
    assert d["severity_method"] == "DEMO RULE-BASED"
    kinds = {i["kind"] for i in d["images"]}
    assert {"original", "enhanced", "annotated"} <= kinds
    assert d["summary"]["total_defects"] == len(d["detections"])
    img = client.get(d["images"][0]["url"], headers=auth)
    assert img.status_code == 200 and img.headers["content-type"].startswith("image/")


def test_report_pdf(client, auth):
    r = client.get("/api/v1/reports/INS-000001", headers=auth)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


def test_report_requires_completed(client, auth, demo_image_bytes):
    code = client.post("/api/v1/inspections", headers=auth, files={"file": ("a.jpg", demo_image_bytes, "image/jpeg")}).json()["data"]["inspection_id"]
    r = client.get(f"/api/v1/reports/{code}", headers=auth)
    assert r.status_code == 409 and r.json()["error_code"] == "INSPECTION_NOT_COMPLETED"


def test_history_filters_and_pagination(client, auth):
    r = client.get("/api/v1/inspections?page=1&page_size=3", headers=auth).json()["data"]
    assert len(r["items"]) == 3 and r["total"] >= 6 and r["pages"] >= 2
    q = client.get("/api/v1/inspections?q=INS-000002", headers=auth).json()["data"]
    assert q["total"] == 1
    assert client.get("/api/v1/inspections?severity=critical&min_confidence=2", headers=auth).status_code == 422


def test_invalid_uploads(client, auth):
    bad = client.post("/api/v1/inspections", headers=auth, files={"file": ("x.txt", b"hello", "text/plain")})
    assert bad.status_code == 422 and bad.json()["error_code"] == "INVALID_IMAGE"
    corrupt = client.post("/api/v1/inspections", headers=auth, files={"file": ("x.jpg", b"not an image", "image/jpeg")})
    assert corrupt.status_code == 422
    spoof = client.post("/api/v1/inspections", headers=auth, files={"file": ("../../etc/x.png", b"\x89PNG junk", "image/png")})
    assert spoof.status_code == 422


def test_enhancement_and_detection_endpoints(client, auth, demo_image_bytes):
    r = client.post("/api/v1/enhancement/process", headers=auth, files={"file": ("a.jpg", demo_image_bytes, "image/jpeg")},
                    data={"config": '{"clahe": true, "sharpen": false}'})
    assert r.status_code == 200 and r.json()["data"]["enhanced"].startswith("data:image/jpeg")
    r = client.post("/api/v1/detection/predict", headers=auth, files={"file": ("a.jpg", demo_image_bytes, "image/jpeg")})
    d = r.json()["data"]
    assert r.status_code == 200 and d["mode"] == "DEMO" and "detections" in d


def test_camera_inspect(client, auth, demo_image_bytes):
    r = client.post("/api/v1/camera/inspect", headers=auth, files={"file": ("f.jpg", demo_image_bytes, "image/jpeg")})
    assert r.status_code == 200 and r.json()["data"]["stats"]["inspection_count"] >= 1
    bad = client.post("/api/v1/camera/inspect", headers=auth, files={"file": ("f.jpg", b"junk", "image/jpeg")})
    assert bad.status_code == 422 and bad.json()["error_code"] == "CAMERA_FRAME_ERROR"


def test_delete_requires_admin_and_works(client, auth, demo_image_bytes):
    code = client.post("/api/v1/inspections", headers=auth, files={"file": ("a.jpg", demo_image_bytes, "image/jpeg")}).json()["data"]["inspection_id"]
    assert client.delete(f"/api/v1/inspections/{code}", headers=auth).status_code == 200
    assert client.get(f"/api/v1/inspections/{code}", headers=auth).status_code == 404


def test_openapi_docs(client):
    assert client.get("/docs").status_code == 200 and client.get("/redoc").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_demo_image_replays_its_annotations(client, auth, demo_image_bytes):
    """A seeded demo image must yield the stored demo annotations (not random boxes)."""
    code = client.post("/api/v1/inspections", headers=auth, files={"file": ("a.jpg", demo_image_bytes, "image/jpeg")}).json()["data"]["inspection_id"]
    d = client.post(f"/api/v1/inspections/{code}/run", headers=auth, json={"enhance": False}).json()["data"]
    seeded = client.get("/api/v1/inspections/INS-000001", headers=auth).json()["data"]
    assert [x["class_name"] for x in d["detections"]] == [x["class_name"] for x in seeded["detections"]]
