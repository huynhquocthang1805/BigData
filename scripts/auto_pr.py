"""Tự mở PR vào `main` cho mọi nhánh có commit mới (chạy trong .github/workflows/auto-pr.yml).

Có PR thì CI chạy và cổng `scripts/automerge_gate.py` tự merge khi đạt luật (docs/TEAM_TASKS.md mục 6.3–6.4), nên
không ai phải nhớ mở PR. Script chỉ gọi GitHub API, không chạy code của nhánh.

- Nhánh không có commit nào mà `main` chưa có, hoặc đã có PR đang mở vào `main`: bỏ qua.
- Nhánh `wip/...` hoặc commit mới nhất bắt đầu bằng `WIP`: mở PR dạng Draft (cổng tự merge bỏ qua Draft).
- PR do GITHUB_TOKEN mở không tự kích hoạt workflow khác, nên script gọi CI (workflow_dispatch) trên nhánh đó;
  CI pass thì workflow Auto-merge chạy như với PR thường.

Biến môi trường: GITHUB_TOKEN, REPO (owner/name), BRANCH (rỗng = quét mọi nhánh), PUSHER (người push, nếu biết).
"""
from __future__ import annotations

import os
import re
import sys
import urllib.parse

from scripts.automerge_gate import BASE_BRANCH, api, paged

MARKER = "<!-- auto-pr pusher:{login} -->"
MARKER_RE = re.compile(r"<!-- auto-pr pusher:([A-Za-z0-9-]+(?:\[bot\])?) -->")
WIP_RE = re.compile(r"^\s*\[?wip\]?\b", re.IGNORECASE)
CODE_RE = re.compile(r"\[(TV\d[^\]]*)\]")


def pusher_from_body(body: str | None) -> str | None:
    m = MARKER_RE.search(body or "")
    return m.group(1) if m else None


def is_wip(branch: str, subject: str) -> bool:
    return branch.lower().startswith("wip/") or bool(WIP_RE.match(subject))


def pr_title(branch: str, subjects: list[str]) -> str:
    """Tiêu đề PR: một commit thì lấy dòng đầu của commit; nhiều commit thì gom mã việc [TVx.y] nếu có."""
    if len(subjects) == 1:
        return subjects[0][:200]
    codes = list(dict.fromkeys(c for s in subjects for c in CODE_RE.findall(s)))
    prefix = f"[{', '.join(codes)}] " if codes else ""
    return f"{prefix}{branch}: {len(subjects)} commit mới"[:200]


def pr_body(branch: str, subjects: list[str], pusher: str | None) -> str:
    lines = "\n".join(f"- {s}" for s in subjects[-30:])
    more = f"\n- … và {len(subjects) - 30} commit trước đó" if len(subjects) > 30 else ""
    return (f"{MARKER.format(login=pusher or 'unknown')}\n"
            f"PR tự mở cho nhánh `{branch}` (workflow Auto PR). CI chạy ngay; CI pass và đạt luật ở mục 6.4 của "
            "`docs/TEAM_TASKS.md` thì PR được merge vào `main`. Push tiếp lên cùng nhánh thì PR cập nhật theo.\n\n"
            "Muốn chưa merge: đặt tên nhánh `wip/...` hoặc bắt đầu commit bằng `WIP`, hoặc chuyển PR về Draft.\n\n"
            f"## Commit trong PR\n\n{lines}{more}\n\n"
            "## Ghi chú cho người review\n\nTác giả bổ sung mã việc, cách chạy lại và kết quả chính nếu PR có số liệu.")


def open_pr(repo: str, branch: str, pusher: str | None) -> bool:
    """Mở PR nếu cần. Trả về False khi GitHub từ chối, để lượt chạy báo đỏ thay vì im lặng."""
    owner = repo.split("/")[0]
    q = urllib.parse.quote
    st, cmp_ = api("GET", f"/repos/{repo}/compare/{q(BASE_BRANCH, safe='')}...{q(branch, safe='')}")
    if st != 200:
        print(f"{branch}: không so sánh được với {BASE_BRANCH} ({st})")
        return st == 404  # nhánh vừa bị xóa: không phải lỗi
    if not cmp_.get("ahead_by"):
        print(f"{branch}: không có commit mới so với {BASE_BRANCH}")
        return True
    if paged(f"/repos/{repo}/pulls?state=open&base={BASE_BRANCH}&head={q(owner + ':' + branch, safe='')}"):
        print(f"{branch}: đã có PR mở")
        return True
    commits = cmp_.get("commits") or []
    subjects = [(c["commit"]["message"].splitlines() or [""])[0] for c in commits] or [branch]
    if not pusher and commits:
        pusher = (commits[-1].get("author") or {}).get("login")
    draft = is_wip(branch, subjects[-1])
    st, pr = api("POST", f"/repos/{repo}/pulls", {"title": pr_title(branch, subjects), "head": branch,
                                                  "base": BASE_BRANCH, "body": pr_body(branch, subjects, pusher),
                                                  "draft": draft})
    if st != 201:
        msg = pr.get("message") if isinstance(pr, dict) else pr
        print(f"{branch}: mở PR lỗi {st}: {msg}")
        if st == 403:
            print("  Bật Settings > Actions > General > 'Allow GitHub Actions to create and approve pull requests'.")
        return False
    print(f"{branch}: đã mở PR #{pr['number']}{' (Draft)' if draft else ''}")
    if draft:
        return True
    st, res = api("POST", f"/repos/{repo}/actions/workflows/ci.yml/dispatches", {"ref": branch})
    if st != 204:
        print(f"  gọi CI lỗi {st}: {res}")
        api("POST", f"/repos/{repo}/issues/{pr['number']}/comments", {"body": (
            "Chưa tự chạy được CI cho PR này (nhánh có thể còn bản CI cũ). Gộp `main` vào nhánh "
            "(`git pull origin main`) rồi push lại, CI và cổng tự merge sẽ chạy.")})
    return True


def main() -> int:
    repo, branch, pusher = os.environ["REPO"], os.environ.get("BRANCH", ""), os.environ.get("PUSHER") or None
    if branch:
        branches = [branch]
    else:  # lượt quét định kỳ: người push không rõ, lấy tác giả commit mới nhất
        branches, pusher = [b["name"] for b in paged(f"/repos/{repo}/branches")], None
    ok = [open_pr(repo, b, pusher) for b in branches if b != BASE_BRANCH]
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
