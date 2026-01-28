import pygame  # ใช้สำหรับจัดการ GUI และอินพุตต่าง ๆ
import chess  # ไลบรารีหมากรุกสำหรับจัดการบอร์ดและกฎของหมากรุก
from stockfish import Stockfish  # ใช้สำหรับเรียกใช้งานเอนจิน Stockfish
import os  # ใช้สำหรับจัดการ path และระบบไฟล์

# กำหนดขนาดหน้าต่าง
WIDTH, HEIGHT = 480, 480
SQ_SIZE = WIDTH // 8  # ขนาดแต่ละช่องของกระดาน
FPS = 60  # เฟรมต่อวินาที

PLAYER_COLOR = chess.WHITE  # สีเริ่มต้นของผู้เล่น
AI_DEPTH = 1  # ระดับความยากของ AI

# ระบุ path ไปยังไฟล์ของ Stockfish
stockfish_path = os.path.join("stockfish", "stockfish-windows-x86-64-avx2.exe")
stockfish = Stockfish(path=stockfish_path)  # สร้างอ็อบเจ็กต์ Stockfish

# ฟังก์ชันขอคำใบ้การเดินจาก Stockfish
def get_hint(board, skill_level):
    stockfish.set_skill_level(max(0, min(8, skill_level)))  # ตั้งค่าระดับความสามารถของ AI
    stockfish.set_depth(12)  # ความลึกในการคิด
    stockfish.set_fen_position(board.fen())  # ตั้งค่า board ปัจจุบันให้ Stockfish
    move = stockfish.get_best_move()  # รับการเดินที่ดีที่สุด
    return chess.Move.from_uci(move) if move else None  # แปลงจาก uci เป็น Move และคืนค่า

# โหลดภาพหมากรุกทั้งหมดเก็บไว้ใน dictionary
def load_images():
    pieces = ['p', 'r', 'n', 'b', 'q', 'k']  # รายชื่อหมาก 
    images = {}
    for piece in pieces:
        # โหลดภาพหมากดำและหมากขาวและปรับขนาด
        images[piece] = pygame.transform.scale(pygame.image.load(f"images/b{piece}.png"), (SQ_SIZE, SQ_SIZE))
        images[piece.upper()] = pygame.transform.scale(pygame.image.load(f"images/w{piece}.png"), (SQ_SIZE, SQ_SIZE))
    return images

# ฟังก์ชันวาดกระดานและหมาก
def draw_board(screen, board, images, selected_square=None, last_move=None, dragging=False, drag_piece=None, flip=False):
    colors = [pygame.Color(240, 217, 181), pygame.Color(181, 136, 99)]  # สีช่องสลับกัน
    for r in range(8):
        for c in range(8):
            # กำหนดตำแหน่งช่องตามว่าผู้เล่นสีไหน
            x, y = (7 - c if flip else c), (r if flip else 7 - r)
            color = colors[(r + c) % 2]  # เลือกสีสลับ
            pygame.draw.rect(screen, color, pygame.Rect(x * SQ_SIZE, y * SQ_SIZE, SQ_SIZE, SQ_SIZE))  # วาดช่อง

    # ไฮไลต์การเดินล่าสุด
    if last_move:
        for sq in [last_move.from_square, last_move.to_square]:
            fc, fr = chess.square_file(sq), chess.square_rank(sq)
            c, r = (7 - fc if flip else fc), (fr if flip else 7 - fr)
            pygame.draw.rect(screen, (255, 255, 153), pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))

    # ถ้าราชาถูกเช็ค ให้แสดงกรอบสีแดง
    if board.is_check():
        king_square = board.king(board.turn)
        if king_square is not None:
            fc, fr = chess.square_file(king_square), chess.square_rank(king_square)
            c, r = (7 - fc if flip else fc), (fr if flip else 7 - fr)
            pygame.draw.rect(screen, (255, 0, 0), pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE), 5)

    # วาดหมากทั้งหมด (ยกเว้นตัวที่ลากอยู่)
    for r in range(8):
        for c in range(8):
            file = 7 - c if flip else c
            rank = r if flip else 7 - r
            square = chess.square(file, rank)
            piece = board.piece_at(square)
            if piece and (not dragging or square != selected_square):
                screen.blit(images[piece.symbol()], pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))

            if selected_square == square:
                pygame.draw.rect(screen, (0, 255, 0), pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE), 4)

    # วาดจุดบอกตำแหน่งที่เดินได้
    if selected_square is not None:
        piece = board.piece_at(selected_square)
        if piece and piece.color == PLAYER_COLOR:
            for move in board.legal_moves:
                if move.from_square == selected_square:
                    to_sq = move.to_square
                    fc, fr = chess.square_file(to_sq), chess.square_rank(to_sq)
                    c, r = (7 - fc if flip else fc), (fr if flip else 7 - fr)
                    center = (c * SQ_SIZE + SQ_SIZE // 2, r * SQ_SIZE + SQ_SIZE // 2)
                    target_piece = board.piece_at(to_sq)
                    if target_piece:
                        pygame.draw.circle(screen, (255, 0, 0), center, 15, 4)
                    else:
                        pygame.draw.circle(screen, (255, 0, 0), center, 8)

    # แสดงหมากที่ลากตามเมาส์
    if dragging and drag_piece:
        mx, my = pygame.mouse.get_pos()
        img = images[drag_piece.symbol()]
        rect = img.get_rect(center=(mx, my))
        screen.blit(img, rect)

    # วาดเส้นคำใบ้ถ้ามี
    if last_move and hasattr(draw_board, "hint_move") and draw_board.hint_move:
        move = draw_board.hint_move
        fc1, fr1 = chess.square_file(move.from_square), chess.square_rank(move.from_square)
        fc2, fr2 = chess.square_file(move.to_square), chess.square_rank(move.to_square)
        c1, r1 = (7 - fc1 if flip else fc1), (fr1 if flip else 7 - fr1)
        c2, r2 = (7 - fc2 if flip else fc2), (fr2 if flip else 7 - fr2)
        start = (c1 * SQ_SIZE + SQ_SIZE // 2, r1 * SQ_SIZE + SQ_SIZE // 2)
        end = (c2 * SQ_SIZE + SQ_SIZE // 2, r2 * SQ_SIZE + SQ_SIZE // 2)
        pygame.draw.line(screen, (0, 0, 255), start, end, 5)

# แสดงเมนูเลือกสี
def show_color_menu():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Choose your color")
    clock = pygame.time.Clock()
    selected = False
    color = chess.WHITE  # สีเริ่มต้น

    while not selected:
        screen.fill((255, 255, 255))
        show_text_center(screen, "Press W for White or B for Black", 28)
        pygame.display.flip()
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_w:
                    color = chess.WHITE
                    selected = True
                elif event.key == pygame.K_b:
                    color = chess.BLACK
                    selected = True
    return color

# ฟังก์ชันวาดข้อความตรงกลางหน้าจอ
def show_text_center(screen, text, size=36, color=(0, 0, 0)):
    font = pygame.font.SysFont("arial", size, True)
    label = font.render(text, True, color)
    rect = label.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    screen.blit(label, rect)

# จัดการกรณีโปรโมตหมาก
def handle_promotion(board, start_square, end_square, screen, flip):
    piece = board.piece_at(start_square)
    move = chess.Move(start_square, end_square)

    # ตรวจสอบว่าเป็นการโปรโมตหรือไม่
    if piece and piece.piece_type == chess.PAWN:
        promotion_rank = 7 if piece.color == chess.WHITE else 0
        if chess.square_rank(end_square) == promotion_rank:
            promo_piece = show_promotion_menu(screen, flip)
            promotion_map = {
                'q': chess.QUEEN,
                'r': chess.ROOK,
                'b': chess.BISHOP,
                'n': chess.KNIGHT
            }
            promo_move = chess.Move(start_square, end_square, promotion=promotion_map[promo_piece])
            if promo_move in board.legal_moves:
                return promo_move
            else:
                return None

    if move in board.legal_moves:
        return move
    return None

# เมนูเลือกโปรโมตเป็นตัวไหน
def show_promotion_menu(screen, flip=False):
    options = ['q', 'r', 'b', 'n']
    names = {'q': 'Queen', 'r': 'Rook', 'b': 'Bishop', 'n': 'Knight'}
    selected = None
    font = pygame.font.SysFont("arial", 28)
    menu_width, menu_height = 300, 200
    rect = pygame.Rect((WIDTH - menu_width) // 2, (HEIGHT - menu_height) // 2, menu_width, menu_height)
    
    while not selected:
        pygame.draw.rect(screen, (220, 220, 220), rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 2)
        for i, opt in enumerate(options):
            label = font.render(names[opt], True, (0, 0, 0))
            screen.blit(label, (rect.x + 30, rect.y + 20 + i * 40))
        
        pygame.display.flip()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                if rect.collidepoint(mx, my):
                    index = (my - rect.y - 20) // 40
                    if 0 <= index < len(options):
                        selected = options[index]
    return selected

# เรียกหา best move จาก Stockfish
def find_best_move(board, depth=1):
    skill = max(0, min(8, depth - 1))
    search_depth = 3 + depth

    stockfish.set_skill_level(skill)
    stockfish.set_depth(search_depth)
    stockfish.set_fen_position(board.fen())

    best_move_uci = stockfish.get_best_move()
    return chess.Move.from_uci(best_move_uci)

# เมนูเลือกระดับความยากของ AI
def show_level_menu():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Choose AI Level")
    clock = pygame.time.Clock()
    selected = False
    difficulty = 1

    while not selected:
        screen.fill((255, 255, 255))
        show_text_center(screen, "Choose level 1 to 9 (1 = Easiest, 9 = Hardest)", 28)
        pygame.display.flip()
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            elif event.type == pygame.KEYDOWN:
                if pygame.K_1 <= event.key <= pygame.K_9:
                    difficulty = event.key - pygame.K_0
                    selected = True
    return difficulty

# ฟังก์ชันหลัก
def main():
    global AI_DEPTH, PLAYER_COLOR

    PLAYER_COLOR = show_color_menu()  # ให้ผู้เล่นเลือกสี
    flip = PLAYER_COLOR == chess.BLACK  # ถ้าเป็นดำให้พลิกกระดาน
    level = show_level_menu()  # เลือกระดับ AI
    AI_DEPTH = level

    hint_move = None
    hint_timer = 0

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Chess with AI")
    clock = pygame.time.Clock()
    images = load_images()

    board = chess.Board()
    selected_square = None
    running = True
    last_move = None

    dragging = False
    drag_piece = None
    drag_start_square = None

    if board.turn != PLAYER_COLOR:
        ai_move = find_best_move(board, depth=AI_DEPTH)
        board.push(ai_move)
        last_move = ai_move

    while running:
        screen.fill((255, 255, 255))
        draw_board(screen, board, images, selected_square, last_move, dragging, drag_piece, flip=flip)

        if hint_move and pygame.time.get_ticks() - hint_timer < 3000:
            draw_board.hint_move = hint_move
        else:
            draw_board.hint_move = None

        if board.is_game_over():
            result = board.result()
            if result == "1-0":
                msg = "You win!" if PLAYER_COLOR == chess.WHITE else "AI wins!"
            elif result == "0-1":
                msg = "You win!" if PLAYER_COLOR == chess.BLACK else "AI wins!"
            else:
                msg = "Draw!"
            show_text_center(screen, f"Game Over: {msg}", size=40, color=(200, 0, 0))

        pygame.display.flip()
        clock.tick(FPS)

        if board.turn != PLAYER_COLOR and not board.is_game_over():
            ai_move = find_best_move(board, depth=AI_DEPTH)
            board.push(ai_move)
            last_move = ai_move

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_h and board.turn == PLAYER_COLOR:
                    hint_move = get_hint(board, AI_DEPTH)
                    hint_timer = pygame.time.get_ticks()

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

                move = handle_promotion(board, drag_start_square, square, screen, flip)
                if move and move in board.legal_moves:
                    board.push(move)
                    last_move = move

                selected_square = None
                drag_piece = None
                drag_start_square = None

    pygame.quit()

# เรียก main
if __name__ == "__main__":
    main()
