#!/usr/bin/env python3
"""Assignment 3 - MiniMax and Alpha-Beta Pruning for a chess position.

Usage:
    pip install -r requirements.txt
    python detyra3.py                  # depths 1-4
    python detyra3.py --depths 1 2 3   # faster

The python-chess library is used only for the rules of chess (legal moves,
checkmate, FEN). MiniMax, Alpha-Beta and the evaluation are implemented here.
"""
import argparse
import csv
import time
from pathlib import Path

import chess

FEN = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"
INF = 10**9
MATE = 10**6

# 1. Evaluation function (always from White's point of view)
VALUES = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
          chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}


def table(rows):
    """The table is written as seen on the board (rank 8 first); converted to index a1=0."""
    return [v for row in reversed(rows) for v in row]


PST = {
    chess.PAWN: table([
        [0] * 8, [50] * 8,
        [10, 10, 20, 30, 30, 20, 10, 10], [5, 5, 10, 25, 25, 10, 5, 5],
        [0, 0, 0, 20, 20, 0, 0, 0], [5, -5, -10, 0, 0, -10, -5, 5],
        [5, 10, 10, -20, -20, 10, 10, 5], [0] * 8]),
    chess.KNIGHT: table([
        [-50, -40, -30, -30, -30, -30, -40, -50], [-40, -20, 0, 0, 0, 0, -20, -40],
        [-30, 0, 10, 15, 15, 10, 0, -30], [-30, 5, 15, 20, 20, 15, 5, -30],
        [-30, 0, 15, 20, 20, 15, 0, -30], [-30, 5, 10, 15, 15, 10, 5, -30],
        [-40, -20, 0, 5, 5, 0, -20, -40], [-50, -40, -30, -30, -30, -30, -40, -50]]),
    chess.BISHOP: table([
        [-20, -10, -10, -10, -10, -10, -10, -20], [-10, 0, 0, 0, 0, 0, 0, -10],
        [-10, 0, 5, 10, 10, 5, 0, -10], [-10, 5, 5, 10, 10, 5, 5, -10],
        [-10, 0, 10, 10, 10, 10, 0, -10], [-10, 10, 10, 10, 10, 10, 10, -10],
        [-10, 5, 0, 0, 0, 0, 5, -10], [-20, -10, -10, -10, -10, -10, -10, -20]]),
    chess.ROOK: table([
        [0] * 8, [5, 10, 10, 10, 10, 10, 10, 5],
        *([[-5, 0, 0, 0, 0, 0, 0, -5]] * 5), [0, 0, 0, 5, 5, 0, 0, 0]]),
    chess.QUEEN: table([
        [-20, -10, -10, -5, -5, -10, -10, -20], [-10, 0, 0, 0, 0, 0, 0, -10],
        [-10, 0, 5, 5, 5, 5, 0, -10], [-5, 0, 5, 5, 5, 5, 0, -5],
        [0, 0, 5, 5, 5, 5, 0, -5], [-10, 5, 5, 5, 5, 5, 0, -10],
        [-10, 0, 5, 0, 0, 0, 0, -10], [-20, -10, -10, -5, -5, -10, -10, -20]]),
}
# In the endgame (no queens) the king should move toward the centre.
KING_MIDDLE = table([
    *([[-30, -40, -40, -50, -50, -40, -40, -30]] * 4),
    [-20, -30, -30, -40, -40, -30, -30, -20], [-10, -20, -20, -20, -20, -20, -20, -10],
    [20, 20, 0, 0, 0, 0, 20, 20], [20, 30, 10, 0, 0, 10, 30, 20]])
KING_END = table([
    [-50, -40, -30, -20, -20, -30, -40, -50], [-30, -20, -10, 0, 0, -10, -20, -30],
    [-30, -10, 20, 30, 30, 20, -10, -30], [-30, -10, 30, 40, 40, 30, -10, -30],
    [-30, -10, 30, 40, 40, 30, -10, -30], [-30, -10, 20, 30, 30, 20, -10, -30],
    [-30, -30, 0, 0, 0, 0, -30, -30], [-50, -30, -30, -30, -30, -30, -30, -50]])

MOBILITY = {chess.KNIGHT: 4, chess.BISHOP: 4, chess.ROOK: 2, chess.QUEEN: 1}
PASSED = [0, 10, 15, 25, 40, 60, 90, 0]  # by rank (from the pawn owner's side)


def king_safety(board, color):
    """Pawn shield and the squares around the king that the opponent attacks."""
    if not board.pieces(chess.QUEEN, not color):
        return 0  # with no enemy queen the king is relatively safe
    king = board.king(color)
    ring = chess.SquareSet(chess.BB_KING_ATTACKS[king])
    forward = 1 if color == chess.WHITE else -1
    own_pawn = chess.Piece(chess.PAWN, color)
    shield = sum(1 for s in ring
                 if (chess.square_rank(s) - chess.square_rank(king)) == forward
                 and board.piece_at(s) == own_pawn)
    attacked = sum(1 for s in ring if board.is_attacked_by(not color, s))
    return 12 * shield - 8 * attacked


def pawn_structure(board, color):
    """Passed pawns (+), doubled pawns (-) and isolated pawns (-)."""
    own = board.pieces(chess.PAWN, color)
    enemy = board.pieces(chess.PAWN, not color)
    files = [chess.square_file(s) for s in own]
    score = 0
    for s in own:
        f, r = chess.square_file(s), chess.square_rank(s)
        ahead = (lambda x: x > r) if color == chess.WHITE else (lambda x: x < r)
        if not any(abs(chess.square_file(e) - f) <= 1 and ahead(chess.square_rank(e))
                   for e in enemy):
            score += PASSED[r if color == chess.WHITE else 7 - r]
        if f - 1 not in files and f + 1 not in files:
            score -= 15
    score -= 12 * (len(files) - len(set(files)))
    return score


def evaluate(board):
    """Score in centipawns: positive = better for White."""
    endgame = not board.queens
    score = 0
    for square, piece in board.piece_map().items():
        kind, color = piece.piece_type, piece.color
        idx = square if color == chess.WHITE else chess.square_mirror(square)
        value = VALUES[kind]                                   # 1) material
        if kind == chess.KING:                                 # 2) piece position
            value += (KING_END if endgame else KING_MIDDLE)[idx]
        else:
            value += PST[kind][idx]
        if kind in MOBILITY:                                   # 4) mobility
            moves = board.attacks_mask(square) & ~board.occupied_co[color]
            value += MOBILITY[kind] * chess.popcount(moves)
        score += value if color == chess.WHITE else -value
    for color, sign in ((chess.WHITE, 1), (chess.BLACK, -1)):
        score += sign * king_safety(board, color)              # 3) king safety
        score += sign * pawn_structure(board, color)           # 4) positional advantage (pawn structure)
    if board.is_check():
        score += -30 if board.turn == chess.WHITE else 30
    return score


# 2. Search
def ordered_moves(board):
    """Captures and promotions first (MVV-LVA). Same ordering for both algorithms."""
    def key(move):
        score = 0
        if board.is_capture(move):
            victim = board.piece_type_at(move.to_square) or chess.PAWN  # en passant
            score += 10_000 + 10 * VALUES[victim] - VALUES[board.piece_type_at(move.from_square)]
        if move.promotion:
            score += 9_000 + VALUES[move.promotion]
        return (-score, move.uci())
    return sorted(board.legal_moves, key=key)


class Searcher:
    def __init__(self):
        self.nodes = 0

    def leaf(self, board, moves, depth, ply):
        """Returns the score if the search stops here, otherwise None."""
        if not moves:
            if board.is_check():  # checkmate: a faster mate is worth more
                return -(MATE - ply) if board.turn == chess.WHITE else MATE - ply
            return 0  # stalemate
        if board.is_insufficient_material():
            return 0
        if depth == 0:
            return evaluate(board)
        return None

    def minimax(self, board, depth, ply=0):
        self.nodes += 1
        moves = ordered_moves(board)
        score = self.leaf(board, moves, depth, ply)
        if score is not None:
            return score, []
        maximizing = board.turn == chess.WHITE
        best, best_line = (-INF if maximizing else INF), []
        for move in moves:
            board.push(move)
            value, line = self.minimax(board, depth - 1, ply + 1)
            board.pop()
            if (value > best) if maximizing else (value < best):
                best, best_line = value, [move] + line
        return best, best_line

    def alphabeta(self, board, depth, alpha=-INF, beta=INF, ply=0):
        self.nodes += 1
        moves = ordered_moves(board)
        score = self.leaf(board, moves, depth, ply)
        if score is not None:
            return score, []
        maximizing = board.turn == chess.WHITE
        best, best_line = (-INF if maximizing else INF), []
        for move in moves:
            board.push(move)
            value, line = self.alphabeta(board, depth - 1, alpha, beta, ply + 1)
            board.pop()
            if (value > best) if maximizing else (value < best):
                best, best_line = value, [move] + line
            if maximizing:
                alpha = max(alpha, best)
            else:
                beta = min(beta, best)
            if alpha >= beta:  # this branch cannot change the result
                break
        return best, best_line


def run(board, depth, algorithm):
    searcher = Searcher()
    search = searcher.minimax if algorithm == "MiniMax" else searcher.alphabeta
    start = time.perf_counter()
    score, line = search(board.copy(), depth)
    elapsed = (time.perf_counter() - start) * 1000
    replay, san = board.copy(), []
    for move in line:
        san.append(replay.san(move))
        replay.push(move)
    return {"depth": depth, "algorithm": algorithm, "nodes": searcher.nodes,
            "ms": elapsed, "best": san[0] if san else "-", "pv": " ".join(san),
            "score": score}


def fmt_score(score):
    if abs(score) > MATE - 1000:
        return ("+" if score > 0 else "-") + f"mate ({MATE - abs(score)} plies)"
    return f"{score / 100:+.2f}"


# 3. Experiments and results
def make_chart(rows, title, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is missing - chart skipped.")
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, key, label in ((axes[0], "nodes", "Nodes explored"),
                           (axes[1], "ms", "Time (ms)")):
        for name, color, marker in (("MiniMax", "#2a78d6", "o"), ("Alpha-Beta", "#eb6834", "s")):
            data = [r for r in rows if r["algorithm"] == name]
            ax.plot([r["depth"] for r in data], [r[key] for r in data],
                    color=color, marker=marker, markersize=7, linewidth=2, label=name)
        ax.set_yscale("log")
        ax.set_xticks(sorted({r["depth"] for r in rows}))
        ax.set_xlabel("Depth")
        ax.set_title(f"{label} (log scale)", fontsize=10)
        ax.grid(True, alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--depths", type=int, nargs="+", default=[1, 2, 3, 4])
    parser.add_argument("--fen", default=FEN)
    parser.add_argument("--out", default="results")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(exist_ok=True)

    report, csv_rows = ["# Run results", ""], []
    for color, name, slug in ((chess.WHITE, "White to Move", "white"),
                              (chess.BLACK, "Black to Move", "black")):
        board = chess.Board(args.fen)
        board.turn = color
        assert board.is_valid(), "Invalid position"
        print(f"\n=== {name} ===  {board.fen()}\n{board}")
        print(f"Static evaluation: {fmt_score(evaluate(board))}")
        report += [f"## {name}", "", f"FEN: `{board.fen()}`  ",
                   f"Static evaluation: {fmt_score(evaluate(board))}", "",
                   "| Depth | Algorithm | Nodes Explored | Time (ms) | Best Move | Score | Principal Variation |",
                   "|:-:|:--|--:|--:|:-:|--:|:--|"]
        rows, gains = [], []
        for depth in args.depths:
            pair = []
            for algorithm in ("MiniMax", "Alpha-Beta"):
                r = run(board, depth, algorithm)
                pair.append(r)
                rows.append(r)
                csv_rows.append({"side": name, **r, "score": r["score"] / 100,
                                 "ms": round(r["ms"], 2)})
                line = (f"| {depth} | {algorithm} | {r['nodes']:,} | {r['ms']:,.2f} | "
                        f"{r['best']} | {fmt_score(r['score'])} | {r['pv']} |")
                report.append(line)
                print(line, flush=True)
            mm, ab = pair
            assert mm["score"] == ab["score"], "Alpha-Beta must give the same result as MiniMax"
            gains.append(f"| {depth} | {100 * (1 - ab['nodes'] / mm['nodes']):.1f}% | "
                         f"{mm['nodes'] / ab['nodes']:.1f}x | {mm['ms'] / ab['ms']:.1f}x |")
        report += ["", "Improvement with Alpha-Beta:", "",
                   "| Depth | Nodes saved | Fewer nodes | Faster |",
                   "|:-:|--:|--:|--:|", *gains, "",
                   f"![{name}](chart_{slug}.png)", ""]
        make_chart(rows, name, out / f"chart_{slug}.png")

    (out / "results.md").write_text("\n".join(report), encoding="utf-8")
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    print(f"\nResults saved in folder '{out}/'.")


if __name__ == "__main__":
    main()