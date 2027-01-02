"""Một tấm mạch đi trọn hệ thống, rồi truy ngược lại từ số seri."""

from aoi.inspection.decision import Verdict


def test_board_from_scan_to_qc_and_back(client, fixed_rules):
    fixed_rules.answers.update(decide_image=Verdict.FAIL, decide_board=Verdict.FAIL, decide_after_qc=Verdict.FAIL)
    client.put("/api/station/thresholds", json={"review_from": 0.33, "fail_from": 0.77})
    serial = client.get(f"/api/boards/{client.post('/api/station/step').json()['board_id']}").json()["serial"]

    # Người dùng chỉ biết số seri.
    [found] = client.get("/api/boards", params={"serial": serial.lower()}).json()
    board = client.get(f"/api/boards/{found['id']}").json()
    assert (board["station"], board["shift"], board["captured_at"]) == ("ST-01", "day", "2027-01-04T06:00:00")

    for tile in board["images"]:
        image = client.get(f"/api/images/{tile['id']}").json()
        for box in image["boxes"]:
            body = {"action": "confirmed", "detection_id": box["id"], "class_id": 1, "note": "mất hẳn"}
            assert client.post(f"/api/images/{image['id']}/reviews", json=body).status_code == 200
        assert client.post(f"/api/images/{image['id']}/reviews", json={"action": "image_done"}).status_code == 200

        # Ảnh nào, model nào, ngưỡng nào, ai nói gì, mất bao lâu: đều tìm lại được.
        again = client.get(f"/api/images/{image['id']}").json()
        assert again["model"] == "b1-so-bang-tot"
        assert (again["review_from"], again["fail_from"]) == (0.33, 0.77)
        assert again["source_name"].startswith("pcb1_") and again["duration_ms"] > 0
        assert again["done"] and all(b["review"]["note"] == "mất hẳn" for b in again["boxes"])

    assert client.get("/api/boards", params={"show": "waiting"}).json() == []
    assert client.get(f"/api/boards/{board['id']}").json()["final_verdict"] == "FAIL"
