import pygame
import random

pygame.init()

# 상수
COLS, ROWS = 10, 20
BLOCK = 32
WIDTH = COLS * BLOCK + 200
HEIGHT = ROWS * BLOCK

BLACK   = (0, 0, 0)
GRAY    = (40, 40, 40)
WHITE   = (255, 255, 255)

COLORS = [
    (0, 240, 240),   # I - 청록
    (240, 160, 0),   # O - 노랑
    (160, 0, 240),   # T - 보라
    (0, 240, 0),     # S - 초록
    (240, 0, 0),     # Z - 빨강
    (0, 0, 240),     # J - 파랑
    (240, 120, 0),   # L - 주황
]

SHAPES = [
    [[1,1,1,1]],                          # I
    [[1,1],[1,1]],                         # O
    [[0,1,0],[1,1,1]],                     # T
    [[0,1,1],[1,1,0]],                     # S
    [[1,1,0],[0,1,1]],                     # Z
    [[1,0,0],[1,1,1]],                     # J
    [[0,0,1],[1,1,1]],                     # L
]

def rotate(shape):
    return [list(row) for row in zip(*shape[::-1])]

class Piece:
    def __init__(self):
        idx = random.randrange(len(SHAPES))
        self.shape = [row[:] for row in SHAPES[idx]]
        self.color = COLORS[idx]
        self.x = COLS // 2 - len(self.shape[0]) // 2
        self.y = 0

class Tetris:
    def __init__(self):
        self.board = [[None]*COLS for _ in range(ROWS)]
        self.score = 0
        self.level = 1
        self.lines = 0
        self.piece = Piece()
        self.next = Piece()
        self.game_over = False
        self.fall_speed = 500
        self.last_fall = pygame.time.get_ticks()

    def valid(self, piece, dx=0, dy=0, shape=None):
        s = shape if shape else piece.shape
        for r, row in enumerate(s):
            for c, cell in enumerate(row):
                if cell:
                    nx, ny = piece.x + c + dx, piece.y + r + dy
                    if nx < 0 or nx >= COLS or ny >= ROWS:
                        return False
                    if ny >= 0 and self.board[ny][nx]:
                        return False
        return True

    def lock(self):
        for r, row in enumerate(self.piece.shape):
            for c, cell in enumerate(row):
                if cell:
                    ny = self.piece.y + r
                    if ny < 0:
                        self.game_over = True
                        return
                    self.board[ny][self.piece.x + c] = self.piece.color
        self.clear_lines()
        self.piece = self.next
        self.next = Piece()
        if not self.valid(self.piece):
            self.game_over = True

    def clear_lines(self):
        cleared = [r for r in range(ROWS) if all(self.board[r])]
        for r in cleared:
            del self.board[r]
            self.board.insert(0, [None]*COLS)
        n = len(cleared)
        pts = [0, 100, 300, 500, 800]
        self.score += pts[n] * self.level
        self.lines += n
        self.level = self.lines // 10 + 1
        self.fall_speed = max(100, 500 - (self.level - 1) * 40)

    def hard_drop(self):
        while self.valid(self.piece, dy=1):
            self.piece.y += 1
        self.lock()

    def ghost_y(self):
        y = self.piece.y
        while self.valid(self.piece, dy=y - self.piece.y + 1):
            y += 1
        return y

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.last_fall >= self.fall_speed:
            if self.valid(self.piece, dy=1):
                self.piece.y += 1
            else:
                self.lock()
            self.last_fall = now

def draw_block(surf, x, y, color, size=BLOCK):
    rect = pygame.Rect(x, y, size - 1, size - 1)
    pygame.draw.rect(surf, color, rect)
    light = tuple(min(255, c + 60) for c in color)
    pygame.draw.rect(surf, light, rect, 2)

def draw_board(surf, game):
    # 배경
    pygame.draw.rect(surf, GRAY, (0, 0, COLS * BLOCK, ROWS * BLOCK))
    for r in range(ROWS):
        for c in range(COLS):
            if game.board[r][c]:
                draw_block(surf, c * BLOCK, r * BLOCK, game.board[r][c])
            else:
                pygame.draw.rect(surf, (25, 25, 25),
                                 (c * BLOCK, r * BLOCK, BLOCK - 1, BLOCK - 1))

    # 고스트
    gy = game.ghost_y()
    for r, row in enumerate(game.piece.shape):
        for c, cell in enumerate(row):
            if cell:
                gx = (game.piece.x + c) * BLOCK
                gyy = (gy + r) * BLOCK
                ghost_color = tuple(c // 4 for c in game.piece.color)
                pygame.draw.rect(surf, ghost_color,
                                 (gx, gyy, BLOCK - 1, BLOCK - 1), 2)

    # 현재 조각
    for r, row in enumerate(game.piece.shape):
        for c, cell in enumerate(row):
            if cell:
                draw_block(surf, (game.piece.x + c) * BLOCK,
                           (game.piece.y + r) * BLOCK, game.piece.color)

def draw_side(surf, game, font, small_font):
    ox = COLS * BLOCK + 10
    # 다음 조각
    surf.blit(font.render("NEXT", True, WHITE), (ox, 10))
    nw = len(game.next.shape[0])
    nh = len(game.next.shape)
    nx0 = ox + (180 - nw * BLOCK) // 2
    ny0 = 40 + (4 * BLOCK - nh * BLOCK) // 2
    for r, row in enumerate(game.next.shape):
        for c, cell in enumerate(row):
            if cell:
                draw_block(surf, nx0 + c * BLOCK, ny0 + r * BLOCK, game.next.color)

    y = 190
    for label, val in [("SCORE", str(game.score)),
                       ("LEVEL", str(game.level)),
                       ("LINES", str(game.lines))]:
        surf.blit(font.render(label, True, WHITE), (ox, y))
        surf.blit(font.render(val, True, (255, 220, 0)), (ox, y + 28))
        y += 80

    controls = ["← → 이동", "↑ 회전", "↓ 빠르게",
                "Space 즉시낙하", "P 일시정지", "R 재시작"]
    y = HEIGHT - len(controls) * 22 - 10
    for line in controls:
        surf.blit(small_font.render(line, True, (160, 160, 160)), (ox, y))
        y += 22

def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("테트리스")
    clock = pygame.time.Clock()

    try:
        font = pygame.font.SysFont("맑은고딕", 22, bold=True)
        small_font = pygame.font.SysFont("맑은고딕", 16)
    except:
        font = pygame.font.SysFont(None, 24, bold=True)
        small_font = pygame.font.SysFont(None, 18)

    game = Tetris()
    paused = False
    das_timer = 0
    das_dir = 0
    DAS_DELAY = 170
    DAS_REPEAT = 50
    das_last = 0

    pygame.time.set_timer(pygame.USEREVENT, 50)

    running = True
    while running:
        dt = clock.tick(60)
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    game = Tetris()
                    paused = False
                elif event.key == pygame.K_p and not game.game_over:
                    paused = not paused
                elif not paused and not game.game_over:
                    if event.key == pygame.K_UP:
                        new_shape = rotate(game.piece.shape)
                        # 벽 킥
                        for kick in [0, -1, 1, -2, 2]:
                            if game.valid(game.piece, dx=kick, shape=new_shape):
                                game.piece.shape = new_shape
                                game.piece.x += kick
                                break
                    elif event.key == pygame.K_SPACE:
                        game.hard_drop()
                    elif event.key == pygame.K_LEFT:
                        das_dir = -1
                        das_timer = now
                        if game.valid(game.piece, dx=-1):
                            game.piece.x -= 1
                    elif event.key == pygame.K_RIGHT:
                        das_dir = 1
                        das_timer = now
                        if game.valid(game.piece, dx=1):
                            game.piece.x += 1
                    elif event.key == pygame.K_DOWN:
                        if game.valid(game.piece, dy=1):
                            game.piece.y += 1
                            game.last_fall = now

            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    das_dir = 0

        # DAS (방향키 연속 입력)
        if das_dir and not paused and not game.game_over:
            if now - das_timer > DAS_DELAY:
                if now - das_last > DAS_REPEAT:
                    if game.valid(game.piece, dx=das_dir):
                        game.piece.x += das_dir
                    das_last = now

        # 아래 키 누르고 있는 동안 빠른 낙하
        keys = pygame.key.get_pressed()
        if keys[pygame.K_DOWN] and not paused and not game.game_over:
            if now - game.last_fall >= 50:
                if game.valid(game.piece, dy=1):
                    game.piece.y += 1
                game.last_fall = now

        if not paused and not game.game_over:
            game.update()

        # 그리기
        screen.fill(BLACK)
        draw_board(screen, game)
        pygame.draw.line(screen, (80, 80, 80),
                         (COLS * BLOCK, 0), (COLS * BLOCK, HEIGHT))
        draw_side(screen, game, font, small_font)

        if paused:
            overlay = pygame.Surface((COLS * BLOCK, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            screen.blit(overlay, (0, 0))
            txt = font.render("일시정지 (P)", True, WHITE)
            screen.blit(txt, (COLS * BLOCK // 2 - txt.get_width() // 2,
                               HEIGHT // 2 - txt.get_height() // 2))

        if game.game_over:
            overlay = pygame.Surface((COLS * BLOCK, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            screen.blit(overlay, (0, 0))
            for i, line in enumerate(["GAME OVER",
                                       f"점수: {game.score}",
                                       "R키로 재시작"]):
                txt = font.render(line, True, (255, 80, 80) if i == 0 else WHITE)
                screen.blit(txt, (COLS * BLOCK // 2 - txt.get_width() // 2,
                                   HEIGHT // 2 - 40 + i * 35))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
