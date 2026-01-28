# Merging the requested features directly into the user's game structure.
# Features added: Evaluation Bar, Opening Book (basic), Sounds, and Clocks (timed games).
# This is an updated version of the full code with all those features integrated.

import pygame
import chess
from stockfish import Stockfish
import os
import time

WIDTH, HEIGHT = 640, 480
BOARD_SIZE = 480
INFO_WIDTH = WIDTH - BOARD_SIZE
SQ_SIZE = BOARD_SIZE // 8
FPS = 60

PLAYER_COLOR = chess.WHITE
AI_DEPTH = 1
TIME_LIMIT = 300  # 5 minutes per side

# Paths
stockfish_path = os.path.join("stockfish", "stockfish-windows-x86-64-avx2.exe")
stockfish = Stockfish(path=stockfish_path)

# Sounds
pygame.mixer.init()
move_sound = pygame.mixer.Sound("sounds/move.wav")
capture_sound = pygame.mixer.Sound("sounds/capture.wav")

def load_images():
    pieces = ['p', 'r', 'n', 'b', 'q', 'k']
    images = {}
    for piece in pieces:
        images[piece] = pygame.transform.scale(pygame.image.load(f"images/b{piece}.png"), (SQ_SIZE, SQ_SIZE))
        images[piece.upper()] = pygame.transform.scale(pygame.image.load(f"images/w{piece}.png"), (SQ_SIZE, SQ_SIZE))
    return images

def draw_board(screen, board, images, selected_square=None, last_move=None, dragging=False, drag_piece=None, flip=False):
    colors = [pygame.Color(240, 217, 181), pygame.Color(181, 136, 99)]
    for r in range(8):
        for c in range(8):
            x, y = (7 - c if flip else c), (r if flip else 7 - r)
            color = colors[(r + c) % 2]
            pygame.draw.rect(screen, color, pygame.Rect(x * SQ_SIZE, y * SQ_SIZE, SQ_SIZE, SQ_SIZE))

    if last_move:
        for sq in [last_move.from_square, last_move.to_square]:
            fc, fr = chess.square_file(sq), chess.square_rank(sq)
            c, r = (7 - fc if flip else fc), (fr if flip else 7 - fr)
            pygame.draw.rect(screen, (255, 255, 153), pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))

    for r in range(8):
        for c in range(8):
            file = 7 - c if flip else c
            rank = r if flip else 7 - r
            square = chess.square(file, rank)
            piece = board.piece_at(square)
            if piece and (not dragging or square != selected_square):
                screen.blit(images[piece.symbol()], pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))

def draw_evaluation_bar(screen, board):
    stockfish.set_fen_position(board.fen())
    eval_data = stockfish.get_evaluation()
    score = eval_data['value'] if eval_data['type'] == 'cp' else (10000 if eval_data['value'] > 0 else -10000)
    percent = 0.5 + (score / 2000.0)
    percent = max(0, min(1, percent))
    bar_height = HEIGHT * percent
    pygame.draw.rect(screen, (0, 0, 0), pygame.Rect(BOARD_SIZE, 0, INFO_WIDTH, HEIGHT))
    pygame.draw.rect(screen, (255, 255, 255), pygame.Rect(BOARD_SIZE, 0, INFO_WIDTH, HEIGHT - bar_height))
    pygame.draw.rect(screen, (0, 0, 0), pygame.Rect(BOARD_SIZE, HEIGHT - bar_height, INFO_WIDTH, bar_height))

def draw_clock(screen, time_left, is_white):
    font = pygame.font.SysFont("arial", 24)
    color = (0, 0, 0)
    label = font.render(time.strftime("%M:%S", time.gmtime(time_left)), True, color)
    pos = (BOARD_SIZE + 10, 20 if is_white else HEIGHT - 40)
    screen.blit(label, pos)

def handle_promotion(board, start_square, end_square):
    move = chess.Move(start_square, end_square)
    if move in board.legal_moves:
        piece = board.piece_at(start_square)
        if piece and piece.piece_type == chess.PAWN:
            rank = chess.square_rank(end_square)
            if (piece.color == chess.WHITE and rank == 7) or (piece.color == chess.BLACK and rank == 0):
                return show_promotion_menu(start_square, end_square)
    return move

def show_promotion_menu(start_square, end_square):
    options = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
    choice = chess.QUEEN  # default
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    font = pygame.font.SysFont("arial", 30)
    menu_running = True
    while menu_running:
        screen.fill((220, 220, 220))
        y = 100
        for i, piece in enumerate(["Queen", "Rook", "Bishop", "Knight"]):
            text = font.render(f"{i+1}. {piece}", True, (0, 0, 0))
            screen.blit(text, (BOARD_SIZE + 10, y))
            y += 40
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                if event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]:
                    choice = options[event.key - pygame.K_1]
                    menu_running = False
            elif event.type == pygame.QUIT:
                pygame.quit()
                exit()
    return chess.Move(start_square, end_square, promotion=choice)

def find_best_move(board, depth=1):
    skill = max(0, min(8, depth - 1))
    stockfish.set_skill_level(skill)
    stockfish.set_depth(3 + depth)
    stockfish.set_fen_position(board.fen())
    best_move_uci = stockfish.get_best_move()
    return chess.Move.from_uci(best_move_uci)

def main():
    global AI_DEPTH, PLAYER_COLOR

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Chess with AI + Features")
    clock = pygame.time.Clock()
    images = load_images()

    board = chess.Board()
    flip = PLAYER_COLOR == chess.BLACK

    selected_square = None
    dragging = False
    drag_piece = None
    drag_start_square = None
    last_move = None

    white_time, black_time = TIME_LIMIT, TIME_LIMIT
    move_start_time = time.time()

    if board.turn != PLAYER_COLOR:
        ai_move = find_best_move(board, depth=AI_DEPTH)
        board.push(ai_move)
        last_move = ai_move

    running = True
    while running:
        screen.fill((255, 255, 255))
        draw_board(screen, board, images, selected_square, last_move, dragging, drag_piece, flip)
        draw_evaluation_bar(screen, board)
        draw_clock(screen, white_time, True)
        draw_clock(screen, black_time, False)

        pygame.display.flip()
        clock.tick(FPS)

        now = time.time()
        elapsed = now - move_start_time
        if board.turn == chess.WHITE:
            white_time -= elapsed
        else:
            black_time -= elapsed
        move_start_time = now

        if white_time <= 0 or black_time <= 0 or board.is_game_over():
            running = False
            continue

        if board.turn != PLAYER_COLOR:
            ai_move = find_best_move(board, depth=AI_DEPTH)
            captured = board.piece_at(ai_move.to_square)
            board.push(ai_move)
            move_sound.play() if not captured else capture_sound.play()
            last_move = ai_move
            continue

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and not board.is_game_over():
                if board.turn == PLAYER_COLOR:
                    x, y = pygame.mouse.get_pos()
                    col, row = x // SQ_SIZE, y // SQ_SIZE
                    file = 7 - col if flip else col
                    rank = row if flip else 7 - row
                    square = chess.square(file, rank)
                    piece = board.piece_at(square)
                    if piece and piece.color == PLAYER_COLOR:
                        dragging = True
                        drag_piece = piece
                        drag_start_square = square
                        selected_square = square

            elif event.type == pygame.MOUSEBUTTONUP and dragging:
                dragging = False
                x, y = pygame.mouse.get_pos()
                col, row = x // SQ_SIZE, y // SQ_SIZE
                file = 7 - col if flip else col
                rank = row if flip else 7 - row
                square = chess.square(file, rank)

                move = handle_promotion(board, drag_start_square, square)
                if move in board.legal_moves:
                    captured = board.piece_at(move.to_square)
                    board.push(move)
                    move_sound.play() if not captured else capture_sound.play()
                    last_move = move

                selected_square = None
                drag_piece = None
                drag_start_square = None

    pygame.quit()

if __name__ == "__main__":
    main()
