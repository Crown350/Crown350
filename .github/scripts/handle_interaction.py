#!/usr/bin/env python3
"""Handle interactive GitHub Issue commands for Crown350/Crown350."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_assets import (  # noqa: E402
    CELL_NAMES,
    generate_interactive_svgs,
    load_state,
    save_state,
)

WIN_LINES = [
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
]

TTT_START = "<!-- TTT_START -->"
TTT_END = "<!-- TTT_END -->"

REPO_DEFAULT = "Crown350/Crown350"


def check_winner(board: list[str]) -> str:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return ""


def find_winning_move(board: list[str], symbol: str) -> int | None:
    for idx in range(9):
        if board[idx] == "":
            board[idx] = symbol
            won = check_winner(board) == symbol
            board[idx] = ""
            if won:
                return idx
    return None


def choose_bot_move(board: list[str]) -> int | None:
    empty = [i for i, v in enumerate(board) if v == ""]
    if not empty:
        return None
    # 1. Take immediate win
    win = find_winning_move(board, "O")
    if win is not None:
        return win
    # 2. Block player win
    block = find_winning_move(board, "X")
    if block is not None:
        return block
    # 3. Prefer center, then corners, then edges
    for preferred in (4, 0, 2, 6, 8, 1, 3, 5, 7):
        if board[preferred] == "":
            return preferred
    return empty[0]


def issue_url(repo: str, title: str, body: str = "") -> str:
    params = {"title": title}
    if body:
        params["body"] = body
    return f"https://github.com/{repo}/issues/new?{urllib.parse.urlencode(params)}"


def render_ttt_block(ttt: dict, lang: str, repo: str) -> str:
    board: list[str] = list(ttt["board"])
    status = str(ttt.get("status") or "playing")
    wins = int(ttt.get("wins") or 0)
    losses = int(ttt.get("losses") or 0)
    draws = int(ttt.get("draws") or 0)

    if lang == "ru":
        status_texts = {
            "playing": "твой ход за X",
            "x_won": "победа X! кликни любую клетку, чтобы начать заново",
            "o_won": "бот O выиграл. кликни любую клетку, чтобы начать заново",
            "draw": "ничья. кликни любую клетку, чтобы начать заново",
        }
        score_text = f"счёт: X {wins} / O {losses} / ничьи {draws}"
        reset_label = "Новая игра"
        hint_body = "Отправь это issue, чтобы сделать ход."
        reset_body = "Отправь это issue, чтобы сбросить доску."
    else:
        status_texts = {
            "playing": "your turn as X",
            "x_won": "X wins! click any cell to start a new game",
            "o_won": "bot O wins. click any cell to start a new game",
            "draw": "draw. click any cell to start a new game",
        }
        score_text = f"score: X {wins} / O {losses} / draw {draws}"
        reset_label = "New game"
        hint_body = "Submit this issue to make your move."
        reset_body = "Submit this issue to reset the board."

    rows_md = []
    for r in range(3):
        cells_md = []
        for c in range(3):
            idx = r * 3 + c
            val = board[idx]
            cell_name = CELL_NAMES[idx]
            if val == "X":
                cells_md.append('<img alt="X" src="./assets/ttt-x.svg" width="44" height="44" />')
            elif val == "O":
                cells_md.append('<img alt="O" src="./assets/ttt-o.svg" width="44" height="44" />')
            else:
                url = issue_url(repo, f"ttt: move {cell_name}", hint_body)
                cells_md.append(
                    f'<a href="{url}"><img alt="{cell_name}" src="./assets/ttt-{cell_name.lower()}.svg" width="44" height="44" /></a>'
                )
        rows_md.append("| " + " | ".join(cells_md) + " |")

    reset_url = issue_url(repo, "ttt: reset", reset_body)
    reset_badge_label = urllib.parse.quote(reset_label, safe="")
    reset_badge = (
        f'<a href="{reset_url}"><img alt="{reset_label}" '
        f'src="https://img.shields.io/badge/{reset_badge_label}-30363d?style=flat-square&labelColor=161b22" /></a>'
    )
    status_line = status_texts.get(status, status_texts["playing"])
    last_move = str(ttt.get("last_move") or "").strip()
    meta_line = f"`{status_line}` · `{score_text}`" + (f" · `{last_move}`" if last_move else "")

    return "\n".join(
        [
            TTT_START,
            "",
            "| | | |",
            "| :---: | :---: | :---: |",
            *rows_md,
            "",
            meta_line,
            "",
            f"<p>{reset_badge}</p>",
            "",
            TTT_END,
        ]
    )


def update_readme_ttt(readme_path: Path, ttt: dict, lang: str, repo: str) -> bool:
    if not readme_path.exists():
        return False
    content = readme_path.read_text(encoding="utf-8")
    if TTT_START not in content or TTT_END not in content:
        return False
    new_block = render_ttt_block(ttt, lang, repo)
    pattern = re.compile(re.escape(TTT_START) + r".*?" + re.escape(TTT_END), re.DOTALL)
    updated, count = pattern.subn(new_block, content, count=1)
    if count and updated != content:
        readme_path.write_text(updated, encoding="utf-8", newline="\n")
        return True
    return False


def sanitize_guestbook_text(body: str) -> str:
    if not body:
        return ""
    skip_phrases = ("replace this line", "замени эту строку", "submit this issue")
    chosen = ""
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("<!--"):
            continue
        if any(p in line.lower() for p in skip_phrases):
            continue
        chosen = line
        break
    if not chosen:
        return ""
    # Convert markdown links [label](url) -> label, then strip remaining URLs
    chosen = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", chosen)
    chosen = re.sub(r"https?://\S+", "", chosen, flags=re.IGNORECASE)
    chosen = re.sub(r"\bwww\.\S+", "", chosen, flags=re.IGNORECASE)
    # Strip control chars and collapse whitespace
    chosen = re.sub(r"[\x00-\x1f\x7f]", " ", chosen)
    # Neutralize @mentions inside guestbook notes
    chosen = chosen.replace("@", "")
    # Remove any em-dash just to stay consistent with style
    chosen = chosen.replace("\u2014", "-")
    chosen = " ".join(chosen.split()).strip()
    if len(chosen) > 72:
        chosen = chosen[:69].rstrip() + "..."
    return chosen


def gh_api_request(method: str, url: str, token: str, payload: dict) -> None:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "Crown350-profile-bot",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20):
            return
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {method} {url} HTTP {exc.code}: {body[:300]}") from exc


def process_issue(
    title: str,
    body: str,
    author: str,
    state: dict,
    repo: str,
) -> tuple[bool, bool, str]:
    """Return (handled, ttt_changed, reply_message)."""
    norm = " ".join(title.strip().split())
    low = norm.lower()
    now_utc = dt.datetime.now(dt.timezone.utc)
    clean_author = re.sub(r"[^A-Za-z0-9-]", "", author or "visitor")[:39] or "visitor"

    # 1. Interactive cat commands
    if low.startswith("cat:"):
        cmd = low[4:].strip()
        cat = state["cat"]
        if cmd == "pet":
            cat["pets"] = int(cat.get("pets") or 0) + 1
            cat["energy"] = min(100, int(cat.get("energy", 80)) + 8)
            cat["mood"] = "purring"
            cat["last_action"] = "pet"
            cat["last_user"] = clean_author
            cat["last_updated"] = now_utc.isoformat()
            return True, False, f"Got it! Cat is purring now (pets: {cat['pets']}). The profile updates in a few seconds."
        if cmd in ("feed", "snack"):
            cat["snacks"] = int(cat.get("snacks") or 0) + 1
            cat["energy"] = min(100, int(cat.get("energy", 80)) + 20)
            cat["mood"] = "fed"
            cat["last_action"] = "feed"
            cat["last_user"] = clean_author
            cat["last_updated"] = now_utc.isoformat()
            return True, False, f"Snack delivered! Cat is well-fed (snacks: {cat['snacks']}). The profile updates in a few seconds."
        if cmd == "play":
            cat["plays"] = int(cat.get("plays") or 0) + 1
            cat["energy"] = max(20, int(cat.get("energy", 80)) - 6)
            cat["mood"] = "playing"
            cat["last_action"] = "play"
            cat["last_user"] = clean_author
            cat["last_updated"] = now_utc.isoformat()
            return True, False, f"Cat chased the dot! (plays: {cat['plays']}). The profile updates in a few seconds."
        return True, False, "Unknown cat command. Try `cat: pet`, `cat: feed`, or `cat: play`."

    # 2. Tic-Tac-Toe commands
    if low.startswith("ttt:"):
        ttt = state["ttt"]
        cmd = low[4:].strip()
        if cmd == "reset":
            ttt["board"] = ["", "", "", "", "", "", "", "", ""]
            ttt["status"] = "playing"
            ttt["last_move"] = f"reset by @{clean_author}"
            return True, True, "Board reset. Your turn as X!"

        match = re.match(r"^move\s+([abc][123])$", cmd)
        if not match:
            return True, False, "Invalid move. Use a button in the README (`ttt: move A1`..`C3` or `ttt: reset`)."

        cell = match.group(1).upper()
        idx = CELL_NAMES.index(cell)

        if ttt.get("status") != "playing":
            ttt["board"] = ["", "", "", "", "", "", "", "", ""]
            ttt["status"] = "playing"

        board: list[str] = ttt["board"]
        if board[idx] != "":
            return True, False, f"Cell `{cell}` is already taken. Pick an empty cell on the profile."

        board[idx] = "X"
        winner = check_winner(board)
        if winner == "X":
            ttt["wins"] = int(ttt.get("wins") or 0) + 1
            ttt["status"] = "x_won"
            ttt["last_move"] = f"@{clean_author} -> {cell} (win)"
            return True, True, f"Played `X` on `{cell}`. You won!"

        if "" not in board:
            ttt["draws"] = int(ttt.get("draws") or 0) + 1
            ttt["status"] = "draw"
            ttt["last_move"] = f"@{clean_author} -> {cell} (draw)"
            return True, True, f"Played `X` on `{cell}`. It's a draw!"

        bot_idx = choose_bot_move(board)
        bot_cell = ""
        if bot_idx is not None:
            board[bot_idx] = "O"
            bot_cell = CELL_NAMES[bot_idx]
            winner = check_winner(board)
            if winner == "O":
                ttt["losses"] = int(ttt.get("losses") or 0) + 1
                ttt["status"] = "o_won"
                ttt["last_move"] = f"@{clean_author} -> {cell}, bot -> {bot_cell}"
                return True, True, f"Played `X` on `{cell}`. Bot played `O` on `{bot_cell}` and won."
            if "" not in board:
                ttt["draws"] = int(ttt.get("draws") or 0) + 1
                ttt["status"] = "draw"
                ttt["last_move"] = f"@{clean_author} -> {cell}, bot -> {bot_cell}"
                return True, True, f"Played `X` on `{cell}`. Bot played `O` on `{bot_cell}`. Draw!"

        ttt["status"] = "playing"
        ttt["last_move"] = f"@{clean_author} -> {cell}, bot -> {bot_cell}"
        return True, True, f"Played `X` on `{cell}`. Bot answered `O` on `{bot_cell}`. Board updates in a few seconds."

    # 3. Guestbook command
    if low.startswith("guestbook:"):
        cmd = low[10:].strip()
        if cmd != "sign":
            return True, False, "Use the guestbook button (`guestbook: sign`) to leave a note."
        clean_text = sanitize_guestbook_text(body)
        if not clean_text:
            return True, False, "No text found (links and empty placeholders are skipped). Try again with a short message."

        entries: list[dict] = list(state.get("guestbook") or [])
        # Keep only latest note per author among recent entries to prevent flooding
        top5 = [e for e in entries[:5] if str(e.get("author") or "").lower() != clean_author.lower()]
        rest = entries[5:]
        new_entry = {
            "author": clean_author,
            "date": now_utc.strftime("%Y-%m-%d"),
            "text": clean_text,
        }
        state["guestbook"] = ([new_entry] + top5 + rest)[:20]
        return True, False, f"Added your note to the guestbook: `{clean_text}`. It will show up on the profile shortly."

    # Unrelated normal issue: leave untouched
    return False, False, ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Process interactive GitHub issue commands.")
    parser.add_argument("--state", required=True, help="Path to state.json.")
    parser.add_argument("--out-dir", required=True, help="Output directory for regenerated SVGs.")
    parser.add_argument("--readme-en", default="", help="Path to README.md.")
    parser.add_argument("--readme-ru", default="", help="Path to README.ru.md.")
    parser.add_argument("--reply-and-close", action="store_true", help="Comment and close the issue via GitHub API.")
    parser.add_argument("--title", default=None, help="Override ISSUE_TITLE env var.")
    parser.add_argument("--body", default=None, help="Override ISSUE_BODY env var.")
    parser.add_argument("--author", default=None, help="Override ISSUE_AUTHOR env var.")
    parser.add_argument("--repo", default=None, help="Override GITHUB_REPOSITORY env var.")
    args = parser.parse_args()

    title = args.title if args.title is not None else os.environ.get("ISSUE_TITLE", "")
    body = args.body if args.body is not None else os.environ.get("ISSUE_BODY", "")
    author = args.author if args.author is not None else os.environ.get("ISSUE_AUTHOR", "visitor")
    repo = args.repo if args.repo is not None else (os.environ.get("GITHUB_REPOSITORY") or REPO_DEFAULT)

    state_path = Path(args.state)
    out_dir = Path(args.out_dir)
    state = load_state(state_path)

    handled, ttt_changed, reply_msg = process_issue(title, body, author, state, repo)
    if not handled:
        print("IGNORED=1")
        return 0

    save_state(state_path, state)
    generate_interactive_svgs(state, out_dir)

    readme_changed = False
    if ttt_changed:
        if args.readme_en:
            readme_changed = update_readme_ttt(Path(args.readme_en), state["ttt"], "en", repo) or readme_changed
        if args.readme_ru:
            readme_changed = update_readme_ttt(Path(args.readme_ru), state["ttt"], "ru", repo) or readme_changed

    if args.reply_and_close:
        token = os.environ.get("GITHUB_TOKEN", "")
        issue_num = os.environ.get("ISSUE_NUMBER", "").strip()
        if token and issue_num and repo:
            base = f"https://api.github.com/repos/{repo}/issues/{issue_num}"
            gh_api_request("POST", f"{base}/comments", token, {"body": reply_msg})
            gh_api_request("PATCH", base, token, {"state": "closed"})

    print(f"HANDLED=1")
    print(f"README_CHANGED={'1' if readme_changed else '0'}")
    print(f"REPLY={reply_msg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
