import unittest
from enum import Enum, auto


class EChessmanType(Enum):
    KING = auto()
    QUEEN = auto()
    ROOK = auto()
    BISHOP = auto()
    KNIGHT = auto()
    PAWN = auto()


class ESide(Enum):
    WHITE = auto()
    BLACK = auto()


class TChessField:
    def __init__(self, row: int, col: int):
        self.row = row
        self.col = col
        self.chessman = None  # Добавляем атрибут для хранения фигуры на поле
        self.fields = ["A", "B", "C", "D", "E", "F", "G", "H"]

    def __repr__(self):
        return f"{self.fields[self.row - 1]}{self.col}"

    def get_row(self) -> int:
        return self.row

    def get_col(self) -> int:
        return self.col

    def is_busy(self) -> bool:
        return self.chessman is not None  # Проверка наличия фигуры на поле

    def set_chessman(self, chessman: 'TChessman'):
        self.chessman = chessman

    def remove_chessman(self):
        self.chessman.position = None
        self.chessman = None


class TChessboard:
    def __init__(self):
        self.board = [[TChessField(row, col) for col in range(1, 9)] for row in range(1, 9)]

    def place_chessman(self, chessman: "TChessman", row: int, col: int):
        self.board[row - 1][col - 1].set_chessman(chessman)

    def get_field(self, row: int, col: int) -> TChessField | bool:
        try:
            return self.board[row - 1][col - 1]
        except IndexError:
            return False

    def __iter__(self):
        for columns in self.board:
            for fields in columns:
                yield fields


class TChessMove:
    def __init__(self, from_position: TChessField, to_position: TChessField, chessman, flag):
        self.from_position = from_position
        self.to_position = to_position
        self.chessman = chessman
        self.flag = flag

    def __str__(self) -> str:
        if self.flag == "Поле занято":
            return f"Поле занято"
        if self.flag == "Выход за границы поля":
            return f"Выход за пределы игрового поля"
        if self.flag == "Фигура не может сходить на данное поле":
            return f"Недосягаемое поле"
        return f"{self.flag} {self.from_position}->{self.to_position}"


class iChessman:
    def get_position(self) -> TChessField:
        raise NotImplementedError("Метод get_position должен быть переопределен в подклассах")

    def go_to_position(self, new_position: TChessField) -> TChessMove:
        raise NotImplementedError("Метод go_to_position должен быть переопределен в подклассах")


class TChessman(iChessman):
    def __init__(self, chessman_type: EChessmanType, cb: TChessboard, side: ESide, position: TChessField):
        self.chessman_type = chessman_type
        self.cb = cb
        self.side = side
        self.position = position
        self.position.set_chessman(self)  # Устанавливаем фигуру на поле

    def get_position(self) -> TChessField:
        return self.position

    def __repr__(self):
        return f"{self.side.name} {self.chessman_type.name}"

    def go_to_position(self, new_position: TChessField) -> TChessMove:
        # Проверка, что новое поле не занято фигурой того же цвета
        if new_position is False:
            flag = "Выход за границы поля"
            move = TChessMove(self.position, new_position, self, flag)
            return move
        if new_position.is_busy():
            if new_position.chessman.side == self.side:
                flag = "Поле занято"
                move = TChessMove(self.position, new_position, self, flag)
                return move
        if new_position.get_col() not in range(1, 9) or new_position.get_row() not in range(1, 9):
            flag = "Выход за границы поля"
            move = TChessMove(self.position, new_position, self, flag)
            return move
        # Вызов метода проверки возможности хода для конкретного типа фигуры
        if self._can_move(new_position):
            flag = f"{str(self)}"
            move = TChessMove(self.position, new_position, self, flag)
            if new_position.is_busy():
                new_position.chessman.remove_from_board()
            self.position.remove_chessman()
            self.position = new_position
            self.position.set_chessman(self)
            return move
        flag = "Фигура не может сходить на данное поле"
        move = TChessMove(self.position, new_position, self, flag)
        return move

    def remove_from_board(self):
        """Отвязывает фигуру от поля."""
        self.position.remove_chessman()
        self.position = None

    def _can_move(self, new_position: TChessField) -> bool:
        # Этот метод должен быть переопределен в подклассах для каждого типа фигуры
        raise NotImplementedError("Метод _can_move должен быть переопределен в подклассах")


# Класс Ферзя
class TQueen(TChessman):
    def __init__(self, cb: TChessboard, side: ESide, position: TChessField):
        super().__init__(EChessmanType.QUEEN, cb, side, position)

    def _can_move(self, new_position: TChessField) -> bool:
        row_diff = abs(self.position.get_row() - new_position.get_row())
        col_diff = abs(self.position.get_col() - new_position.get_col())

        # Проверяем, что ход по диагонали, горизонтали или вертикали
        if (row_diff == col_diff) or (row_diff == 0) or (col_diff == 0):
            # Проверяем наличие фигур на пути
            if row_diff == 0:  # Горизонтальный ход
                for col in range(min(self.position.get_col(), new_position.get_col()) + 1,
                                 max(self.position.get_col(), new_position.get_col())):
                    if self.cb.get_field(self.position.get_row(), col).is_busy():
                        return False
            elif col_diff == 0:  # Вертикальный ход
                for row in range(min(self.position.get_row(), new_position.get_row()) + 1,
                                 max(self.position.get_row(), new_position.get_row())):
                    if self.cb.get_field(row, self.position.get_col()).is_busy():
                        return False
            else:  # Диагональный ход
                row_step = 1 if self.position.get_row() < new_position.get_row() else -1
                col_step = 1 if self.position.get_col() < new_position.get_col() else -1
                for i in range(1, row_diff):
                    if self.cb.get_field(self.position.get_row() + i * row_step,
                                         self.position.get_col() + i * col_step).is_busy():
                        return False
            return True
        return False


# Класс Коня
class TKnight(TChessman):
    def __init__(self, cb, side: ESide, position: TChessField):
        super().__init__(EChessmanType.KNIGHT, cb, side, position)

    def _can_move(self, new_position: TChessField) -> bool:
        row_diff = abs(self.position.get_row() - new_position.get_row())
        col_diff = abs(self.position.get_col() - new_position.get_col())
        return (row_diff == 2 and col_diff == 1) or (row_diff == 1 and col_diff == 2)


# Тесты для TQueen
class TestQueen(unittest.TestCase):
    def test_queen_move_horizontal(self):
        chessboard = TChessboard()
        queen = TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 3))
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(1, 2))), "WHITE QUEEN A1->A2")
        # фигура queen2 мешает перемещению
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(1, 8))), "Недосягаемое поле")

    def test_queen_move_vertical(self):
        chessboard = TChessboard()
        queen = TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TQueen(chessboard, ESide.WHITE, chessboard.get_field(3, 1))
        # Попытка выхода за доску
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(1, 9))), "Выход за пределы игрового поля")
        # фигура мешает перемещению
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(8, 1))), "Недосягаемое поле")

    def test_queen_move_diagonal(self):
        chessboard = TChessboard()
        queen = TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TQueen(chessboard, ESide.WHITE, chessboard.get_field(3, 3))
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(2, 2))), "WHITE QUEEN A1->B2")
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(8, 8))), "Недосягаемое поле")

    def test_queen_move_invalid(self):
        chessboard = TChessboard()
        queen = TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(3, 4))),
                         "Недосягаемое поле")  # Не по диагонали, горизонтали или вертикали
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(2, 3))),
                         "Недосягаемое поле")  # Не по диагонали, горизонтали или вертикали

    def test_queen_move_to_occupied_square(self):
        chessboard = TChessboard()
        queen = TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 2))
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(1, 2))),
                         "Поле занято")  # Поле занято фигурой того же цвета

    def test_queen_attacks_occupied_square(self):
        chessboard = TChessboard()
        queen = TQueen(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TKnight(chessboard, ESide.BLACK, chessboard.get_field(1, 2))
        self.assertEqual(str(queen.go_to_position(chessboard.get_field(1, 2))), "WHITE QUEEN A1->A2")


# Тесты для TKnight
class TestKnight(unittest.TestCase):
    def test_knight_move_1(self):
        chessboard = TChessboard()
        knight1 = TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        self.assertEqual(str(knight1.go_to_position(chessboard.get_field(2, 3))), "WHITE KNIGHT A1->B3")
        knight2 = TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        self.assertEqual(str(knight2.go_to_position(chessboard.get_field(3, 2))), "WHITE KNIGHT A1->C2")
        knight3 = TKnight(chessboard, ESide.WHITE, chessboard.get_field(4, 5))
        self.assertEqual(str(knight3.go_to_position(chessboard.get_field(6, 6))), "WHITE KNIGHT D5->F6")

    def test_knight_move_invalid_positions(self):
        chessboard = TChessboard()
        knight = TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        self.assertEqual(str(knight.go_to_position(chessboard.get_field(1, 2))),
                         "Недосягаемое поле")  # Неправильный ход
        self.assertEqual(str(knight.go_to_position(chessboard.get_field(2, 2))),
                         "Недосягаемое поле")  # Неправильный ход
        self.assertEqual(str(knight.go_to_position(chessboard.get_field(3, 3))),
                         "Недосягаемое поле")  # Неправильный ход

    def test_knight_move_to_occupied_square(self):
        chessboard = TChessboard()
        knight = TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TQueen(chessboard, ESide.WHITE, chessboard.get_field(2, 3))
        self.assertEqual(str(knight.go_to_position(chessboard.get_field(2, 3))), "Поле занято")  # Поле занято

    def test_knight_attack_an_occupied_square(self):
        chessboard = TChessboard()
        knight = TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 1))
        TQueen(chessboard, ESide.BLACK, chessboard.get_field(2, 3))
        self.assertEqual(str(knight.go_to_position(chessboard.get_field(2, 3))),
                         "WHITE KNIGHT A1->B3")  # взятие фигуры

    def test_knight_move_out(self):
        chessboard = TChessboard()
        knight = TKnight(chessboard, ESide.WHITE, chessboard.get_field(1, 8))
        self.assertEqual(str(knight.go_to_position(chessboard.get_field(3, 9))),
                         "Выход за пределы игрового поля")  # Выход за границы"""


# Запуск тестов
if __name__ == '__main__':
    unittest.main()
