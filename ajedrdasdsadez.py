# -*- coding: utf-8 -*-
import curses
import os
import sys
import locale

# -------- Forzar UTF-8 en Windows (VS Code/CMD/Windows Terminal) --------------
if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
    except Exception:
        pass
os.environ.setdefault("PYTHONUTF8", "1")
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass
locale.setlocale(locale.LC_ALL, "")

# -------- Config: usa FIGURAS Unicode (cambia a True para ASCII clásico) -----
USE_ASCII = False

SYMBOLS = {
    ("Pawn", "white"):  "P" if USE_ASCII else "♙",
    ("Pawn", "black"):  "p" if USE_ASCII else "♟",
    ("Rook", "white"):  "R" if USE_ASCII else "♖",
    ("Rook", "black"):  "r" if USE_ASCII else "♜",
    ("Knight","white"): "N" if USE_ASCII else "♘",
    ("Knight","black"): "n" if USE_ASCII else "♞",
    ("Bishop","white"): "B" if USE_ASCII else "♗",
    ("Bishop","black"): "b" if USE_ASCII else "♝",
    ("Queen","white"):  "Q" if USE_ASCII else "♕",
    ("Queen","black"):  "q" if USE_ASCII else "♛",
    ("King", "white"):  "K" if USE_ASCII else "♔",
    ("King", "black"):  "k" if USE_ASCII else "♚",
}

CELL_W = 3  # cada casilla se dibuja como " x " (ancho fijo)

# ============================= MODELO DE PIEZAS ===============================
class Piece:
    def __init__(self, color):
        self.color = color
        self.symbol = '?'
    def get_legal_moves(self, board, pos):
        return []

class Pawn(Piece):
    def __init__(self, color):
        super().__init__(color)
        self.symbol = SYMBOLS[("Pawn", color)]
    def get_legal_moves(self, board, pos):
        moves = []
        r, c = pos
        dir = -1 if self.color == 'white' else 1
        start_row = 6 if self.color == 'white' else 1

        # Avance de 1
        f1 = (r+dir, c)
        if 0 <= f1[0] < 8 and board[f1[0]][f1[1]] is None:
            moves.append(f1)
            # Avance de 2 en salida
            f2 = (r+2*dir, c)
            if r == start_row and 0 <= f2[0] < 8 and board[f2[0]][f2[1]] is None:
                moves.append(f2)

        # Capturas
        for dc in (-1, 1):
            nr, nc = r+dir, c+dc
            if 0 <= nr < 8 and 0 <= nc < 8:
                tgt = board[nr][nc]
                if tgt is not None and tgt.color != self.color:
                    moves.append((nr, nc))
        return moves

class Rook(Piece):
    def __init__(self, color):
        super().__init__(color)
        self.symbol = SYMBOLS[("Rook", color)]
    def get_legal_moves(self, board, pos):
        return slide_moves(board, pos, self.color, [(1,0),(-1,0),(0,1),(0,-1)])

class Bishop(Piece):
    def __init__(self, color):
        super().__init__(color)
        self.symbol = SYMBOLS[("Bishop", color)]
    def get_legal_moves(self, board, pos):
        return slide_moves(board, pos, self.color, [(1,1),(1,-1),(-1,1),(-1,-1)])

class Queen(Piece):
    def __init__(self, color):
        super().__init__(color)
        self.symbol = SYMBOLS[("Queen", color)]
    def get_legal_moves(self, board, pos):
        dirs = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
        return slide_moves(board, pos, self.color, dirs)

class Knight(Piece):
    def __init__(self, color):
        super().__init__(color)
        self.symbol = SYMBOLS[("Knight", color)]
    def get_legal_moves(self, board, pos):
        moves = []
        r, c = pos
        for dr, dc in [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]:
            nr, nc = r+dr, c+dc
            if 0 <= nr < 8 and 0 <= nc < 8:
                tgt = board[nr][nc]
                if tgt is None or tgt.color != self.color:
                    moves.append((nr, nc))
        return moves

class King(Piece):
    def __init__(self, color):
        super().__init__(color)
        self.symbol = SYMBOLS[("King", color)]
    def get_legal_moves(self, board, pos):
        moves = []
        r, c = pos
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr == 0 and dc == 0: 
                    continue
                nr, nc = r+dr, c+dc
                if 0 <= nr < 8 and 0 <= nc < 8:
                    tgt = board[nr][nc]
                    if tgt is None or tgt.color != self.color:
                        moves.append((nr, nc))
        # Nota: sin jaque/enroque (se puede añadir luego)
        return moves

def slide_moves(board, pos, color, dirs):
    moves = []
    r, c = pos
    for dr, dc in dirs:
        nr, nc = r+dr, c+dc
        while 0 <= nr < 8 and 0 <= nc < 8:
            tgt = board[nr][nc]
            if tgt is None:
                moves.append((nr, nc))
            else:
                if tgt.color != color:
                    moves.append((nr, nc))
                break
            nr += dr; nc += dc
    return moves

# ============================= TABLERO INICIAL ================================
def create_board():
    b = [[None]*8 for _ in range(8)]
    for c in range(8):
        b[1][c] = Pawn("black")
        b[6][c] = Pawn("white")
    b[0] = [Rook("black"), Knight("black"), Bishop("black"), Queen("black"),
            King("black"), Bishop("black"), Knight("black"), Rook("black")]
    b[7] = [Rook("white"), Knight("white"), Bishop("white"), Queen("white"),
            King("white"), Bishop("white"), Knight("white"), Rook("white")]
    return b

# ============================== RENDER ========================================
def draw_cell(stdscr, r, c, ch, is_cursor, is_selected, is_legal):
    """
    Unicode: colores de fondo (NO corchetes) para evitar artefactos con wide chars.
    ASCII: usa corchetes/llaves/paréntesis.
    """
    if USE_ASCII:
        if is_cursor and is_selected:  cell = "{%s}" % ch
        elif is_cursor:                cell = "[%s]" % ch
        elif is_selected:              cell = "{%s}" % ch
        elif is_legal:                 cell = "(%s)" % (ch if ch != "." else ".")
        else:                          cell = f" {ch} "
        stdscr.addstr(r, c*CELL_W, cell)
        return

    # --- Unicode con celdas " x " y colores de fondo ---
    cell = f" {ch} "
    # Base: damero
    attr = curses.A_BOLD
    if (r + c) % 2 == 0:
        attr |= curses.color_pair(4)  # clara
    else:
        attr |= curses.color_pair(5)  # oscura (azul)

    # Prioridades visuales: cursor > seleccionado > legal > base
    if is_legal:
        attr = curses.color_pair(3) | curses.A_BOLD
    if is_selected:
        attr = curses.color_pair(1) | curses.A_BOLD
    if is_cursor:
        attr = curses.color_pair(2) | curses.A_BOLD

    stdscr.addstr(r, c*CELL_W, cell, attr)

def draw_board(stdscr, board, cursor, selected, legal, turn):
    stdscr.clear()
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            ch = piece.symbol if piece else "."
            draw_cell(
                stdscr, r, c, ch,
                is_cursor=(r, c) == cursor,
                is_selected=(selected == (r, c)),
                is_legal=((r, c) in legal)
            )
    stdscr.addstr(9, 0, f"Turno de: {turn}")
    stdscr.addstr(10, 0, "Leyenda: cursor=magenta | seleccionado=amarillo | destino=cian")
    stdscr.addstr(11, 0, "Flechas: mover | Espacio/Enter: seleccionar/mover | q: salir")
    stdscr.refresh()

# ============================== LOOP PRINCIPAL ================================
def main(stdscr):
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()

    # PALETA ALTO CONTRASTE (soporta 16-colores típicos)
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_YELLOW)  # seleccionado
    curses.init_pair(2, curses.COLOR_WHITE, curses.COLOR_MAGENTA) # cursor
    curses.init_pair(3, curses.COLOR_BLACK, curses.COLOR_CYAN)    # destino legal
    curses.init_pair(4, -1, -1)                                   # casilla clara (default)
    curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_BLUE)    # casilla oscura (azul)

    board = create_board()
    turn = "white"
    cursor = (7, 0)
    selected = None
    legal = set()

    while True:
        draw_board(stdscr, board, cursor, selected, legal, turn)
        key = stdscr.getch()
        r, c = cursor

        if key == curses.KEY_UP and r > 0: cursor = (r-1, c)
        elif key == curses.KEY_DOWN and r < 7: cursor = (r+1, c)
        elif key == curses.KEY_LEFT and c > 0: cursor = (r, c-1)
        elif key == curses.KEY_RIGHT and c < 7: cursor = (r, c+1)
        elif key in (ord('q'), ord('Q')): return
        elif key in (ord(' '), 10):  # Espacio / Enter
            if selected is None:
                piece = board[r][c]
                if piece and piece.color == turn:
                    selected = (r, c)
                    legal = set(piece.get_legal_moves(board, selected))
            else:
                if (r, c) in legal:
                    sr, sc = selected
                    board[r][c] = board[sr][sc]   # mover / capturar
                    board[sr][sc] = None          # limpiar origen

                    # Promoción automática del peón
                    moved = board[r][c]
                    if isinstance(moved, Pawn) and (r == 0 or r == 7):
                        board[r][c] = Queen(moved.color)

                    # Cambiar turno
                    turn = "black" if turn == "white" else "white"
                # limpiar selección
                selected = None
                legal = set()

if __name__ == "__main__":
    curses.wrapper(main)
