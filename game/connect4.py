"""Community Connect Four, played through GitHub issues.

A visitor opens an issue titled "c4|3" (drop in column 3) or "c4|new".
The workflow runs this script, which applies every pending move, lets the
bot reply, redraws the board in README.md and closes the issue.
Issue titles are untrusted input: only the exact pattern below is accepted.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

ROWS, COLS = 6, 7
EMPTY, PLAYER, BOT = 0, 1, 2
ICONS = {EMPTY: "⚪", PLAYER: "🔴", BOT: "🟡"}
TITLE = re.compile(r"c4\|(new|[1-7])")
LOGIN = re.compile(r"[A-Za-z0-9-]{1,39}(\[bot\])?")
ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "game" / "state.json"
README = ROOT / "README.md"
START, END = "<!-- C4:START -->", "<!-- C4:END -->"


def new_state(previous=None):
    previous = previous or {}
    return {"board": [[EMPTY] * COLS for _ in range(ROWS)], "over": "", "last": "",
            "wins": previous.get("wins", 0), "losses": previous.get("losses", 0),
            "draws": previous.get("draws", 0)}


def open_columns(board):
    return [c for c in range(COLS) if board[0][c] == EMPTY]


def drop(board, col, who):
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == EMPTY:
            board[row][col] = who
            return row
    raise ValueError("column is full")


def wins(board, who):
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(r + dr * i, c + dc * i) for i in range(4)]
                if all(0 <= y < ROWS and 0 <= x < COLS and board[y][x] == who for y, x in cells):
                    return True
    return False


def would_win(board, col, who):
    copy = [row[:] for row in board]
    drop(copy, col, who)
    return wins(copy, who)


def bot_column(board):
    """Win if possible, block if needed, avoid gifting a win, prefer the centre."""
    options = sorted(open_columns(board), key=lambda c: abs(c - 3))
    for who in (BOT, PLAYER):
        for col in options:
            if would_win(board, col, who):
                return col
    for col in options:
        copy = [row[:] for row in board]
        drop(copy, col, BOT)
        if not any(would_win(copy, c, PLAYER) for c in open_columns(copy)):
            return col
    return options[0]


def play(state, command, user):
    """Apply one command and return the reply to post on the issue."""
    if command == "new":
        if not state["over"] and any(any(row) for row in state["board"]):
            return "A game is still in progress. Pick a column instead."
        state.update(new_state(state))
        return "New board ready. Your move."
    if state["over"]:
        return "That game has ended. Start a new one from the profile."
    col = int(command) - 1
    board = state["board"]
    if col not in open_columns(board):
        return "That column is full. Try another."
    drop(board, col, PLAYER)
    state["last"] = f"@{user} played column {col + 1}"
    if wins(board, PLAYER):
        state["over"] = f"@{user} wins for the visitors!"
        state["wins"] += 1
        return "You win! 🎉"
    if open_columns(board):
        reply = bot_column(board)
        drop(board, reply, BOT)
        state["last"] += f", the bot answered in column {reply + 1}"
        if wins(board, BOT):
            state["over"] = "The bot wins this one."
            state["losses"] += 1
            return "The bot wins this round."
    if not open_columns(board):
        state["over"] = "Draw."
        state["draws"] += 1
        return "It's a draw."
    return "Move played. The board on the profile is updated."


def render(state, repo):
    link = lambda cmd: (f"https://github.com/{repo}/issues/new?title=c4%7C{cmd}"
                        "&body=Just+press+%22Create%22.+The+board+updates+in+about+a+minute.")
    lines = [" | ".join(f"[⬇️ {c + 1}]({link(c + 1)})" if not state["over"] and c in open_columns(state["board"])
                        else "▫️" for c in range(COLS)),
             "|".join([":-:"] * COLS)]
    lines += [" | ".join(ICONS[cell] for cell in row) for row in state["board"]]
    table = "\n".join(f"| {line} |" for line in lines)
    status = state["over"] or "Your turn: you are 🔴. Click an arrow above a column."
    if state["over"]:
        status += f" **[Start a new game]({link('new')})**"
    score = f"Visitors {state['wins']} · Bot {state['losses']} · Draws {state['draws']}"
    last = f"<br><sub>Last move: {state['last']}</sub>" if state["last"] else ""
    return f"{START}\n<div align=\"center\">\n\n{table}\n\n{status}<br><sub>{score}</sub>{last}\n\n</div>\n{END}"


def update_readme(state, repo):
    text = README.read_text(encoding="utf-8")
    head, rest = text.split(START, 1)
    tail = rest.split(END, 1)[1]
    README.write_text(head + render(state, repo) + tail, encoding="utf-8")


def api(path, data=None, method=None):
    request = urllib.request.Request(
        f"https://api.github.com{path}", method=method,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.load(response)


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    state = json.loads(STATE.read_text()) if STATE.exists() else new_state()
    issues = api(f"/repos/{repo}/issues?state=open&sort=created&direction=asc&per_page=50")
    replies = []
    for issue in issues:
        match = TITLE.fullmatch(issue["title"].strip())
        user = issue["user"]["login"]
        if "pull_request" in issue or not match or not LOGIN.fullmatch(user):
            continue
        replies.append((issue["number"], play(state, match.group(1), user)))
    STATE.write_text(json.dumps(state))
    update_readme(state, repo)
    # Replies are written out and posted only after the new board is pushed.
    Path(os.environ.get("REPLIES", "replies.json")).write_text(json.dumps(replies))


def reply():
    repo = os.environ["GITHUB_REPOSITORY"]
    for number, message in json.loads(Path(os.environ.get("REPLIES", "replies.json")).read_text()):
        api(f"/repos/{repo}/issues/{number}/comments", {"body": message})
        api(f"/repos/{repo}/issues/{number}", {"state": "closed"}, "PATCH")


if __name__ == "__main__":
    import sys
    reply() if "--reply" in sys.argv else main()
