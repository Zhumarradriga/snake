import unittest
import os
from snake import SnakeGame, LeaderboardDB


class TestLeaderboardDB(unittest.TestCase):
    """Тесты для класса LeaderboardDB"""

    def setUp(self):
        """Создает временную базу данных для тестов"""
        self.test_db = 'test_leaderboard.db'
        self.db = LeaderboardDB(self.test_db)

    def tearDown(self):
        """Удаляет временную базу данных после тестов"""
        self.db.close()
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_create_table(self):
        """Тест создания таблицы в базе данных"""
        # Проверяем, что таблица создана
        cursor = self.db.conn.cursor()
        cursor.execute(
            "SELECT name"
            " FROM sqlite_master"
            " WHERE type='table' AND name='leaderboard'")
        result = cursor.fetchone()
        self.assertIsNotNone(result)

    def test_validate_player_name_valid(self):
        """Тест валидации корректного имени игрока"""
        self.assertTrue(self.db.validate_player_name("Player1"))
        self.assertTrue(self.db.validate_player_name("JohnDoe"))
        self.assertTrue(self.db.validate_player_name("A1b2C3"))

    def test_validate_player_name_invalid(self):
        """Тест валидации некорректного имени игрока"""
        self.assertFalse(self.db.validate_player_name(""))  # пустое имя
        self.assertFalse(self.db.validate_player_name(" "*20))  # пробелы
        self.assertFalse(self.db.validate_player_name(
            "Player_1"))  # спецсимволы
        self.assertFalse(self.db.validate_player_name(
            "a"*21))  # слишком длинное

    def test_save_score_valid(self):
        """Тест сохранения корректного результата"""
        result = self.db.save_score("Player1", 100)
        self.assertTrue(result)

        # Проверяем, что результат сохранен
        cursor = self.db.conn.cursor()
        cursor.execute(
            "SELECT *"
            " FROM"
            " leaderboard"
            " WHERE"
            " player_name = 'Player1' AND score = 100")
        self.assertIsNotNone(cursor.fetchone())

    def test_save_score_invalid(self):
        """Тест сохранения некорректного результата"""
        result = self.db.save_score("", 100)  # пустое имя
        self.assertFalse(result)

        result = self.db.save_score("Invalid@Name", 100)  # спецсимволы в имени
        self.assertFalse(result)

        # Проверяем, что результаты не сохранены
        cursor = self.db.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM leaderboard")
        count = cursor.fetchone()[0]
        self.assertEqual(count, 0)

    def test_get_leaderboard(self):
        """Тест получения таблицы лидеров"""
        # Сохраняем несколько результатов
        self.db.save_score("Player1", 100)
        self.db.save_score("Player2", 150)
        self.db.save_score("Player3", 75)

        leaderboard = self.db.get_leaderboard()

        # Проверяем, что результаты отсортированы по убыванию
        self.assertEqual(len(leaderboard), 3)
        self.assertEqual(leaderboard[0][1], 150)  # лучший результат
        self.assertEqual(leaderboard[1][1], 100)
        self.assertEqual(leaderboard[2][1], 75)


class TestSnakeGame(unittest.TestCase):
    """Тесты для класса SnakeGame"""

    def setUp(self):
        """Создает экземпляр игры для тестов"""
        self.game = SnakeGame(width=400, height=400, cell_size=20)

    def test_initial_state(self):
        """Тест начального состояния игры"""
        self.assertEqual(len(self.game.snake), 1)
        self.assertEqual(self.game.score, 0)
        self.assertFalse(self.game.game_over)
        self.assertEqual(self.game.speed, 10)

    def test_generate_food_position(self):
        """Тест генерации позиции для еды"""
        # Проверяем, что еда не генерируется на змейке
        self.game.snake = [(100, 100), (100, 120), (100, 140)]
        food = self.game.generate_food_position()
        self.assertNotIn(food, self.game.snake)

        # Проверяем границы поля
        self.assertGreaterEqual(food[0], 0)
        self.assertLess(food[0], self.game.width)
        self.assertGreaterEqual(food[1], 0)
        self.assertLess(food[1], self.game.height)

    def test_move_snake(self):
        """Тест движения змейки"""
        initial_head = self.game.snake[0]
        self.game.move_snake()

        # Проверяем, что голова переместилась
        new_head = self.game.snake[0]
        self.assertNotEqual(initial_head, new_head)

    def test_food_consumption(self):
        """Тест поедания еды змейкой"""
        # Помещаем еду перед головой змейки
        head_x, head_y = self.game.snake[0]
        self.game.food = (head_x, head_y - self.game.cell_size)
        self.game.direction = (0, -1)  # движение вверх

        initial_score = self.game.score
        initial_length = len(self.game.snake)

        self.game.move_snake()

        # Проверяем, что счет увеличился и змейка выросла
        self.assertEqual(self.game.score, initial_score + 10)
        self.assertEqual(len(self.game.snake), initial_length + 1)

    def test_wall_collision(self):
        """Тест столкновения со стенами (в режиме замкнутого поля)"""
        # Тестируем, что игра не заканчивается при достижении границы
        # потому что поле замкнуто (змейка появляется с другой стороны)
        self.game.snake = [(0, 0)]
        self.game.direction = (-1, 0)  # движение влево за границу
        self.game.move_snake()

        # Змейка должна появиться с правой стороны
        self.assertEqual(self.game.snake[0][0],
                         self.game.width - self.game.cell_size)
        self.assertFalse(self.game.game_over)

    def test_self_collision(self):
        """Тест столкновения змейки с самой собой"""
        # Создаём змейку, которая при движении вправо ударится в своё тело
        self.game.snake = [
            (100, 100),   # голова
            (120, 100),   # тело — сюда пойдёт голова
            (120, 120),
            (100, 120),
            (100, 140)    # хвост (не проверяется при коллизии)
        ]
        self.game.direction = (1, 0)  # движение вправо

        self.game.move_snake()

        # Проверяем, что игра завершилась
        self.assertTrue(self.game.game_over)

    def test_direction_change(self):
        """Тест изменения направления движения"""
        # Начальное направление вверх (0, -1)
        self.assertEqual(self.game.direction, (0, -1))

        # Пытаемся развернуться вниз (запрещено)
        self.game.change_direction((0, 1))
        # направление не изменилось
        self.assertEqual(self.game.direction, (0, -1))

        # Меняем направление вправо
        self.game.change_direction((1, 0))
        self.assertEqual(self.game.direction, (1, 0))

    def test_reset_game(self):
        """Тест сброса игры"""
        # Изменяем состояние игры
        self.game.snake = [(100, 100), (100, 120), (100, 140)]
        self.game.score = 50
        self.game.game_over = True

        # Сбрасываем игру
        self.game.reset_game()

        # Проверяем начальное состояние
        self.assertEqual(len(self.game.snake), 1)
        self.assertEqual(self.game.score, 0)
        self.assertFalse(self.game.game_over)

    def test_speed_increase(self):
        """Тест увеличения скорости"""
        initial_speed = self.game.speed
        self.game.increase_speed(5)
        self.assertEqual(self.game.speed, initial_speed + 5)

        # Проверяем границы скорости
        self.game.speed = 30
        self.game.increase_speed(5)
        self.assertEqual(self.game.speed, 30)  # не больше максимума

        self.game.speed = 5
        self.game.increase_speed(-10)
        self.assertEqual(self.game.speed, 5)  # не меньше минимума

    def test_game_state_serialization(self):
        """Тест сериализации состояния игры"""
        state = self.game.get_game_state()

        # Проверяем наличие всех необходимых полей
        self.assertIn('snake', state)
        self.assertIn('direction', state)
        self.assertIn('food', state)
        self.assertIn('score', state)
        self.assertIn('game_over', state)
        self.assertIn('speed', state)

        # Проверяем типы данных
        self.assertIsInstance(state['snake'], list)
        self.assertIsInstance(state['direction'], tuple)
        self.assertIsInstance(state['food'], tuple)
        self.assertIsInstance(state['score'], int)


if __name__ == '__main__':
    unittest.main()
