package model;

import org.junit.Test;
import org.junit.Before;
import static org.junit.Assert.*;

public class CasinoGameJUnitTest {

    private CasinoGameSimpleTest casino;

    @Before
    public void setUp() {
        // Перед каждым тестом создаем новый экземпляр с начальным балансом
        casino = new CasinoGameSimpleTest();
        System.out.println("--- Настройка теста: новый экземпляр казино ---");
    }

    @Test
    public void testCasinoFlow() {
        System.out.println("=== Тест 1: Полный цикл игры (выигрыш) ===");

        // 1. Делаем ставку
        casino.placeBet();
        assertTrue("Ставка должна быть сделана", casino.isBetPlaced());
        assertEquals("Баланс должен уменьшиться на ставку",
                90.0, casino.getBalance(), 0.001);

        // 2. Запускаем игру
        casino.startGame();
        assertTrue("Игра должна быть запущена", casino.isGameRunning());

        // 3. Объявляем результат (выигрыш)
        casino.declareResult(true);
        assertTrue("Результат должен быть объявлен", casino.isResultDeclared());
        assertFalse("Игра не должна быть запущена после результата", casino.isGameRunning());
        assertEquals("При выигрыше баланс должен увеличиться на ставку × 2",
                110.0, casino.getBalance(), 0.001);

        System.out.println("Тест 1 пройден: успешная игра с выигрышем");
    }

    @Test
    public void testBetCancellation() {
        System.out.println("=== Тест 2: Отмена ставки ===");

        // 1. Делаем ставку
        casino.placeBet();
        assertTrue(casino.isBetPlaced());
        assertEquals(90.0, casino.getBalance(), 0.001);

        // 2. Отменяем ставку
        casino.cancelBet();
        assertFalse("Ставка должна быть отменена", casino.isBetPlaced());
        assertEquals("При отмене баланс должен вернуться к исходному",
                100.0, casino.getBalance(), 0.001);

        System.out.println("Тест 2 пройден: отмена ставки");
    }

    @Test
    public void testLosingGame() {
        System.out.println("=== Тест 3: Игра с проигрышем ===");

        // 1. Делаем ставку
        casino.placeBet();
        assertEquals(90.0, casino.getBalance(), 0.001);

        // 2. Запускаем игру
        casino.startGame();

        // 3. Объявляем результат (проигрыш)
        casino.declareResult(false);
        assertTrue(casino.isResultDeclared());
        assertEquals("При проигрыше баланс должен остаться уменьшенным на ставку",
                90.0, casino.getBalance(), 0.001);

        System.out.println("Тест 3 пройден: игра с проигрышем");
    }

    @Test(expected = IllegalStateException.class)
    public void testInsufficientBalance() {
        System.out.println("=== Тест 4: Недостаточный баланс ===");

        // Устанавливаем маленький баланс
        casino.setBalance(5.0);

        // Попытка сделать ставку должна выбросить исключение
        casino.placeBet();
    }

    @Test(expected = IllegalStateException.class)
    public void testStartGameWithoutBet() {
        System.out.println("=== Тест 5: Запуск игры без ставки ===");

        // Попытка запустить игру без ставки должна выбросить исключение
        casino.startGame();
    }

    @Test(expected = IllegalStateException.class)
    public void testCancelBetWithoutBet() {
        System.out.println("=== Тест 6: Отмена несуществующей ставки ===");

        // Попытка отменить несуществующую ставку
        casino.cancelBet();
    }

    @Test
    public void testModelCoverage() {
        System.out.println("=== Тест 7: Проверка покрытия всех состояний ===");

        // Проверяем начальное состояние
        assertFalse("Начальное состояние: ставка не сделана", casino.isBetPlaced());
        assertFalse("Начальное состояние: игра не запущена", casino.isGameRunning());
        assertFalse("Начальное состояние: результат не объявлен", casino.isResultDeclared());
        assertEquals("Начальный баланс", 100.0, casino.getBalance(), 0.001);

        // Переход: сделать ставку
        casino.placeBet();
        assertTrue("После placeBet: ставка сделана", casino.isBetPlaced());
        assertFalse("После placeBet: игра не запущена", casino.isGameRunning());

        // Переход: отменить ставку
        casino.cancelBet();
        assertFalse("После cancelBet: ставка отменена", casino.isBetPlaced());

        // Полный цикл
        casino.placeBet();
        casino.startGame();
        assertTrue("После startGame: игра запущена", casino.isGameRunning());

        casino.declareResult(true);
        assertTrue("После declareResult: результат объявлен", casino.isResultDeclared());
        assertFalse("После declareResult: игра не запущена", casino.isGameRunning());

        System.out.println("Тест 7 пройден: все состояния модели проверены");
    }

    @Test
    public void testMultipleGames() {
        System.out.println("=== Тест 8: Несколько игр подряд ===");

        double initialBalance = casino.getBalance();
        int gamesCount = 3;

        for (int i = 1; i <= gamesCount; i++) {
            System.out.println("  Игра #" + i);

            casino.placeBet();
            casino.startGame();

            // Чередуем выигрыши и проигрыши
            boolean win = (i % 2 == 1); // нечетные - выигрыш, четные - проигрыш
            casino.declareResult(win);

            // Сброс для следующей игры
            casino.resetState();
        }

        // После 3 игр: выигрыш, проигрыш, выигрыш
        // 100 -10 +20 = 110, затем 110 -10 = 100, затем 100 -10 +20 = 110
        assertEquals("Баланс после нескольких игр",
                110.0, casino.getBalance(), 0.001);

        System.out.println("Тест 8 пройден: несколько игр подряд");
    }
}

// Класс для тестирования модели казино
class CasinoGameSimpleTest {
    private boolean betPlaced = false;
    private boolean gameRunning = false;
    private boolean resultDeclared = false;
    private double balance = 100.0;
    private double currentBet = 0.0;

    public void placeBet() {
        if (balance < 10.0) {
            throw new IllegalStateException("Недостаточно средств для ставки. Баланс: " + balance);
        }
        currentBet = 10.0;
        balance -= currentBet;
        betPlaced = true;
        gameRunning = false;
        resultDeclared = false;
        System.out.println("    -> Ставка сделана: " + currentBet + " (баланс: " + balance + ")");
    }

    public void cancelBet() {
        if (!betPlaced) {
            throw new IllegalStateException("Нет активной ставки для отмены");
        }
        balance += currentBet;
        currentBet = 0.0;
        betPlaced = false;
        gameRunning = false;
        resultDeclared = false;
        System.out.println("    -> Ставка отменена (баланс: " + balance + ")");
    }

    public void startGame() {
        if (!betPlaced) {
            throw new IllegalStateException("Нет активной ставки для запуска игры");
        }
        gameRunning = true;
        resultDeclared = false;
        System.out.println("    -> Игра запущена");
    }

    public void declareResult(boolean win) {
        if (!gameRunning) {
            throw new IllegalStateException("Игра не запущена, нельзя объявить результат");
        }
        resultDeclared = true;
        gameRunning = false;
        if (win) {
            balance += currentBet * 2; // выигрыш 2x
            System.out.println("    -> Выигрыш! +" + (currentBet * 2) + " (баланс: " + balance + ")");
        } else {
            System.out.println("    -> Проигрыш (баланс: " + balance + ")");
        }
        currentBet = 0.0; // сбрасываем ставку после игры
    }

    // Сброс состояния (кроме баланса)
    public void resetState() {
        betPlaced = false;
        gameRunning = false;
        resultDeclared = false;
        currentBet = 0.0;
        System.out.println("    -> Состояние сброшено");
    }

    // Полный сброс (включая баланс)
    public void fullReset() {
        resetState();
        balance = 100.0;
        System.out.println("    -> Полный сброс (баланс: " + balance + ")");
    }

    // Геттеры
    public boolean isBetPlaced() {
        return betPlaced;
    }

    public boolean isGameRunning() {
        return gameRunning;
    }

    public boolean isResultDeclared() {
        return resultDeclared;
    }

    public double getBalance() {
        return balance;
    }

    public void setBalance(double balance) {
        this.balance = balance;
    }

    public double getCurrentBet() {
        return currentBet;
    }
}