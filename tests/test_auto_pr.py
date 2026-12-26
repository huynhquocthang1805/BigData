"""Phần không gọi mạng của scripts/auto_pr.py: tiêu đề, mô tả và nhận diện nhánh đang làm dở."""
from scripts.auto_pr import is_wip, pr_body, pr_title, pusher_from_body
from scripts.automerge_gate import author


def test_title_uses_single_commit_or_task_codes():
    assert pr_title("tai/TV3", ["[TV3.5] Thêm bảng RMSE"]) == "[TV3.5] Thêm bảng RMSE"
    t = pr_title("quang/TV2", ["[TV2.2a] QC", "sửa lỗi", "[TV2.2c] WQI", "[TV2.2a] thêm test"])
    assert t == "[TV2.2a, TV2.2c] quang/TV2: 4 commit mới"
    assert pr_title("nam/TV4", ["a", "b"]) == "nam/TV4: 2 commit mới"


def test_wip_branches_and_commits_open_as_draft():
    assert is_wip("wip/kalman", "Thêm Kalman")
    assert is_wip("nam/TV4", "WIP: chưa xong")
    assert is_wip("nam/TV4", "[WIP] chưa xong")
    assert not is_wip("nam/TV4", "Wipe cache before training")
    assert not is_wip("nam/TV4", "[TV4.1] Hoàn thành")


def test_body_marks_the_pusher_for_the_merge_gate():
    body = pr_body("tai/TV3", ["[TV3.5] Thêm bảng"], "taita2005")
    assert pusher_from_body(body) == "taita2005"
    assert author({"user": {"login": "github-actions[bot]"}, "body": body}) == "taita2005"
    many = pr_body("x", [f"c{i}" for i in range(35)], None)
    assert "… và 5 commit trước đó" in many and pusher_from_body(many) == "unknown"
