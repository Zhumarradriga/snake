import pygame
import sqlite3
import random
import time
from typing import List, Tuple, Optional
import sys

# Инициализация Pygame
pygame.init()
pygame.font.init()

# Константы
WIDTH, HEIGHT = 640, 480
CELL_SIZE = 20
GRID_WIDTH = WIDTH // CELL_SIZE
GRID_HEIGHT = HEIGHT // CELL_SIZE
YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GRAY = (128, 128, 128)
FPS = 10


class LeaderboardDB:
    """Класс для работы с базой данных таблицы лидеров"""

    def __init__(self, db_name: str = 'snake_leaderboard.db'):
        self.conn = sqlite3.connect(db_name)
        self.create_table()

    def create_table(self) -> None:
        """Создает таблицу для хранения результатов, если она не существует"""
        cursor = self.conn.cursor()
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS leaderboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT NOT NULL,
            score INTEGER NOT NULL,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        self.conn.commit()

    def validate_player_name(self, player_name: str) -> bool:
        if not player_name or len(player_name) > 20:
            return False
        return player_name.isalnum()

    def save_score(self, player_name: str, score: int) -> bool:
        """Сохраняет результат игрока в базу данных"""
        if not self.validate_player_name(player_name):
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            'INSERT INTO leaderboard (player_name, score) VALUES (?, ?)',
            (player_name, score)
        )
        self.conn.commit()
        return True

    def get_leaderboard(self, limit: int = 10) -> List[Tuple[str, int, str]]:
        """Получает таблицу лидеров из базы данных"""
        cursor = self.conn.cursor()
        cursor.execute('''
        SELECT player_name, score, date 
        FROM leaderboard 
        ORDER BY score DESC 
        LIMIT ?
        ''', (limit,))
        return cursor.fetchall()

    def close(self) -> None:
        """Закрывает соединение с базой данных"""
        self.conn.close()


class SnakeGame:
    """Класс с основной логикой игры Змейка"""

    def __init__(self, width: int = 640, height: int = 480, cell_size: int = 20):
        self.width = width
        self.height = height
        self.cell_size = cell_size
        self.reset_game()

    def reset_game(self) -> None:
        """Сбрасывает игру к начальному состоянию"""
        self.snake = [(self.width // 2, self.height // 2)]
        self.direction = (0, -1)  # Начальное направление - вверх
        self.food = self.generate_food_position()
        self.score = 0
        self.game_over = False
        self.speed = 10  # Начальная скорость

    def generate_food_position(self) -> Tuple[int, int]:
        """Генерирует новую позицию для еды"""
        while True:
            x = random.randint(0, (self.width - self.cell_size) //
                               self.cell_size) * self.cell_size
            y = random.randint(0, (self.height - self.cell_size) //
                               self.cell_size) * self.cell_size
            if (x, y) not in self.snake:
                return (x, y)

    def move_snake(self) -> bool:
        """Двигает змейку в текущем направлении и возвращает True, если игра продолжается"""
        if self.game_over:
            return False

        # Вычисляем новую позицию головы
        head_x, head_y = self.snake[0]
        dir_x, dir_y = self.direction
        new_head = (
            (head_x + dir_x * self.cell_size) % self.width,
            (head_y + dir_y * self.cell_size) % self.height
        )

        # Проверка на столкновение с собой
        self.snake.insert(0, new_head)

        # Проверяем столкновение с самим собой (кроме хвоста, который мы удалим позже)
        # Проверяем все сегменты кроме будущего нового хвоста
        if new_head in self.snake[1:-1]:
            self.game_over = True
            return False

        # Проверка на поедание еды
        if new_head == self.food:
            self.score += 10
            self.food = self.generate_food_position()
            # Увеличиваем скорость каждые 50 очков
            self.speed = 10 + (self.score // 50)
        else:
            # Удаляем хвост, если не съели еду
            self.snake.pop()

        return True

    def change_direction(self, new_direction: Tuple[int, int]) -> None:
        """Изменяет направление движения змейки"""
        # Запрещаем разворот на 180 градусов
        if (self.direction[0] + new_direction[0] != 0) or (self.direction[1] + new_direction[1] != 0):
            self.direction = new_direction

    def is_game_over(self) -> bool:
        """Проверяет, закончена ли игра"""
        return self.game_over

    def get_score(self) -> int:
        """Возвращает текущий счет"""
        return self.score

    def get_game_state(self) -> dict:
        """Возвращает текущее состояние игры в виде словаря"""
        return {
            'snake': self.snake,
            'direction': self.direction,
            'food': self.food,
            'score': self.score,
            'game_over': self.game_over,
            'speed': self.speed
        }

    def increase_speed(self, amount: int = 1) -> None:
        """Увеличивает скорость игры"""
        self.speed = max(5, min(30, self.speed + amount))

    # Также можно реализовать метод установки сложности
    def set_difficulty(self, difficulty: str) -> None:
        """Устанавливает уровень сложности"""
        difficulties = {
            'easy': 8,
            'medium': 12,
            'hard': 18
        }
        self.speed = difficulties.get(difficulty, 10)


class GameUI:
    """Класс для отображения графического интерфейса игры"""

    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Змейка с таблицей лидеров')
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('Arial', 24)
        self.small_font = pygame.font.SysFont('Arial', 18)
        self.game = SnakeGame(WIDTH, HEIGHT, CELL_SIZE)
        self.db = LeaderboardDB()
        self.input_active = False
        self.player_name = ""
        self.show_leaderboard = False
        self.running = True

    def draw_grid(self):
        """Рисует сетку на игровом поле"""
        for x in range(0, WIDTH, CELL_SIZE):
            pygame.draw.line(self.screen, GRAY, (x, 0), (x, HEIGHT), 1)
        for y in range(0, HEIGHT, CELL_SIZE):
            pygame.draw.line(self.screen, GRAY, (0, y), (WIDTH, y), 1)

    def draw_snake(self):
        """Рисует змейку на экране"""
        for i, segment in enumerate(self.game.snake):
            color = GREEN if i > 0 else (0, 200, 0)  # Голова темнее
            pygame.draw.rect(self.screen, color,
                             (segment[0], segment[1], CELL_SIZE, CELL_SIZE))
            pygame.draw.rect(self.screen, BLACK,
                             (segment[0], segment[1], CELL_SIZE, CELL_SIZE), 1)

    def draw_food(self):
        """Рисует еду на экране"""
        pygame.draw.rect(self.screen, RED,
                         (self.game.food[0], self.game.food[1], CELL_SIZE, CELL_SIZE))
        pygame.draw.rect(self.screen, BLACK,
                         (self.game.food[0], self.game.food[1], CELL_SIZE, CELL_SIZE), 1)

    def draw_score(self):
        """Отображает текущий счет"""
        score_text = self.font.render(
            f'Счет: {self.game.get_score()}', True, WHITE)
        self.screen.blit(score_text, (10, 10))

    def draw_game_over(self):
        """Отображает экран окончания игры"""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        self.screen.blit(overlay, (0, 0))

        game_over_text = self.font.render('Игра окончена!', True, WHITE)
        score_text = self.font.render(
            f'Ваш счет: {self.game.get_score()}', True, WHITE)
        save_text = self.font.render(
            'Введите имя для сохранения результата:', True, WHITE)
        name_text = self.font.render(self.player_name, True, GREEN)
        instruction_text = self.small_font.render(
            'Нажмите Enter для сохранения или Esc для выхода', True, WHITE)

        self.screen.blit(game_over_text, (WIDTH//2 -
                         game_over_text.get_width()//2, HEIGHT//2 - 60))
        self.screen.blit(
            score_text, (WIDTH//2 - score_text.get_width()//2, HEIGHT//2 - 20))
        self.screen.blit(
            save_text, (WIDTH//2 - save_text.get_width()//2, HEIGHT//2 + 20))
        self.screen.blit(
            name_text, (WIDTH//2 - name_text.get_width()//2, HEIGHT//2 + 60))
        self.screen.blit(instruction_text, (WIDTH//2 -
                         instruction_text.get_width()//2, HEIGHT//2 + 100))

    def draw_leaderboard(self):
        """Отображает таблицу лидеров"""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        title = self.font.render('Таблица лидеров', True, WHITE)
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 30))

        leaderboard = self.db.get_leaderboard()
        y_pos = 80

        # Заголовок таблицы
        header = self.font.render('Место | Игрок | Счет | Дата',
                                  True, YELLOW if 'YELLOW' in globals() else (255, 255, 0))
        self.screen.blit(header, (WIDTH//2 - header.get_width()//2, y_pos))
        y_pos += 40

        # Строки таблицы
        for i, (name, score, date_str) in enumerate(leaderboard, 1):
            # Берем только дату без времени
            date_formatted = date_str.split()[0]
            entry = self.small_font.render(
                f'{i}. {name} - {score} очков ({date_formatted})', True, WHITE)
            self.screen.blit(entry, (WIDTH//2 - entry.get_width()//2, y_pos))
            y_pos += 30

        instruction = self.small_font.render(
            'Нажмите Esc для возврата в игру', True, WHITE)
        self.screen.blit(
            instruction, (WIDTH//2 - instruction.get_width()//2, HEIGHT - 40))

    def handle_events(self):
        """Обрабатывает события игры"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            # Обработка клавиш во время игры
            if not self.game.is_game_over() and not self.show_leaderboard:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP or event.key == pygame.K_w:
                        self.game.change_direction((0, -1))
                    elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                        self.game.change_direction((0, 1))
                    elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                        self.game.change_direction((-1, 0))
                    elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                        self.game.change_direction((1, 0))
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_TAB:
                        self.show_leaderboard = True

            # Обработка клавиш на экране окончания игры
            if self.game.is_game_over() and not self.show_leaderboard:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_RETURN and self.player_name:
                        if self.db.save_score(self.player_name, self.game.get_score()):
                            self.player_name = ""
                            self.game.reset_game()
                        # Если имя некорректное, не сохраняем и не выходим
                    elif event.key == pygame.K_BACKSPACE:
                        self.player_name = self.player_name[:-1]
                    elif len(self.player_name) < 20 and event.unicode.isalnum() or event.unicode in ['_', '-']:
                        self.player_name += event.unicode

            # Обработка клавиш в таблице лидеров
            if self.show_leaderboard:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.show_leaderboard = False

    def game_loop(self):
        """Основной цикл игры"""
        last_move_time = time.time()

        while self.running:
            self.handle_events()

            # Обновление игры
            current_time = time.time()
            if not self.game.is_game_over() and not self.show_leaderboard and current_time - last_move_time > 1.0 / self.game.get_game_state()['speed']:
                self.game.move_snake()
                last_move_time = current_time

            # Отрисовка
            self.screen.fill(BLACK)
            self.draw_grid()
            self.draw_snake()
            self.draw_food()
            self.draw_score()

            if self.game.is_game_over() and not self.show_leaderboard:
                self.draw_game_over()

            if self.show_leaderboard:
                self.draw_leaderboard()

            pygame.display.flip()
            self.clock.tick(FPS)

        # Закрытие соединения с базой данных
        self.db.close()
        pygame.quit()
        sys.exit()


# Запуск игры
if __name__ == "__main__":
    game_ui = GameUI()
    game_ui.game_loop()
